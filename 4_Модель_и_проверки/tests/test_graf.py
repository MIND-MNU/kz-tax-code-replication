"""11.5: анализ графа отсылок НК (nk/analysis/graf.py)."""
import networkx as nx
from nk.analysis import graf


def test_graph_shape():
    G, t, sec = graf.build()
    assert G.number_of_nodes() == 848
    assert 1300 <= G.number_of_edges() <= 1400


def test_big_cycle_held_by_deduction_norms_not_848():
    """Б3-6: редакционные примечания ст. 848 исключены: ст. 848 вне круга, круг держит ст. 305."""
    G, t, sec, calc, sccs, df = graf.analyse()
    assert len(sccs[0]) > 100 and '848' not in sccs[0] and G.in_degree('848') == 0
    H = G.copy(); H.remove_node('305')
    assert max(len(c) for c in nx.strongly_connected_components(H)) < len(sccs[0])


def test_paragraph_cycles():
    pg, pe, H = graf.paragraph_cycles()
    assert len(pg) == 17 and len(pg[0]) == 7 and ('756', '4') in pg[0]
    assert set(graf.RAZBOR) == set(range(1, 18))


def test_land_rate_cycle_and_depth():
    G, t, sec, calc, sccs, df = graf.analyse()
    assert any(set(c) == {'578', '579', '581', '582'} for c in sccs)
    assert df['глубина'].max() >= 8 and (df['глубина'] > 4).sum() > 50


def test_aerodrome_rate_range():
    from nk.land.tax import industry_rate
    assert industry_rate(0) == 48.25 and industry_rate(101) == 5790.0
    assert round(5790 / 48.25) == 120
