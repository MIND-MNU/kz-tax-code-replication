"""В3-12 (П-5, исполнитель 7, 08.12.2026): обе ветки развилок в функциях, которые в docs/v3/razvilki_obe_vetvi.csv значились без альтернативной ветки.
Проверяется поведение ядра при reading 'A' и 'B' на входах из docs; какой вариант верен по норме, тест не решает (см. docs/razvilki.md)."""
from datetime import date
import pytest
from nk.admin.np_invoice import paper_entry_deadline as np_deadline
from nk.nds.invoice import paper_entry_deadline as nds_deadline
from nk.admin.trust import manager_individual_options
from nk.analysis.forma_150 import carry_out_form
from nk.analysis.semya import exemption_benefit
from nk.fees.plata_misc import mining_payers_for_object
from nk.kpn.fixed_assets import initial_cost_trust_return, transition_initial_cost
from nk.kpn.reduction_337 import sunset_active, exempt_income_reduction
from nk.kpn2.cfc_reductions import group_dividends_reduction
from nk.prefs.invest import capped_end_year


@pytest.mark.parametrize('rd', ['A', 'B'])
def test_paper_entry_deadline_emergency_same_in_both_modules(rd):
    # НК ст. 209 п. 1 и ст. 492 п. 1: чрезвычайная ситуация, 30 дней; два модуля согласованы
    d = date(2026, 3, 10)
    assert np_deadline('emergency', d, reading=rd) == nds_deadline('emergency', d, reading=rd) == date(2026, 4, 9)


@pytest.mark.parametrize('rd', ['A', 'B'])
def test_paper_entry_deadline_unknown_reason_refused(rd):
    with pytest.raises((KeyError, ValueError)):
        np_deadline('x', date(2026, 3, 10), reading=rd)
    with pytest.raises(ValueError):
        nds_deadline('x', date(2026, 3, 10), reading=rd)


def test_trust_manager_legal_founder_branches_differ_by_rate_key():
    a = manager_individual_options('legal', reading='A')
    b = manager_individual_options('legal', reading='B')
    assert a['rate_art357'] == 0.2 and 'rate_art363' not in a
    assert b['rate_art363'] is True and 'rate_art357' not in b
    for x in (a, b):
        assert x['apply_art400'] is False and x['special_regime'] is False
    # резидент-физлицо: варианты совпадают
    assert manager_individual_options('resident_individual', reading='A') == manager_individual_options('resident_individual', reading='B')
    with pytest.raises(ValueError):
        manager_individual_options('other')


def test_forma_150_carry_out_branches():
    # год с убытком от выбытия: чтение B переносит больше (600 против 100), год с доходом: ветки совпадают (200)
    assert carry_out_form(0, 100, 500, 1000, reading='A') == 100
    assert carry_out_form(0, 100, 500, 1000, reading='B') == 600
    assert carry_out_form(200, 0, 0, 1000, reading='A') == carry_out_form(200, 0, 0, 1000, reading='B') == 200


def test_family_exemption_benefit_b_smaller_than_a_and_within_tax():
    a = exemption_benefit(50_000_000, reading='A')
    b = exemption_benefit(50_000_000, reading='B')
    assert (a['benefit'], b['benefit']) == (21625.0, 17005.9)
    assert a['tax_no'] == b['tax_no'] == 196600.0
    assert 0 < b['benefit'] < a['benefit'] < a['tax_no']


def test_mining_payers_branches():
    assert mining_payers_for_object(True, True, reading='A') == ['miner', 'provider']
    assert mining_payers_for_object(True, True, reading='B') == ['miner']
    # без майнера плательщик один при обоих чтениях
    assert mining_payers_for_object(False, True, reading='A') == mining_payers_for_object(False, True, reading='B') == ['provider']


def test_sunset_art337_sub13_2027_branches():
    assert sunset_active('sub13', 2026, reading='A') and sunset_active('sub13', 2026, reading='B')
    assert sunset_active('sub13', 2027, reading='A') is False
    assert sunset_active('sub13', 2027, reading='B') is True
    assert sunset_active('part3', 2027, reading='A') and sunset_active('part3', 2027, reading='B')


def test_capped_end_year_month_branch():
    # срок с 1 числа месяца: чтение A доводит до конца года (12), чтение B до месяца, предшествующего началу (4)
    assert capped_end_year(2026, 5, 2036, reading='A') == (2036, 12)
    assert capped_end_year(2026, 5, 2036, reading='B') == (2036, 4)


def test_readings_without_effect_on_sample_inputs_recorded():
    # на этих входах ветки дают одно число: эффект развилки здесь не виден (кандидат на аудит, не находка)
    for rd in ('A', 'B'):
        assert initial_cost_trust_return(1e6, 0.1, 3, reading=rd) == 700000.0
        assert transition_initial_cost(1e6, 'II', 12, reading=rd) == 750400.0
        assert [exempt_income_reduction(s, 1e6, reading=rd) for s in (9, 13, 15)] == [1e6, 1e6, 1e6]
        assert group_dividends_reduction(100.0, 50.0, 50.0, reading=rd, p10_condition_met=True) == 50.0   # К-1.12: условие пп. 10) ч. 2 названо


# ---- второй блок: развилки аналитических и прикладных модулей ----
from nk.analysis.formy import property_rate_individual_business, fx_income_ipn
from nk.analysis.sankcii_sochetaniya import fine_278_1, total_ratio
from nk.applied.zerno.scenarios import avg_refund_per_t, vat80_gain_per_t
from nk.ipn.agent_source import dr_remit_deadline
from nk.kpn.fx_gain import fx_gain_tenge
from nk.nonres.withholding import resident_voluntary_payment, resident_voluntary_report_deadline
from nk.transport.tax import stolen_year_share


def test_property_rate_individual_business_branches():
    # Н3.7-10, Р3.7-3: А 0,5%, Б 1,5%
    assert property_rate_individual_business('A') == 0.005
    assert property_rate_individual_business('B') == 0.015
    with pytest.raises(ValueError):
        property_rate_individual_business('Б')


def test_fx_income_ipn_law_vs_form_branch():
    # В3-59: курс дня получения (форма 270.09) и среднегодовой (закон): ИПН 10% от дохода в тенге
    f = fx_income_ipn(1000, 480, 470, 460, variant='form_270_09')
    l = fx_income_ipn(1000, 480, 470, 460, variant='law_270_09')
    assert (f['income'], f['ipn']) == (470000, 47000.0)
    assert (l['income'], l['ipn']) == (460000, 46000.0)
    assert l['ipn'] < f['ipn']


def test_koap_278_1_variants_fine_and_ratio():
    # малый бизнес: вариант A 20% от суммы, вариант Б 8,65% (86 500 тг при 1 000 000 тг налога); физлицо одинаково
    assert fine_278_1(1e6, 'малое', variant='A') == 200000.0
    assert fine_278_1(1e6, 'малое', variant='Б') == 86500
    assert fine_278_1(1e6, 'физлицо', variant='A') == fine_278_1(1e6, 'физлицо', variant='Б') == 43250
    assert total_ratio(1e6, 'малое', 30, variant='Б') < total_ratio(1e6, 'малое', 30, variant='A')


def test_zerno_refund_per_t_branches_differ_and_vat80_control_below_full():
    assert avg_refund_per_t(reading='A') < avg_refund_per_t(reading='B')
    assert vat80_gain_per_t('control') < vat80_gain_per_t('full') == vat80_gain_per_t(None)


def test_dr_remit_deadline_branches():
    # Р3.5-14, ст. 354 п. 3: A (ст. 683 п. 1 пп. 1)) не позднее дня выплаты, при нерабочем дне перенос на следующий рабочий (3 мая 2026 воскресенье, срок 4 мая); B (ст. 684 п. 1 пп. 1)) 25 календарных дней после месяца выплаты (25 июня)
    assert dr_remit_deadline(date(2026, 5, 3), reading='A') == date(2026, 5, 4)
    assert dr_remit_deadline(date(2026, 5, 3), reading='B') == date(2026, 6, 25)


def test_fx_gain_tenge_variants():
    assert fx_gain_tenge(1000, 480, 470, variant='sale_day') == 480000
    assert fx_gain_tenge(1000, 480, 470, variant='period_end') == 470000
    with pytest.raises(ValueError):
        fx_gain_tenge(1000, 480, 470, variant='x')


def test_resident_voluntary_payment_b_requires_resident_date():
    d = date(2026, 5, 3)
    assert resident_voluntary_payment(d, 1000, reading='A')['deadline'] == date(2026, 6, 25)
    assert resident_voluntary_report_deadline(d, reading='A') == date(2026, 8, 17)   # было 15.08.2026 (суббота) без переноса; с I10 перенос (НК ст. 64 п. 2 ч. 2)
    with pytest.raises(ValueError):
        resident_voluntary_payment(d, 1000, reading='B')
    with pytest.raises(ValueError):
        resident_voluntary_report_deadline(d, reading='B')


def test_stolen_year_share_months_vs_days():
    # ст. 566 п. 6, Р2-3: пример из текста функции: угон 15 марта (74-й день), возврат 10 августа (222-й): А 7/12, Б (365 - 148) / 365
    a = stolen_year_share(365, 74, 222, reading='A', months=7)
    b = stolen_year_share(365, 74, 222, reading='B')
    assert a == 7 / 12 and abs(b - 217 / 365) < 1e-12
    # угон без возврата: Б считает до конца года
    assert abs(stolen_year_share(365, 100, None, reading='B') - 100 / 365) < 1e-12
    assert stolen_year_share(365, None, reading='B') == 1.0


# ---- третий блок ----
from nk.analysis.forma_150 import three_years
from nk.subsoil.historic import start_of_payment


def test_forma_150_three_years_law_equals_a_and_b_differs():
    # В3-77: чтение A совпадает с законом, B даёт меньший налог во 2 и 3 годах и переносит 200 каждый год
    inc = [1000, 500, 2000]
    law = three_years(inc, 200, 'law')
    a = three_years(inc, 200, 'A')
    b = three_years(inc, 200, 'B')
    assert law == a == {'tax': [160.0, 100.0, 400.0], 'carry': [0.0, 0.0, 0.0]}
    assert b == {'tax': [160.0, 60.0, 360.0], 'carry': [200.0, 200.0, 200.0]}
    assert sum(b['tax']) < sum(a['tax'])
    # значение вне перечня не проверяется и действует как A (наблюдение, не находка: функция аналитическая)
    assert three_years(inc, 200, 'C') == a


def test_start_of_payment_a_later_b_earliest_and_example_from_text():
    # Р2-4-10: лицензия 01.03.2026, добыча 01.09.2026: А 01.09.2026, Б 01.03.2026
    args = (None, None, date(2026, 3, 1), None, date(2026, 9, 1))
    assert start_of_payment(*args, reading='A') == date(2026, 9, 1)
    assert start_of_payment(*args, reading='B') == date(2026, 3, 1)
    # дат событий нет: начало добычи при обоих чтениях
    none = (None, None, None, None, date(2026, 9, 1))
    assert start_of_payment(*none, reading='A') == start_of_payment(*none, reading='B') == date(2026, 9, 1)
    # событие позже начала добычи: берётся начало добычи у A, ранняя дата не меняется у B
    late = (None, None, date(2027, 1, 1), None, date(2026, 9, 1))
    assert start_of_payment(*late, reading='A') >= start_of_payment(*late, reading='B')


def test_land_base_rate_azs_casino_multiplier_branch():
    # Р2-А2-2, ст. 581 п. 1-4: на неиспользуемом под строительство участке чтение A накладывает оба множителя, B один: отношение 10
    from nk.land.tax import base_rate, Parcel

    def r(use, reading, unused=True):
        return base_rate(Parcel('industry_outside', 1.0, use=use, unused_construction=unused, nearby_row=5, centre_rate=19.30), reading=reading)
    for use in ('azs', 'casino'):
        assert r(use, 'A') == 6_750_000.0 and r(use, 'B') == 675_000.0
        assert abs(r(use, 'A') / r(use, 'B') - 10) < 1e-9
        assert r(use, 'A', False) == r(use, 'B', False)      # участок используется: развилка не действует
    assert r('parking', 'A') == r('parking', 'B') == 675_000.0   # стоянка: множитель АЗС и казино не применяется


# ---- четвёртый блок ----
def test_ndpi_gas_own_needs_branch():
    # Р2-4-12, ст. 778 п. 1: A всё по ставке внутреннего рынка (0,5% при годовом объёме 1 млрд куб. м), B часть собственных нужд по 10%
    from nk.subsoil.ndpi_hc import ndpi_gas, gas_rate_domestic
    v = dict(gas_domestic_or_own=100.0, lpg_gas=0.0, industrial_innovative=0.0, flare=0.0, commodity_gas=0.0)
    assert gas_rate_domestic(1e9) == 0.005
    assert ndpi_gas(v, 1e9, own_needs_reading='A', own_needs_value=40.0) == ndpi_gas(v, 1e9, own_needs_reading='A', own_needs_value=500.0) == ndpi_gas(v, 1e9, own_needs_reading='B', own_needs_value=0.0) == 0.5
    assert abs(ndpi_gas(v, 1e9, own_needs_reading='B', own_needs_value=40.0) - 4.3) < 1e-9          # 60 x 0,5% + 40 x 10%
    assert abs(ndpi_gas(v, 1e9, own_needs_reading='B', own_needs_value=500.0) - 10.0) < 1e-9        # собственные нужды ограничены объёмом: всё по 10%


def test_zerno_refund_per_t_b_raises_only_scenario_3():
    from nk.applied.zerno.refund_speed import refund_per_t
    a, b = refund_per_t(reading='A'), refund_per_t(reading='B')
    assert a['1'] == b['1'] and a['2'] == b['2'] == 3200.0
    assert a['3'] < b['3'] and round(b['3']) == 17556 and round(a['3']) == 4756


def test_worker_form_ep_variant_c_ceilings_lower_tax_only_at_high_income():
    # Р-11: вариант A без потолков, C с месячными потолками: на малом доходе совпадают, на большом C платит меньше
    from nk.compare import worker_form_ep
    lo_a, lo_c = worker_form_ep(3_000_000, variant='A'), worker_form_ep(3_000_000, variant='C')
    assert lo_a == lo_c
    for R in (30_000_000, 100_000_000):
        a, c = worker_form_ep(R, variant='A'), worker_form_ep(R, variant='C')
        assert c['tax'] < a['tax'] and c['net'] > a['net']
        assert abs(a['tax'] + a['net'] - R) < 1e-3 and abs(c['tax'] + c['net'] - R) < 1e-3
    assert round(worker_form_ep(100_000_000, variant='A')['tax']) == 22_345_080
    assert round(worker_form_ep(100_000_000, variant='C')['tax']) == 10_585_280


def test_profile_self_employed_reading_changes_basis_of_vosms_deadline():
    # Р3.1-1: по умолчанию и B срок ВОСМС по ОСМС ст. 30 п. 6 пп. 6), A: срок ВОСМС в законе не установлен
    from nk.analysis.sroki import profile_self_employed
    d, a, b = profile_self_employed(), profile_self_employed(reading='A'), profile_self_employed(reading='B')
    assert d == b and a != b
    assert [x[0] for x in a] == [x[0] for x in b]                      # даты те же, разное основание
    assert all('ОСМС ст. 30 п. 6 пп. 6)' in x[2] for x in b)
    assert all('Р3.1-1 вариант А' in x[2] for x in a)
