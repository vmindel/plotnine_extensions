# Pie and donut charts

plotnine has no `coord_polar`; do not try `geom_bar` + polar coordinates.

```python
pnx.ggpie(df, "cell_type", y="n", label="percent", inner=0, start=0,
          clockwise=True, label_r=None, label_size=9, label_color="black")
```

- One call: slices, labels, `coord_fixed()`, `theme_void()`. Add
  `facet_wrap(...)` for one pie per panel, fill scales and themes on top.
- `fill` (positional): slice column; order follows its categorical
  levels. `y`: amounts summed per slice; omit to count rows.
- `label`: `"percent"`, `"count"`, a column name, or `None`.
- `inner=0.5` makes a donut. `label_r > 1` places labels outside (limits
  are expanded to fit).

Building it yourself:

```python
(ggplot(df, aes(fill="cell_type", y="n"))
 + pnx.geom_pie(inner=0.5)
 + geom_text(stat=pnx.stat_pie_label(inner=0.5, r=0.75))
 + coord_fixed() + theme_void())
```

- `pnx.geom_pie` uses `pnx.stat_pie`; without `coord_fixed()` the pie is
  an ellipse.
- `pnx.stat_pie_label` needs the same `inner`, `start`, `clockwise` as
  the pie, or labels miss their slices. Default label is the percentage;
  map `label` to a column or `after_stat("count")` to change it.
- Computed variables: `count`, `prop`, `percent` (string).
- The pie sits at the origin with radius 1; pies at data coordinates
  (scatterpie) are not supported.
