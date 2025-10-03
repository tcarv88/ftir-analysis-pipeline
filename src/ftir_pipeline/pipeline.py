from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Literal
import numpy as np
import pandas as pd

from .io_utils import (
    list_files_any, mode_hint_from_file, read_numeric_table,
    column_scan_report, extract_with_mode
)
from .preprocessing import (
    asls_baseline, savgol_smooth, linear_regrid, standardize_direction,
    normalize_none, normalize_max1, normalize_vector, normalize_area1, normalize_minmax01,
    guess_mode_from_values
)
from .bands import parse_bands_windows, parse_maxima_to_bands, find_band_limits_adaptive

NormName = Literal["none", "max1", "vector", "area1", "minmax"]

@dataclass
class PipelineConfig:
    input_path: str
    # extraction / pairing
    pairing: Literal["auto","first","odd-even","manual-x"] = "auto"
    manual_x: Optional[List[int]] = None
    min_pts: int = 16
    # range & regrid
    range_lo: Optional[float] = None
    range_hi: Optional[float] = None
    regrid: Literal["none","union","intersection","custom"] = "union"
    custom_start: Optional[float] = None
    custom_end: Optional[float] = None
    custom_step: float = 1.0
    # mode & conversion
    mode: Optional[Literal["absorbance","transmittance01","transmittance100"]] = None
    convert_transmittance: bool = True
    # preprocessing
    baseline: bool = False
    lam: float = 1e5
    p: float = 0.01
    niter: int = 10
    smoothing: bool = False
    window: int = 11
    polyorder: int = 3
    # normalization
    normalization: NormName = "none"
    # outputs
    outdir: str = "outputs"
    # bands (optional)
    bands_str: Optional[str] = None              # e.g., "1730:1700-1760;1510:1490-1530" OR "1730;1600;1510"
    maxima_half_width: float = 30.0
    percentages_basis: Literal["total","bandsum"] = "total"

def _convert_transmittance_if_needed(spectra: Dict[str, Tuple[np.ndarray,np.ndarray]], mode: str, do_convert: bool):
    if not (mode.startswith("transmittance") and do_convert):
        return spectra
    out = {}
    for k, (x, y) in spectra.items():
        y = y.astype(float)
        if mode.endswith("100"):
            y = y / 100.0
        y = np.clip(y, 1e-12, None)
        out[k] = (x, -np.log10(y))
    return out

def run_pipeline(**kwargs):
    cfg = PipelineConfig(**kwargs)
    Path(cfg.outdir).mkdir(parents=True, exist_ok=True)

    base_path = Path(cfg.input_path)
    if not base_path.exists():
        raise FileNotFoundError(cfg.input_path)

    files = list_files_any(base_path)
    if not files:
        raise RuntimeError("No .xlsx/.xls/.csv files found.")

    spectra: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    mode_hints: List[str] = []

    # --------- extraction ---------
    for f in files:
        hint = mode_hint_from_file(f)
        if hint:
            mode_hints.append(hint)

        df = read_numeric_table(f)
        if df.shape[1] < 2:
            continue

        # console report (ok for CLI)
        column_scan_report(df, f.name)

        spec = extract_with_mode(
            df, f.name, pairing=cfg.pairing, manual_x=cfg.manual_x, min_pts=cfg.min_pts
        )
        for k, (x, y) in spec.items():
            x, y = standardize_direction(x, y)
            spectra[k] = (x, y)

    if not spectra:
        raise RuntimeError("No spectra extracted from input.")

    # --------- decide mode & convert ---------
    allY = np.concatenate([v[1] for v in spectra.values()])
    mode_from_values = guess_mode_from_values(allY) or "absorbance"
    if cfg.mode is None:
        if ("absorbance" in mode_hints) and ("transmittance" not in mode_hints):
            merged = "absorbance"
        elif ("transmittance" in mode_hints) and ("absorbance" not in mode_hints):
            merged = "transmittance01" if (mode_from_values == "transmittance01") else ("transmittance100" if mode_from_values == "transmittance100" else "transmittance01")
        else:
            merged = mode_from_values
    else:
        merged = cfg.mode
    spectra = _convert_transmittance_if_needed(spectra, merged, cfg.convert_transmittance)

    # --------- range selection ---------
    xs_all = []
    for (x, _) in spectra.values():
        xv = x[np.isfinite(x)]
        if xv.size:
            xs_all.append(xv)
    x_all = np.concatenate(xs_all); pos = x_all[x_all > 0]
    if pos.size:
        x_all = pos
    xmin, xmax = float(np.nanmin(x_all)), float(np.nanmax(x_all))
    lo = cfg.range_lo if cfg.range_lo is not None else xmin
    hi = cfg.range_hi if cfg.range_hi is not None else xmax
    if lo > hi:
        lo, hi = hi, lo

    kept = {}
    for k, (x, y) in spectra.items():
        m = (x >= lo) & (x <= hi) & np.isfinite(y) & np.isfinite(x)
        if np.sum(m) >= 3:
            x2, y2 = x[m], y[m]
            x2, y2 = standardize_direction(x2, y2)
            kept[k] = (x2, y2)
    spectra = kept
    if not spectra:
        raise RuntimeError("All spectra removed by range selection. Adjust range.")

    # --------- regridding ---------
    grids = {tuple(np.round(v[0].astype(float), 6)) for v in spectra.values()}
    same_grid = len(grids) == 1
    if not same_grid and cfg.regrid != "none":
        if cfg.regrid == "intersection":
            sets = [np.round(v[0].astype(float), 4) for v in spectra.values()]
            common = sets[0]
            for s in sets[1:]:
                common = np.intersect1d(common, s)
            common_x = np.array(common, dtype=float)
        elif cfg.regrid == "custom":
            start = cfg.custom_start if cfg.custom_start is not None else lo
            end = cfg.custom_end if cfg.custom_end is not None else hi
            step = cfg.custom_step
            common_x = np.arange(start, end + 0.5 * step, step, dtype=float)
        else:  # union
            common_x = np.unique(np.concatenate([v[0] for v in spectra.values()]))
        common_x = np.sort(common_x)
        for k in list(spectra.keys()):
            x, y = spectra[k]
            spectra[k] = (common_x.copy(), linear_regrid(x, y, common_x))

    # --------- build matrix ---------
    sample_names = list(spectra.keys())
    X = spectra[sample_names[0]][0]
    Y = np.column_stack([spectra[s][1] for s in sample_names])

    row_has_data = np.isfinite(Y).any(axis=1)
    X = X[row_has_data]; Y = Y[row_has_data, :]

    # --------- normalization ---------
    norms = {
        "none": normalize_none,
        "max1": normalize_max1,
        "vector": normalize_vector,
        "area1": lambda z: normalize_area1(X, z),
        "minmax": normalize_minmax01,
    }
    if cfg.normalization not in norms:
        raise ValueError(f"Unknown normalization: {cfg.normalization}")
    Yn = norms[cfg.normalization](Y)

    # --------- (optional) baseline and smoothing were already applied before matrixing in original script.
    # Here users can run baseline/smoothing BEFORE normalization if desired.
    if cfg.baseline:
        for j in range(Yn.shape[1]):
            base = asls_baseline(np.nan_to_num(Yn[:, j], nan=0.0), lam=cfg.lam, p=cfg.p, niter=cfg.niter)
            Yn[:, j] = Yn[:, j] - base

    if cfg.smoothing:
        for j in range(Yn.shape[1]):
            Yn[:, j] = savgol_smooth(np.nan_to_num(Yn[:, j], nan=0.0), window=cfg.window, polyorder=cfg.polyorder)

    # --------- save normalized spectra ---------
    out_norm = Path(cfg.outdir) / "normalized_spectra.xlsx"
    norm_df = pd.DataFrame({"wavenumber_cm-1": X})
    for i, s in enumerate(sample_names):
        norm_df[s] = Yn[:, i]
    with pd.ExcelWriter(out_norm) as writer:
        norm_df.to_excel(writer, index=False, sheet_name="normalized")
        pd.DataFrame({"sample": sample_names}).to_excel(writer, index=False, sheet_name="samples")
    print(f"Saved normalized spectra: {out_norm}")

    # --------- optional band analysis ---------
    if cfg.bands_str:
        if ":" in cfg.bands_str or ("-" in cfg.bands_str):
            bands = parse_bands_windows(cfg.bands_str)
        else:
            bands = parse_maxima_to_bands(cfg.bands_str, cfg.maxima_half_width)

        rows = []
        for j, s in enumerate(sample_names):
            y = Yn[:, j]
            for bname, (blo, bhi) in bands.items():
                m = (X >= blo) & (X <= bhi) & np.isfinite(y)
                if m.sum() < 3:
                    rows.append({"sample": s, "band": bname, "area": np.nan,
                                 "left": np.nan, "right": np.nan,
                                 "peak_pos": np.nan, "peak_height": np.nan})
                    continue
                xb = X[m]; yb = y[m]
                p_idx = int(np.nanargmax(yb))
                li, ri = find_band_limits_adaptive(xb, yb, p_idx, rel_threshold=0.02, abs_threshold=0.0, confirm=1)
                if ri - li + 1 < 2:
                    li = max(0, p_idx - 1); ri = min(len(yb) - 1, p_idx + 1)
                xb2 = xb[li:ri+1]; yb2 = yb[li:ri+1]
                area = np.trapz(np.nan_to_num(yb2), xb2)
                rows.append({
                    "sample": s, "band": bname, "area": float(area),
                    "left": float(xb2.min()), "right": float(xb2.max()),
                    "peak_pos": float(xb2[np.nanargmax(yb2)]), "peak_height": float(np.nanmax(yb2))
                })
        df_areas = pd.DataFrame(rows)
        wide_areas = df_areas.pivot(index="band", columns="sample", values="area").reset_index()

        totals = np.trapz(np.nan_to_num(Yn), X, axis=0)
        rel_rows = []
        for i, s in enumerate(sample_names):
            sub = df_areas[df_areas["sample"] == s]
            if cfg.percentages_basis == "bandsum":
                tot = float(sub["area"].sum()) if sub["area"].notna().any() else np.nan
            else:
                tot = float(totals[i]) if np.isfinite(totals[i]) and totals[i] != 0 else np.nan
            for _, r in sub.iterrows():
                pct = (r["area"] / tot * 100.0) if (tot is not None and np.isfinite(tot) and tot != 0) else np.nan
                rel_rows.append({"sample": s, "band": r["band"], "percent": pct})
        df_pct = pd.DataFrame(rel_rows)
        wide_pct = df_pct.pivot(index="band", columns="sample", values="percent").reset_index()

        out_bands = Path(cfg.outdir) / "band_analysis.xlsx"
        with pd.ExcelWriter(out_bands) as writer:
            wide_areas.to_excel(writer, index=False, sheet_name="areas")
            wide_pct.to_excel(writer, index=False, sheet_name="percentages")
            df_areas.to_excel(writer, index=False, sheet_name="areas_long")
            df_pct.to_excel(writer, index=False, sheet_name="percentages_long")
        print(f"Saved band analysis: {out_bands}")

    return {"X": X, "Y": Y, "Yn": Yn, "samples": sample_names}
