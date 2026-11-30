# Pie and donut charts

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
