# EcoScepter/scripts/masking.py
import numpy as np

def valid_data_mask(arr: np.ndarray) -> np.ndarray:
    if arr.ndim != 3:
        raise ValueError("Expected array shape (bands, H, W)")
    mask = np.ones(arr.shape[1:], dtype=bool)
    for b in range(arr.shape[0]):
        band = arr[b]
        mask &= np.isfinite(band)
    return mask

def water_mask_from_mndwi(mndwi: np.ndarray, threshold: float = 0.0) -> np.ndarray:
    return mndwi > threshold

def apply_masks(*arrays: np.ndarray, mask: np.ndarray) -> list:
    out = []
    for arr in arrays:
        if arr.shape != mask.shape:
            raise ValueError("Mask and array shape mismatch")
        masked = arr.copy()
        masked[~mask] = np.nan
        out.append(masked)
    return out