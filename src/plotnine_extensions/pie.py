"""
Pie and donut charts, as ggpubr's ggpie

plotnine has no coord_polar, so the slices are polygons computed in data
space: a circle of radius 1 at the origin. They are round on screen only
with an aspect ratio of 1, which `ggpie` sets with `coord_fixed`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from plotnine import aes, coord_fixed, expand_limits, geom_text, ggplot
from plotnine.geoms.geom_polygon import geom_polygon
from plotnine.mapping.evaluation import after_stat
from plotnine.stats.stat import stat
from plotnine.themes.theme_void import theme_void

__all__ = ["geom_pie", "ggpie", "stat_pie", "stat_pie_label"]

_PIE_PARAMS = {
    "position": "identity",
    "na_rm": False,
    "inner": 0.0,
    "start": 0.0,
    "clockwise": True,
}


def _slices(data: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    One row per slice of a panel: amounts, proportions and angles

    Columns other than the amount keep their first value in the slice, so
    `fill`, `label` and the like survive the stat.
    """
    inner = params["inner"]
    if not 0 <= inner < 1:
        raise ValueError(f"inner must be in [0, 1), got {inner}")
    data = data.copy()
    if "y" in data:
        amount = pd.to_numeric(data["y"], errors="raise")
        if (amount < 0).any():
            raise ValueError("pie amounts (y) must be non-negative")
    else:
        amount = pd.Series(1.0, index=data.index)
    data["count"] = amount.to_numpy(float)
    data = data[np.isfinite(data["count"])]

    agg = {c: "first" for c in data.columns if c not in ("count", "y", "group")}
    agg["count"] = "sum"
    out = data.groupby("group", sort=True).agg(agg).reset_index()
    out = out[out["count"] > 0].reset_index(drop=True)
    total = out["count"].sum()
    if total == 0:
        return out.iloc[:0]
    out["prop"] = out["count"] / total
    out["percent"] = [f"{100 * p:.0f}%" for p in out["prop"]]

    # Angles in radians, measured anticlockwise from +x (matplotlib's
    # convention); slice 1 starts at 12 o'clock + `start` degrees
    sign = -1.0 if params["clockwise"] else 1.0
    cum = np.concatenate([[0.0], np.cumsum(out["prop"].to_numpy())])
    theta0 = np.pi / 2 + sign * np.radians(params["start"])
    out["theta_start"] = theta0 + sign * 2 * np.pi * cum[:-1]
    out["theta_end"] = theta0 + sign * 2 * np.pi * cum[1:]
    return out


class stat_pie(stat):
    """
    Slices of a pie as polygons

    One pie per panel. Each group (by default each level of a discrete
    `fill`) is a slice whose size is the sum of `y` in that group, or
    the number of rows when `y` is not mapped.

    Parameters
    ----------
    inner : float, default=0
        Radius of the hole as a fraction of the outer radius; above 0
        draws a donut.
    start : float, default=0
        Degrees from 12 o'clock at which the first slice begins.
    clockwise : bool, default=True
        Lay slices out clockwise in group order.
    n : int, default=360
        Vertices along a full circle; each slice gets its share.

    Notes
    -----
    Computed variables: ``count`` (amount in the slice), ``prop`` (its
    fraction of the panel), ``percent`` (``prop`` as a string, e.g.
    ``"34%"``).
    """

    REQUIRED_AES = set()
    DEFAULT_PARAMS = {"geom": "pie", **_PIE_PARAMS, "n": 360}
    CREATES = {"count", "prop", "percent"}

    def compute_panel(self, data: pd.DataFrame, scales):
        s = _slices(data, self.params)
        if not len(s):
            return s
        inner = self.params["inner"]
        n = self.params["n"]
        pieces = []
        for _, row in s.iterrows():
            k = max(int(np.ceil(n * row["prop"])), 2) + 1
            t = np.linspace(row["theta_start"], row["theta_end"], k)
            xs, ys = np.cos(t), np.sin(t)
            if inner > 0:
                xs = np.concatenate([xs, inner * xs[::-1]])
                ys = np.concatenate([ys, inner * ys[::-1]])
            elif row["prop"] < 1:
                xs = np.concatenate([[0.0], xs])
                ys = np.concatenate([[0.0], ys])
            piece = pd.DataFrame({"x": xs, "y": ys})
            for col in s.columns:
                if col not in ("x", "y", "theta_start", "theta_end"):
                    piece[col] = row[col]
            pieces.append(piece)
        return pd.concat(pieces, ignore_index=True)


class stat_pie_label(stat):
    """
    Label positions for the slices of a pie

    Use with `geom_text` or `geom_label`, with the same data, grouping
    and `inner`, `start`, `clockwise` as the pie. Without a `label`
    mapping, the label is ``after_stat("percent")``.

    Parameters
    ----------
    r : float, optional
        Distance of the labels from the centre, as a fraction of the
        radius. Default: 0.6 of the way out across the ring. Above 1
        puts them outside the pie.

    Notes
    -----
    Computed variables as `stat_pie`.
    """

    REQUIRED_AES = set()
    DEFAULT_PARAMS = {"geom": "text", **_PIE_PARAMS, "r": None}
    CREATES = {"count", "prop", "percent"}

    def compute_panel(self, data: pd.DataFrame, scales):
        s = _slices(data, self.params)
        if not len(s):
            return s
        inner = self.params["inner"]
        r = self.params["r"]
        if r is None:
            r = inner + 0.6 * (1 - inner)
        mid = (s["theta_start"] + s["theta_end"]) / 2
        s["x"] = r * np.cos(mid)
        s["y"] = r * np.sin(mid)
        # A default here rather than in DEFAULT_AES, where after_stat
        # would override a label mapped to a column
        if "label" not in s:
            s["label"] = s["percent"]
        return s.drop(columns=["theta_start", "theta_end"])


class geom_pie(geom_polygon):
    """
    Pie or donut slices

    Map a discrete variable to `fill` for the slices and, optionally, the
    amounts to `y`; without `y`, rows are counted. Add `coord_fixed()`
    so the pie is round, and usually `theme_void()`. `ggpie` does both.

    Parameters
    ----------
    inner : float, default=0
        Radius of the hole as a fraction of the outer radius.
    start : float, default=0
        Degrees from 12 o'clock at which the first slice begins.
    clockwise : bool, default=True
        Lay slices out clockwise in the order of the `fill` levels.
    """

    DEFAULT_AES = {**geom_polygon.DEFAULT_AES, "color": "white"}
    REQUIRED_AES = set()
    DEFAULT_PARAMS = {**geom_polygon.DEFAULT_PARAMS, "stat": "pie"}


def ggpie(
    data: pd.DataFrame,
    fill: str,
    y: str | None = None,
    label: str | None = "percent",
    inner: float = 0.0,
    start: float = 0.0,
    clockwise: bool = True,
    label_r: float | None = None,
    label_size: float = 9,
    label_color: str = "black",
    **kwargs,
) -> ggplot:
    """
    A pie or donut chart in one call

    Parameters
    ----------
    data : DataFrame
        One row per observation, or one row per slice with `y`.
    fill : str
        Column naming the slices. Slices follow its categorical order,
        or sorted order otherwise.
    y : str, optional
        Column of amounts, summed per slice. Without it, rows are counted.
    label : str or None, default="percent"
        ``"percent"``, ``"count"``, a column of `data` (its first value per
        slice), or `None` for no labels.
    inner : float, default=0
        Hole radius as a fraction of the outer radius; 0.5 is a donut.
    start, clockwise :
        Where the first slice begins (degrees from 12 o'clock) and which
        way slices run.
    label_r : float, optional
        Label distance from the centre as a fraction of the radius;
        above 1 puts labels outside.
    label_size, label_color :
        Text size in points and colour of the labels.
    **kwargs :
        Passed to `geom_pie`, e.g. ``color=None`` to drop the white edges.

    Returns
    -------
    ggplot
        With `coord_fixed` and `theme_void`; add scales, facets or a
        theme on top.
    """
    mapping = aes(fill=fill) if y is None else aes(fill=fill, y=y)
    shape = {"inner": inner, "start": start, "clockwise": clockwise}
    p = ggplot(data, mapping) + geom_pie(**shape, **kwargs)
    if label is not None:
        if label == "percent":
            lab = aes()
        elif label == "count":
            lab = aes(label=after_stat("count.map('{:g}'.format)"))
        elif label in data.columns:
            lab = aes(label=label)
        else:
            raise ValueError(
                f"label must be 'percent', 'count', a column of data or "
                f"None, got {label!r}"
            )
        p += geom_text(
            lab,
            stat=stat_pie_label(**shape, r=label_r),
            size=label_size,
            color=label_color,
        )
        if label_r is not None and label_r > 1:
            # Room for the text itself, which the scales do not see
            m = label_r + 0.3
            p += expand_limits(x=(-m, m), y=(-m, m))
    return p + coord_fixed() + theme_void()
