import re
from datetime import date
from pathlib import Path
import pytest
from nk.subsoil.ndpi_min import *


def test_rates_match_source():
    t = [l.strip() for l in (Path(__file__).resolve().parent.parent / 'sources/nk/st_0781.txt').read_text(encoding='utf-8').splitlines()]
    src = {}
    for i, l in enumerate(t):
        if re.fullmatch(r'\d+,\d+|\d+', l) and i > 0 and not re.fullmatch(r'\d+\.', t[i]):
            pass
    must = {'Медь': ('copper', 8.55), 'Цинк': ('zinc', 10.5), 'Свинец': ('lead', 10.4), 'Никель': ('nickel', 7.8), 'Олово': ('tin', 3.9),
            'Алюминий': ('aluminium', 0.38), 'Хромовая руда (концентрат)': ('chrome_ore', 21.06), 'Железная руда (концентрат)': ('iron_ore', 3.64),
            'Тальк': ('talc', 2.0), 'Гипс': ('gypsum', 5.6), 'Барит': ('barite', 4.5), 'Сера': ('sulfur', 6.0), 'Флюориты': ('fluorite', 3.0)}
    for name, (k, v) in must.items():
        i = t.index(name)
        assert float(t[i + 1].replace(',', '.')) == v == RATES[k], name


def test_volume():
    assert taxable_volume(1000, 30, 20) == 1010
    assert taxable_volume(1000, 10, 20) == 1000
    assert taxable_volume(1000, 0, 0, uranium_returned=400) == 600


def test_prices_and_value():
    assert daily_average(100, 102) == 101
    assert exchange_price([100, 102], 500) == 101 * 500
    with pytest.raises(ValueError):
        exchange_price([], 500)
    assert uranium_price_kg([80, 82], [None, 84], 500) == pytest.approx((80 + 83) / 2 * URANIUM_K * 500)
    assert weighted_sale_price([(100, 50), (300, 70)]) == 65
    assert weighted_sale_price([(100, 50)], cost_per_unit=50) == 60        # ниже себестоимости x 1,2
    assert value('listed_only', 10, price=100) == 1000 and value('other', 10, price=80) == 800
    assert value('other', 10, last_sale_price=70) == 700
    assert value('other', 10, cost_per_unit=50, never_sold=True) == 600
    with pytest.raises(ValueError):
        value('other', 10)
    assert first_sale_correction(100, 130) == 30


def test_uranium_gold_silver():
    assert uranium_rate(500, 60) == 0.04 and uranium_rate(4001, 60) == 0.18
    assert uranium_rate(500, 70) == 0.04 and uranium_rate(500, 70.01) == 0.045 and uranium_rate(1500, 115) == pytest.approx(0.115)
    assert gold_rate(2800) == 0.075 and gold_rate(2800.01) == 0.08 and gold_rate(3800) == 0.10 and gold_rate(3800.01) == 0.11
    assert silver_rate(28) == 0.075 and silver_rate(38) == 0.10 and silver_rate(38.01) == 0.11


def test_rate_flags():
    assert rate('copper') == 0.0855
    assert rate('copper', offbalance=True) == 0.0
    assert rate('copper', offbalance=True, offbalance_sold=True) == 0.0855
    assert rate('copper', technogenic_extracted=True) == pytest.approx(0.00855)
    assert rate('coal_brown_shale', coal_case=True) == pytest.approx(0.00027)
    assert rate('coal_brown_shale') == pytest.approx(0.027)
    assert coal_coefficient(False) == 1.0


def test_other_nonmetal():
    assert other_nonmetal_tax(1000, 100_000) == 0.02 * 4325 * 1000        # минимум 86 500 больше 4,7% x 100 000 = 4 700
    assert other_nonmetal_tax(10, 10_000_000) == pytest.approx(470_000)
    assert ndpi('other_nonmetal', 100_000, 1000) == 86_500 and ndpi('copper', 1000) == pytest.approx(85.5)


def test_zero_rate():
    s = date(2025, 1, 1)
    assert zero_rate_60_months(s, date(2025, 1, 1), True, 15, True)
    assert zero_rate_60_months(s, date(2029, 12, 1), True, 15, True) and not zero_rate_60_months(s, date(2030, 1, 1), True, 15, True)
    assert not zero_rate_60_months(s, date(2026, 1, 1), True, 15.1, True)
    assert not zero_rate_60_months(s, date(2026, 1, 1), False, 10, True) and not zero_rate_60_months(s, date(2026, 1, 1), True, 10, False)
    assert not zero_rate_60_months(s, date(2026, 1, 1), True, 10, True, split_from_contract=True)
    assert low_profit_option(5, True) and not low_profit_option(5.1, True) and not low_profit_option(1, False)


def test_technogenic_common_water():
    assert technogenic_taxable(7) == 7 and technogenic_unextracted_tax(1000) == 0.02 * 4325 * 1000
    assert common_tax('sedimentary', 1000) == pytest.approx(0.015 * 4325 * 1000)
    assert water_tax({'general': 100, 'mineral_for_food_alcohol': 10}) == pytest.approx((100 * 0.003 + 10 * 0.25) * 4325)
    assert water_tax({'general': 100, 'other_loss': 10}, separate_accounting=False) == pytest.approx(110 * 1.0 * 4325)
    assert water_exempt(reinjection=True) and water_exempt(individual_own_plot=True) and not water_exempt(individual_own_plot=True, business_use=True)
    assert not water_exempt()


def test_dates():
    assert period_end(2026, 4) == date(2026, 12, 31)
    assert payment_due(2026, 1) == date(2026, 5, 25) and payment_due(2026, 4) == date(2027, 2, 25)
    # было 25.04.2026; по норме 25.04.2026 суббота, срок переносится на понедельник 27.04.2026 (ст. 64 п. 2 ч. 2, развилка Р2-4-21 вариант Б)
    assert payment_due(2026, 1, offbalance_sale=True) == date(2026, 4, 27) and payment_due(2026, 4, True) == date(2027, 1, 25)
    assert payment_due(2026, 1, offbalance_sale=True, reading_2421='A') == date(2026, 4, 25)
    assert return_due(2026, 3, reading_64='A') == date(2026, 11, 15)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert return_due(2026, 3) == date(2026, 11, 16)   # 15.11.2026 воскресенье


def test_zero_rate_arrears():
    from datetime import date
    from nk.subsoil.ndpi_min import zero_rate_arrears
    s = date(2026, 1, 1)
    tax = {date(2026 + (i // 12), i % 12 + 1, 1): 300e6 for i in range(24)}
    assert zero_rate_arrears(tax, 'conditions_1_3', date(2027, 12, 1), s) == 7.2e9
    assert zero_rate_arrears(tax, 'conditions_1_3', date(2026, 6, 1), s) == 6 * 300e6
    assert zero_rate_arrears(tax, 'irr', date(2027, 5, 1), s) == 12 * 300e6


def test_uranium_plan_adjustment():
    from nk.subsoil.ndpi_min import uranium_plan_adjustment
    r = uranium_plan_adjustment(3_000_000_000, 1_000_000_000, 900, 1100, 60)
    assert round(r['correction']) == 90_000_000 and r['rate_plan'] == 0.06 and r['rate_fact'] == 0.09
    assert round(r['tax_q4']) == 90_000_000 + 90_000_000
    assert uranium_plan_adjustment(3e9, 1e9, 900, 900, 60)['correction'] == 0


def test_zero_rate_after_irr_exceeded():
    from datetime import date
    from nk.subsoil.ndpi_min import zero_rate_60_months
    s = date(2025, 1, 1)
    assert zero_rate_60_months(s, date(2028, 1, 1), True, 14, True)
    assert not zero_rate_60_months(s, date(2028, 1, 1), True, 14, True, irr_exceeded_year=2027)
    assert not zero_rate_60_months(s, date(2027, 6, 1), True, 14, True, irr_exceeded_year=2027)
    assert zero_rate_60_months(s, date(2026, 6, 1), True, 14, True, irr_exceeded_year=2027)


def test_water_no_separate_accounting_reading():
    from nk.subsoil.ndpi_min import water_tax, WATER_MRP
    keys = list(WATER_MRP)
    a = water_tax({keys[0]: 1_000_000}, 4325, separate_accounting=False)
    assert round(a) == round(1_000_000 * max(WATER_MRP.values()) * 4325)
    kinds = [k for k, v in WATER_MRP.items() if v in (0.001, 0.003)]
    b = water_tax({keys[0]: 1_000_000}, 4325, separate_accounting=False, no_separate_reading='B', kinds_produced=kinds)
    assert round(b) == 12_975_000


def test_uranium_surcharge_razvilka_A125():
    """Р3.9-A125 (НК ст. 781 п. 1 пп. 2) таблица прибавок): наивысшая ступень (А) или сумма ступеней (Б); годовая добыча 1 100 т (9%), цена 115 долларов за фунт."""
    from nk.subsoil.ndpi_min import uranium_rate
    assert abs(uranium_rate(1100, 115) - 0.115) < 1e-12
    assert abs(uranium_rate(1100, 115, 'sum') - 0.165) < 1e-12
    base = 10_000_000_000
    assert round(base * (uranium_rate(1100, 115, 'sum') - uranium_rate(1100, 115))) == 500_000_000
    assert uranium_rate(1100, 70) == uranium_rate(1100, 70, 'sum') == 0.09     # до 70 включительно прибавки нет в обоих
    assert uranium_rate(1100, 75) == uranium_rate(1100, 75, 'sum')              # одна ступень: варианты совпадают
    import pytest
    with pytest.raises(ValueError):
        uranium_rate(1100, 75, 'x')
