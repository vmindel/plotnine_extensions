import io

import numpy as np
import pandas as pd
import pytest
from plotnine import aes, facet_wrap, geom_text, ggplot

from plotnine_extensions import geom_pie, ggpie, stat_pie_label


@pytest.fixture
def slices():
    return pd.DataFrame({"ct": ["T", "B", "NK", "Mono"], "n": [40, 30, 20, 10]})


def layer_data(p, k=0):
    """
    Data of layer k after building

    plotnine 0.15 builds the plot in place; later versions build a copy.
    """
    p.draw()
    built = getattr(p, "built", None) or p._build_objs
    return built.layers[k].data


def angles(layer_data):
    """Fraction of the circle each polygon covers, from its arc vertices"""
    out = {}
    for g, d in layer_data.groupby("group"):
        t = np.unwrap(np.arctan2(d["y"], d["x"])[np.hypot(d["x"], d["y"]) > 0.99])
        out[g] = abs(t[-1] - t[0]) / (2 * np.pi)
    return out


def test_slice_sizes_follow_amounts_and_close_the_circle(slices):
    d = layer_data(ggpie(slices, "ct", y="n", label=None))
    frac = angles(d)
    props = d.groupby("group")["prop"].first()
    np.testing.assert_allclose(list(frac.values()), props.to_numpy(), atol=1e-9)
    assert props.sum() == pytest.approx(1)
    # Ordered by fill level (alphabetical here): B, Mono, NK, T
    assert list(d.groupby("group")["count"].first()) == [30, 10, 20, 40]
    # Every vertex lies on or inside the unit circle
    assert (np.hypot(d["x"], d["y"]) <= 1 + 1e-12).all()


def test_first_slice_starts_at_twelve_and_runs_clockwise(slices):
    d = layer_data(ggpie(slices, "ct", y="n", label=None), 0)
    first = d[d["group"] == 1]
    # arc starts straight up, then moves to +x
    arc = first[np.hypot(first["x"], first["y"]) > 0.99]
    assert arc[["x", "y"]].iloc[0].tolist() == pytest.approx([0, 1])
    assert arc["x"].iloc[1] > 0
    ccw = layer_data(ggpie(slices, "ct", y="n", label=None, clockwise=False))
    arc = ccw.query("group == 1")
    assert arc["x"].iloc[2] < 0


def test_rows_are_counted_without_y():
    obs = pd.DataFrame({"g": list("aaab")})
    d = layer_data(ggplot(obs, aes(fill="g")) + geom_pie(), 0)
    assert d.groupby("group")["count"].first().tolist() == [3, 1]


def test_donut_has_a_hole(slices):
    d = layer_data(ggpie(slices, "ct", y="n", inner=0.5, label=None), 0)
    r = np.hypot(d["x"], d["y"])
    assert r.min() == pytest.approx(0.5)


def test_single_slice_is_a_full_disc():
    d = layer_data(ggpie(pd.DataFrame({"g": ["a", "a"]}), "g", label=None), 0)
    np.testing.assert_allclose(np.hypot(d["x"], d["y"]), 1)


def test_labels(slices):
    lab = lambda p: list(layer_data(p, 1)["label"])  # noqa: E731
    assert lab(ggpie(slices, "ct", y="n")) == ["30%", "10%", "20%", "40%"]
    assert lab(ggpie(slices, "ct", y="n", label="count")) == ["30", "10", "20", "40"]
    assert lab(ggpie(slices, "ct", y="n", label="ct")) == ["B", "Mono", "NK", "T"]
    plain = ggplot(slices, aes(fill="ct", y="n")) + geom_pie() + geom_text(
        stat=stat_pie_label(r=0.5)
    )
    d = layer_data(plain, 1)
    assert np.hypot(d["x"], d["y"]).to_numpy() == pytest.approx(0.5)
    with pytest.raises(ValueError, match="label"):
        ggpie(slices, "ct", label="nope")


def test_one_pie_per_facet():
    obs = pd.DataFrame({"g": list("aabab"), "s": list("xxxyy")})
    d = layer_data(ggpie(obs, "g") + facet_wrap("s"), 0)
    props = d.groupby(["PANEL", "group"])["prop"].first()
    assert props.loc[1].tolist() == pytest.approx([2 / 3, 1 / 3])
    assert props.loc[2].tolist() == pytest.approx([0.5, 0.5])


def test_bad_input(slices):
    with pytest.raises(Exception, match="non-negative"):
        layer_data(ggpie(slices.assign(n=[1, -1, 1, 1]), "ct", y="n"))
    with pytest.raises(Exception, match="inner"):
        layer_data(ggpie(slices, "ct", inner=1))


def test_pie_saves(slices):
    buf = io.BytesIO()
    ggpie(slices, "ct", y="n").save(buf, format="pdf", width=4, height=3, verbose=False)
    assert buf.getbuffer().nbytes > 0
