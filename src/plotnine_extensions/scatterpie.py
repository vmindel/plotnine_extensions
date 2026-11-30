"""
Pie charts at (x, y) positions, as R's scatterpie
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Literal, Sequence

import numpy as np
import pandas as pd
from plotnine import aes
from plotnine._utils import SIZE_FACTOR, to_rgba
from plotnine.geoms.geom import geom
from plotnine.geoms.geom_polygon import geom_polygon
from plotnine.mapping.aes import rename_aesthetics

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from plotnine.coords.coord import coord
    from plotnine.iapi import panel_view

__all__ = ["geom_scatterpie", "geom_scatterpie_legend"]

UNITS = ("pt", "data")
_DEFAULT_PT = 8.0


def _check_unit(unit):
    if unit not in UNITS:
        raise ValueError(f"unit must be one of {UNITS}, got {unit!r}")


def _transform(unit: str, ax: Axes):
    """Transform for vertices given relative to a centre, in `unit`"""
    from matplotlib.transforms import Affine2D

    if unit == "data":
        return ax.transData
    # points -> inches -> pixels, tracking the figure's dpi at save time
    return Affine2D().scale(1 / 72) + ax.figure.dpi_scale_trans


def _circle(n: int) -> np.ndarray:
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([np.cos(t), np.sin(t)])


def _wedges(props, start: float, clockwise: bool, n: int) -> list[np.ndarray]:
    """Unit-circle polygons for slices with these proportions"""
    sign = -1.0 if clockwise else 1.0
    cum = np.concatenate([[0.0], np.cumsum(props)])
    theta0 = np.pi / 2 + sign * np.radians(start)
    out = []
    for a, b in zip(cum[:-1], cum[1:]):
        if b - a >= 1 - 1e-12:
            out.append(_circle(n))
            continue
        k = max(int(np.ceil(n * (b - a))), 2) + 1
        t = theta0 + sign * 2 * np.pi * np.linspace(a, b, k)
        arc = np.column_stack([np.cos(t), np.sin(t)])
        out.append(np.vstack([[0.0, 0.0], arc]))
    return out


def _slice_rank(fill: pd.Series) -> np.ndarray:
    """Order of slices: categorical levels, else sorted unique values"""
    if isinstance(fill.dtype, pd.CategoricalDtype):
        return fill.cat.codes.to_numpy()
    try:
        levels = sorted(fill.dropna().unique())
    except TypeError:
        levels = list(dict.fromkeys(fill.dropna()))
    return fill.map({v: i for i, v in enumerate(levels)}).to_numpy()


def _default_radius(x, y) -> float:
    """Data units: 0.45 of the smallest distance between two centres"""
    from scipy.spatial import cKDTree

    pts = np.unique(np.column_stack([x, y]), axis=0)
    if len(pts) < 2:
        return 0.5
    d, _ = cKDTree(pts).query(pts, k=2)
    return 0.45 * float(d[:, 1].min())


def _melt(df: pd.DataFrame, cols: list, legend_name: str) -> pd.DataFrame:
    missing = [c for c in cols if c not in df]
    if missing:
        raise ValueError(f"cols not in the data: {missing}")
    wide = df.reset_index(drop=True).assign(_pie=lambda d: np.arange(len(d)))
    long = wide.melt(
        id_vars=[c for c in wide.columns if c not in cols],
        value_vars=list(cols),
        var_name=legend_name,
        value_name="_amount",
    )
    long[legend_name] = pd.Categorical(long[legend_name], list(cols))
    return long


class geom_scatterpie(geom):
    """
    Pie charts centred at (`x`, `y`)

    Long data has one row per slice: map the slice to `fill`, its size to
    `amount` (rows are counted without it) and, when several pies share
    a position, the pie to `pie`. Otherwise rows at the same (`x`, `y`)
    form one pie. Wide data, as R's scatterpie takes, has one row per pie
    and a column per slice: pass the columns as `cols`.

    Parameters
    ----------
    unit : {"pt", "data"}, default="pt"
        Unit of the radius `r`. ``"pt"``: points on the page, so pies are
        round on any axes and keep their size when the plot is resized.
        ``"data"``: x-axis units, for pies whose size belongs to the data
        (spatial spots, a grid); round only with `coord_fixed()`, and
        the axes expand to fit them.
    r : float or mapped column
        Radius in `unit`. Defaults: 8 points, or 0.45 of the smallest
        distance between two pie centres in data units. For area
        proportional to a count, map ``r`` to ``k * sqrt(count)``.
    cols : list of str, optional
        Wide data: the columns holding the slice amounts, in slice order.
    legend_name : str, default="type"
        With `cols`: name of the fill variable, and so the legend title.
    start : float, default=0
        Degrees from 12 o'clock at which the first slice begins.
    clockwise : bool, default=True
        Lay slices out clockwise in the order of the `fill` levels.
    n : int, default=90
        Vertices along a full circle.
    """

    DEFAULT_AES = {
        "alpha": 1,
        "color": "white",
        "fill": "#595959",
        "linetype": "solid",
        "size": 0.3,
        "amount": None,
        "pie": None,
        "r": None,
    }
    REQUIRED_AES = {"x", "y"}
    DEFAULT_PARAMS = {
        "stat": "identity",
        "position": "identity",
        "na_rm": False,
        "unit": "pt",
        "start": 0.0,
        "clockwise": True,
        "n": 90,
        "cols": None,
        "legend_name": "type",
    }
    draw_legend = staticmethod(geom_polygon.draw_legend)

    def __init__(self, mapping=None, data=None, **kwargs):
        _check_unit(kwargs.get("unit", "pt"))
        cols = kwargs.get("cols")
        if cols is not None:
            # plotnine accepts the two positional arguments in either order
            if isinstance(mapping, pd.DataFrame) or isinstance(data, aes):
                mapping, data = data, mapping
            name = kwargs.get("legend_name", "type")
            cols = list(cols)
            mapping = aes(
                **(mapping or {}), fill=name, amount="_amount", pie="_pie"
            )
            if data is None:
                data = lambda d: _melt(d, cols, name)  # noqa: E731
            elif callable(data):
                f = data
                data = lambda d: _melt(f(d), cols, name)  # noqa: E731
            else:
                data = _melt(pd.DataFrame(data), cols, name)
        super().__init__(mapping, data, **kwargs)

    def setup_data(self, data: pd.DataFrame) -> pd.DataFrame:
        if not len(data):
            return data
        data = data.copy()
        amount = data["amount"] if "amount" in data else None
        if amount is None or amount.isna().all():
            data["amount"] = 1.0
        data["amount"] = pd.to_numeric(data["amount"]).astype(float)
        if (data["amount"] < 0).any():
            raise ValueError("geom_scatterpie: amounts must be non-negative")
        data = data[data["amount"] > 0]

        # Pie identity: `pie` if mapped, else the position, within a panel
        if "pie" in data and data["pie"].notna().any():
            key = data["pie"].astype(str)
        else:
            key = data["x"].astype(str) + "|" + data["y"].astype(str)
        data["_pie"] = pd.factorize(data["PANEL"].astype(str) + "|" + key)[0]
        data["_slice"] = (
            _slice_rank(data["fill"]) if "fill" in data else np.zeros(len(data))
        )

        agg = {c: "first" for c in data.columns if c not in ("_pie", "_slice")}
        agg["amount"] = "sum"
        data = (
            data.groupby(["_pie", "_slice"], sort=True, observed=True)
            .agg(agg)
            .reset_index()
        )

        if "r" in self.aes_params:
            data["r"] = float(self.aes_params["r"])
        elif "r" not in data or data["r"].isna().all():
            data["r"] = (
                _default_radius(data["x"], data["y"])
                if self.params["unit"] == "data"
                else _DEFAULT_PT
            )
        if self.params["unit"] == "data":
            # So the position scales take in whole pies
            data["xmin"], data["xmax"] = data["x"] - data["r"], data["x"] + data["r"]
            data["ymin"], data["ymax"] = data["y"] - data["r"], data["y"] + data["r"]
        return data

    def draw_panel(
        self,
        data: pd.DataFrame,
        panel_params: panel_view,
        coord: coord,
        ax: Axes,
    ):
        from matplotlib.collections import PolyCollection

        if not len(data):
            return
        params = self.params
        data = coord.transform(data, panel_params)
        data = data.sort_values(["_pie", "_slice"])
        verts, centres, rows = [], [], []
        for _, d in data.groupby("_pie", sort=False):
            amount = d["amount"].to_numpy(float)
            shapes = _wedges(
                amount / amount.sum(), params["start"], params["clockwise"], params["n"]
            )
            r = float(d["r"].iloc[0])
            cx, cy = float(d["x"].iloc[0]), float(d["y"].iloc[0])
            for shape in shapes:
                verts.append(shape * r)
                centres.append((cx, cy))
            rows.append(d)
        data = pd.concat(rows)
        centres = np.array(centres)

        edge = data["color"]
        kw = {
            "facecolors": to_rgba(data["fill"], data["alpha"]),
            "edgecolors": "none" if edge.isna().all() else list(edge),
            "linewidths": data["size"] * SIZE_FACTOR,
            "linestyles": data["linetype"],
            "zorder": params["zorder"],
            "rasterized": params["raster"],
        }
        if params["unit"] == "data":
            col = PolyCollection(
                [v + c for v, c in zip(verts, centres)], **kw
            )
        else:
            col = PolyCollection(
                verts,
                offsets=centres,
                offset_transform=ax.transData,
                transform=_transform("pt", ax),
                **kw,
            )
        ax.add_collection(col)


class _geom_radius_key(geom):
    """Nested reference circles with labels, drawn by geom_scatterpie_legend"""

    DEFAULT_AES = {"color": "black", "size": 0.4, "alpha": 1}
    REQUIRED_AES = {"x", "y", "r", "label"}
    DEFAULT_PARAMS = {
        "stat": "identity",
        "position": "identity",
        "na_rm": False,
        "unit": "data",
        "label_size": 8,
        "n": 90,
    }

    def setup_data(self, data: pd.DataFrame) -> pd.DataFrame:
        if self.params["unit"] == "data" and len(data):
            # So the position scales take in the circles (not the labels)
            rmax = data["r"].max()
            data = data.assign(
                xmin=data["x"] - rmax, xmax=data["x"] + 1.25 * rmax,
                ymin=data["y"], ymax=data["y"] + 2 * rmax,
            )
        return data

    def draw_panel(self, data, panel_params, coord, ax):
        from matplotlib.collections import PolyCollection
        from matplotlib.transforms import ScaledTranslation

        if not len(data):
            return
        unit = self.params["unit"]
        data = coord.transform(data, panel_params)
        x0, y0 = float(data["x"].iloc[0]), float(data["y"].iloc[0])
        r = data["r"].to_numpy(float)
        rmax = r.max()
        circle = _circle(self.params["n"])
        # Circles share their bottom point; labels sit level with each top
        shapes = [circle * ri + [0.0, ri] for ri in r]
        ticks = [np.array([[0.0, 2 * ri], [rmax * 1.25, 2 * ri]]) for ri in r]
        color = data["color"].iloc[0]
        lw = data["size"].iloc[0] * SIZE_FACTOR
        kw = {"zorder": self.params["zorder"], "linewidths": lw}
        if unit == "data":
            off = np.array([x0, y0])
            ax.add_collection(
                PolyCollection(
                    [s + off for s in shapes], facecolors="none",
                    edgecolors=color, **kw,
                )
            )
            ax.add_collection(
                PolyCollection(
                    [t + off for t in ticks], closed=False, facecolors="none",
                    edgecolors=color, linestyles="dotted", **kw,
                )
            )
            for ri, lab in zip(r, data["label"]):
                ax.text(
                    x0 + rmax * 1.3, y0 + 2 * ri, str(lab), va="center",
                    ha="left", fontsize=self.params["label_size"], color=color,
                    zorder=self.params["zorder"],
                )
            return
        trans = _transform("pt", ax)
        common = {"offsets": [(x0, y0)], "offset_transform": ax.transData,
                  "transform": trans}
        ax.add_collection(
            PolyCollection(shapes, facecolors="none", edgecolors=color,
                           **common, **kw)
        )
        ax.add_collection(
            PolyCollection(ticks, closed=False, facecolors="none",
                           edgecolors=color, linestyles="dotted", **common, **kw)
        )
        for ri, lab in zip(r, data["label"]):
            shift = ScaledTranslation(
                rmax * 1.3 / 72, 2 * ri / 72, ax.figure.dpi_scale_trans
            )
            ax.text(
                x0, y0, str(lab), va="center", ha="left",
                fontsize=self.params["label_size"], color=color,
                transform=ax.transData + shift, zorder=self.params["zorder"],
            )


def geom_scatterpie_legend(
    radius: Sequence[float],
    x: float,
    y: float,
    labels: Sequence | Callable | None = None,
    unit: Literal["pt", "data"] = "data",
    label_size: float = 8,
    **kwargs,
):
    """
    A key for pie sizes: nested circles with labels, placed in the panel

    Parameters
    ----------
    radius : list of float
        Radii to show, in `unit` (as given to `geom_scatterpie`).
    x, y : float
        Data position of the circles' shared bottom point.
    labels : list or callable, optional
        Text per radius, or a function of the radius (e.g. inverting
        ``r = k * sqrt(n)`` to show counts). Default: the radii.
    unit : {"data", "pt"}, default="data"
        Must match the pies.
    label_size : float, default=8
        Label size in points.
    **kwargs :
        Circle `color`, `size` (line width).
    """
    _check_unit(unit)
    radius = np.asarray(radius, float)
    if callable(labels):
        labels = [labels(r) for r in radius]
    elif labels is None:
        labels = [f"{r:g}" for r in radius]
    elif len(labels) != len(radius):
        raise ValueError("labels must have one entry per radius")
    # Largest first, so smaller circles draw on top; labels move with them
    order = np.argsort(-radius)
    radius = radius[order]
    labels = [list(labels)[i] for i in order]
    df = pd.DataFrame({"x": x, "y": y, "r": radius, "label": list(labels)})
    kwargs = rename_aesthetics(kwargs)
    return _geom_radius_key(
        aes("x", "y", r="r", label="label"),
        df,
        inherit_aes=False,
        unit=unit,
        label_size=label_size,
        show_legend=False,
        **kwargs,
    )
