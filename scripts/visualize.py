# EcoScepter/scripts/visualize.py
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib import colormaps

def sanitize_image(img: np.ndarray) -> np.ndarray:
    img = np.nan_to_num(img, nan=0.0, posinf=0.0, neginf=0.0)
    return np.clip(img, 0.0, 1.0).astype(np.float32)

def adjust_display(img: np.ndarray, brightness: float = 1.0, contrast: float = 1.0) -> np.ndarray:
    img = (img - 0.5) * contrast + 0.5
    img = img * brightness
    return np.clip(img, 0.0, 1.0)

def stretch(img: np.ndarray, pmin: float = 2, pmax: float = 98) -> np.ndarray:
    lo, hi = np.nanpercentile(img, (pmin, pmax))
    if hi == lo: return np.zeros_like(img, dtype=np.float32)
    return np.clip((img - lo) / (hi - lo), 0, 1)

def index_to_rgb(index: np.ndarray, cmap_name: str, pmin: float = 2, pmax: float = 98) -> np.ndarray:
    stretched = stretch(index, pmin, pmax)
    cmap = colormaps[cmap_name]
    rgb = cmap(stretched)[..., :3]
    return rgb.astype(np.float32)

def plot_with_grid(img: np.ndarray, bounds: dict, title: str = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 10), constrained_layout=True)
    fig.patch.set_facecolor('#0e1117')
    ax.set_facecolor('#0e1117')
    extent = [bounds["min_lon"], bounds["max_lon"], bounds["min_lat"], bounds["max_lat"]]
    ax.imshow(img, extent=extent)
    ax.tick_params(axis='x', colors='#a1a1aa', labelsize=8)
    ax.tick_params(axis='y', colors='#a1a1aa', labelsize=8)
    ax.yaxis.tick_right()
    ax.xaxis.tick_bottom()
    ax.xaxis.set_major_formatter(ticker.FormatStrFormatter('%.4f'))
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter('%.4f'))
    for spine in ax.spines.values(): spine.set_edgecolor('#30333d')
    if title: ax.set_title(title, color='#e4e4e7', pad=15, fontsize=10)
    return fig