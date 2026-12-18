import pytest
from datetime import date
from nk.property import individual as I


def test_progressive_scale_continuous():
    assert I.progressive_tax(2e6) == pytest.approx(1000)
    assert I.progressive_tax(1e6) == pytest.approx(500)
    for hi, fixed, pct, lo in I.PROGRESSIVE[:-1]:
        nxt = I.progressive_tax(hi + 1)
        assert nxt == pytest.approx(I.progressive_tax(hi), abs=0.05)   # шкала непрерывна
    assert I.progressive_tax(450e6) == 2_946_600 and I.progressive_tax(500e6) == pytest.approx(2_946_600 + 0.02 * 50e6)
    assert I.progressive_tax(20e6) == pytest.approx(46_600)
    assert I.progressive_tax(75e6) == pytest.approx(321_600)


def test_limit_cliff_aggregation():
    """Н2-10: пять объектов по 90 млн: по каждому отдельно; с 5 объектами по 90,2 млн (всего 451 млн): совокупно по 2%."""
    five = [90e6] * 5
    assert I.tax_base_choice(five) == ('per_object', 450e6)
    t1 = I.total_tax(five)
    assert t1 == pytest.approx(5 * I.progressive_tax(90e6))
    t2 = I.total_tax([90.2e6] * 5)
    assert t2 == pytest.approx(2_946_600 + 0.02 * 1e6)
    assert t2 - t1 > 900_000
    parts = I.total_tax_aggregate([300e6, 200e6])
    assert sum(parts) == pytest.approx(I.progressive_tax(500e6), abs=0.02)
    assert parts[0] == pytest.approx(I.progressive_tax(500e6) * 0.6, abs=0.02)


def test_splitting_incentive():
    one = I.total_tax([400e6])
    four = I.total_tax([100e6] * 4)
    assert four < one


def test_wear_and_coefficients():
    assert I.depreciation(2026, 2006, 3) == pytest.approx(0.2) and I.k_phys(2026, 2006, 3) == pytest.approx(0.8)
    assert I.k_phys(2026, 1950, 3) == pytest.approx(0.2)           # износ 76% > 70%
    assert I.k_phys(2026, 1956, 3, stone_or_panel=True) == pytest.approx(0.3)          # ровно 70%: не больше 70
    assert I.k_phys(2026, 1955, 3, stone_or_panel=True) == 0.2
    assert I.k_phys(2026, 1960, 4, stone_or_panel=False) == pytest.approx(0.2) and I.k_phys(2026, 1994, 4, stone_or_panel=False) == pytest.approx(0.36)
    assert I.k_functional('first', 'corner', 'brick', True, 'central') == pytest.approx(0.95 * 0.95 * 1.1)
    assert I.k_functional(improved=False, heat='stove', wall='adobe', individual_house=True) == pytest.approx(0.5 * 0.8 * 0.9)
    assert I.k_functional('last', multi_floor_up_to_3=True) == 1.0
    assert I.k_mrp(4325, 3932) == pytest.approx(4325 / 3932)
    assert I.k_luxury() == 1.0 and I.k_luxury(0.5) == 1.5
    with pytest.raises(ValueError):
        I.k_luxury(0.51)


def test_values():
    v = I.housing_value(3, 100, 0.8, 1.0, 1.2, 1.1)
    assert v == pytest.approx(60_000 * 100 * 0.8 * 1.2 * 1.1)
    g = I.ancillary_value(3, 'garage_parking', 20, 0.8, 1.0, 1.1)
    assert g == pytest.approx(60_000 * 0.15 * 20 * 0.8 * 1.1)
    assert I.ancillary_value(5, 'storage_cold_extension_basement', 10, 1, 1, 1) == pytest.approx(36_000 * 0.25 * 10)
    assert I.BASE_COST[21] == 12_000 and I.BASE_COST[24] == 2_700 and I.BASE_COST[20] == 36_000


def test_land_taxes():
    assert I.housing_land_rate(1) == 0.96 and I.housing_land_rate(1, 0.5) == pytest.approx(1.44)
    with pytest.raises(ValueError):
        I.housing_land_rate(1, 0.6)
    assert I.yard_plot_tax(1000, True) == 200 and I.yard_plot_tax(1500, True) == pytest.approx(200 + 500 * 6)
    assert I.yard_plot_tax(1500, True, reduced_above=True) == pytest.approx(300)
    assert I.yard_plot_tax(6000, False) == pytest.approx(1000 + 1000)
    assert I.agri_lph_plot_tax(0.5) == pytest.approx(1000) and I.agri_lph_plot_tax(0.6) == pytest.approx(1000 + 1000)
    assert I.settlement_nonhousing_land_tax(3, 100) == pytest.approx(1930)


def test_land_cliff_yard():
    """Н2-11: двор 1000 кв. м в городе: 200 тг; 1001: 206."""
    assert I.yard_plot_tax(1001, True) - I.yard_plot_tax(1000, True) == pytest.approx(6.0)


def test_exemptions():
    mrp = 4325
    assert I.exempt_value('hero', 10_000_000, mrp) == 1000 * mrp
    assert I.exempt_value('veteran', 10_000_000, mrp) == 1500 * mrp and I.exempt_value('veteran', 1_000_000, mrp) == 1_000_000
    assert I.exempt_value('orphan', 7e6, mrp) == 7e6 and I.exempt_value('hero', 5e6, mrp, rented_out=True) == 0
    assert I.exempt_land('veteran') and not I.exempt_land('hero')
    assert I.is_lonely_pensioner(['pensioner', 'pensioner']) and not I.is_lonely_pensioner(['pensioner', 'worker']) and not I.is_lonely_pensioner([])
    assert I.ip_not_payer(True, False) and not I.ip_not_payer(True, True)
    assert I.payer_in_case('joint') == 'one_by_agreement'


def test_months_and_dates():
    assert I.owned_months(None, 4) == 3 and I.owned_months(4, None) == 9 and I.owned_months(None, None, destroyed_month=5) == 5
    assert I.tax_for_months(1200, 3) == 300
    assert I.payment_date(2026) == date(2027, 10, 1)


def test_benefit_and_business():
    assert I.benefit_months(4, None) == 9 and I.benefit_months(None, 4) == 3
    assert I.business_use_regime(True) == 'chapter_67' and I.business_use_regime(False) == 'chapters_64_66'


def test_b214_exemption_tax_land_kinds_transferor_yard():
    mrp = 4325
    assert I.exempt_threshold_mrp('disabled') == 1500
    assert I.tax_with_exemption([30e6], 'veteran', mrp) == pytest.approx(64_162.5)
    assert I.tax_with_exemption([30e6], 'veteran', mrp, reading='B') == pytest.approx(75_710.25)
    assert I.tax_with_exemption([30e6], 'hero', mrp) == pytest.approx(46_600 + 0.005 * (30e6 - 1000 * mrp - 20e6))
    assert I.tax_with_exemption([30e6], 'veteran', mrp, rented_out_flags=[True]) == 96_600
    assert I.tax_with_exemption([30e6, 5e6], 'disabled', mrp) == pytest.approx(I.progressive_tax(30e6 - 6_487_500) + I.progressive_tax(5e6))
    with pytest.raises(ValueError):
        I.tax_with_exemption([1.0], 'veteran', mrp, reading='D')
    assert I.exempt_land('veteran', 'garage') and not I.exempt_land('lonely_pensioner', 'garage')
    assert I.exempt_land('large_family_mother', 'yard') and not I.exempt_land('veteran', 'industrial')
    assert not I.exempt_land('veteran', 'yard', rented_out=True) and I.exempt_land('disabled')
    assert I.transferor_tax(30e6, 7) == pytest.approx(96_600 / 12 * 7)
    assert I.yard_plot_tax(1500, True, above_rate=3.0) == pytest.approx(200 + 500 * 3.0)
    assert I.yard_plot_tax(1500, True, reduced_above=True) == pytest.approx(300)
    with pytest.raises(ValueError):
        I.yard_plot_tax(1500, True, above_rate=0.1)
    with pytest.raises(ValueError):
        I.yard_plot_tax(6000, False, above_rate=2.0)


def test_shared_object_tax_readings():
    from nk.property import individual as I
    assert I.shared_object_tax(30e6, [0.5, 0.5]) == [26_100.0, 26_100.0]
    assert I.shared_object_tax(30e6, [0.5, 0.5], reading='B') == [48_300.0, 48_300.0]


def test_exemption_reading_c_constant_gain():
    """Е3-11 п. 2: вариант В развилки Р2-14: выигрыш постоянен при стоимости не ниже предела."""
    mrp = 4325
    assert I.tax_with_exemption([30e6], 'veteran', mrp, reading='C') == pytest.approx(96_600 - I.progressive_tax(1500 * mrp))
    for v in (6e6, 15e6, 40e6, 500e6):
        gain = I.progressive_tax(v) - I.tax_with_exemption([v], 'lonely_pensioner', mrp, reading='C')
        assert gain == pytest.approx(I.progressive_tax(1000 * mrp)) and gain == pytest.approx(2925)
    assert I.tax_with_exemption([2e6], 'lonely_pensioner', mrp, reading='C') == 0
