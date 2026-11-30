import io

import numpy as np
import pandas as pd
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from plotnine import aes, coord_fixed, facet_wrap, ggplot, scale_x_log10

from plotnine_extensions import geom_scatterpie, geom_scatterpie_legend


def drawn(p, dpi=100):
    fig = p.draw()
    fig.set_dpi(dpi)
    FigureCanvasAgg(fig).draw()
    return fig


def pies(fig, k=0):
    """
    Polygons of the k-th PolyCollection, as vertex arrays in data units

    matplotlib closes each path by repeating its first vertex; that is
    dropped here.
    """
    cols = [c for c in fig.axes[0].collections if isinstance(c, PolyCollection)]
    return [p.vertices[:-1] for p in cols[k].get_paths()], cols[k]


@pytest.fixture
def long():
    return pd.DataFrame({
        "x": [0, 0, 0, 5, 5],
        "y": [0, 0, 0, 2, 2],
        "cls": pd.Categorical(["b", "a", "c", "a", "b"], ["a", "b", "c"]),
        "n": [1, 1, 2, 3, 1],
    })


def test_slices_ordered_by_level_from_twelve_clockwise(long):
    p = ggplot(long, aes("x", "y")) + geom_scatterpie(
        aes(fill="cls", amount="n"), unit="data", r=1
    )
    verts, _ = pies(drawn(p))
    assert len(verts) == 5
    a = verts[0]  # level "a" of the pie at the origin: a quarter
    assert a[0] == pytest.approx([0, 0])  # the centre
    assert a[1] == pytest.approx([0, 1])  # starts at 12 o'clock
    assert a[-1] == pytest.approx([1, 0], abs=1e-9)  # ends at 3 o'clock
    c = verts[2]  # "c" is half the pie: from 6 o'clock round to 12
    assert c[1] == pytest.approx([0, -1], abs=1e-9)
    assert c[-1] == pytest.approx([0, 1], abs=1e-9)


def test_wide_cols_match_long():
    wide = pd.DataFrame({"x": [0, 4], "y": [0, 1], "A": [1, 0], "B": [3, 2]})
    long = wide.melt(["x", "y"], var_name="type", value_name="v")
    kw = {"unit": "data", "r": 0.5}
    fw = drawn(ggplot(wide, aes("x", "y")) + geom_scatterpie(cols=["A", "B"], **kw))
    fl = drawn(
        ggplot(long, aes("x", "y")) + geom_scatterpie(aes(fill="type", amount="v"), **kw)
    )
    vw, cw = pies(fw)
    vl, cl = pies(fl)
    assert len(vw) == len(vl) == 3  # zero slice dropped
    for a, b in zip(vw, vl):
        np.testing.assert_allclose(a, b)
    np.testing.assert_allclose(cw.get_facecolors(), cl.get_facecolors())
    # wide data given to the geom rather than the plot
    fd = drawn(ggplot() + geom_scatterpie(aes("x", "y"), wide, cols=["A", "B"], **kw))
    assert len(pies(fd)[0]) == 3
    with pytest.raises(ValueError, match="not in the data"):
        drawn(ggplot(wide, aes("x", "y")) + geom_scatterpie(cols=["A", "Z"]))


def test_rows_counted_and_duplicates_summed():
    df = pd.DataFrame({"x": 0, "y": 0, "g": list("aaab")})
    verts, _ = pies(drawn(ggplot(df, aes("x", "y", fill="g")) + geom_scatterpie(unit="data", r=1)))
    assert len(verts) == 2
    # "a" is 3/4: its arc ends at 9 o'clock
    assert verts[0][-1] == pytest.approx([-1, 0], abs=1e-9)


def test_pie_aesthetic_separates_pies_at_one_position():
    df = pd.DataFrame({"x": 0, "y": 0, "id": ["p", "p", "q"], "g": ["a", "b", "a"]})
    p = ggplot(df, aes("x", "y", fill="g")) + geom_scatterpie(aes(pie="id"), unit="data", r=1)
    verts, _ = pies(drawn(p))
    # pie q is a single full disc
    assert len(verts) == 3
    assert np.hypot(*verts[2].T) == pytest.approx(1)


def test_data_radius_default_and_axes_cover_pies():
    df = pd.DataFrame({"x": [0, 2, 10], "y": [0, 0, 0], "g": "a"})
    fig = drawn(ggplot(df, aes("x", "y", fill="g")) + geom_scatterpie(unit="data"))
    verts, _ = pies(fig)
    r = np.hypot(*verts[0].T).max()  # this pie is centred on the origin
    assert r == pytest.approx(0.45 * 2, rel=1e-3)
    lo, hi = fig.axes[0].get_xlim()
    assert lo < -0.9 and hi > 10.9
    assert fig.axes[0].get_ylim()[1] > 0.9


def test_mapped_radius():
    df = pd.DataFrame({"x": [0, 5], "y": [0, 0], "g": "a", "r": [0.5, 2.0]})
    verts, _ = pies(drawn(ggplot(df, aes("x", "y", fill="g", r="r")) + geom_scatterpie(unit="data")))
    radii = [np.ptp(v[:, 0]) / 2 for v in verts]
    assert radii == pytest.approx([0.5, 2.0], rel=1e-3)


def test_point_radius_is_fixed_on_the_page_and_round_on_any_axes():
    df = pd.DataFrame({"x": [10, 1000], "y": [0, 1], "g": ["a", "a"]})
    p = ggplot(df, aes("x", "y", fill="g")) + geom_scatterpie(r=10) + scale_x_log10()
    for dpi in (72, 144):
        fig = drawn(p, dpi)
        _, col = pies(fig)
        path = col.get_paths()[0]
        disp = col.get_transform().transform(path.vertices)
        w, h = np.ptp(disp[:, 0]), np.ptp(disp[:, 1])
        assert w == pytest.approx(h, rel=1e-3)  # round
        assert w == pytest.approx(20 * dpi / 72, rel=1e-3)  # 10 pt radius


def test_one_set_of_pies_per_facet():
    df = pd.DataFrame({"x": 0, "y": 0, "g": list("abab"), "f": list("uuvv"), "n": [1, 1, 1, 3]})
    fig = drawn(
        ggplot(df, aes("x", "y", fill="g", amount="n")) + geom_scatterpie() + facet_wrap("f")
    )
    counts = [
        len([c for c in ax.collections if isinstance(c, PolyCollection)][0].get_paths())
        for ax in fig.axes
    ]
    assert counts == [2, 2]


def test_legend_labels_follow_their_radius():
    df = pd.DataFrame({"x": [0], "y": [0], "g": ["a"]})
    base = ggplot(df, aes("x", "y", fill="g")) + geom_scatterpie(unit="data", r=1) + coord_fixed()
    fig = drawn(base + geom_scatterpie_legend([1, 3, 2], x=6, y=0, labels=["one", "three", "two"]))
    texts = {t.get_text(): t.get_position()[1] for t in fig.axes[0].texts}
    assert texts == {"three": 6.0, "two": 4.0, "one": 2.0}  # level with each circle's top
    assert fig.axes[0].get_ylim()[1] >= 6  # the largest circle fits
    fig = drawn(base + geom_scatterpie_legend([2], x=6, y=0, labels=lambda r: f"n={r ** 2:g}"))
    assert [t.get_text() for t in fig.axes[0].texts] == ["n=4"]
    with pytest.raises(ValueError, match="one entry per radius"):
        geom_scatterpie_legend([1, 2], x=0, y=0, labels=["a"])


def test_point_legend_draws():
    df = pd.DataFrame({"x": [0, 1], "y": [0, 1], "g": ["a", "b"]})
    p = ggplot(df, aes("x", "y", fill="g")) + geom_scatterpie() + geom_scatterpie_legend(
        [4, 8], x=0.5, y=0, unit="pt"
    )
    fig = drawn(p)
    assert sorted(t.get_text() for t in fig.axes[0].texts) == ["4", "8"]


def test_bad_input():
    df = pd.DataFrame({"x": [0, 0], "y": [0, 0], "g": ["a", "b"], "n": [1, -1]})
    with pytest.raises(ValueError, match="unit"):
        geom_scatterpie(unit="cm")
    with pytest.raises(Exception, match="non-negative"):
        drawn(ggplot(df, aes("x", "y", fill="g", amount="n")) + geom_scatterpie())


def test_saves_pdf():
    df = pd.DataFrame({"x": [0, 1], "y": [0, 1], "a": [1, 2], "b": [2, 1]})
    buf = io.BytesIO()
    (ggplot(df, aes("x", "y")) + geom_scatterpie(cols=["a", "b"])).save(
        buf, format="pdf", width=4, height=3, verbose=False
    )
    assert buf.getbuffer().nbytes > 0
