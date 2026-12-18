"""Пункт 11.15: перебор вариантов (nk/analysis/poisk.py). Числа проверены вторым способом в docs/v3/poisk.md."""
import nk.analysis.poisk as P
from nk import total
from nk.ipn.other import ipn_dividends

MRP = 4325


def test_ip_general_matches_manual_ipn():
    # субъект 289: ИПН ИП по пп. 4) ст. 363: 10% до 230 000 МРП, 15% свыше
    r = total.ip_general(1334301696.0, 21506074749.0, 1727)
    assert round(r['taxes']['ИПН']) == 149398494
    assert round(r['taxes']['СН']) == (2 + 1727) * MRP * 12


def test_too_dividends_manual():
    div = 1334301696.0 * 0.8
    assert round(ipn_dividends(div)) == 60641204
    third = ipn_dividends(div / 3) * 3
    assert round(third) == 53372068


def test_simplified_is_dominated_at_low_margin():
    P.VAT_MODE, P.IP_BASE = 'none', 'min'
    v_s, _ = P.v_ip_simplified(21029557.0, 1651886.0, 2104075.0, 1)
    v_g, _ = P.v_ip_general(21029557.0, 1651886.0, 2104075.0, 1)
    P.VAT_MODE, P.IP_BASE = 'A', 'full'
    assert v_s > v_g


def test_self_employed_unavailable_with_workers():
    v, why = P.v_self_employed(5e6, 1e6, 1e6, 1)
    assert v is None


def test_split_multiplies_fixed_payments():
    P.VAT_MODE = 'none'
    one, _ = P.v_ip_general(10e6, 2e6, 1e6, 0)
    two, _ = P.split(P.v_ip_general, 2, 10e6, 2e6, 1e6, 0)
    P.VAT_MODE = 'A'
    assert two > one      # каждая часть платит свой СН 2 МРП и взносы за себя


def test_household_forms_worker_vs_self_employed():
    from nk.analysis.poisk_hh import forms, person_R
    from types import SimpleNamespace
    r = SimpleNamespace(status='worker', income_month=195058.0)
    R, w = person_R(r)
    assert round(w['taxes']['ИПН']) == 50281
    f = forms(R, 'worker', w)
    assert round(f['найм'][0]) == 712230 and f['найм'][1] > 0
    assert round(f['самозанятый'][0]) == 108870 and f['самозанятый'][1] == 0.0


def test_self_employed_unavailable_above_limit_in_forms():
    from nk.analysis.poisk_hh import forms
    f = forms(300 * 4325 * 12 * 1.5, 'ip_general', None)
    assert 'самозанятый' not in f


def test_admin_obligations_from_norms():
    from types import SimpleNamespace
    from nk.analysis.admin_load import obligations, hours
    r = SimpleNamespace(type='self_employed', turnover=5e6, employees=0)
    o = obligations(r)
    assert o['payments'] == 12 and hours(o) == 3.0
    r = SimpleNamespace(type='ip_simplified', turnover=5e6, employees=0)
    assert obligations(r)['forms'] == {'упрощённая': 2, 'ИПН/СН ежеквартальная': 4}   # НК ст. 727 п. 1; ст. 445 п. 1 абзац третий (за себя), ст. 722 п. 1 ч. 2
    r = SimpleNamespace(type='farm', turnover=5e6, employees=0)
    o = obligations(r)
    assert o['forms']['ИПН/СН ежеквартальная'] == 4 and o['payments'] == 14   # ст. 731 п. 2; Соцкодекс ст. 248 п. 4 пп. 1), п. 9
    small = obligations(SimpleNamespace(type='too_general_small', turnover=2_595_000_000, employees=3))
    big = obligations(SimpleNamespace(type='too_general_small', turnover=2_595_000_001, employees=3))
    assert 'расчёт авансов после декларации' not in small['forms'] and big['forms']['расчёт авансов после декларации'] == 1   # ст. 348 п. 1 пп. 1): 600 000 МРП
    assert big['payments'] - small['payments'] == 12
    r = SimpleNamespace(type='too_general_small', turnover=1e8, employees=3)
    f = obligations(r)['forms']
    assert f['КПН годовая'] == 1 and f['НДС'] == 4              # ст. 359 п. 1, ст. 505 п. 1 (оборот выше 10 000 МРП)


def test_admin_obligations_wave2():
    from types import SimpleNamespace as S
    from nk.analysis.admin_load import obligations, hours
    base = dict(turnover=1e8, employees=3, vehicles_count=2, land_area_ha=1.0, property_book_value=100_000_000, excise_activity=True)
    o = obligations(S(type='too_general_small', **base))
    f = o['forms']
    assert f['декларация 700.00'] == 1 and o['refs']['attachments'] == 3 and f['акциз'] == 12     # одна декларация 700.00 на транспорт, землю, имущество (свод форм)
    assert f['расчёт текущих платежей по имуществу'] == 1           # 100 000 000 x 1,5% = 1 500 000 > 300 МРП = 1 297 500 (ст. 596 п. 1)
    w1 = obligations(S(type='too_general_small', **base), wave2=False)
    assert o['payments'] - w1['payments'] == 1 + 1 + 1 + 4 + 12
    assert hours(o) - hours(w1) == 2 + 3 * 1 + 2 + 12 * 4 + 19 * 0.25   # форма 700.00, 3 приложения, расчёт текущих платежей, 12 акцизных, 19 платежей
    ip = obligations(S(type='ip_simplified', **base))
    assert 'расчёт текущих платежей по имуществу' not in ip['forms'] and ip['forms']['декларация 700.00'] == 1 and ip['refs']['attachments'] == 2   # ст. 596 п. 1: ИП на упрощёнке без текущих; транспорт ИП без декларации (ст. 566 п. 1)
    assert ip['payments'] - obligations(S(type='ip_simplified', **base), wave2=False)['payments'] == 1 + 1 + 1 + 12     # транспорт ИП (1 апреля), земля, имущество, акциз
    small = dict(base, property_book_value=86_000_000)             # 1,29 млн при 1,5% < 1 297 500
    assert 'расчёт текущих платежей по имуществу' not in obligations(S(type='too_general_small', **small))['forms']
    mid = dict(base, property_book_value=200_000_000)              # у ИП на ОУР ставка 0,5% (ст. 592 п. 2 пп. 1): 1 000 000 < 1 297 500
    assert 'расчёт текущих платежей по имуществу' not in obligations(S(type='ip_general', **mid))['forms']
    assert 'расчёт текущих платежей по имуществу' in obligations(S(type='ip_general', **dict(base, property_book_value=300_000_000)))['forms']
    assert 'декларация 700.00' not in obligations(S(type='farm', **base))['forms'] and 'акциз' in obligations(S(type='farm', **base))['forms']
    assert 'декларация 700.00' not in obligations(S(type='self_employed', **base))['forms']


def test_admin_self_social_reading_switch():
    from types import SimpleNamespace as S
    from nk.analysis import admin_load as A
    r = S(type='ip_simplified', turnover=5e6, employees=0)
    assert A.obligations(r, wave2=False)['forms'] == {'упрощённая': 2, 'ИПН/СН ежеквартальная': 4}      # прочтение А (НК ст. 445 п. 1)
    A.SELF_SOCIAL_READING = 'B'
    try:
        assert A.obligations(r, wave2=False)['forms'] == {'упрощённая': 2}                               # прочтение Б (свод форм: 910.00)
        assert A.obligations(S(type='farm', turnover=5e6, employees=0), wave2=False)['forms'] == {'КФХ годовая': 1}
        assert A.obligations(S(type='farm', turnover=5e6, employees=2), wave2=False)['forms']['ИПН/СН ежеквартальная'] == 4
    finally:
        A.SELF_SOCIAL_READING = 'A'


def test_admin_farm_denominator_includes_social():
    from nk.analysis import admin_load as A
    assert round(A.FARM_SO) == 51000 and round(A.FARM_VOSMS) == 71400 and round(A.FARM_OPV) == 102000   # Соцкодекс ст. 244, ОСМС ст. 28 п. 3, Соцкодекс ст. 249 пп. 2)
    d = A.run()
    f = d[d.type == 'farm']
    # было: tax_denominator = tax_without_vat + 122 400 (СО и ВОСМС главы по минимуму) и 40 КФХ с cost_to_tax_high > 0,1 (после Д3-7);
    # после W1-D poisk.v_farm сам считает ОПВ, СО, ВОСМС главы (docs/v5/yadro/w1d_kfh.md, раздел 2), прибавка снята как двойной счёт
    # (R1, docs/v5/yadro/r1_peresborka.md): знаменатель равен налогу из v3_poisk.csv, КФХ с отношением выше 0,1 нет (0)
    # I11a (Д3-6, Д3-11): было tax_denominator = tax_without_vat (полная база Р-7); стало: минимальная база, без ОПВ за себя, с платежами работодателя;
    # знаменатель без платежей работодателя: налог 0,5 % + СО 51 000 + ВОСМС 71 400 (столбец tax_denominator_no_employer)
    assert ((f.tax_denominator_with_opv - f.tax_denominator) - A.FARM_OPV).abs().max() < 1e-6
    assert round((f.cost_to_tax_high > 0.1).sum()) == 0
    assert round((f.cost_to_tax_high_no_employer > 0.1).sum()) == 40


def test_admin_payments_unified_rule():
    from types import SimpleNamespace as S
    from nk.analysis.admin_load import obligations
    base = dict(turnover=1e8, employees=3)
    assert obligations(S(type='ip_simplified', **base), wave2=False)['payments'] == 26     # 2 + 12 за себя + 12 за работников
    assert obligations(S(type='ip_general', **base), wave2=False)['payments'] == 29        # 1 + 12 + 12 + 4 НДС (оборот выше 43 250 000)
    assert obligations(S(type='farm', **base), wave2=False)['payments'] == 26              # 2 + 12 + 12
    assert obligations(S(type='farm', turnover=1e7, employees=0), wave2=False)['payments'] == 14


def test_mnogoletka_dividend_timing_and_cliff():
    from nk.analysis import mnogoletka as M
    d = M.fam2_too_dividends()
    tot = {}
    for r in d:
        tot[r['план']] = tot.get(r['план'], 0.0) + r['нагрузка']
    assert round(tot['А всё в последний год']) == 668525000
    assert round(tot['Б ежегодно равными долями']) == 576000000
    c = {r['план']: r['нагрузка'] for r in M.fam4_self_employed_limit()}
    assert round(c['А доход ровно на пределе']) == 538500 and c['Б на 1 тенге выше предела'] > 4 * c['А доход ровно на пределе']


def test_mnogoletka_housing_two_year_exemption():
    from nk.analysis import mnogoletka as M
    r = {x['год']: x for x in M.fam3_housing()}
    assert r[2027]['режим'] == 'облагается' and r[2028]['режим'] == 'освобождено'


def test_sanctions_koap_fixed_fines_and_penalty_share():
    from nk.analysis import sanctions as S
    assert S.FINE_272_2['малое'] * S.MRP == 129750 and S.FINE_272_2['физлицо'] * S.MRP == 64875     # КоАП ст. 272 ч. 2
    assert S.FINE_269_3 * S.MRP == 216250                                                        # КоАП ст. 269 ч. 3
    assert abs(S.penalty_share(365, 0.165) - 0.20625) < 1e-9                                      # НК ст. 5 пп. 2): 1,25 x ставка


def test_social_deduction_saving_grows_with_income():
    from nk.analysis.vychety import saving
    assert saving(100_000, 'inv12') == 0.0
    # I11a: экономия у одного лица (без ВОСМС в обоих расчётах): 200 000: весь ИПН 10% x 12 x (200 000 - 20 000 - 129 750) = 60 300 (было 55 500)
    assert round(saving(200_000, 'inv12')) == 60300
    # было 2 121 700 (база без вычета с ВОСМС, расчёт с вычетом без него: в «экономию» входила потеря вычета ВОСМС 40 800); по ст. 404 п. 1 пп. 1),
    # ст. 363 пп. 1) у одного лица: 10% x 5000 МРП = 2 162 500; 6 000 000 в месяц: вычет весь на ставке 15%: 15% x 21 625 000 = 3 243 750
    assert round(saving(3_000_000, 'inv12')) == 2162500
    assert round(saving(6_000_000, 'inv12')) == 3243750
    assert saving(6_000_000, 'inv12') > 1.4 * saving(3_000_000, 'inv12')   # часть вычета попадает на ставку 15%


def test_simplified_breakeven_margin():
    import numpy as np
    P.VAT_MODE, P.IP_BASE = 'none', 'min'
    T = 500e6
    be = None
    for m in np.arange(0.02, 0.95, 0.005):
        if P.v_ip_simplified(T, m * T, 0.0, 0)[0] <= P.v_ip_general(T, m * T, 0.0, 0)[0]:
            be = round(float(m), 3)
            break
    be_too = None
    for m in np.arange(0.02, 0.95, 0.005):
        if P.v_too_simplified(T, m * T, 0.0, 0)[0] <= P.v_too_general(T, m * T, 0.0, 0)[0]:
            be_too = round(float(m), 3)
            break
    P.VAT_MODE, P.IP_BASE = 'A', 'full'
    assert be == 0.405 and be_too == 0.2
