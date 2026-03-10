# EcoScepter/scripts/io.py
import rasterio
import numpy as np
import os
import re
from datetime import datetime
from rasterio.warp import transform_bounds

BAND_ORDER = {
    "R": 0, "G": 1, "B": 2, "NIR": 3, "SWIR": 4,
}

DATE_RE_1 = re.compile(r"(\d{2})_(\d{2})_(\d{4})")
DATE_RE_2 = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
DATE_RE_3 = re.compile(r"(\d{4})(\d{2})(\d{2})")

def extract_date(path: str) -> datetime:
    name = os.path.basename(path)
    m1 = DATE_RE_1.search(name)
    if m1: return datetime(int(m1.group(3)), int(m1.group(2)), int(m1.group(1)))
    m2 = DATE_RE_2.search(name)
    if m2: return datetime(int(m2.group(1)), int(m2.group(2)), int(m2.group(3)))
    m3 = DATE_RE_3.search(name)
    if m3: return datetime(int(m3.group(1)), int(m3.group(2)), int(m3.group(3)))
    raise ValueError(f"ERR_DATE_PARSE: {name}")

def read_bands(path: str) -> np.ndarray:
    with rasterio.open(path) as src:
        arr = src.read().astype(np.float32)
    return arr

def read_metadata(path: str) -> dict:
    with rasterio.open(path) as src:
        meta = {
            "driver": src.driver, "width": src.width, "height": src.height,
            "count": src.count, "crs_raw": src.crs.to_string() if src.crs else "Undefined",
            "nodata": src.nodata, "tags": src.tags()
        }
        bounds = src.bounds
        meta["bounds_native"] = {"left": bounds.left, "bottom": bounds.bottom, "right": bounds.right, "top": bounds.top}
        try:
            if src.crs:
                wgs_b = transform_bounds(src.crs, "EPSG:4326", bounds.left, bounds.bottom, bounds.right, bounds.top)
                meta["bounds_wgs84"] = {"min_lon": wgs_b[0], "min_lat": wgs_b[1], "max_lon": wgs_b[2], "max_lat": wgs_b[3]}
                meta["center"] = {"lat": (wgs_b[1] + wgs_b[3]) / 2, "lon": (wgs_b[0] + wgs_b[2]) / 2}
            else:
                meta["error"] = "CRS Undefined - Cannot determine Lat/Lon"
        except Exception as e:
            meta["error"] = str(e)
        return meta