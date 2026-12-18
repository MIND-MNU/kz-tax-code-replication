"""В3-105 п. 1 часть 11: убиты выжившие мутанты nk/transport/tax.py (22) и nk/property/individual.py (7) по нормам:
НК ст. 563, 565, 566 (транспорт), ст. 597, 600, 602 (имущество физических лиц). Ожидаемые числа посчитаны вручную из текста нормы."""
import pytest
from nk.transport import tax as T
from nk.property import individual as I


def test_st565_p1_car_grade_upper_bounds_inclusive():
    # ст. 565 п. 1 таблица: до 1100 включительно 1 МРП; 1101-1500: 2; 1501-2000: 3; 2001-2500: 6; 2501-3000: 9; 3001-4000: 15
    for cc, mrp in ((1100, 1), (1101, 2), (2500, 6), (2501, 9), (3000, 9), (3001, 15)):
        assert T.rate_mrp(T.Vehicle('car', engine_cc=cc)) == mrp


def test_st565_aircraft_rounding_to_tiyn():
    # 4 % МРП = 173 тг с кВт; 1,2347 кВт: 213,5983 -> 213,60 (до двух знаков)
    assert T.annual_tax(T.Vehicle('aircraft', power_kw=1.2347)) == 213.6


def test_st566_p2_agri_reduction_rounding():
    # 1234,57 x 0,3 = 370,371 -> 370,37
    assert T.legal_entity_agri_reduction(1234.57, False, True) == 370.37


def test_st566_p3_months_bounds_and_rounding():
    assert T.months_taxed(0) == 0 and T.months_taxed(12) == 12
    assert T.tax_for_period(1000, 7) == 583.33          # 1000 / 12 x 7 = 583,333...


def test_st566_p6_stolen_months_floors():
    # угон в январе без возврата, в периоде 3 месяца: начисление 3 - 12 < 0 -> 0 (не 1)
    assert T.stolen_months(3, 1) == 0
    # возврат раньше заявления (месяц возврата 2, заявление 5): resume - stop < 0 -> 0, начислено все 12
    assert T.stolen_months(12, 5, 2) == 12


def test_st563_p3_kfh_trucks_norm_and_fraction():
    # 500 га, грузовой 100 кВт: норма 500 кВт, 5,0 единиц (не 5,5, которое округлилось бы до 6)
    assert T.kfh_trucks_exempt_units(500, 100) == 5.0
    assert T.kfh_trucks_exempt_units(100, 100) == 1.0
    assert T.kfh_trucks_exempt_set(500, []) == 0


def test_st563_p3_kfh_trucks_exact_fit_is_exempt():
    # норма 450 кВт, машины 200 и 250: 450 не превышает норму, обе освобождены
    assert T.kfh_trucks_exempt_set(450, [200, 250]) == 2
    assert T.kfh_trucks_exempt_set(449, [200, 250]) == 1


def test_st563_p3_person_exempt_count():
    assert T.person_exempt_count(True) == 1 and T.person_exempt_count(False) == 0


def test_st563_p3_org_tax_fractional_trucks_rounding():
    vs = [T.Vehicle('truck', payload_t=1.0, power_kw=98.0) for _ in range(3)]
    # 3 x 12 975; норма 241 кВт, средняя мощность 98: 2,459 единицы освобождено; 38 925 - 12 975 x 2,45918... = 7 017,0918 -> 7 017,09
    assert T.org_tax(vs, 2026, 'kfh_regime', arable_ha=241) == 7017.09


def test_st563_p4_over_4000cc_boundary():
    assert T.excluded_from_person_benefit(T.Vehicle('car', engine_cc=4000), True) is False
    assert T.excluded_from_person_benefit(T.Vehicle('car', engine_cc=4001), True) is True


def test_st563_p6_benefit_months_floor():
    assert T.benefit_months(6, 3) == 0          # право возникло в июне, прекратилось в марте: 0 месяцев, не 1
    assert T.benefit_months(None, None) == 12


def test_st566_p3_person_tax_relief_rounding():
    # легковой 1100 куб. см: 4 325; освобождение на 5 месяцев: 4 325 / 12 x 5 = 1 802,0833; налог 2 522,9167 -> 2 522,92
    assert T.person_tax([T.Vehicle('car', engine_cc=1100)], 2026, True, 5) == 2522.92


def test_st565_p7_payload_floor_zero():
    assert T.payload_when_not_stated(4000, 4100) == 0.0
    assert T.payload_when_not_stated(7500, 4100) == 3.4


# --- имущество физических лиц ---

def test_st600_p1_housing_value_all_factors():
    # Сб 60 000 x 50 м2 x 0,9 x 1,1 x 0,95 x 1,2 x 1,5 = 5 078 700
    exp = round(60000 * 50 * 0.9 * 1.1 * 0.95 * 1.2 * 1.5, 2)
    assert I.housing_value(1, 50, 0.9, 1.1, 0.95, 1.2, 1.5) == exp
    assert exp == 5_078_700


def test_st600_p3_ancillary_rounding():
    # гараж 15 % Сб: 60 000 x 0,15 x 7,77 x 0,913 = 63 846,09
    assert I.ancillary_value(1, 'garage_parking', 7.77, 0.913, 1.0, 1.0) == 63846.09


def test_st602_p3_yard_rounding():
    # большой город: 1000 x 0,20 + 0,37 x 0,55 = 200,2035 -> 200,20
    assert I.yard_plot_tax(1000.37, True, above_rate=0.55) == 200.2


def test_st602_p4_agri_plot_rounding():
    # 0,5 га: 1000; 0,0001234 га свыше: 1,234 -> 1 001,23
    assert I.agri_lph_plot_tax(0.5001234) == 1001.23


def test_st597_p2_exempt_value_zero_for_other_categories():
    assert I.exempt_value('other', 1_000_000) == 0.0
    assert I.exempt_value('hero', 1e9) == 1000 * 4325


def test_settlement_row_boundary_of_first_share():
    # hh_id 436: u = 0,080853 лежит в [0,08; 0,081): строка 2, а не 1 (накопление долей начинается с 0)
    assert I.settlement_row(436) == 2


# --- часть 12: места 180..273 transport/tax.py (org_tax, ст. 563 п. 3 пп. 1)-4)) ---

def _trucks(n, kw=100.0, payload=1.0):
    return [T.Vehicle('truck', payload_t=payload, power_kw=kw) for _ in range(n)]


def test_st563_p3_transferred_to_use_no_exemption_exact():
    # часть вторая п. 3: передача в пользование, освобождения пп. 1), 2), 4) не применяются: налог полный (10 x 4325)
    cars = [T.Vehicle('car', engine_cc=1000) for _ in range(10)]
    assert T.org_tax(cars, 2026, 'agri_legal', transferred_to_use=True) == 43250.0


def test_st563_p3_pp1_non_specialized_not_exempt_exact():
    assert T.org_tax(_trucks(20), 2026, 'agri_legal') == 20 * 12975.0
    spec = T.Vehicle('tractor', agri_specialized=True)
    assert T.org_tax([spec, T.Vehicle('car', engine_cc=1000)], 2026, 'agri_legal') == 4325.0


def test_st563_p3_pp4_disabled_ngo_3000_boundary():
    assert T.org_tax([T.Vehicle('car', engine_cc=3000)], 2026, 'disabled_ngo') == 0.0
    assert T.org_tax([T.Vehicle('car', engine_cc=3001)], 2026, 'disabled_ngo') == 15 * 4325 + 7 * 1        # 64 875 + надбавка 7 тг за 1 куб. см свыше 3000


def test_st563_p3_pp2_kfh_car_2500_boundary():
    assert T.org_tax([T.Vehicle('car', engine_cc=2500)], 2026, 'kfh_regime') == 0.0
    assert T.org_tax([T.Vehicle('car', engine_cc=2501)], 2026, 'kfh_regime') == T.annual_tax(T.Vehicle('car', engine_cc=2501))


def test_st563_p3_pp2_kfh_non_pickup_car_over_2500_not_exempt_as_pickup():
    cars = [T.Vehicle('car', engine_cc=1600), T.Vehicle('car', engine_cc=3000)]
    # освобождается только легковой до 2500 (1600): налог остаётся с 3000 куб. см
    assert T.org_tax(cars, 2026, 'kfh_regime') == T.annual_tax(cars[1])


def test_st563_p3_pp2_kfh_small_arable_one_truck():
    # 0,5 га пашни: норма меньше одной единицы, освобождается один грузовой с наименьшей мощностью
    vs = [T.Vehicle('truck', payload_t=1.0, power_kw=100), T.Vehicle('truck', payload_t=6.0, power_kw=300)]
    assert T.org_tax(vs, 2026, 'kfh_regime', arable_ha=0.5) == 38925.0       # осталась машина 300 кВт, 6 т: 9 x 4325


def test_st563_p3_pp2_kfh_exactly_one_unit_takes_costliest():
    # 100 га, средняя мощность 100: ровно 1,0 единицы: освобождается одна единица, по наибольшему налогу (а не наименьшей мощности)
    vs = [T.Vehicle('truck', payload_t=6.0, power_kw=120), T.Vehicle('truck', payload_t=1.0, power_kw=80)]
    assert T.org_tax(vs, 2026, 'kfh_regime', arable_ha=100) == 12975.0


def test_st563_p3_pp2_kfh_one_and_half_units_rounds_up_to_two():
    # 1,5 единицы -> 2 (дробная часть 0,5 и выше, более одной единицы): две машины из трёх освобождены
    assert T.org_tax(_trucks(3), 2026, 'kfh_regime', arable_ha=150) == 12975.0
    assert T.org_tax(_trucks(3), 2026, 'kfh_regime', arable_ha=150, truck_reading='B') == 12975.0


def test_st563_p3_pp2_kfh_reading_b_rounding_of_fraction():
    # развилка Р2-Б2-2, вариант Б: дробная часть 0,5 и выше округляется вверх, ниже 0,5 отбрасывается
    for ha, free in ((250, 3), (253, 3), (240, 2), (249, 2)):
        assert T.org_tax(_trucks(4), 2026, 'kfh_regime', arable_ha=ha, truck_reading='B') == (4 - free) * 12975.0


# --- часть 12: места individual.py, не прогнанные в частях 9-10 (ст. 597, 600, 602, 603, 604) ---

def test_st602_p1_scale_is_continuous_at_every_boundary():
    # шкала кусочно-непрерывна: на границе строки значение по нижней и по верхней строке совпадает, знак <= или < у границы значения не меняет
    rows = I.PROGRESSIVE
    for (hi, fx, pct, lo), (hi2, fx2, pct2, lo2) in zip(rows, rows[1:]):
        assert round(fx + pct * (hi - lo), 2) == round(fx2 + pct2 * (hi - lo2), 2)
    assert I.progressive_tax(1_234_567) == 617.28            # 0,05 % x 1 234 567 = 617,2835


def test_st602_p5_nonhousing_land_rounding():
    assert I.settlement_nonhousing_land_tax(4, 1.002) == 9.67      # 9,65 x 1,002 = 9,6693


def test_st603_p3_months_rounding_and_floor():
    assert I.tax_for_months(1000, 7) == 583.33
    assert I.owned_months(8, 3) == 0           # приобретено в августе, передано в марте: 0 месяцев, не 1


def test_st597_p2_zero_value_object_skipped_in_reading_b():
    assert I.tax_with_exemption([0.0, 1e7], 'hero', reading='B') == 6583.0
    assert I.tax_with_exemption([0.0, 1e7], 'hero', reading='A') == I.tax_with_exemption([1e7], 'hero', reading='A')


def test_st597_p2_thresholds_all_categories():
    assert [I.exempt_threshold_mrp(c) for c in ('hero', 'veteran', 'disabled', 'large_family_mother', 'lonely_pensioner')] == [1000, 1500, 1500, 1000, 1000]


def test_st597_p2_lonely_pensioner_single_person():
    assert I.is_lonely_pensioner(['pensioner']) is True
    assert I.is_lonely_pensioner([]) is False and I.is_lonely_pensioner(['pensioner', 'adult']) is False


def test_st600_p2_base_cost_rows_21_24():
    assert [I.BASE_COST[r] for r in (21, 22, 23, 24)] == [12_000, 6_000, 4_200, 2_700]


def test_st600_population_settlement_shares_and_row():
    # допущение калибровки (калибровка приблизительная): 24 % (Алматы, Шымкент, Астана 8+6+10), 18, 12, 10, 7, 29 %
    assert I.SETTLEMENT_SHARES == ((1, 0.08), (2, 0.06), (3, 0.10), (4, 0.18), (21, 0.12), (22, 0.10), (23, 0.07), (24, 0.29))
    # u = frac((hh_id + 1) x 0,6180339887): hh 0: 0,618 -> строка 22; hh 1: 0,2361 -> 3; hh 2: 0,8541 -> 24; hh 3: 0,4721 -> 21
    assert [I.settlement_row(h) for h in range(4)] == [22, 3, 24, 21]
    # было: доли в сумме 0,1, u больше суммы долей: молча последняя строка; по норме категория населённого пункта тогда не определена
    # (НК ст. 600 п. 2): ValueError
    with pytest.raises(ValueError):
        I.settlement_row(1, shares=((1, 0.1),))


def test_st602_p1_shared_reading_b_rounding_and_tolerance():
    assert I.shared_object_tax(30_000_000, [0.33333, 0.66667], 'B') == [32199.68, 64400.32]
    try:
        I.shared_object_tax(30_000_000, [0.5, 0.5005])
    except ValueError:
        pass
    else:
        raise AssertionError('сумма долей 1,0005 должна отвергаться')


def test_st602_p6_local_adjustment_50_percent_limit():
    for bad in (0.52, 0.5005, -0.52):
        try:
            I.housing_land_rate(4, bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    assert I.housing_land_rate(4, 0.5) == I.housing_land_rate(4, 0.0) * 1.5


def test_st602_p3_local_reduction_limits():
    # местное снижение ставки свыше лимита: от 0,20 до базовой 6,00 (города) или 1,00 (прочие), границы включительно
    for big, hi in ((True, 6.0), (False, 1.0)):
        for ok in (0.2, 0.21, hi, 0.2 - 1e-12):
            I.yard_plot_tax(9000, big, above_rate=ok)
        for bad in (0.1995, hi + 0.0005, 0.19):
            try:
                I.yard_plot_tax(9000, big, above_rate=bad)
            except ValueError:
                continue
            raise AssertionError((big, bad))


def test_st604_p1_aggregate_rounding():
    vals = [300e6, 200e6, 123456789]
    agg = 2946600 + 0.02 * (sum(vals) - 450e6)           # 6 415 735,78
    assert I.total_tax_aggregate(vals) == [round(agg * v / sum(vals), 2) for v in vals]


# --- часть 15: три настоящих выживших из замечания аудитора 3 (запуск 65) ---

def test_st565_p4_surcharge_2600cc_from_grade_lower_bound_2500():
    # НК ст. 565 п. 4: 7 тг за каждую единицу превышения нижней границы градации п. 1; 2600 куб. см лежит в градации 2501-3000,
    # нижняя граница 2500: 7 x (2600 - 2500) = 700 тг (при границе 2501 было бы 693)
    assert T.surcharge(T.Vehicle('car', engine_cc=2600)) == 700.0


def test_st563_p3_pp2_kfh_1000ha_100kw_gives_10_units():
    # НК ст. 563 п. 3 пп. 2): 1000 кВт на 1000 га; 1000 га дают норму 1000 кВт, при мощности одного автомобиля 100 кВт освобождаются 10 единиц
    # (порча делителя 1000 даёт 9,09 -> 9 или 11)
    assert T.kfh_trucks_exempt_units(1000.0, 100.0) == 10


def test_st600_p3_ancillary_value_rounds_to_tiyn_not_to_tenth_of_tiyn():
    # НК ст. 600 п. 3: гараж 15% от Сб; 60 000 x 0,15 x 7,771 x 0,913 = 63 854,307 -> 63 854,31 (с тремя знаками было бы 63 854,307)
    assert I.ancillary_value(1, 'garage_parking', 7.771, 0.913, 1.0, 1.0) == 63854.31
