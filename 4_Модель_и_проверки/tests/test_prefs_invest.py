import pytest
from nk.prefs.invest import *
from nk.prefs import hub


def test_terms():
    assert kpn_term('new', 2026) == (2026, 2036)
    assert kpn_term('expand', 2027, 2027) == (2028, 2030)
    assert kpn_term('staged', 2027, 2029) == (2030, 2032)
    assert land_term(2026, 5) == (2026, 5, 2036) and property_term(2027, 3) == (2027, 3, 2035)
    assert term_cap(15) == 10 and term_cap(7) == 7
    with pytest.raises(ValueError):
        kpn_term('expand', 2026)


def test_payable():
    kt, lt, pt = kpn_term('new', 2026), land_term(2026, 5), property_term(2027, 3)
    r = payable(100, 10, 20, 2026, kt, lt, pt)
    assert (r['kpn'], r['land_tax'], r['property_tax']) == (0.0, pytest.approx(10 * 4 / 12), 20)
    r = payable(100, 10, 20, 2027, kt, lt, pt, leased_out=True)
    assert (r['kpn'], r['land_tax'], r['property_tax']) == (0.0, 10, 20)
    assert payable(100, 10, 20, 2027, kt, lt, pt)['land_tax'] == 0.0
    assert payable(100, 10, 20, 2037, kt, lt, pt)['kpn'] == 100


def test_stable():
    assert stable_rate(0.01, 0.02) == 0.01 and stable_rate(0.02, 0.01) == 0.01
    assert back_years(2026, 2028) == [2026, 2027, 2028]


def test_art737():
    assert is_commodity_producer(70, 100) and not is_commodity_producer(69.9, 100)
    assert is_inv_obligations_holder(True, 80, 100, False, True, False, False)
    assert not is_inv_obligations_holder(True, 80, 100, True, True, False, False)
    assert not is_inv_obligations_holder(True, 80, 100, False, False, False, False)
    assert regime_year('property', 2026, 2030) == 2026
    assert regime_year('vat', 2026, 2030) == 2030
    assert regime_year('property', 2026, 2036) == 2036
    assert regime_year('property', 2026, 2028, early_terminated=True) == 2028
    assert regime_year('property', 2026, 2028, True, 2029, 0.9) == 2026
    assert regime_year('property', 2026, 2029, True, 2029, 0.9) == 2029


def test_solid():
    assert is_solid_minerals_holder(True, False, False) and not is_solid_minerals_holder(True, True, False)
    assert solid_term('kpn', 2026) == (2026, 2036) and solid_term('land', 2026, 4) == (2026, 4, 2036)
    assert solid_term('property', 2026, first_asset_year=2028) == (2028, 2036)
    assert solid_annul_from(0.9, 2026, 2030) == 2030 and solid_annul_from(0.89, 2026, 2030) == 2026
    assert solid_kpn(100, 2030, solid_term('kpn', 2026)) == 0 and solid_kpn(100, 2037, solid_term('kpn', 2026)) == 100


def test_hub():
    assert hub.link_coefficient(60, 20, 10, 10) == pytest.approx(0.8)
    assert hub.link_coefficient(60, 20, 0, 0, uplift=1.3) == 1.0
    assert hub.link_coefficient(0, 0, 0, 0) == 0.0
    assert hub.ip_income(1, 2, 3, 4, 5) == 15 and hub.ip_income(1, 2, 3, 4, 5, False) == 0
    assert hub.ip_reduction(1000, 0.8) == pytest.approx(160)
    assert hub.ip_reduction(1000, 0.8, literal=True) == 200   # буквально 800, но не более налога 200
    ok = {k: True for k in hub.CONDITIONS}
    assert hub.info_services_reduction({'testing': 100, 'other': 50}, ok) == 20
    assert hub.info_services_reduction({'testing': 100}, {**ok, 'expenses_match': False}) == 0
    r = hub.hub_kpn(1000, 0.5, {'tech_support': 100}, ok, 200, 2026)
    assert r['assessed'] == 260 and r['to_pay'] == pytest.approx(100)
    assert hub.hub_kpn(0, 0, {'web_hosting': 1_000_000}, ok, 0, 2026)['to_pay'] == 0     # Г2-4: вид вне перечня ст. 741 п. 1 - пп. 3) п. 1 ст. 739
    assert hub.hub_kpn(0, 0, {'testing': 1_000_000, 'web_hosting': 1_000_000}, {**ok, 'expenses_match': False}, 0, 2026)['to_pay'] == 200_000
    from nk.kpn.reduction_337 import disabled_org_kpn_reduction, npo_social_kpn
    assert disabled_org_kpn_reduction(100_000, 10, 0.9, hub_participant=True) == 0 and disabled_org_kpn_reduction(100_000, 5, 0.9, hub_participant=True) == 50_000   # Г2-5
    assert npo_social_kpn(1000, True, True, 2026, hub_participant=True)[1] > 0
    assert hub.hub_kpn(1000, 0.5, {}, ok, 0, 2029)['to_pay'] == 200
    assert hub.hub_kpn(1000, 0.5, {}, ok, 0, 2026, conforms=False)['to_pay'] == 200


def test_gas_onshore():
    assert gas_onshore_kpn(100) == 0 and gas_onshore_kpn(100, False) == 100


def test_kpn_term_variant_b():
    assert kpn_term('new', 2026, ten_calendar_years=True) == (2026, 2035)


def test_a25_solid_annul_reading():
    from nk.prefs.invest import solid_annul_from
    assert solid_annul_from(0.95, 2024, 2028) == 2028
    assert solid_annul_from(0.95, 2024, 2028, reading='B') == 2024
    assert solid_annul_from(0.5, 2024, 2028) == 2024


def test_g23_month_start_and_cap():
    kt, lt, pt = kpn_term('new', 2026), land_term(2026, 5), property_term(2027, 3)
    r = payable(0, 1_200_000, 600_000, 2026, kt, lt, pt)          # соглашение в мае 2026: 8 месяцев
    assert r['land_tax'] == pytest.approx(400_000) and r['property_tax'] == 600_000
    r = payable(0, 1_200_000, 600_000, 2027, kt, lt, pt)          # имущество с марта 2027: за год 10/12 льготы
    assert r['land_tax'] == 0 and r['property_tax'] == pytest.approx(100_000)
    # п. 5 Р2-4-17: вариант Б, 2036 год: земля льготируется январь-апрель
    assert payable(0, 1_200_000, 0, 2036, kt, lt, pt, reading='B')['land_tax'] == pytest.approx(800_000)
    assert payable(0, 1_200_000, 0, 2036, kt, lt, pt)['land_tax'] == 0
    assert payable(0, 1_200_000, 0, 2037, kt, lt, pt)['land_tax'] == 1_200_000
    # п. 7: другие уменьшения КПН не принимаются
    assert payable(0, 0, 0, 2026, kt, lt, pt, other_kpn_reductions_claimed=5)['rejected_other_kpn'] == 5


def test_g23_category_years():
    kt, lt, pt = kpn_term('new', 2026), land_term(2026, 5), property_term(2026, 5)
    # категория 7 лет: земля с 05.2026 по 04.2033; КПН 2026-2032
    assert payable(100, 1_200_000, 0, 2032, kt, lt, pt, category_years=7)['land_tax'] == 0
    assert payable(100, 1_200_000, 0, 2033, kt, lt, pt, category_years=7)['land_tax'] == pytest.approx(800_000)   # январь-апрель льготируется
    assert payable(100, 0, 0, 2032, kt, lt, pt, category_years=7)['kpn'] == 0 and payable(100, 0, 0, 2033, kt, lt, pt, category_years=7)['kpn'] == 100
    assert payable(100, 1_200_000, 0, 2036, kt, lt, pt, category_years=12)['land_tax'] == pytest.approx(800_000)   # не более 10 лет: до 04.2036


def test_g26_ip_base_switch():
    ok = {k: True for k in hub.CONDITIONS}
    b = hub.hub_kpn(600_000, 0.5, {}, ok, 0, 2026)
    a = hub.hub_kpn(600_000, 0.5, {}, ok, 0, 2026, ip_base='A', ip_gross=1_000_000)
    assert b['reduction'] == pytest.approx(60_000) and a['reduction'] == pytest.approx(100_000)
    assert hub.hub_kpn(600_000, 1.0, {}, ok, 0, 2026, ip_base='A', ip_gross=1_000_000)['reduction'] == pytest.approx(120_000)
    with pytest.raises(ValueError):
        hub.hub_kpn(1, 1, {}, ok, 0, 2026, ip_base='C')


def test_solid_land_property_g2_7():
    from nk.prefs.invest import solid_payable
    r = solid_payable(1_200_000, 0, 2026, 2026, 4)
    assert r['land_tax'] == pytest.approx(300_000)
    assert solid_payable(1_200_000, 0, 2036, 2026, 4)['land_tax'] == 0 and solid_payable(1_200_000, 0, 2037, 2026, 4)['land_tax'] == 1_200_000
    assert solid_payable(0, 800_000, 2027, 2026, 4, 2027, 9)['property_tax'] == pytest.approx(533_333.33, abs=0.01)
    assert solid_payable(0, 800_000, 2035, 2026, 4, 2027, 9)['property_tax'] == 0
    assert solid_payable(0, 800_000, 2036, 2026, 4, 2027, 9)['property_tax'] == 800_000
    assert solid_payable(0, 800_000, 2030, 2026, 4)['property_tax'] == 800_000
    assert solid_term('property', 2026, first_asset_year=2027, first_asset_month=9) == (2027, 9, 2035)
