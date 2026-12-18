"""Соцплатежи. МЗП 85 000, МРП 4325. Ручной расчёт в комментариях."""
import pytest
from nk.social.contrib import *

A = pytest.approx


def test_opvr():
    assert opvr(300000) == A(10500)          # 3,5% x 300 000
    assert opvr(50000) == A(2975)            # минимум: 3,5% x 85 000
    assert opvr(5000000) == A(148750)        # потолок 50 МЗП = 4 250 000 x 3,5%


def test_so():
    # 300 000: ОПВ 30 000, база 270 000, 5% = 13 500
    assert social_contrib(300000) == A(13500)
    assert social_contrib(100000) == A(4500)     # ОПВ 10 000, база 90 000 > 85 000: 5% x 90 000 = 4 500
    assert social_contrib(1000000) == A(29750)   # потолок 7 МЗП = 595 000 x 5%


def test_osms_employer():
    assert osms_employer(300000) == A(9000)
    assert osms_employer(5000000) == A(102000)   # 3% x 40 x 85 000 = 3 400 000 x 3%


def test_sn():
    # 300 000: ОПВ 30 000, ВОСМС 6 000: база 264 000, 6% = 15 840
    assert social_tax(300000) == A(15840)
    # нижний порог 14 МРП = 60 550: при доходе 50 000 база 44 000 < 60 550 -> 6% x 60 550 = 3 633
    assert social_tax(50000) == A(3633)
    # месяц найма: без повышения до 14 МРП: 6% x 44 000 = 2 640
    assert social_tax(50000, new_or_dismissed_month=True) == A(2640)
    assert social_tax(0) == 0


def test_employer_cost_300k():
    c = employer_cost(300000)
    assert c.total == A(10500 + 13500 + 9000 + 15840)    # 48 840
    assert c.rate == A(48840 / 300000)


def test_ip_self():
    r = ip_self_contrib(85000)
    assert r['opv'] == A(8500) and r['so'] == A(4250) and r['osms'] == A(5950) and r['sn'] == A(8650)
    r = ip_self_contrib(10000000)
    assert r['opv'] == A(425000) and r['so'] == A(29750)


def test_low_and_high():
    # 30 000: ОПВ 2 975 + СО 4 250 + ОСМС 900 + СН 3 633 = 11 758; 5 000 000: 148 750 + 29 750 + 102 000 + 272 460 = 552 960
    assert employer_cost(30000).total == A(11758)
    assert employer_cost(5000000).total == A(552960)


def test_r7_min_base_variant():
    full = ip_self_contrib(10000000)
    low = ip_self_contrib(10000000, base_mode='min')
    assert low['opv'] == 0.10 * 85000 and low['so'] == 0.05 * 85000
    assert low['osms'] == full['osms'] and low['sn'] == full['sn']
    assert ip_self_contrib(50000, base_mode='min')['opv'] == 8500


def test_opvr_by_year():
    assert opvr(300000, year=2027) == A(13500)         # 4,5%
    assert opvr(300000, year=2028) == A(15000)         # 5%


def test_b9_ip_base_capped_by_tax_income():
    from nk.social.contrib import ip_base_cap_annual
    r = ip_self_contrib(1_000_000, tax_income_month=300_000)
    assert r['opv'] == 30_000 and r['so'] == 15_000
    assert ip_self_contrib(50_000, tax_income_month=20_000)['opv'] == 8_500        # не ниже 1 МЗП
    assert ip_self_contrib(1_000_000)['opv'] == 100_000                              # без предела прежнее поведение
    b = ip_base_cap_annual([1_000_000] * 12, 3_600_000)
    assert b[:3] == [1_000_000] * 3 and b[3] == 600_000 and b[4] == 85_000


def test_b10_429_hub_sunset():
    from nk.social.contrib import osms_object_worker, so_contrib_worker
    assert osms_object_worker(1_000_000, reductions_429={3: 1_000_000}, year=2028) == 0
    assert osms_object_worker(1_000_000, reductions_429={3: 1_000_000}, year=2029) == 1_000_000
    assert so_contrib_worker(1_000_000, reductions_429={3: 1_000_000}, year=2029) == so_contrib_worker(1_000_000)


def test_b10_368_sunset():
    from nk.ipn.non_income import taxable_amount
    k = 'прощение долга организации оздоровления портфелей (до 01.01.2029)'
    assert taxable_amount(k, 1_000_000, 2028) == 0 and taxable_amount(k, 1_000_000, 2029) == 1_000_000


def test_b10_454_sunset():
    from nk.nds.turnover import nonresident_purchase_turnover as f
    assert f(1_000_000, exempt_legal_art17=True, year=2028) == 0
    assert f(1_000_000, exempt_legal_art17=True, year=2029) == 1_000_000


def test_ip_opv_min_mzp_pravo():
    from nk.social.contrib import ip_opv_base_annual, ip_base_cap_annual
    assert ip_self_contrib(50000)['opv'] == 8500
    r = ip_self_contrib(50000, opv_min_mzp=False)
    assert r['opv'] == 5000 and r['so'] == 4250
    d = [1_000_000] * 12
    assert sum(ip_opv_base_annual(d, 3_600_000)) == 3_600_000
    assert sum(ip_opv_base_annual(d, 3_600_000, opv_min_mzp=True)) == 4_280_000
    assert sum(ip_base_cap_annual(d, 3_600_000)) == 4_280_000


def test_platform_executor_contrib_102_1():
    from nk.social.contrib import platform_executor_contrib
    r = platform_executor_contrib(1_000_000)
    assert (r['opv'], r['opvr'], r['so']) == (10_000, 10_000, 5_950)
    # было: обрезка по умолчанию; по норме выше 300 МРП режим недоступен (НК ст. 718 п. 2 пп. 3)): обрезка явно over_threshold='cap'
    big = platform_executor_contrib(5_000_000, over_threshold='cap')
    assert big['opv'] == 0.01 * 300 * 4325 and big['so'] == 5_950


def test_so_ip_annual_cap_7mzp():
    from nk.social.contrib import so_ip_annual
    r = so_ip_annual([1_000_000] * 12, 3_600_000)
    assert r['bases'][:6] == [595_000] * 6 and r['bases'][6:] == [85_000] * 6 and r['so'] == 204_000


def test_ip_opv_cap_text_r3_4_2():
    """Н3.4-17: ОПВ ИП при доходе 10 000 000: rus 425 000 (предел 50 МЗП), kaz 1 000 000 (предела нет в пп. 2) казахского текста)."""
    from nk.social import contrib as C
    assert round(C.ip_self_contrib(10_000_000)['opv']) == 425_000
    assert round(C.ip_self_contrib(10_000_000, opv_cap_text='kaz')['opv']) == 1_000_000
    assert C.ip_self_contrib(100_000, opv_cap_text='kaz')['opv'] == C.ip_self_contrib(100_000)['opv']


def test_gfss_opv_withheld_and_care_subsidy_limit():
    """СК ст. 76 п. 1, 117 п. 1, 174 п. 3: ОПВ 10 % из выплаты; СК ст. 87 п. 3: предел субсидии 10 % среднемесячного дохода."""
    from nk.social.rules import opv_withheld_from_gfss_payment, care_opv_subsidy_allowed
    for k in ('care', 'job_loss', 'disability', 'maternity'):
        assert opv_withheld_from_gfss_payment(200_000, k) == 20_000
    assert opv_withheld_from_gfss_payment(-5) == 0
    assert care_opv_subsidy_allowed(30_000, 300_000)
    assert not care_opv_subsidy_allowed(30_001, 300_000)


def test_r36_zero_month_obe_vetki():
    """Развилка Р-36 (сверка с независимым расчётом зарплатных налогов, 10.12.2026): месяц без начисленного дохода работнику. Соцкодекс ст. 245 п. 1 ч. 4
    (sources/social/st_0245.txt строка 10): «В случае если объект исчисления социальных отчислений от одного плательщика за календарный месяц составляет менее минимального размера
    заработной платы»; ст. 251 п. 2 ч. 2 (sources/social/st_0251.txt строка 9): «должен быть не менее минимального размера заработной платы». А (умолчание): ОПВР 2 975, СО 4 250; Б: 0."""
    import pathlib
    import pytest
    from nk.social.contrib import employer_cost
    root = pathlib.Path(__file__).resolve().parents[1]
    so = (root / 'sources/social/st_0245.txt').read_text(encoding='utf-8').splitlines()
    assert so[9].startswith('В случае если объект исчисления социальных отчислений от одного плательщика за календарный месяц составляет менее минимального размера заработной платы')
    assert so[2].startswith('дохода работника, подлежащего налогообложению у источника выплаты, начисленного за налоговый период')
    assert 'должен быть не менее минимального размера заработной платы' in (root / 'sources/social/st_0251.txt').read_text(encoding='utf-8').splitlines()[8]
    assert 'от одного теңге до 14-кратного' in (root / 'sources/nk/st_0556.txt').read_text(encoding='utf-8').splitlines()[14]
    a, b = employer_cost(0), employer_cost(0, zero_reading='B')
    assert (a.opvr, a.so, a.osms, a.sn) == (pytest.approx(2975), pytest.approx(4250), 0, 0) and a.total == pytest.approx(7225)
    assert (b.opvr, b.so, b.osms, b.sn) == (0, 0, 0, 0) and b.total == 0
    assert employer_cost(0, zero_reading='A').total == a.total
    # при начисленном доходе вариант Б ничего не меняет, в том числе ниже МЗП (минимум действует: объект есть)
    for g in (1, 30000, 85000, 300000, 5000000):
        x, y = employer_cost(g), employer_cost(g, zero_reading='B')
        assert (x.opvr, x.so, x.osms, x.sn) == (y.opvr, y.so, y.osms, y.sn)
    assert employer_cost(1, zero_reading='B').so == pytest.approx(4250) and employer_cost(1, zero_reading='B').opvr == pytest.approx(2975)
    with pytest.raises(ValueError):
        employer_cost(0, zero_reading='C')


def test_r37_ip_so_zero_base_obe_vetki():
    """Развилка Р-37 (К-5.2, решение координатора: умолчание А прежнее): СО ИП «за себя» при нулевой базе. Соцкодекс ст. 245 п. 2 (sources/social/st_0245.txt
    строка 13): «за себя и членов крестьянских или фермерских хозяйств – сумма получаемого дохода»; строка 15: «то они уплачивают социальные отчисления в свою пользу
    с минимального размера заработной платы». А (умолчание): СО 4 250 в месяц (51 000 в год); Б широкое («нулевая база»): 0; Б узкое («не было дохода в месяце»): 0 только без дохода."""
    import pathlib
    import pytest
    from nk.social.contrib import ip_self_contrib
    root = pathlib.Path(__file__).resolve().parents[1]
    so = (root / 'sources/social/st_0245.txt').read_text(encoding='utf-8').splitlines()
    assert so[12].startswith('за себя и членов крестьянских или фермерских хозяйств – сумма получаемого дохода')
    assert 'но не более дохода, определяемого для целей налогообложения' in so[12]
    assert so[14].startswith('В случае, если доход указанных лиц составляет менее минимального размера заработной платы')
    assert 'то они уплачивают социальные отчисления в свою пользу с минимального размера заработной платы' in so[14]
    # нулевой доход: А 4 250, Б (оба прочтения) 0; ОПВ, ОСМС, СН переключатель не трогает
    a, b, bm = (ip_self_contrib(0, so_zero_reading=r) for r in ('A', 'B', 'B_month'))
    assert a['so'] == pytest.approx(4250) and ip_self_contrib(0)['so'] == a['so'] and 12 * a['so'] == pytest.approx(51000)
    assert b['so'] == 0 and bm['so'] == 0
    for k in ('opv', 'osms', 'sn'):
        assert a[k] == b[k] == bm[k]
    # доход есть, база обнулена ограничением «не более дохода для целей налогообложения» (убыточный ИП): широкое Б 0, узкое Б как А
    kw = dict(tax_income_month=0.0)
    assert ip_self_contrib(300000, **kw)['so'] == pytest.approx(4250)
    assert ip_self_contrib(300000, so_zero_reading='B', **kw)['so'] == 0
    assert ip_self_contrib(300000, so_zero_reading='B_month', **kw)['so'] == pytest.approx(4250)
    assert ip_self_contrib(0, so_zero_reading='B_month', received_month=300000)['so'] == pytest.approx(4250)
    # база выше нуля, но ниже МЗП: минимум действует во всех вариантах
    for inc in (1, 50000, 85000, 300000, 1_000_000):
        assert {ip_self_contrib(inc, so_zero_reading=r)['so'] for r in ('A', 'B', 'B_month')} == {ip_self_contrib(inc)['so']}
    with pytest.raises(ValueError):
        ip_self_contrib(0, so_zero_reading='C')
