from nk.analysis.rus_kaz import compare_table_cells


def test_table_cells_rus_kaz():
    arts, cells, bad = compare_table_cells()
    assert (arts, cells) == (27, 3922)
    assert [(a, n) for a, n, _, _ in bad] == [("537", 8), ("537", 10), ("778", 10)]
    d = {(a, n): (r, k) for a, n, r, k in bad}
    assert "2805" in d[("537", 8)][0] and "2850" in d[("537", 8)][1]
    assert "187" in d[("537", 10)][0] and "180" in d[("537", 10)][1]
