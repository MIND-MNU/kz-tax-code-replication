import pytest
from datetime import date
from nk.property import legal as P

M = 4325


def test_payers():
    assert P.is_payer('legal', 'economic_mgmt') and not P.is_payer('ip', 'economic_mgmt') and P.is_payer('ip', 'owner')
    assert P.is_payer('concessionaire', 'use') and not P.is_payer('concessionaire', 'owner')
    assert not P.is_payer('kfh_ip', 'owner', used_in_own_farm_production=True) and P.is_payer('kfh_ip', 'owner')
    assert not P.is_payer('state_institution') and P.is_payer('religious', leases_out=True) and not P.is_payer('religious')
    assert not P.is_payer('subsoil_complex')
    assert P.payer_in_case('finance_rent') == 'lessor' and P.payer_in_case('finance_lease') == 'lessee' and P.payer_in_case('pif') == 'management_company'


def test_objects():
    assert P.is_object(True, 'building') and not P.is_object(True, 'building', conserved=True)
    assert not P.is_object(True, 'structure', unfinished=True) and P.is_object(True, 'structure', unfinished=True, unfinished_exception=True)
    assert not P.is_object(True, 'building', land=True) and not P.is_object(False, 'other')


def test_average_value_13():
    vals = [100.0] * 12 + [200.0]
    assert P.average_annual_value(vals) == pytest.approx((1200 + 200) / 13)
    with pytest.raises(ValueError):
        P.average_annual_value([1.0] * 12)


def test_ip_base():
    assert P.base_ip_no_accounting(True, 10.0, 15.0) == 10.0 and P.base_ip_no_accounting(False, 10.0, 15.0) == 15.0
    assert P.base_ip_no_accounting(True, None, 15.0) == 15.0 and P.base_ip_no_accounting(True, 10, 15, acquired_without_docs=True) == 15
    assert P.base_trust(None, 99) == 99 and P.base_trust(50, 99) == 50
    assert P.base_subsoil_minus_contract(100, 30) == 70
    assert P.base_elec_networks(100, False, True) == 0 and P.base_elec_networks(100, True, True) == 100
    assert P.base_leased_share(1000, 0.4) == 400


def test_rates():
    assert P.rate(set()) == 0.015
    assert P.rate({'ip'}) == 0.005 and P.rate({'simplified_declaration_legal'}) == 0.005 and P.rate({'social_entrepreneur'}) == 0.005
    assert P.rate({'nko'}) == 0.001 and P.rate({'nko'}, leases_out=True) == 0.001
    assert P.rate({'library'}, leases_out=True) == 0.015
    assert P.rate({'sez'}) == 0 and P.rate({'social_entrepreneur', 'nko'}) == 0.001
    assert P.rate({'social_entrepreneur', 'sez'}) == 0
    assert P.rate(set(), housing_program_602=True) is None     # было {'x'}: признак вне перечня теперь ValueError (p33, ст. 592)
    assert P.airfield_strip_rate('Астана') == 0.015 and P.airfield_strip_rate('Актау') == 0.001
    assert P.tech_park_conditions(True, 0.5, False) and not P.tech_park_conditions(True, 0.5, True)
    assert P.expo_org_active(2028) and not P.expo_org_active(2029)


def test_tax_and_cliff_ip_vs_too():
    assert P.annual_tax(100e6, 0.015) == 1_500_000
    assert P.annual_tax(100e6, 0.015, agri_producer_reduction=True) == pytest.approx(450_000)
    assert P.annual_tax(100e6, 0.015, share=0.5) == 750_000


def test_current_payments():
    # порог: 300 МРП = 1 297 500; ставка 1,5% -> база 86 500 000
    assert not P.current_payer(86_500_000, 0.015) and P.current_payer(86_500_001, 0.015)
    assert not P.current_payer(1e9, 0.005, ip_simplified=True)
    q = P.current_payments(100e6, 0.015)
    assert q == [375_000.0] * 4
    q2 = P.current_payments(100e6, 0.015, additions=[(7, 13e6)])
    assert q2 == pytest.approx([375_000, 375_000, 420_000, 420_000]) and sum(q2) == pytest.approx(1_500_000 + 0.015 * 13e6 / 13 * 6)
    q3 = P.current_payments(100e6, 0.015, disposals=[(10, 13e6)])
    assert q3 == pytest.approx([375_000, 375_000, 375_000, 330_000])
    q4 = P.current_payments(100e6, 0.015, additions=[(4, 13e6)])
    assert q4 == pytest.approx([375_000, 420_000, 420_000, 420_000]) and sum(q4) == pytest.approx(1_635_000)
    dates, final = P.payment_dates(2026)
    # было 10.04.2027, по норме 10.04.2027 суббота -> 12.04.2027 (ст. 64 п. 2)
    assert dates[0] == date(2026, 2, 25) and dates[3] == date(2026, 11, 25) and final == date(2027, 4, 12)


def test_misc():
    assert P.period_for_lessor('religious', 4, None) == 9 and P.period_for_lessor('religious', 4, 8) == 4
    assert P.ip_business_use(True, True) is False and P.ip_business_use(True, False) is True


def test_housing_program():
    assert P.housing_program_tax([10_000_000.0] * 13, [5_000_000.0] * 13, False) == 11_600
    assert P.housing_program_tax([10_000_000.0] * 13, [5_000_000.0] * 13, True) == 3_600


def test_b29_concession_threshold():
    from nk.property.legal import is_object, CONCESSION_EXEMPT_MRP
    lim = CONCESSION_EXEMPT_MRP * 4325
    assert lim == 216_250_000_000
    assert not is_object(True, 'building', concession_value=lim + 1, concession_special_significance=True)
    assert is_object(True, 'building', concession_value=lim, concession_special_significance=True)
    assert is_object(True, 'building', concession_value=lim + 1, concession_special_significance=False)


def test_b212_obligations_nko_form_p7_reading():
    assert P.average_annual_value([100_000_000] * 13, [8_000_000] * 13) == 92_000_000
    with pytest.raises(ValueError):
        P.average_annual_value([1.0] * 13, [1.0] * 12)
    assert P.rate({'nko'}) == 0.001
    assert P.rate({'nko'}, nko_legal_form='ao') == 0.015 and P.rate({'nko'}, nko_legal_form='consumer_coop') == 0.015
    assert P.rate({'nko'}, nko_legal_form='fund') == 0.001
    assert P.rate({'ip', 'library'}) == 0.005     # было 0.001; по норме ст. 592 п. 3 ставка 0,1% только у юрлиц, ИП 0,5% (п. 2 пп. 1))
    assert P.rate({'ip', 'library'}, p7_reading='B') == 0.005
    assert P.rate({'social_entrepreneur', 'library'}, p7_reading='B') == 0.001
    with pytest.raises(ValueError):
        P.rate({'ip'}, p7_reading='C')


def test_current_payments_january_event():
    # Б2-35, ст. 596 п. 2 ч. 2: поступление в январе: корректировка 180 000 на 4 срока
    assert P.current_payments(100e6, 0.015, additions=[(1, 13e6)]) == pytest.approx([420_000] * 4)


def test_housing_program_tax_progressive_by_object():
    """НК ст. 593 п. 2, 602 п. 1: шкала к базе каждого объекта."""
    from nk.property.legal import housing_program_tax_by_objects as f
    one = lambda v: ([v] * 13, [0.0] * 13, False)
    assert f([one(10_000_000)]) == 11_600
    assert f([one(50_000_000)]) == 196_600
    assert f([one(10_000_000), one(10_000_000)]) == 23_200


def test_leased_share_two_readings_n3_5_55():
    """Н3.5-55: здание 800 млн, сдано 30% площади, переданная часть 60% стоимости: база 240 и 480 млн, налог 1,5% 3,6 и 7,2 млн."""
    a = P.base_leased_share(800_000_000, P.leased_share(3, 10, 480_000_000, 800_000_000, 'area'))
    b = P.base_leased_share(800_000_000, P.leased_share(3, 10, 480_000_000, 800_000_000, 'value'))
    assert (round(a), round(b)) == (240_000_000, 480_000_000)
    assert (round(a * 0.015), round(b * 0.015)) == (3_600_000, 7_200_000)


def test_network_in_base_two_readings_n3_5_54():
    """Н3.5-54: прочее имущество 2 000 млн, сети 500 млн, в смете учтено 40% налога по сетям: база 2 000, 2 200, а после полного учёта 2 500 млн."""
    other, net = 2_000_000_000, 500_000_000
    assert other + P.network_in_base(net, 0.4, 'whole') == 2_000_000_000
    assert other + P.network_in_base(net, 0.4, 'part') == 2_200_000_000
    assert other + P.network_in_base(net, 1.0, 'whole') == 2_500_000_000
    assert round((other + P.network_in_base(net, 0.4, 'part')) * 0.015) == 33_000_000


def test_a3_104_base_elec_networks_is_case_of_variant_a_and_table_maps_one_function():
    # А3-104 п. 2: булев признак совпадает с network_in_base 'whole' при доле учёта 0 или 1
    for covered in (False, True):
        assert P.base_elec_networks(100, covered, True) == P.network_in_base(100, 1.0 if covered else 0.0, 'whole')
    assert P.base_elec_networks(100, False, False) == 100
    # п. 4: в таблице развилок Р3.5-17 это leased_share, Р3.5-18 network_in_base
    import csv
    rows = {r['развилка']: r['функции'] for r in csv.DictReader(open('data/results/v3_razvilki_tablica.csv', encoding='utf-8'))}
    assert rows['Р3.5-17'] == 'nk/property/legal.py::leased_share(reading)'
    assert rows['Р3.5-18'] == 'nk/property/legal.py::network_in_base(reading)'
