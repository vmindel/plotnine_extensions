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

## Pies at (x, y): geom_scatterpie (R's scatterpie)

```python
# wide: one row per pie, one column per slice
pnx.geom_scatterpie(cols=["A", "B", "C"], legend_name="cell_type",
                    unit="data")
# long: one row per slice
pnx.geom_scatterpie(aes(fill="cls", amount="n", pie="id", r="r"),
                    unit="pt", r=10, start=0, clockwise=True)
pnx.geom_scatterpie_legend([0.5, 1], x=10, y=0, labels=None, unit="data")
```

- `unit="pt"` (default, r=8): radius in points; round on any axes
  including log scales, no `coord_fixed` needed. Use on ordinary scatter
  plots.
- `unit="data"`: radius in x-axis units (spot size, grid cell); needs
  `coord_fixed()` or pies become ellipses. Axes expand to fit pies.
  Default r = 0.45 x smallest distance between centres.
- Long data: rows at the same (x, y) are one pie unless `pie` is mapped.
  `amount` omitted counts rows; repeated pie+slice rows are summed.
- Slice order: `fill` levels; make it a pandas Categorical to control it.
- Area proportional to a count: map `r` to `k * np.sqrt(n)` and label
  the key with `labels=lambda r: f"{(r / k) ** 2:.0f}"`.
- `pnx.geom_scatterpie_legend` takes radii in the same `unit` as the
  pies; (x, y) is the bottom of the nested circles, in data coordinates.
- Overlapping pies are not repelled; pt-unit pies at the panel edge are
  clipped (widen scale `expand`).
