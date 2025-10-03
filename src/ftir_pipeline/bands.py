from __future__ import annotations
import re
from typing import Dict, Tuple
import numpy as np

# ---------- Parsers ----------

def parse_exclude_ranges(ranges_str: str):
    out = []
    for token in ranges_str.split(";"):
        tok = token.strip()
        if not tok:
            continue
        m = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)\s*-\s*([0-9]+(?:\.[0-9]+)?)\s*$", tok)
        if not m:
            raise ValueError(f"Invalid range: {tok}")
        a = float(m.group(1)); b = float(m.group(2))
        out.append((min(a, b), max(a, b)))
    return out

def parse_bands_windows(s: str) -> Dict[str, Tuple[float, float]]:
    out: Dict[str, Tuple[float, float]] = {}
    for token in s.split(";"):
        tok = token.strip()
        if not tok:
            continue
        if ":" in tok:
            label, rng = tok.split(":", 1)
            label = label.strip()
        else:
            label, rng = None, tok
        m = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)\s*-\s*([0-9]+(?:\.[0-9]+)?)\s*$", rng)
        if not m:
            raise ValueError(f"Invalid band window: {tok}")
        lo = float(m.group(1)); hi = float(m.group(2))
        if label is None:
            label = f"{(lo + hi)/2:.0f}"
        out[label] = (min(lo, hi), max(lo, hi))
    return out

def parse_maxima_to_bands(maxima_str: str, half_width: float) -> Dict[str, Tuple[float, float]]:
    out: Dict[str, Tuple[float, float]] = {}
    for token in maxima_str.split(";"):
        tok = token.strip()
        if not tok:
            continue
        center = float(tok); lo = center - half_width; hi = center + half_width
        out[str(int(round(center)))] = (min(lo, hi), max(lo, hi))
    return out

# ---------- Peak window detection ----------

def find_band_limits_adaptive(x: np.ndarray, y: np.ndarray, peak_idx: int,
                              rel_threshold: float = 0.02, abs_threshold: float = 0.0, confirm: int = 1):
    n = len(y)
    if n == 0:
        return 0, -1
    peak_height = y[peak_idx]
    thresh = max(abs_threshold, rel_threshold * abs(peak_height))

    li = peak_idx; streak = 0
    for k in range(peak_idx, 0, -1):
        curr, prev = y[k], y[k-1]
        if prev > curr:
            streak = 0; li = k-1; continue
        if (curr - prev) >= thresh:
            streak += 1
        else:
            streak = 0; li = k-1; continue
        if streak >= confirm:
            li = k; break

    ri = peak_idx; streak = 0
    for k in range(peak_idx, n-1):
        curr, nxt = y[k], y[k+1]
        if nxt < curr:
            streak = 0; ri = k+1; continue
        if (nxt - curr) >= thresh:
            streak += 1
        else:
            streak = 0; ri = k+1; continue
        if streak >= confirm:
            ri = k; break

    return int(li), int(ri)
