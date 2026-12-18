"""11.5: граф отсылок между актами (nk/analysis/graf_akty.py)."""
from nk.analysis import graf_akty as ga


def test_shares_close_to_100():
    assert ga.share_sums() == {2026: 100.0, 2027: 100.0, 2028: 100.0}


def test_cross_act_cycle_articles():
    a = ga.to_nk(); n = ga.from_nk()
    nk_targets = set(a.статья_НК.astype(str))
    assert {'820', '822', '720', '117'} <= nk_targets and 820 in n and 822 in n and 720 in n
    assert len(n) == 20 and len(a) == 20       # Б3-20: пары ст. 122 -> 117 и ОСМС ст. 30 -> 720 учтены


def test_share_gap_300000():
    g = ga.share_gap(300_000.0, 2026)
    assert g == {'opv': -16.8, 'opvr': -9.6, 'vosms': 26.4, 'oosms': 2.4, 'so': -33.6}     # Б3-20: СО 4,5% (ст. 244 п. 3)
