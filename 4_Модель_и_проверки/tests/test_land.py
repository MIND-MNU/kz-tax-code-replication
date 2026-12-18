import json
import pytest
from pathlib import Path
from nk.land import tax as L

ROOT = Path(__file__).resolve().parent.parent


def test_tables_match_source_samples():
    src576 = (ROOT / 'sources/nk/st_0576.txt').read_text(encoding='utf-8')
    assert L.bonitet_rate('steppe', 1) == 2.4 and L.bonitet_rate('steppe', 50) == 193 and L.bonitet_rate('steppe', 100) == 965
    assert L.bonitet_rate('steppe', 101) == 1013.3 and L.bonitet_rate('desert', 101) == 250.9
    assert L.bonitet_rate('desert', 30) == 48.25 and L.bonitet_rate('desert', 60) == 120.6
    assert '1 013,3' in src576 and '250,9' in src576
    assert len(L.T['steppe']) == 101 and len(L.T['desert']) == 101 and len(L.T['industry']) == 102
    assert L.industry_rate(0) == 48.25 and L.industry_rate(100) == 5693.5 and L.industry_rate(150) == 5790


def test_settlement_rates():
    assert L.settlement_rate(1) == 28.95 and L.settlement_rate(1, True) == 0.96
    assert L.settlement_rate(3) == 19.30 and L.settlement_rate(20) == 7.79 and L.settlement_rate(20, True) == 0.39
    assert L.settlement_rate(30) == 0.48 and L.settlement_rate(30, True) == 0.09
    assert L.settlement_rate(27, centre_rate=9.17) == pytest.approx(0.85 * 9.17, abs=1e-3)
    assert L.settlement_rate(28, centre_rate=9.17) == pytest.approx(0.75 * 9.17, abs=1e-3)
    assert L.settlement_rate(28, True, 9.17) == 0.19


def test_not_taxed_categories():
    assert L.annual_tax(L.Parcel('reserve', 100)) == 0 and L.annual_tax(L.Parcel('nuclear_safety', 100, granted_permanent=True)) == 0
    assert L.annual_tax(L.Parcel('forest', 10, bonitet=20)) == 0
    p = L.Parcel('forest', 10, bonitet=20, protected_use='agri', granted_permanent=True)
    assert L.annual_tax(p) == pytest.approx(10 * 24.1)
    p2 = L.Parcel('water', 10, bonitet=20, protected_use='other', granted_permanent=True)
    assert L.annual_tax(p2) == pytest.approx(10 * 1084.66)


def test_agri_and_unused_multiplier():
    p = L.Parcel('agri', 100, bonitet=30)
    assert L.annual_tax(p) == pytest.approx(100 * 48.25)
    p.unused_agri = True
    assert L.annual_tax(p) == pytest.approx(100 * 48.25 * 40)


def test_azs_casino_parking_and_unused():
    base = L.Parcel('settlement', 1000, row=3)
    assert L.annual_tax(base) == pytest.approx(19300)
    azs = L.Parcel('settlement', 1000, row=3, use='azs')
    assert L.annual_tax(azs) == pytest.approx(193000)
    assert L.annual_tax(L.Parcel('settlement', 1000, row=3, use='casino')) == pytest.approx(193000)
    assert L.annual_tax(L.Parcel('settlement', 1000, row=3, use='parking', housing=True)) == pytest.approx(19300)
    assert L.annual_tax(L.Parcel('settlement', 1000, row=3, unused_construction=True)) == pytest.approx(193000)
    # строки 27-30 не увеличиваются (ст. 581 п. 4)
    assert L.annual_tax(L.Parcel('settlement', 1000, row=30, unused_construction=True)) == pytest.approx(480)
    # комбинация: АЗС на неиспользуемом по назначению: x10 x10 (Н2-6)
    assert L.annual_tax(L.Parcel('settlement', 1000, row=3, use='azs', unused_construction=True)) == pytest.approx(1_930_000)


def test_local_factor():
    assert L.local_factor(0.5, 'settlement') == 1.5 and L.local_factor(-0.5, 'settlement') == 0.5
    with pytest.raises(ValueError):
        L.local_factor(0.51, 'settlement')
    assert L.local_factor(0.3, 'settlement', 'azs') == 1.0
    assert L.local_factor(-0.3, 'industry_inside') == 0.7
    with pytest.raises(ValueError):
        L.local_factor(-0.31, 'industry_inside')


def test_coefficients():
    assert L.coefficient('sez') == 0 and L.coefficient('nko') == 0.1 and L.coefficient('') == 1
    assert L.coefficient('disabled_org', rented_or_commercial=True) == 1
    assert L.coefficient('disabled_org', rented_or_commercial=True, income_to_budget=True) == 0
    assert L.coefficient('medical_production', rented_or_commercial=True) == 1
    assert L.coefficient('social_sphere', rented_or_commercial=True) == 0.1
    assert L.tech_park_eligible(True, 0.5) and not L.tech_park_eligible(True, 0.49)
    assert not L.nko_eligible('ao') and L.nko_eligible('fund')


def test_payers_and_objects():
    assert L.not_payer('kfh_regime') and L.not_payer('religious') and not L.not_payer('religious', leases_out=True)
    assert L.not_payer('state_institution', leases_out=True)
    assert not L.not_payer('')
    assert not L.is_object(public_use_settlement_land=True) and L.is_object()
    assert L.payer_shares(2) == [0.5, 0.5] and L.payer_shares(2, [1, 3]) == [0.25, 0.75]


def test_months():
    assert L.months_from_grant(3) == 9 and L.months_from_grant(12) == 0
    assert L.months_transfer(None, 4) == 3 and L.months_transfer(4, None) == 9
    assert L.annual_tax(L.Parcel('settlement', 100, row=3), months=3) == pytest.approx(19.3 * 100 * 3 / 12)


def test_condo_and_legal_housing():
    r = L.condo_split(1000, 0.5, 0.2, 0.3)
    assert r['physical_housing_untaxed_m2'] == 500 and r['housing_col4_m2'] == 200 and r['nonresidential_col3_m2'] == 300
    p = L.Parcel('settlement', 1000, row=1, housing=True)
    assert L.annual_tax(p) == pytest.approx(960)
    assert L.annual_tax(L.housing_acquired_by_legal(p, True)) == pytest.approx(28950)   # Н2-5: 30 раз
    assert L.annual_tax(L.housing_acquired_by_legal(p, False)) == pytest.approx(960)


def test_changed_category_and_due():
    assert L.rate_for_changed_category(30, 29) == 0.48
    from datetime import date
    d = L.due(2026, True)
    # было 10.04.2027, по норме 12.04.2027: 10.04.2027 суббота, перенос на рабочий день (НК ст. 64 п. 2 ч. 2)
    assert d['declaration'] == date(2027, 3, 31) and d['payment'] == date(2027, 4, 12)


def test_table_monotonic_anomalies():
    """Находка Н2-4: в таблицах есть участки, где ставка не растёт с баллом."""
    bad = []
    for name in ('steppe', 'desert', 'industry'):
        t = L.T[name]
        keys = [k for k in t if k != 'over100']
        for a, b in zip(sorted(map(int, keys)), sorted(map(int, keys))[1:]):
            if t[str(b)] < t[str(a)]:
                bad.append((name, a, b))
    assert bad == [('industry', 46, 47)]
    # и почти плоский шаг у полупустынной зоны 90-91
    assert L.T['desert']['91'] - L.T['desert']['90'] == pytest.approx(0.05)


def test_special_cases_added():
    assert L.payer_in_special_case('pif') == 'management_company' and L.payer_in_special_case('financial_lease') == 'lessee'
    assert L.special_object('rail', 100, 80) == 100
    assert L.azs_local_factor(10) == 1.0 and L.azs_local_factor(1) == 0.1
    with pytest.raises(ValueError):
        L.azs_local_factor(0.5)
    assert L.parking_local_multiplier(3) == 3
    with pytest.raises(ValueError):
        L.parking_local_multiplier(11)
    assert L.bonitet_when_unknown([10, 20]) == 15 and L.bonitet_when_unknown([10, 20], 'max') == 20
    assert L.rate_after_boundary_change_agri(30, 'steppe', True) == 48.25
    p = L.Parcel('agri', 10, bonitet=30, unused_agri=True, distressed_assets_org=True)
    assert L.annual_tax(p) == pytest.approx(482.5)
    assert L.annual_tax(L.Parcel('defense', 2, bonitet=0)) == pytest.approx(96.5)
    assert L.annual_tax(L.Parcel('rail_forest_belt', 2, bonitet=1)) == pytest.approx(4.8)
    from datetime import date
    assert L.local_decision_effective(2026, 12, 1) == (date(2027, 1, 1), True)
    assert L.local_decision_effective(2026, 12, 2)[1] is False


def test_a22_multiplier_reading():
    azs = L.Parcel('settlement', 1000, row=3, use='azs', unused_construction=True)
    assert L.annual_tax(azs) == pytest.approx(1_930_000)
    assert L.annual_tax(azs, reading='B') == pytest.approx(193_000)


def test_b25_b28():
    from datetime import date
    assert L.is_payer_by_right('ownership') and L.is_payer_by_right('permanent_use') and L.is_payer_by_right('primary_free_temporary_use')
    assert not L.is_payer_by_right('lease') and not L.is_payer_by_right('secondary_use')
    assert L.not_payer('kfh_regime') and not L.not_payer('kfh_regime', used_in_regime=False)
    assert L.transferor_payment_deadline(date(2026, 5, 20)) == date(2026, 5, 20) and L.transferor_months(5) == 4


def test_b26_azs_other_category():
    p = L.Parcel('industry_outside', 0.5, bonitet=50, use='azs', nearby_row=20)
    assert L.annual_tax(p) == pytest.approx(389_500)
    park = L.Parcel('industry_outside', 0.5, bonitet=50, use='parking', nearby_row=20)
    assert L.annual_tax(park) == pytest.approx(38_950)


def test_b27_local_factor_scope():
    assert L.local_factor(0.5, 'agri') == 1.0
    assert L.local_factor(0.5, 'defense_agri_use') == 1.5
    assert L.local_factor(0.3, 'settlement', unused=True) == 1.0
    assert L.local_factor(-0.5, 'industry_airport') == 0.5
    with pytest.raises(ValueError):
        L.local_factor(-0.31, 'industry_inside')
    assert L.local_factor(-0.5, 'industry_outside') == 0.5          # Б2-11: вне населённых пунктов предел 50%
    with pytest.raises(ValueError):
        L.local_factor(-0.51, 'industry_outside')
    assert L.annual_tax(L.Parcel('industry_outside', 100, bonitet=50), adj=-0.5) == pytest.approx(L.annual_tax(L.Parcel('industry_outside', 100, bonitet=50)) * 0.5)
    assert L.annual_tax(L.Parcel('agri', 100, bonitet=30), adj=0.5) == pytest.approx(L.annual_tax(L.Parcel('agri', 100, bonitet=30)))
    azs = L.Parcel('settlement', 1000, row=3, use='azs', unused_construction=True)
    assert L.annual_tax(azs, adj=0.3) == pytest.approx(1_930_000)


def test_local_decision_late_readings():
    from datetime import date
    assert L.local_decision_effective(2026, 12, 15) == (date(2028, 1, 1), False)
    assert L.local_decision_effective(2026, 12, 15, reading='B') == (None, False)


def test_r2_8_576_reference_readings():
    assert L.local_factor(0.5, 'defense_agri_use') == 1.5 and L.local_factor(0.5, 'defense_agri_use', reading_576='B') == 1.0
    assert L.local_factor(0.5, 'forest', reading_576='B', protected_use='agri') == 1.0 and L.local_factor(0.5, 'forest', reading_576='B') == 1.5
    assert L.local_factor(0.5, 'agri') == 1.0


def test_text_switch_airport_and_condo_r3_4_3():
    """Н3.4-18: ст. 579 п. 3 ч. 2 (577 рус / 578 каз), ст. 583 п. 9 ч. 2 пп. 2) (графа 3 / 4)."""
    p = L.Parcel('industry_airport', 1_000_000, bonitet=50, row=1)
    rus = L.annual_tax(p)
    kaz = L.annual_tax(p, text='kaz')
    assert rus == round(L.settlement_rate(1) * 1_000_000, 2)
    assert kaz == round(L.industry_rate(50) * 100, 2)
    assert kaz != rus
    c_rus = L.condo_split(1000, 0.2, 0.3, 0.5)
    c_kaz = L.condo_split(1000, 0.2, 0.3, 0.5, text='kaz')
    assert c_rus['nonresidential_col3_m2'] == 500 and c_kaz['nonresidential_col3_m2'] == 0 and c_kaz['housing_col4_m2'] == 800
    import pytest
    with pytest.raises(ValueError):
        L.condo_split(1, 0, 0, 0, text='x')


def test_taxable_category_570_p3():
    """НК ст. 570 п. 3 пп. 1)-5): ООПТ, лесной и водный фонд, земли запаса, зона ядерной безопасности не облагаются; ч. 2: после передачи в постоянное пользование ООПТ, лес и вода облагаются, запас и ядерная зона нет."""
    for cat in ('protected', 'forest', 'water'):
        assert L.taxable_category(L.Parcel(cat, 1)) is False
        assert L.taxable_category(L.Parcel(cat, 1, granted_permanent=True)) is True
    for cat in ('reserve', 'nuclear_safety'):
        assert L.taxable_category(L.Parcel(cat, 1)) is False
        assert L.taxable_category(L.Parcel(cat, 1, granted_permanent=True)) is False
    assert L.taxable_category(L.Parcel('agri', 1)) is True


def test_due_584_p3():
    """НК ст. 584 п. 3: декларация до 31 марта следующего года, уплата юрлиц и ИП 10 апреля."""
    from datetime import date
    # было 10.04.2027, по норме 12.04.2027: 10.04.2027 суббота, перенос на рабочий день (НК ст. 64 п. 2 ч. 2)
    assert L.due(2026, True) == {'declaration': date(2027, 3, 31), 'payment': date(2027, 4, 12)}
    assert L.due(2026, False)['payment'] is None
    # Б2-50, ст. 587 п. 1 пп. 3): физлицо с участком в деятельности или частной практике платит 10 апреля
    assert L.due(2026, False, business_or_practice_parcel=True)['payment'] == date(2027, 4, 12)


def test_share_by_area_585_p1():
    """НК ст. 585 п. 1, ст. 582 п. 4: доля пропорционально площади."""
    assert L.share_by_area(250, 1000) == 0.25
