# Pie charts

plotnine has no `coord_polar`, so the ggplot2 idiom (`geom_bar` +
`coord_polar("y")`) is not available. `geom_pie` draws the slices as
polygons on a circle of radius 1 at the origin; `ggpie` is the one-call
version, after ggpubr's `ggpie`.

```python
--8<-- "examples/pie.py"
```

![Donut charts](img/pie.png)

## ggpie

```python
ggpie(data, fill, y=None, label="percent", inner=0, start=0,
      clockwise=True, label_r=None, label_size=9, label_color="black")
```

`fill` names the slices; `y` holds amounts, summed per slice, and without
it rows are counted. `label` is `"percent"`, `"count"`, a column of
`data`, or `None`. `inner=0.5` makes a donut. `label_r` above 1 puts the
labels outside the pie. The result has `coord_fixed()` and
`theme_void()`, and takes facets, fill scales and themes on top: one pie
per panel.

## geom_pie

For pies inside your own plot:

```python
(
    ggplot(cells, aes(fill="cell_type", y="n"))
    + geom_pie(inner=0.5)
    + geom_text(stat=stat_pie_label(inner=0.5))
    + coord_fixed()
    + theme_void()
)
```

Without `coord_fixed()` the pie is an ellipse stretched to the panel.
Slices follow the order of the `fill` levels, clockwise from 12 o'clock;
`start` (degrees) and `clockwise=False` change that. Edges are white by
default; `color=None` removes them.

`stat_pie_label` places one row per slice. Give it the same `inner`,
`start` and `clockwise` as the pie. Its label is the percentage unless
you map `label`, either to a column or to `after_stat("count")` or
`after_stat("prop")`.

Computed variables for both stats: `count`, `prop`, `percent` (a string
such as `"34%"`; rounded, so the labels need not sum to 100).

Pies cannot be placed at data coordinates (as with scatterpie), and the
radius is fixed at 1.

## geom_scatterpie: pies at positions

After R's scatterpie: a pie at each (`x`, `y`), for compositions that
belong to a place. Typical uses are cell-type fractions per spatial
transcriptomics spot, condition shares per cluster on a UMAP, and a
summary scatter with one pie per TF or sample.

Wide data, one row per pie and a column per slice, as deconvolution
output usually is:

```python
--8<-- "examples/scatterpie_spatial.py"
```

![Cell-type fractions per spot](img/scatterpie_spatial.png)

Long data, one row per slice: map the slice to `fill` and its size to
`amount`. Rows at the same (`x`, `y`) form one pie; map `pie` when
several pies share a position. Here the radius is mapped so pie area is
proportional to cluster size, and `geom_scatterpie_legend` adds a size
key:

```python
--8<-- "examples/scatterpie_umap.py"
```

![Condition share per UMAP cluster](img/scatterpie_umap.png)

### Radius units

`unit="pt"` (the default) gives the radius in points on the page: pies
stay round on any axes, log scales included, and keep their size when
the figure is resized. Use it for pies on an ordinary scatter plot:

```python
--8<-- "examples/scatterpie_tf.py"
```

![One pie per TF](img/scatterpie_tf.png)

`unit="data"` gives the radius in x-axis units, for pies whose size is
part of the data, such as a spot diameter or a grid cell. The axes
expand to take in whole pies. They are round only with `coord_fixed()`;
without it they stretch with the axes. The default radius is 0.45 of the
smallest distance between two centres, so neighbouring pies do not touch.
With `unit="pt"` it is 8 points.

| Parameter | Default | |
|---|---|---|
| `unit` | `"pt"` | `"pt"` or `"data"` |
| `r` | see above | Radius, a value or mapped column; for area proportional to `n`, map `k * sqrt(n)` |
| `cols` | `None` | Wide data: slice columns, in slice order |
| `legend_name` | `"type"` | With `cols`: the fill variable's name and legend title |
| `start`, `clockwise` | `0`, `True` | As `geom_pie` |

Slices follow the `fill` levels, clockwise from 12 o'clock. Rows with the
same pie and slice are summed; zero slices are dropped.

`geom_scatterpie_legend(radius, x, y, labels=None, unit="data")` draws
nested reference circles with their bottom at (`x`, `y`) in data
coordinates. `labels` is a list or a function of the radius; use the
inverse of your radius formula to label counts. Its `unit` must match
the pies. Points-unit pies can extend past the panel edge and are
clipped there; widen the scale's `expand` if that happens. Overlapping
pies are not moved apart.
