"""В3-17 пп. 10, 11: КПН ТОО по признакам subjects.csv (ст. 357 п. 2 пп. 1), 4), ст. 339 п. 1)."""
import pytest
from nk.total import too_general
from nk.analysis import kpn_priznaki


def test_hand_numbers():
    base = too_general(100_000_000, 91_000_000, distribute_dividends=False)['taxes']['КПН']
    assert base == pytest.approx(1_800_000)                                    # 9 000 000 x 20%
    assert too_general(100_000_000, 91_000_000, False, activity='agri')['taxes']['КПН'] == pytest.approx(270_000)    # 3%
    assert too_general(100_000_000, 91_000_000, False, activity='casino')['taxes']['КПН'] == pytest.approx(2_250_000)  # 25%
    assert too_general(100_000_000, 91_000_000, False, loss_prior=4_000_000)['taxes']['КПН'] == pytest.approx(1_000_000)  # (9 - 4) x 20%
    assert too_general(100_000_000, 91_000_000, False, loss_prior=20_000_000)['taxes']['КПН'] == 0


def test_population(tmp_path):
    rows = kpn_priznaki.run(tmp_path / 'x.csv')
    s = kpn_priznaki.summary(rows)
    assert s['agri'] == (5, -29_765_490) and s['casino'] == (9, 10_659_582) and s['убыток'] == (62, -255_093_090)   # В3-18 п. 3: 497 ТОО на ОУР из load_population()
    from nk.analysis.nagruzka import load_population
    t = load_population()[1]
    t = t[t.type.str.startswith('too_general')]
    assert len(t) == 497 and int(t.disability_employer.astype(bool).sum()) == 30 and round(t[t.disability_employer.astype(bool)].wage_bill.sum()) == 236_425_363


def test_disability_employer_cap(tmp_path):
    """В3-21: уменьшение по ст. 337 п. 1 пп. 3) не выводит КПН ниже нуля; верхняя граница не больше КПН без уменьшения."""
    rows = kpn_priznaki.disability(tmp_path / 'y.csv')
    s = kpn_priznaki.disability_summary(rows)
    assert s['n'] == 30 and s['wage'] == 236_425_363 and s['без_убытка'] == 16_728_323
    assert s['без'] == 16_364_205 and s['A'] == 0 and s['B'] == 757_318 and s['нулевой_A'] == 30 and s['нулевой_B'] == 28
    assert all(x['КПН_A'] >= 0 and x['КПН_B'] >= x['КПН_A'] and x['КПН_B'] <= x['КПН_без'] for x in rows)
    assert s['A'] <= s['без'] < 2 * 0.2 * s['wage']   # формула без потолка 94 570 145 больше всего КПН


def test_agri_vat_490(tmp_path):
    """Б3-74: НК ст. 490 п. 4 при закупках модели (НДСрз = 16% закупок): НДС к уплате 20% от обычного, предельная главная составляющая 3,2% вместо 16%."""
    # W1-A: было: экспорт по 16 % (суммы 569 892 153 и 113 978 430, все 17 субъектов с НДС к уплате больше 0); по норме экспорт по нулевой ставке
    # (НК ст. 467 п. 1, ст. 503 п. 4): прежние суммы остаются при допущении VAT_EXPORT='unconfirmed', при 'confirmed' у 5 субъектов зачёт больше начисленного,
    # НДСдз по ст. 490 п. 4 у них 0 («нулевое и отрицательное значение не учитывается»), у остальных 20 % от обычного
    from nk import vat_pop
    try:
        vat_pop.VAT_EXPORT = 'unconfirmed'
        rows = kpn_priznaki.agri_vat(tmp_path / 'z.csv')
        assert len(rows) == 17
        assert sum(x['НДС_без_490'] for x in rows) == 569_892_153 and sum(x['НДС_ст490'] for x in rows) == 113_978_430
        assert all(abs(x['НДС_ст490'] - 0.2 * x['НДС_без_490']) <= 1 for x in rows)
        assert all(abs((x['предельная_без_490'] - x['предельная_ст490']) - 0.128) < 1e-9 for x in rows)     # 0,8 x 16% = 12,8 п. п.
    finally:
        vat_pop.VAT_EXPORT = 'confirmed'
    rows = kpn_priznaki.agri_vat(tmp_path / 'z.csv')
    assert len(rows) == 17
    pos = [x for x in rows if x['НДС_без_490'] > 0]
    assert len(pos) == 12
    assert all(abs(x['НДС_ст490'] - 0.2 * x['НДС_без_490']) <= 1 for x in pos)
    assert all(x['НДС_ст490'] == x['НДС_без_490'] for x in rows if x['НДС_без_490'] <= 0)
    # предельная: +1 МРП оборота, экспорт растёт пропорционально обороту (допущение predelnye.bump_subject): 0,8 x 16 % x (1 - доля экспорта)
    from nk.analysis.nagruzka import load_population
    s = load_population()[1].set_index('subject_id')
    sh = {x['subject_id']: s.loc[x['subject_id'], 'export_turnover'] / s.loc[x['subject_id'], 'turnover'] for x in pos}
    assert all(abs((x['предельная_без_490'] - x['предельная_ст490']) - 0.128 * (1 - sh[x['subject_id']])) < 1e-4 for x in pos)
