"""11.47: индексация по всем суммам в теңге и регионы по всем ставкам маслихатов."""
from nk.analysis import indexaciya_poln as ip
from nk.analysis import regiony_poln as rp


def test_all_articles_with_tenge_are_classified():
    sc = ip.scan()
    assert set(sc) == set(ip.KIND), 'новая или исчезнувшая статья со словом «теңге»: разобрать вручную'
    assert ip.n_articles() == 848


def test_excise_schedules_and_erosion():
    d = ip.schedule_table(0.09)
    cig = d[d['продукт'].str.startswith('сигареты с фильтром')].set_index('год')
    assert cig.loc[2027, 'ставка'] == 21163 and round(cig.loc[2027, 'прирост_к_предыдущему'], 3) == 0.172
    assert round(cig.loc[2031, 'к_2026_реально'], 3) == 0.922
    assert round(ip.erosion(0.09), 3) == 0.65
    ex = ip.car_surcharge_example()
    assert ex['sur'] == 3500 and round(ex['share0'], 3) == 0.119


def test_delegation_scan_matches_table():
    sc = rp.scan()
    assert set(sc) == {d[0] for d in rp.DELEG}
    for d in rp.DELEG:
        if d[3] is not None:
            assert d[3] <= d[4]


def test_delegation_examples():
    ex = {(e[0], e[1][:12]): e for e in rp.examples()}
    yard = [e for e in rp.examples() if e[0] == 'ст. 602 п. 3'][0]
    assert yard[2] == 3200 and yard[3] == 300 or (yard[2] == 3200 and yard[3] == 300)
    ads = [e for e in rp.examples() if e[0] == 'ст. 655']
    assert round(max(a[3] for a in ads) / min(a[2] for a in ads), 1) == 7.5
