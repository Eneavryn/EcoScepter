# EcoScepter/scripts/assessment.py
import numpy as np
from scripts.masking import valid_data_mask
from scripts.indices import compute_ndvi, compute_mndwi, compute_ndbi
from scripts.change import normalize

def assess_vegetation(arr: np.ndarray) -> dict:
    valid_mask = valid_data_mask(arr)
    ndvi = compute_ndvi(arr)
    mndwi = compute_mndwi(arr)
    ndbi = compute_ndbi(arr)

    ndvi = np.where(valid_mask, ndvi, np.nan)
    mndwi = np.where(valid_mask, mndwi, np.nan)
    ndbi = np.where(valid_mask, ndbi, np.nan)

    veg_score = normalize(ndvi)

    return {
        "ndvi": ndvi, "mndwi": mndwi, "ndbi": ndbi, "veg_score": veg_score,
    }

def otsu_threshold(data: np.ndarray) -> float:
    data = data[np.isfinite(data)]
    if data.size == 0: return 0.0
        
    hist, bin_edges = np.histogram(data, bins=256, range=(-1, 1))
    bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
    hist = hist.astype(float) / hist.sum()
    
    weight1 = np.cumsum(hist)
    mean1 = np.cumsum(hist * bin_centers)
    global_mean = mean1[-1]
    
    valid_mask = (weight1 > 0) & (weight1 < 1)
    numerator = (global_mean * weight1[valid_mask] - mean1[valid_mask]) ** 2
    denominator = weight1[valid_mask] * (1.0 - weight1[valid_mask])
    
    if denominator.size == 0: return 0.0
    variance = numerator / denominator
    idx = np.argmax(variance)
    real_idx = np.where(valid_mask)[0][idx]
    return float(bin_centers[real_idx])

def auto_tune_assessment_thresholds(ndvi: np.ndarray, mndwi: np.ndarray) -> dict:
    water_t = otsu_threshold(mndwi)
    water_t = float(np.clip(water_t, -0.2, 0.3))
    water_mask = mndwi > water_t
    
    ndvi_land = ndvi[~water_mask]
    ndvi_land = ndvi_land[np.isfinite(ndvi_land)]
    
    if ndvi_land.size < 100:
        return {"water_t": water_t, "clear_t": 0.2, "veg_low": 0.4, "veg_high": 0.8}

    otsu_val = otsu_threshold(ndvi_land)
    buffer = 0.05
    clear_t = float(otsu_val - buffer)
    veg_low = float(otsu_val + buffer)
    clear_t = float(np.clip(clear_t, 0.1, 0.5))
    veg_low = float(np.clip(veg_low, 0.2, 0.6))
    
    veg_cluster = ndvi_land[ndvi_land > otsu_val]
    veg_high = float(np.percentile(veg_cluster, 95)) if veg_cluster.size > 0 else 0.9

    return {"water_t": water_t, "clear_t": clear_t, "veg_low": veg_low, "veg_high": veg_high}