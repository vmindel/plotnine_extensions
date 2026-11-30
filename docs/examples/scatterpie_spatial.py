import numpy as np
import pandas as pd
from plotnine import aes, coord_fixed, ggplot, scale_fill_brewer, theme_void

from plotnine_extensions import geom_scatterpie

# Deconvolved cell-type fractions per spot on a hexagonal (Visium-like) grid
rng = np.random.default_rng(7)
cols, rows = np.meshgrid(np.arange(16), np.arange(13))
spots = pd.DataFrame({
    "x": (cols + 0.5 * (rows % 2)).ravel(),
    "y": (rows * np.sqrt(3) / 2).ravel(),
})
d = np.hypot(spots["x"] - 7, spots["y"] - 5)
w = np.column_stack([
    np.exp(-(d / 3.5) ** 2),                                       # tumour core
    np.exp(-((d - 5) / 2) ** 2),                                   # stromal rim
    0.15 + np.exp(-((spots["x"] - 13) ** 2 + (spots["y"] - 2) ** 2) / 6),
    0.1 + 0.2 * rng.random(len(spots)),
]) * rng.gamma(12, 1 / 12, (len(spots), 4))
cell_types = ["Epithelial", "Fibroblast", "Immune", "Endothelial"]
spots[cell_types] = w / w.sum(axis=1, keepdims=True)

p = (
    ggplot(spots, aes("x", "y"))
    # wide data, one column per slice; radius in data units = spot size
    + geom_scatterpie(cols=cell_types, legend_name="cell_type", unit="data")
    + scale_fill_brewer(type="qual", palette="Set2")
    + coord_fixed()
    + theme_void()
)
