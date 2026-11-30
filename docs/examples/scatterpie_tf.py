import numpy as np
import pandas as pd
from plotnine import aes, geom_text, ggplot, labs, scale_x_log10, theme_bw

from plotnine_extensions import geom_scatterpie

# Per TF: number of peaks, fraction with its motif, and where peaks fall
rng = np.random.default_rng(1)
tfs = pd.DataFrame({
    "tf": ["Msn2", "Msn4", "Rap1", "Reb1", "Abf1", "Gcn4", "Hsf1", "Sko1"],
    "peaks": [5200, 380, 1300, 9100, 11000, 260, 720, 2400],
    "motif": [0.70, 0.64, 0.84, 0.28, 0.45, 0.80, 0.50, 0.72],
})
where = ["Promoter", "Gene body", "Intergenic"]
long = tfs.loc[tfs.index.repeat(3)].assign(
    location=pd.Categorical(where * len(tfs), where),
    frac=rng.dirichlet([6, 2, 2], len(tfs)).ravel(),
)

p = (
    ggplot(long, aes("peaks", "motif"))
    # radius in points: round on a log axis, no coord_fixed needed
    + geom_scatterpie(aes(fill="location", amount="frac", pie="tf"), r=11)
    + geom_text(tfs, aes(label="tf"), size=8, nudge_y=-0.06)
    + scale_x_log10()
    + theme_bw()
    + labs(x="Peaks", y="Fraction of peaks with motif")
)
