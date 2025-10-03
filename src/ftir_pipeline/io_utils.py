from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

# ---------- File helpers ----------

def list_files_any(path: Path) -> List[Path]:
    if path.is_file():
        return [path]
    files: List[Path] = []
    for ext in ("*.xlsx", "*.xls", "*.csv"):
        files.extend(path.glob(ext))
    return sorted(files)

def mode_hint_from_file(path: Path) -> Optional[str]:
    try:
        if path.suffix.lower() in (".xlsx", ".xls"):
            df0 = pd.read_excel(path, header=None, dtype=str)
        elif path.suffix.lower() == ".csv":
            df0 = pd.read_csv(path, header=None, dtype=str)
        else:
            return None
        sample = df0.head(50).astype(str).fillna("").values.ravel().tolist()
        blob = " ".join(sample).lower()
        if "absorb" in blob: return "absorbance"
        if "transmi" in blob: return "transmittance"
        return None
    except Exception:
        return None

def read_numeric_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in (".xlsx", ".xls"):
        df0 = pd.read_excel(path, header=None, dtype=str)
    elif path.suffix.lower() == ".csv":
        df0 = pd.read_csv(path, header=None, dtype=str)
    else:
        raise ValueError(f"Unsupported file: {path}")
    def to_num_series(s):
        s2 = s.astype(str).str.replace(",", ".", regex=False)
        return pd.to_numeric(s2, errors="coerce")
    df_num = df0.apply(to_num_series).dropna(how="all")
    keep_cols = [c for c in df_num.columns if np.isfinite(df_num[c].to_numpy()).sum() >= 5]
    df_num = df_num[keep_cols].reset_index(drop=True)
    return df_num

# ---------- Column detection ----------

def monotonic_strength(v: np.ndarray) -> Tuple[float, int]:
    v = np.asarray(v, dtype=float); v = v[np.isfinite(v)]
    if v.size < 16: return 0.0, 0
    d = np.diff(v); pos = int(np.sum(d > 0)); neg = int(np.sum(d < 0)); tot = pos + neg
    if tot == 0: return 0.0, 0
    frac_inc = pos / tot; frac_dec = neg / tot
    return (frac_inc, +1 if frac_inc >= 0.5 else 0) if frac_inc >= frac_dec else (frac_dec, -1 if frac_dec >= 0.5 else 0)

def is_x_like(col: np.ndarray) -> bool:
    col = np.asarray(col, dtype=float); col = col[np.isfinite(col)]
    if col.size < 16: return False
    rng = float(np.nanmax(col) - np.nanmin(col))
    if not np.isfinite(rng) or rng < 100.0:
        return False
    frac, sign = monotonic_strength(col)
    return frac >= 0.98 and sign != 0

def is_y_like(col: np.ndarray) -> bool:
    col = np.asarray(col, dtype=float); col = col[np.isfinite(col)]
    if col.size < 16: return False
    rng = float(np.nanmax(col) - np.nanmin(col))
    if not np.isfinite(rng) or rng <= 0.0: return False
    frac, sign = monotonic_strength(col)
    return not (frac >= 0.98 and sign != 0)

def column_scan_report(df: pd.DataFrame, filename: str) -> None:
    print(f"\n--- COLUMN SCAN: {filename} ---")
    print("idx | finite | min..max (span) | mono_frac | dir | X_like | Y_like")
    for i, c in enumerate(df.columns):
        v = df[c].to_numpy(dtype=float)
        finite = int(np.isfinite(v).sum())
        if finite == 0:
            print(f"{i:>3} | {finite:>6} | (no data)")
            continue
        v2 = v[np.isfinite(v)]
        mn, mx = float(np.nanmin(v2)), float(np.nanmax(v2)); span = mx - mn
        frac, sign = monotonic_strength(v2)
        print(f"{i:>3} | {finite:>6} | {mn:.2f}..{mx:.2f} ({span:.2f}) | {frac:5.3f} | {sign:+d} | {is_x_like(v2)} | {is_y_like(v2)}")

# ---------- X/Y pairing/extraction ----------

def extract_with_mode(
    df: pd.DataFrame, filename: str, pairing: str, manual_x: Optional[List[int]], min_pts: int
) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    spectra: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    ncol = df.shape[1]

    if pairing == "first":
        x = df.iloc[:, 0].to_numpy(dtype=float)
        for j in range(1, ncol):
            y = df.iloc[:, j].to_numpy(dtype=float)
            m = np.isfinite(x) & np.isfinite(y)
            if np.sum(m) >= min_pts:
                spectra[f"{filename}:col{j}"] = (x[m], y[m])
        return spectra

    if pairing == "odd-even":
        for i in range(0, ncol - 1, 2):
            x = df.iloc[:, i].to_numpy(dtype=float)
            y = df.iloc[:, i + 1].to_numpy(dtype=float)
            m = np.isfinite(x) & np.isfinite(y)
            if np.sum(m) >= min_pts:
                spectra[f"{filename}:col{i+1}"] = (x[m], y[m])
        return spectra

    if pairing == "manual-x":
        xs = [i for i in (manual_x or []) if 0 <= i < ncol]
        if not xs: 
            return spectra
        for xi in xs:
            x = df.iloc[:, xi].to_numpy(dtype=float)
            for j in range(ncol):
                if j == xi or j in xs: 
                    continue
                y = df.iloc[:, j].to_numpy(dtype=float)
                m = np.isfinite(x) & np.isfinite(y)
                if np.sum(m) >= min_pts:
                    spectra[f"{filename}:X{xi}_col{j}"] = (x[m], y[m])
        return spectra

    # pairing == "auto"
    x_like = [c for c in df.columns if is_x_like(df[c].to_numpy())]
    if len(x_like) == 0 and ncol >= 2:
        x_like = [df.columns[0]]
    if len(x_like) == 1:
        xcol = x_like[0]; x = df[xcol].to_numpy(dtype=float)
        for c in df.columns:
            if c == xcol: continue
            y = df[c].to_numpy(dtype=float)
            m = np.isfinite(x) & np.isfinite(y)
            if np.sum(m) >= min_pts:
                spectra[f"{filename}:{c}"] = (x[m], y[m])
        return spectra

    # fallbacks: parity-based then "best" X
    y_like = [c for c in df.columns if is_y_like(df[c].to_numpy())]
    parities = [int(c) % 2 for c in x_like]
    if len(parities) > 0:
        maj_par = 0 if parities.count(0) >= parities.count(1) else 1
        for i in range(ncol - 1):
            if (i in x_like) and ((i % 2) == maj_par):
                j = i + 1
                if j < ncol and (j in y_like or j not in x_like):
                    x = df[i].to_numpy(dtype=float); y = df[j].to_numpy(dtype=float)
                    m = np.isfinite(x) & np.isfinite(y)
                    if np.sum(m) >= min_pts:
                        spectra[f"{filename}:col{j}"] = (x[m], y[m])
        if spectra:
            return spectra

    # pick best X by range + monotonicity
    best = None; score = -1e18
    for c in x_like or [df.columns[0]]:
        v = df[c].to_numpy(dtype=float); v = v[np.isfinite(v)]
        if v.size < 16: 
            continue
        rng = float(np.nanmax(v) - np.nanmin(v)); frac,_ = monotonic_strength(v)
        sc = rng + 1000.0 * frac
        if sc > score: best = c; score = sc
    if best is None:
        best = df.columns[0]
    x = df[best].to_numpy(dtype=float)
    for c in df.columns:
        if c == best: continue
        y = df[c].to_numpy(dtype=float); m = np.isfinite(x) & np.isfinite(y)
        if np.sum(m) >= min_pts:
            spectra[f"{filename}:{c}"] = (x[m], y[m])
    return spectra
