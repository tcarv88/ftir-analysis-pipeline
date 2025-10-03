from __future__ import annotations
import numpy as np

# ---------- Baseline, smoothing, regridding ----------

def asls_baseline(y: np.ndarray, lam: float = 1e5, p: float = 0.01, niter: int = 10) -> np.ndarray:
    y = np.asarray(y, dtype=float).reshape(-1)
    L = y.size
    if L < 3:
        return np.zeros_like(y, dtype=float)
    D = np.zeros((L - 2, L), dtype=float)
    for i in range(L - 2):
        D[i, i]     = 1.0
        D[i, i + 1] = -2.0
        D[i, i + 2] = 1.0
    DTD = lam * (D.T @ D)
    w = np.ones(L, dtype=float)
    for _ in range(int(niter)):
        w_safe = np.clip(w, 1e-8, None)
        W = np.diag(w_safe); Z = W + DTD; rhs = w_safe * y
        try:
            z = np.linalg.solve(Z, rhs)
        except np.linalg.LinAlgError:
            z, *_ = np.linalg.lstsq(Z, rhs, rcond=None)
        w = p * (y > z) + (1.0 - p) * (y < z)
    return z

def savgol_smooth(y: np.ndarray, window: int = 11, polyorder: int = 3) -> np.ndarray:
    n = len(y)
    if n == 0:
        return y
    if window % 2 == 0:
        window += 1
    if window < polyorder + 2:
        window = polyorder + 3 if (polyorder + 3) % 2 == 1 else polyorder + 4
    half = window // 2
    y_sm = np.empty_like(y, dtype=float)
    x_idx = np.arange(n, dtype=float)
    for i in range(n):
        lo = max(0, i - half); hi = min(n, i + half + 1)
        xi = x_idx[lo:hi]; yi = y[lo:hi]; xc = xi - xi.mean()
        try:
            deg = min(polyorder, len(xi) - 1)
            coeff = np.polyfit(xc, yi, deg); y_sm[i] = np.polyval(coeff, x_idx[i] - xi.mean())
        except np.linalg.LinAlgError:
            y_sm[i] = yi.mean()
    return y_sm

def linear_regrid(x_src: np.ndarray, y_src: np.ndarray, x_target: np.ndarray) -> np.ndarray:
    return np.interp(x_target, x_src, y_src, left=np.nan, right=np.nan)

def standardize_direction(x: np.ndarray, y: np.ndarray):
    if len(x) == 0:
        return x, y
    return (x[::-1], y[::-1]) if x[0] > x[-1] else (x, y)

# ---------- Normalizations ----------

def normalize_none(Y: np.ndarray) -> np.ndarray: 
    return Y

def normalize_max1(Y: np.ndarray) -> np.ndarray:
    denom = np.nanmax(Y, axis=0)
    denom[~np.isfinite(denom) | (denom == 0)] = 1.0
    return Y / denom

def normalize_vector(Y: np.ndarray) -> np.ndarray:
    denom = np.sqrt(np.nansum(Y**2, axis=0))
    denom[~np.isfinite(denom) | (denom == 0)] = 1.0
    return Y / denom

def normalize_area1(X: np.ndarray, Y: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    areas = np.trapz(np.nan_to_num(Y[mask, :] if mask is not None else Y),
                     X[mask] if mask is not None else X, axis=0)
    areas[~np.isfinite(areas) | (areas == 0)] = 1.0
    return Y / areas

def normalize_minmax01(Y: np.ndarray) -> np.ndarray:
    mn = np.nanmin(Y, axis=0); mx = np.nanmax(Y, axis=0)
    span = mx - mn; span[~np.isfinite(span) | (span == 0)] = 1.0
    return (Y - mn) / span

# ---------- Mode guessers ----------

def guess_mode_from_values(Y: np.ndarray) -> str | None:
    vals = Y[np.isfinite(Y)]
    if vals.size == 0:
        return None
    q1, q9 = np.quantile(vals, [0.01, 0.99])
    neg_frac = float(np.mean(vals < -1e-6))
    if neg_frac > 0.005: 
        return "absorbance"
    if q1 >= -0.01 and q9 <= 1.2:
        return "transmittance01"
    if q1 >= -2 and q9 <= 120:
        return "transmittance100"
    return "absorbance"
