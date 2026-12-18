"""В3-34 (остаток, run.py): числа nk/run.py::person_burden и subject_burden посчитаны вручную по нормам, не копированием вывода модели.
Нормы: МРП 4 325, МЗП 85 000 (sources/budget2026_rus.txt ст. 7 пп. 1), 4)); ИПН НК ст. 363 пп. 1), 3), ст. 402, 403; ОПВ Соцкодекс ст. 249 (10%, 50 МЗП); ОПВР ст. 251 (3,5%);
СО ст. 244, 245 (5%, 7 МЗП); ВОСМС 2%, ООСМС 3% (закон об ОСМС ст. 28, 27); СН НК ст. 556, 557 (6%; ИП 1 МРП за работника, 2 МРП за себя); упрощёнка ст. 726 (4%)."""
from types import SimpleNamespace as NS
import pytest
from nk import run

MRP, MZP = 4325, 85000


def _row(**k):
    # было status='pensioner' (вне перечня популяции, считалось как неработающий); по правке w_run статус вне nk.run.PERSON_STATUSES даёт ValueError
    d = dict(status='inactive', income_month=0.0, property_gain=0.0, property_held_years=0.0, dividends_year=0.0, disability_group=None, scholarship_year=0.0)
    d.update(k)
    return NS(**d)


def _subj(t, **k):
    d = dict(type=t, turnover=0.0, wage_bill=0.0, profit_before_tax=0.0, employees=0)
    d.update(k)
    return NS(**d)


def test_worker_300k_by_hand():
    """300 000 в месяц: ОПВ 30 000, ВОСМС 6 000, ИПН 10% x (300 000 - 30 000 - 6 000 - 30 МРП 129 750) = 13 425, ОПВР 10 500, СО 5% x 270 000 = 13 500, ООСМС 9 000, СН 6% x 264 000 = 15 840 (месяц)."""
    b = run.person_burden(_row(status='worker', income_month=300_000.0))
    exp = {'ИПН': 13_425, 'ОПВ': 30_000, 'ВОСМС': 6_000, 'ОПВР': 10_500, 'СО': 13_500, 'ООСМС': 9_000, 'СН': 15_840}
    for k, v in exp.items():
        assert b[f'tax:{k}'] == pytest.approx(v * 12, abs=0.01), k
    assert b['total'] == pytest.approx(sum(exp.values()) * 12) and b['gross_year'] == 3_600_000 and b['rate'] == pytest.approx(b['total'] / 3_600_000)


def test_property_gain_taxable_only_under_one_year():
    """НК ст. 382 п. 5 пп. 1), ст. 841-842: в 2026 году менее года владения: ИПН 10% с дохода 10 000 000 = 1 000 000; пять лет: 0 (доход в совокупный доход входит)."""
    b = run.person_burden(_row(property_gain=10e6, property_held_years=0.5))
    assert b['tax:ИПН имущ. доход'] == pytest.approx(1_000_000) and b['gross_year'] == 10e6 and b['total'] == pytest.approx(1_000_000)
    z = run.person_burden(_row(property_gain=10e6, property_held_years=5.0))
    assert z['tax:ИПН имущ. доход'] == 0 and z['gross_year'] == 10e6 and z['rate'] == 0


def test_property_gain_above_8500_mrp_threshold():
    """Шкала ст. 363 пп. 1): 10% до 8 500 МРП = 36 762 500 тг, 15% с превышения: 50 000 000 -> 3 676 250 + 15% x 13 237 500 = 5 661 875."""
    b = run.person_burden(_row(property_gain=50e6, property_held_years=0.5))
    assert b['tax:ИПН имущ. доход'] == pytest.approx(3_676_250 + 0.15 * (50e6 - 8500 * MRP)) == pytest.approx(5_661_875)


def test_dividends_threshold_230000_mrp():
    """НК ст. 363 пп. 3): 5% до 230 000 МРП = 994 750 000 тг, 15% свыше."""
    assert run.person_burden(_row(dividends_year=100e6))['tax:ИПН дивиденды'] == pytest.approx(5_000_000)
    b = run.person_burden(_row(dividends_year=1_000_000_000.0))
    assert b['tax:ИПН дивиденды'] == pytest.approx(0.05 * 230_000 * MRP + 0.15 * (1e9 - 230_000 * MRP)) == pytest.approx(50_525_000)
    assert b['gross_year'] == 1e9


def test_farm_by_hand():
    """КФХ (НК ст. 730: ИПН 0,5% оборота); глава как ИП: ОПВ 10% дохода в пределах 50 МЗП в месяц (4 250 000), СО 5% в пределах 7 МЗП (595 000), ВОСМС 5% x 1,4 МЗП (Соцкодекс ст. 249 п. 1 пп. 2), 244-245, ОСМС ст. 28 п. 3)."""
    t = 65_358_303.0       # 5 446 525 в месяц: выше 50 МЗП
    b = run.subject_burden(_subj('farm', turnover=t))
    assert b['tax:ИПН КФХ 0,5%'] == pytest.approx(0.005 * t)
    assert b['tax:ОПВ за себя'] == pytest.approx(0.10 * 50 * MZP * 12) == pytest.approx(5_100_000)
    assert b['tax:СО за себя'] == pytest.approx(0.05 * 7 * MZP * 12) == pytest.approx(357_000)
    assert b['tax:ВОСМС за себя'] == pytest.approx(0.05 * 1.4 * MZP * 12) == pytest.approx(71_400)
    assert b['total'] == pytest.approx(0.005 * t + 5_100_000 + 357_000 + 71_400) and b['turnover'] == t and b['rate'] == pytest.approx(b['total'] / t)
    m = run.subject_burden(_subj('farm', turnover=12_000_000.0))     # 1 000 000 в месяц: ОПВ 10% = 100 000; СО 5% от базы, ограниченной 7 МЗП: 29 750
    assert m['tax:ОПВ за себя'] == pytest.approx(1_200_000) and m['tax:СО за себя'] == pytest.approx(357_000)
    lo = run.subject_burden(_subj('farm', turnover=6_000_000.0))    # 500 000 в месяц: ОПВ 50 000, СО 5% x 500 000 = 25 000
    assert lo['tax:ОПВ за себя'] == pytest.approx(600_000) and lo['tax:СО за себя'] == pytest.approx(300_000)


def test_self_employed_four_percent_by_hand():
    """Самозанятый: ИПН 0 (ст. 720 п. 1), ОПВ, ОПВР, СО, ВОСМС по 1% дохода месяца (Соцкодекс ст. 101-1, ОСМС ст. 28 п. 3 ч. 2): 6 000 000 -> 4 x 5 000 x 12 = 240 000."""
    b = run.subject_burden(_subj('self_employed', turnover=6_000_000.0))
    for k in ('ОПВ', 'ОПВР', 'СО', 'ВОСМС'):
        assert b[f'tax:{k}'] == pytest.approx(60_000), k
    assert b['tax:ИПН'] == 0 and b['total'] == pytest.approx(240_000) and b['rate'] == pytest.approx(0.04)


def test_ip_simplified_by_hand():
    """ИП на упрощёнке: 4% оборота (ст. 726 ч. 1); за себя ОПВ 10% месячного дохода (в пределах 50 МЗП), СО 5% до 7 МЗП, ВОСМС 5% x 1,4 МЗП."""
    t = 41_639_203.0
    b = run.subject_burden(_subj('ip_simplified', turnover=t, wage_bill=12_922_166.0))
    assert b['tax:ИПН (упрощёнка)'] == pytest.approx(0.04 * t)
    assert b['tax:ОПВ за себя'] == pytest.approx(0.10 * t, rel=1e-9)
    assert b['tax:СО за себя'] == pytest.approx(357_000) and b['tax:ВОСМС за себя'] == pytest.approx(71_400)


def test_ip_general_loss_minimums_and_sn():
    """ИП на ОУР с убытком: ИПН 0; ОПВ за себя с минимальной базы 1 МЗП (10% x 85 000 x 12 = 102 000), СО 5% x 85 000 x 12 = 51 000, ВОСМС 71 400;
    СН ст. 557 п. 3: за себя 2 МРП и за каждого работника 1 МРП в месяц: 12 x (2 + 10) x 4 325 = 622 800."""
    b = run.subject_burden(_subj('ip_general', turnover=103_168_123.0, profit_before_tax=-328_944.0, wage_bill=36_664_187.0, employees=10))
    assert b['tax:ИПН'] == 0 and b['tax:ОПВ за себя'] == pytest.approx(102_000) and b['tax:СО за себя'] == pytest.approx(51_000)
    assert b['tax:ВОСМС за себя'] == pytest.approx(71_400) and b['tax:СН'] == pytest.approx(12 * 12 * MRP) == pytest.approx(622_800)
    # W1-B: было total 847 200 без платежей работодателя; по норме плюс ОПВР 3,5 %, СО 5 % от (доход - ОПВ 10 %) = 4,5 %, ООСМС 3 % фонда оплаты труда
    # (Соцкодекс ст. 251 п. 1, ст. 244 п. 1, ст. 245 п. 1; закон об ОСМС ст. 27 п. 1; средний работник 305 534,89 в месяц, пределы не достигаются):
    # 0,11 x 36 664 187 = 4 033 060,57; итог 847 200 + 4 033 060,57 = 4 880 260,57
    assert b['tax:ОПВР (работодатель)'] + b['tax:СО (работодатель)'] + b['tax:ООСМС (работодатель)'] == pytest.approx(0.11 * 36_664_187.0)
    assert b['total'] == pytest.approx(847_200 + 4_033_060.57)


def test_too_simplified_wage_deduction_after_24000_mrp():
    """ТОО на упрощёнке: 4% дохода, расходы на оплату труда вычитаются с месяца превышения 24 000 МРП = 103 800 000 (ст. 724 п. 1 ч. 2): оборот 173 524 242 (14 460 354 в месяц) пересекает порог в 8-м месяце: вычет 5/12 оплаты труда."""
    t, w = 173_524_242.0, 17_863_993.0
    b = run.subject_burden(_subj('too_simplified', turnover=t, wage_bill=w))
    assert b['tax:КПН упрощёнка 4%'] == pytest.approx(0.04 * (t - 5 * w / 12), rel=1e-6)


def test_too_general_kpn_and_dividends():
    """ТОО на ОУР: КПН 20% (ст. 357 п. 2 пп. 5)) от прибыли 43 204 740 = 8 640 948; чистая прибыль выплачена дивидендом, ИПН 5% (ст. 363 пп. 3))."""
    p = 43_204_740.0
    b = run.subject_burden(_subj('too_general_small', turnover=280_999_467.0, profit_before_tax=p, wage_bill=64_861_777.0, employees=18))
    assert b['tax:КПН'] == pytest.approx(0.20 * p) and b['tax:ИПН с дивидендов'] == pytest.approx(0.05 * 0.80 * p)


def test_person_regime_self_employed_limit_300_mrp():
    """НК ст. 718 п. 2 пп. 3): доход самозанятого за месяц не более 300 МРП = 1 297 500 тг; на тенге больше режим недоступен (упрощёнка ИП)."""
    assert run.SELF_EMPLOYED_LIMIT_MONTH == 300 * MRP == 1_297_500
    assert run.person_regime('self_employed', 1_297_500.0) == 'self_employed'
    assert run.person_regime('self_employed', 1_297_501.0) == 'ip_simplified'
    assert run.person_regime('worker', 9e9) == 'worker' and run.person_regime('ip_general', 9e9) == 'ip_general'


def test_property_gain_taxable_boundaries():
    """НК ст. 841 пп. 1), ст. 842: регистрация до 01.01.2026: облагается при владении менее одного года; с 01.01.2026 нужно два года. Продажа 01.07.2026."""
    assert [run.property_gain_taxable(x) for x in (0.4, 0.99, 1.0, 1.5, 1.99, 2.01)] == [True, True, False, False, False, False]
    assert run.SALE_DATE_2026.isoformat() == '2026-07-01'


def test_scholar_full_time_switch_removes_vosms_and_oosms():
    """Р3.2-8, ОСМС ст. 26 п. 1 пп. 13), ст. 28 п. 7 пп. 1), ст. 27 п. 3 пп. 1): вариант А: ВОСМС и ООСМС не платятся; у работника без стипендии нет; вариант Б: платятся."""
    r = _row(status='worker', income_month=300_000.0, scholarship_year=120_000.0)
    try:
        run.SCHOLAR_FULL_TIME = False
        b = run.person_burden(r)
        run.SCHOLAR_FULL_TIME = True
        a = run.person_burden(r)
        n = run.person_burden(_row(status='worker', income_month=300_000.0))
    finally:
        run.SCHOLAR_FULL_TIME = False
    assert b['tax:ВОСМС'] == pytest.approx(72_000) and b['tax:ООСМС'] == pytest.approx(108_000)
    assert a['tax:ВОСМС'] == 0 and a['tax:ООСМС'] == 0 and n['tax:ВОСМС'] == pytest.approx(72_000)
