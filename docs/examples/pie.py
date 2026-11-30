import pandas as pd
from plotnine import facet_wrap, scale_fill_brewer

from plotnine_extensions import ggpie

# Cell-type composition of two samples
cells = pd.DataFrame({
    "sample": ["WT"] * 4 + ["KO"] * 4,
    "cell_type": ["T cell", "B cell", "Monocyte", "NK"] * 2,
    "n": [420, 180, 260, 90, 310, 240, 330, 60],
})
cells["sample"] = pd.Categorical(cells["sample"], ["WT", "KO"])

p = (
    ggpie(cells, "cell_type", y="n", inner=0.5)
    + facet_wrap("sample")
    + scale_fill_brewer(type="qual", palette="Set2")
)
