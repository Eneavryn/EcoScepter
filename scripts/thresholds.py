# EcoScepter/scripts/thresholds.py
import numpy as np

def rosins_threshold(score: np.ndarray) -> float:
    data = score[np.isfinite(score)]
    data = data[data > 0] 
    
    if data.size < 100: return 0.3
        
    hist, bin_edges = np.histogram(data, bins=100)
    bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
    
    peak_idx = np.argmax(hist)
    peak_x = bin_centers[peak_idx]
    peak_y = hist[peak_idx]
    
    try:
        last_idx = np.where(hist > 0)[0][-1]
    except IndexError:
        return 0.3
        
    last_x = bin_centers[last_idx]
    last_y = hist[last_idx]
    
    a = peak_y - last_y
    b = last_x - peak_x
    c = (peak_x * last_y) - (last_x * peak_y)
    
    normalization = np.sqrt(a**2 + b**2)
    if normalization == 0: return 0.3

    distances = []
    candidates = range(peak_idx, last_idx)
    
    if not candidates: return 0.3
        
    for i in candidates:
        x0 = bin_centers[i]
        y0 = hist[i]
        d = np.abs(a*x0 + b*y0 + c) / normalization
        distances.append(d)
        
    corner_local_idx = np.argmax(distances)
    corner_idx = candidates[corner_local_idx]
    return float(bin_centers[corner_idx])

def aggressiveness_to_threshold(score: np.ndarray, aggressiveness: float) -> float:
    rosin_t = rosins_threshold(score)
    modifier = 1.0 - (aggressiveness - 0.5) 
    final_t = rosin_t * modifier
    return float(np.clip(final_t, 0.1, 0.6))

def apply_threshold(score: np.ndarray, threshold: float) -> np.ndarray:
    return score >= threshold

def auto_baseline_threshold(score: np.ndarray, percentile: float = 90.0) -> float:
    return float(np.nanpercentile(score, percentile))