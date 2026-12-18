"""П-5 часть 5 (исполнитель 7, 09.12.2026): свойства Hypothesis для функций реестра развилок без property-тестов:
overpaid_amount_p3, filed_late_p9_pp1, doubtful_claim_start, payable, solid_annul_from, tolling_work_rate, local_factor.
Какой вариант чтения верен, тест не решает: проверяются инварианты каждой ветки и порядок веток. Значения reading записаны
литералами (таблица docs/v3/razvilki_obe_vetvi.csv строится по тексту тестов)."""
from datetime import date, timedelta
import pytest
from hypothesis import given, settings, strategies as st
from nk.admin.vat_refund import overpaid_amount_p3
from nk.nonres.treaty_refund import filed_late_p9_pp1, filing_window
from nk.kpn.deduct_interest import doubtful_claim_start
from nk.prefs.invest import payable
from nk.prefs.invest import solid_annul_from
from nk.eaeu.vat import tolling_work_rate, RATE_STD
from nk.land.tax import local_factor

money = st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)
S = settings(max_examples=200, deadline=None)
dates = st.dates(min_value=date(2020, 1, 1), max_value=date(2040, 12, 31))


@S
@given(paid=money, refundable=st.one_of(st.none(), money))
def test_overpaid_p3_treaty_reading_b_not_above_a(paid, refundable):
    # НК ст. 120 п. 3, ст. 700 п. 7 (Р2-1-2): Б (только часть по договору) не больше А (вся сумма); обе в [0, paid]
    a = overpaid_amount_p3('nonresident_income_tax_treaty', paid, refundable, reading='A', treaty_refund=True)
    b = overpaid_amount_p3('nonresident_income_tax_treaty', paid, refundable, reading='B', treaty_refund=True)
    assert 0 <= b <= a <= paid + 1e-6


@S
@given(paid=money, refundable=st.one_of(st.none(), money), rd=st.sampled_from(['A', 'B']))
def test_overpaid_p3_no_condition_is_zero(paid, refundable, rd):
    # условие вида не выполнено: излишне уплаченного нет
    assert overpaid_amount_p3('state_duty', paid, refundable, reading=rd) == 0.0
    assert overpaid_amount_p3('nonresident_income_tax_treaty', paid, refundable, reading=rd) == 0.0


@S
@given(paid=money, rd=st.sampled_from(['A', 'B']))
def test_overpaid_p3_other_kinds_whole_paid(paid, rd):
    # п. 3: для видов кроме договора возвращается вся уплаченная сумма, ветка не влияет
    assert overpaid_amount_p3('state_duty', paid, None, reading=rd, action_not_done=True) == paid


@S
@given(submitted=dates, done=dates, long_term=st.booleans(), stage=st.one_of(st.none(), dates), paid=st.one_of(st.none(), dates))
def test_filed_late_ab_consistent_with_window(submitted, done, long_term, stage, paid):
    # НК ст. 699 п. 7-9: А: подача раньше окна, Б: позже окна; обе сразу истинны только при пустом окне
    a = filed_late_p9_pp1(submitted, 'works_services', done, stage, long_term, paid, reading='A')
    b = filed_late_p9_pp1(submitted, 'works_services', done, stage, long_term, paid, reading='B')
    start, end = filing_window('works_services', done, stage, long_term, paid)
    assert a == (start is not None and submitted < start)
    assert b == (end is not None and submitted > end)
    if a and b:      # обе ветки отказывают только при пустом окне: давность по дате уплаты кончилась раньше завершения работ
        assert start is not None and end is not None and end < start


@S
@given(submitted=dates, paid=dates, large=st.booleans())
def test_filed_late_other_income_never_early(submitted, paid, large):
    # для иных доходов привязки к завершению работ нет: ветка А не отказывает
    assert filed_late_p9_pp1(submitted, 'other', None, None, False, paid, large_entrepreneur=large, reading='A') is False


@S
@given(due=dates, deliv=dates, asg=dates, holder=st.sampled_from(['seller', 'assignee']), kind=st.sampled_from(['loan', 'lease', 'other']))
def test_doubtful_start_latest_not_before_case(due, deliv, asg, holder, kind):
    # НК ст. 267 п. 4 (Р3.5-5): при заданных сроке и переуступке «наиболее поздняя» (А) не раньше «по случаю» (Б)
    a = doubtful_claim_start(holder, kind, due, deliv, asg, assignee_reading='latest')
    b = doubtful_claim_start(holder, kind, due, deliv, asg, assignee_reading='case')
    assert a >= b
    if kind in ('loan', 'lease'):
        assert a == b == due + timedelta(days=1)


@S
@given(due=dates, asg=dates)
def test_doubtful_start_assignee_latest_is_max(due, asg):
    # у приобретателя при обеих датах: максимум из дня после срока и дня переуступки
    r = doubtful_claim_start('assignee', 'other', due, None, asg, assignee_reading='latest')
    assert r == max(due + timedelta(days=1), asg)
    assert r >= asg and r > due


@S
@given(due=st.one_of(st.none(), dates), deliv=dates)
def test_doubtful_start_seller_other(due, deliv):
    r = doubtful_claim_start('seller', 'other', due, deliv)
    assert r == (due + timedelta(days=1) if due is not None else deliv)


@S
@given(kpn=money, land=money, prop=money, year=st.integers(2026, 2045), y0=st.integers(2026, 2030), m0=st.integers(1, 12),
       n=st.integers(0, 9), other=money, leased=st.booleans(), rd=st.sampled_from(['A', 'B']))
def test_payable_bounds(kpn, land, prop, year, y0, m0, n, other, leased, rd):
    # НК ст. 736 п. 2-7: к уплате от 0 до начисленного, преференция не создаёт отрицательных сумм
    r = payable(kpn, land, prop, year, (y0, y0 + n), (y0 + 1, m0, y0 + 1 + n), (y0 + 1, m0, y0 + 1 + n), leased_out=leased,
                reading=rd, other_kpn_reductions_claimed=other)
    assert r['kpn'] in (0.0, kpn)
    assert -1e-6 <= r['land_tax'] <= land + 1e-6
    assert -1e-6 <= r['property_tax'] <= prop + 1e-6
    assert r['rejected_other_kpn'] == other


@S
@given(kpn=money, land=money, prop=money, year=st.integers(2026, 2045), y0=st.integers(2026, 2030), m0=st.integers(1, 12), n=st.integers(0, 12), cat=st.integers(1, 15))
def test_payable_leased_out_no_land_prop_pref(kpn, land, prop, year, y0, m0, n, cat):
    # часть вторая п. 2: объект передан в аренду: преференции по земле и имуществу нет
    r = payable(kpn, land, prop, year, (y0, y0 + n), (y0 + 1, m0, y0 + 1 + n), (y0 + 1, m0, y0 + 1 + n), leased_out=True, reading='A', category_years=cat)
    assert r['land_tax'] == land and r['property_tax'] == prop


@S
@given(kpn=money, land=money, prop=money, y0=st.integers(2026, 2030), m0=st.integers(1, 12), n=st.integers(0, 12), rd=st.sampled_from(['A', 'B']))
def test_payable_category_years_only_shortens(kpn, land, prop, y0, m0, n, rd):
    # п. 5: срок по категории только сокращает преференцию: сумма к уплате не меньше, чем без категории
    for year in range(y0, y0 + 14):
        base = payable(kpn, land, prop, year, (y0, y0 + n), (y0 + 1, m0, y0 + 1 + n), (y0 + 1, m0, y0 + 1 + n), reading=rd)
        cut = payable(kpn, land, prop, year, (y0, y0 + n), (y0 + 1, m0, y0 + 1 + n), (y0 + 1, m0, y0 + 1 + n), reading=rd, category_years=3)
        assert cut['kpn'] >= base['kpn'] and cut['land_tax'] >= base['land_tax'] - 1e-6 and cut['property_tax'] >= base['property_tax'] - 1e-6


@S
@given(share=st.floats(0, 1, allow_nan=False), sy=st.integers(2020, 2040), d=st.integers(0, 15))
def test_solid_annul_from_readings(share, sy, d):
    # НК ст. 744 п. 2 (Р2-4-2а): Б всегда с года заключения; А при доле от 90 % с года прекращения
    ty = sy + d
    assert solid_annul_from(share, sy, ty, reading='B') == sy
    a = solid_annul_from(share, sy, ty, reading='A')
    assert a == (ty if share >= 0.90 else sy)
    assert sy <= a <= ty


@S
@given(dest=st.sampled_from(['other_state', 'same_state', 'other_eaeu', 'non_eaeu']), cm=st.booleans(), dk=st.booleans(), cur=st.booleans(), bar=st.booleans())
def test_tolling_rate_values_and_ab(dest, cm, dk, cur, bar):
    # НК ст. 523 п. 1-4 (Р2-2-39): ставка 0 или общая; ветка Б по бартерным документам, А по валютной выручке
    a = tolling_work_rate(dest, cm, dk, reading='A', currency_proceeds_ok=cur, barter_docs_ok=bar)
    b = tolling_work_rate(dest, cm, dk, reading='B', currency_proceeds_ok=cur, barter_docs_ok=bar)
    assert a in (0.0, RATE_STD) and b in (0.0, RATE_STD)
    assert a == (0.0 if (cm and dk and cur) else RATE_STD)
    assert b == (0.0 if (cm and dk and bar) else RATE_STD)
    if not (cm and dk):
        assert a == b == RATE_STD


@S
@given(cm=st.booleans(), rd=st.sampled_from(['A', 'B']))
def test_tolling_rate_sale_in_kz_always_standard(cm, rd):
    assert tolling_work_rate('kz', cm, True, reading=rd) == RATE_STD


@S
@given(adj=st.floats(-0.5, 0.5, allow_nan=False), cat=st.sampled_from(['settlement', 'industry_outside', 'defense_agri_use', 'rail_forest_belt', 'forest', 'water', 'protected']),
       prot=st.sampled_from(['', 'agri']))
def test_local_factor_reading_b_not_above_a_range(adj, cat, prot):
    # НК ст. 582 п. 1 (Р2-11): множитель в [0,5; 1,5]; ветка Б даёт 1 там, где А даёт 1+adj
    a = local_factor(adj, cat, reading_576='A', protected_use=prot)
    b = local_factor(adj, cat, reading_576='B', protected_use=prot)
    assert 0.5 - 1e-9 <= a <= 1.5 + 1e-9 and 0.5 - 1e-9 <= b <= 1.5 + 1e-9
    assert b in (a, 1.0)


@S
@given(adj=st.floats(-0.5, 0.5, allow_nan=False), rd=st.sampled_from(['A', 'B']))
def test_local_factor_agri_and_exempt_uses_are_one(adj, rd):
    assert local_factor(adj, 'agri', reading_576=rd) == 1.0
    assert local_factor(adj, 'settlement', use='azs', reading_576=rd) == 1.0
    assert local_factor(adj, 'settlement', unused=True, reading_576=rd) == 1.0


@S
@given(adj=st.floats(0.5000001, 5, allow_nan=False) | st.floats(-5, -0.5000001, allow_nan=False), rd=st.sampled_from(['A', 'B']))
def test_local_factor_over_50_percent_rejected(adj, rd):
    with pytest.raises(ValueError):
        local_factor(adj, 'settlement', reading_576=rd)
