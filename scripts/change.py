# EcoScepter/scripts/change.py
import numpy as np

def normalize(arr: np.ndarray) -> np.ndarray:
    vmin = np.nanmin(arr)
    vmax = np.nanmax(arr)
    if vmax == vmin:
        return np.zeros_like(arr, dtype=np.float32)
    return (arr - vmin) / (vmax - vmin)

def delta(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if a.shape != b.shape:
        raise ValueError("Input arrays must have the same shape")
    return b - a

def ndvi_slope(years: np.ndarray, ndvi_stack: np.ndarray) -> np.ndarray:
    t = years[:, None, None]
    y = ndvi_stack.astype(np.float32)

    valid = ~np.isnan(y)
    count = np.sum(valid, axis=0)

    t_mean = np.nanmean(t, axis=0)
    y_mean = np.nanmean(y, axis=0)

    cov = np.nanmean((t - t_mean) * (y - y_mean), axis=0)
    var = np.nanmean((t - t_mean) ** 2, axis=0)

    slope = cov / (var + 1e-6)
    slope[count < 3] = np.nan
    return slope

def composite_change_score(
    d_ndvi: np.ndarray,
    d_ndbi: np.ndarray,
    ndvi_baseline: np.ndarray,
    w_ndvi: float = 0.7,
    w_ndbi: float = 0.3,
) -> np.ndarray:
    if d_ndvi.shape != d_ndbi.shape:
        raise ValueError("Input arrays must have the same shape")
    ndvi_weight = np.clip(ndvi_baseline, 0.0, 1.0)
    ndvi_loss = -d_ndvi 
    weighted_loss = ndvi_loss * ndvi_weight
    ndbi_gain = d_ndbi 
    score = (w_ndvi * weighted_loss) + (w_ndbi * np.clip(ndbi_gain, -0.5, 0.5))
    return score

def compute_extended_stats(
    change_arr: np.ndarray, 
    mask: np.ndarray, 
    loss_mask: np.ndarray, 
    gain_mask: np.ndarray
) -> dict:
    valid_change = change_arr[mask]
    loss_vals = change_arr[mask & loss_mask]
    avg_loss = np.mean(loss_vals) if loss_vals.size > 0 else 0.0
    
    gain_vals = change_arr[mask & gain_mask]
    avg_gain = np.mean(gain_vals) if gain_vals.size > 0 else 0.0
    
    return {
        "avg_loss_val": float(avg_loss), "avg_gain_val": float(avg_gain),
        "std_dev": float(np.std(valid_change)) if valid_change.size > 0 else 0.0,
        "min_val": float(np.min(valid_change)) if valid_change.size > 0 else 0.0,
        "max_val": float(np.max(valid_change)) if valid_change.size > 0 else 0.0
    }