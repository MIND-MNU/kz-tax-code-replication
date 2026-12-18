import pytest
from datetime import date
from nk.transport import tax as T

M = 4325


def car(cc, year=2026):
    return T.Vehicle('car', engine_cc=cc, year_made=year)


@pytest.mark.parametrize('cc,mrp', [(1100, 1), (1101, 2), (1500, 2), (1501, 3), (2000, 3), (2001, 6), (2500, 6), (2501, 9),
                                    (3000, 9), (3001, 15), (4000, 15), (4001, 117)])
def test_car_rates(cc, mrp):
    assert T.rate_mrp(car(cc)) == mrp


def test_surcharge_and_cliff():
    # НК ст. 565 п. 4: 1600 куб. см: 3 МРП + 7 * (1600-1500)
    assert T.annual_tax(car(1600)) == 3 * M + 700
    assert T.surcharge(car(1500)) == 0 and T.surcharge(car(1100)) == 0
    assert T.annual_tax(car(2000)) == 3 * M + 7 * 500
    assert T.annual_tax(car(2001)) == 6 * M + 7          # обрыв у порога 2000 куб. см: Н2-1
    assert T.annual_tax(car(2001)) - T.annual_tax(car(2000)) > 9000
    assert T.annual_tax(car(4001)) == 117 * M + 7


def test_age_coef():
    assert T.car_age_coef(10) == 1.0 and T.car_age_coef(11) == 0.7 and T.car_age_coef(20) == 0.7 and T.car_age_coef(21) == 0.5
    old = car(1600, 2010)     # 16 лет
    assert T.annual_tax(old) == pytest.approx((3 * M + 700) * 0.7)
    assert T.annual_tax(old, coef_on_surcharge=False) == pytest.approx(3 * M * 0.7 + 700)


def test_other_kinds():
    assert T.annual_tax(T.Vehicle('truck', payload_t=1.0)) == 3 * M
    assert T.annual_tax(T.Vehicle('truck', payload_t=5.1)) == 9 * M
    assert T.annual_tax(T.Vehicle('bus', seats=12)) == 9 * M and T.annual_tax(T.Vehicle('bus', seats=26)) == 20 * M
    assert T.annual_tax(T.Vehicle('tractor')) == 3 * M
    assert T.annual_tax(T.Vehicle('moto', power_kw=55)) == M and T.annual_tax(T.Vehicle('moto', power_kw=56)) == 10 * M
    assert T.annual_tax(T.Vehicle('boat', power_hp=500)) == 18 * M and T.annual_tax(T.Vehicle('boat', power_hp=1001)) == 55 * M
    assert T.annual_tax(T.Vehicle('aircraft', power_kw=100)) == pytest.approx(0.04 * M * 100)
    assert T.annual_tax(T.Vehicle('rail', power_kw=1000)) == pytest.approx(0.01 * M * 1000)


def test_aircraft_coef():
    v = T.Vehicle('aircraft', power_kw=100, year_made=2010, aircraft_bought_abroad_after_1999_04_01=True)   # 16 лет
    assert T.annual_tax(v) == pytest.approx(0.04 * M * 100 * 3.0)
    v2 = T.Vehicle('aircraft', power_kw=100, year_made=2018, aircraft_bought_abroad_after_1999_04_01=True)  # 8 лет
    assert T.annual_tax(v2) == pytest.approx(0.04 * M * 100 * 2.0)
    v3 = T.Vehicle('aircraft', power_kw=100, year_made=2018)
    assert T.annual_tax(v3) == pytest.approx(0.04 * M * 100)


def test_objects():
    assert T.annual_tax(T.Vehicle('trailer')) == 0
    assert T.annual_tax(T.Vehicle('quarry_dump_truck', dump_truck_payload_t=40)) == 0
    assert not T.is_object(T.Vehicle('medical'))
    assert not T.is_object(car(2000), registered_in_kz=False)


def test_agri_reduction():
    assert T.legal_entity_agri_reduction(1000, False, True) == 300
    assert T.legal_entity_agri_reduction(1000, True, True) == 1000
    assert T.legal_entity_agri_reduction(1000, False, False) == 1000


def test_months():
    assert T.tax_for_period(12000, 5) == 5000
    assert T.months_for_transfer(None, 4) == 3          # с начала года до 1 апреля
    assert T.months_for_transfer(4, None) == 9          # с 1 апреля до конца года
    assert T.months_for_transfer(3, 3) == 0
    assert T.stolen_months(12, 7) == 6
    assert T.stolen_months(12, 7, 10) == 9
    assert T.stolen_months(12, None) == 12
    with pytest.raises(ValueError):
        T.months_taxed(13)


def test_person_benefit_one_vehicle_max_tax():
    vs = [car(1600), car(3500)]
    full = sum(T.annual_tax(v) for v in vs)
    assert T.person_tax(vs, 2026, True) == pytest.approx(full - T.annual_tax(vs[1]))
    assert T.person_tax(vs, 2026, False) == pytest.approx(full)
    assert T.person_tax(vs, 2026, True, benefit_months_n=6) == pytest.approx(full - T.annual_tax(vs[1]) / 2)


def test_benefit_excluded_big_car():
    v = car(4500)
    assert T.excluded_from_person_benefit(v, True) and not T.excluded_from_person_benefit(v, False)
    vs = [car(1600), v]
    t = T.person_tax(vs, 2026, True, owner_change_after_2013=[False, True])
    assert t == pytest.approx(T.annual_tax(v))        # освобождён более мелкий (единственный допустимый)


def test_benefit_months():
    assert T.benefit_months(None, None) == 12
    assert T.benefit_months(4, None) == 9
    assert T.benefit_months(None, 4) == 3


def test_kfh_units_rounding():
    assert T.round_units(2.5) == 3 and T.round_units(2.4) == 2.4 and T.round_units(0.7) == 0.7
    assert T.kfh_trucks_exempt_units(200, 400) == 1.0    # менее одной единицы: один грузовой
    assert T.kfh_trucks_exempt_units(1000, 250) == 4.0


def test_payer_and_dates():
    assert T.payer('owner', False) == 'owner' and T.payer('economic_mgmt', False) == 'none' and T.payer('economic_mgmt', True) == 'owner'
    assert T.payer('owner', True, financial_lease=True) == 'lessee'
    d = T.due_dates(2026, True)
    # было 10.04.2027, по норме 12.04.2027: 10.04.2027 суббота, перенос на рабочий день (НК ст. 64 п. 2, ст. 567 п. 1)
    assert d['declaration'] == date(2027, 3, 31) and d['payment'] == date(2027, 4, 12)
    assert T.due_dates(2026, False)['payment'] == date(2027, 4, 1)


def test_b21_org_exemptions():
    from nk.transport.tax import Vehicle, org_tax, annual_tax
    combine = Vehicle('tractor', agri_specialized=True)
    assert annual_tax(combine) == 12_975
    assert org_tax([combine], 2026, 'agri_legal') == 0
    assert org_tax([combine], 2026, 'agri_legal', transferred_to_use=True) == 12_975
    car = Vehicle('car', engine_cc=2000)
    assert annual_tax(car) == 16_475
    assert org_tax([car], 2026, 'state') == 0
    assert org_tax([car], 2026, 'state', transferred_to_use=True) == 0        # пп. 3) часть вторая не затрагивает
    bus = Vehicle('bus', seats=30)
    car2 = Vehicle('car', engine_cc=1600)
    assert org_tax([car, car2, bus], 2026, 'disabled_ngo') == annual_tax(car2)
    assert org_tax([car, car2, bus], 2026, 'disabled_ngo', transferred_to_use=True) == annual_tax(car) + annual_tax(car2) + annual_tax(bus)
    big = Vehicle('car', engine_cc=3500)
    assert org_tax([big], 2026, 'disabled_ngo') == annual_tax(big)           # свыше 3000 куб. см не освобождён


def test_b22_kfh_regime():
    from nk.transport.tax import Vehicle, org_tax, annual_tax
    car = Vehicle('car', engine_cc=2000)
    pick = Vehicle('car', engine_cc=2200, pickup=True)
    trucks = [Vehicle('truck', payload_t=3.0, power_kw=250.0) for _ in range(3)]
    base = sum(annual_tax(v) for v in trucks)
    t = annual_tax(trucks[0])
    # 600 га пашни: 600 кВт / 250 = 2,4 единицы
    a = org_tax(trucks, 2026, 'kfh_regime', arable_ha=600)
    b = org_tax(trucks, 2026, 'kfh_regime', arable_ha=600, truck_reading='B')
    assert round(base - a, 2) == round(2.4 * t, 2) and round(base - b, 2) == round(2 * t, 2)
    assert org_tax([car, pick], 2026, 'kfh_regime') == 0
    assert org_tax([car, pick], 2026, 'kfh_regime', transferred_to_use=True) == annual_tax(car) + annual_tax(pick)
    off = Vehicle('car', engine_cc=2000, used_in_regime=False)
    assert org_tax([off], 2026, 'kfh_regime') == annual_tax(off)


def test_b23_benefit_only_autos():
    from nk.transport.tax import Vehicle, person_tax, annual_tax
    car = Vehicle('car', engine_cc=1600)
    boat = Vehicle('boat', power_hp=200)
    assert annual_tax(car) == 13_675 and annual_tax(boat) == 77_850
    assert person_tax([car, boat], 2026, True) == 77_850
    assert person_tax([car, boat], 2026, True, category='6') == 77_850
    truck = Vehicle('truck', payload_t=3.0)
    assert person_tax([truck, boat], 2026, True) == 77_850
    assert person_tax([truck, boat], 2026, True, category='6') == 77_850      # Б2-10: грузовой тоже автомобиль


def test_b24_payload_when_not_stated():
    from nk.transport.tax import payload_when_not_stated, Vehicle, rate_mrp
    t = payload_when_not_stated(7500, 4100)
    assert abs(t - 3.4) < 1e-9 and rate_mrp(Vehicle('truck', payload_t=t)) == 7


def test_b210_disabled_all_autos_and_wheelchair():
    from nk.transport.tax import Vehicle, person_tax
    truck = Vehicle('truck', payload_t=3.0)
    bus = Vehicle('bus', seats=20)
    assert person_tax([truck], 2026, True, category='6') == 0
    assert person_tax([bus], 2026, True, category='6') == 0
    bike = Vehicle('moto', power_kw=30)
    assert person_tax([bike], 2026, True, category='6') > 0
    assert person_tax([Vehicle('moto', power_kw=30, wheelchair=True)], 2026, True, category='6') == 0


def test_payer_trust_state():
    assert T.payer('owner', True, trust_state=True) == 'manager'
    assert T.payer('owner', True, trust_state=True, contract_other_payer=True) == 'owner'


def test_a2_35_readings():
    assert T.stolen_year_share(365, 74, 222, 'A', months=T.stolen_months(12, 3, 8)) == 7 / 12
    assert abs(T.stolen_year_share(365, 74, 222, 'B') - 217 / 365) < 1e-12
    assert T.kfh_trucks_exempt_set(500, [300, 200, 250]) == 2 and T.kfh_trucks_exempt_set(100, [300, 200]) == 1
