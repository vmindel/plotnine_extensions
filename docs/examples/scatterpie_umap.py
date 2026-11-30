import numpy as np
import pandas as pd
from plotnine import (
    aes, coord_fixed, geom_point, ggplot, scale_fill_manual, theme_void,
)

from plotnine_extensions import geom_scatterpie, geom_scatterpie_legend

rng = np.random.default_rng(3)
centres = np.array([
    [-7, 4], [-3, 6], [1, 7], [5, 5], [-6, -2], [-1, 1], [4, 0], [-3, -6], [3, -5],
], float)
size = rng.integers(150, 1500, len(centres))
cells = pd.concat([
    pd.DataFrame({"x": cx + rng.normal(0, 0.9, n), "y": cy + rng.normal(0, 0.9, n)})
    for (cx, cy), n in zip(centres, size)
])
ko = rng.beta(2, 2, len(centres))
ko[[2, 6]] = [0.92, 0.08]  # one KO-specific, one WT-specific cluster

# Long data: one row per cluster and condition
k = 0.035  # radius = k * sqrt(cells), so pie area is proportional to size
clusters = pd.DataFrame({
    "x": np.repeat(centres[:, 0], 2),
    "y": np.repeat(centres[:, 1], 2),
    "condition": pd.Categorical(["WT", "KO"] * len(centres), ["WT", "KO"]),
    "cells": np.column_stack([size * (1 - ko), size * ko]).ravel(),
    "r": np.repeat(k * np.sqrt(size), 2),
})

p = (
    ggplot(clusters, aes("x", "y"))
    + geom_point(cells, color="#9e9e9e", size=0.6, stroke=0, alpha=0.35)
    + geom_scatterpie(aes(fill="condition", amount="cells", r="r"), unit="data")
    + geom_scatterpie_legend(
        k * np.sqrt([200, 600, 1500]), x=7.5, y=-8,
        labels=lambda r: f"{(r / k) ** 2:.0f} cells",
    )
    + scale_fill_manual(values={"WT": "#7f7f7f", "KO": "#d62728"})
    + coord_fixed()
    + theme_void()
)
