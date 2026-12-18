"""В3-106 (аудит 3): тесты на входах, где ветки развилки расходятся (9 функций, по которым мутация «переключатель всегда по умолчанию» не ловилась).
Ветка A и ветка B на каждом входе дают разные числа; значения из докстрок и из замечания аудитора."""
from datetime import date

import pytest

from nk.ipn.property import held_at_least
from nk.ipn.gains import ddu_assignment_exempt, housing_exempt_ddu
from nk.kpn.fixed_assets import initial_cost_trust_return, transition_initial_cost
from nk.kpn.reduction_337 import exempt_income_reduction
from nk.kpn2.cfc_reductions import group_dividends_reduction
from nk.kpn2.uranium import v2_2026


def test_trust_return_ветки_расходятся_ниже_нуля():
    # НК ст. 277 п. 12 пп. 2): группа II 25%, 5 периодов, 1 000 000: A 0, Б -250 000
    assert initial_cost_trust_return(1e6, 0.25, 5, reading='A') == 0.0
    assert initial_cost_trust_return(1e6, 0.25, 5, reading='B') == -250000.0
    assert initial_cost_trust_return(1e6, 0.25, 5) == 0.0


def test_trust_return_ветки_совпадают_при_положительном_результате():
    assert initial_cost_trust_return(1e6, 0.1, 3, reading='A') == initial_cost_trust_return(1e6, 0.1, 3, reading='B') == 700000.0


def test_transition_initial_cost_ветки_расходятся():
    # НК ст. 278 п. 1-2: 10 000 000, группа II, 60 месяцев: A 0, Б -2 480 000
    assert transition_initial_cost(1e7, 'II', 60, reading='A') == 0.0
    assert transition_initial_cost(1e7, 'II', 60, reading='B') == pytest.approx(-2480000.0)
    assert transition_initial_cost(1e7, 'II', 60) == 0.0


def test_exempt_income_reduction_sub13_расходится_в_2027_2028():
    # НК ст. 337 п. 2 пп. 13), ст. 848 п. 2 пп. 1) и 3): A до 01.01.2027, Б до 01.01.2029
    for year in (2027, 2028):
        assert exempt_income_reduction(13, 1_000_000, year, reading='A') == 0.0
        assert exempt_income_reduction(13, 1_000_000, year, reading='B') == 1_000_000
    assert exempt_income_reduction(13, 1_000_000, 2026, reading='A') == exempt_income_reduction(13, 1_000_000, 2026, reading='B') == 1_000_000
    assert exempt_income_reduction(13, 1_000_000, 2029, reading='B') == 0.0


def test_group_dividends_reduction_ветки_расходятся_при_выполненном_условии():
    # НК ст. 335 п. 5 пп. 5): с p5_condition_met = True: A 0 (пп. 5 не применяется), Б 1 000 000
    assert group_dividends_reduction(3e6, 1e6, 0.0, reading='A', p5_condition_met=True) == 0.0
    assert group_dividends_reduction(3e6, 1e6, 0.0, reading='B', p5_condition_met=True) == 1_000_000
    # без условия ветки совпадают
    assert group_dividends_reduction(3e6, 1e6, 0.0, reading='A') == group_dividends_reduction(3e6, 1e6, 0.0, reading='B') == 0.0


def test_held_at_least_calendar_и_days_расходятся_на_високосной_границе():
    # 01.01.2024 -> 31.12.2024, 1 год: по календарю нет (нужно до 01.01.2025), по 365 дням да (високосный год, 365 дней)
    reg, sale = date(2024, 1, 1), date(2024, 12, 31)
    assert held_at_least(reg, sale, 1, mode='calendar') is False
    assert held_at_least(reg, sale, 1, mode='days') is True


def test_housing_exempt_ddu_режимы_расходятся():
    # 01.01.2024 -> 31.12.2025, 2 года: календарь False, дни True (730 дней >= 730)
    reg, sale = date(2024, 1, 1), date(2025, 12, 31)
    assert housing_exempt_ddu(reg, None, sale, mode='calendar') is False
    assert housing_exempt_ddu(reg, None, sale, mode='days') is True


def test_ddu_assignment_exempt_режимы_расходятся():
    # ДДУ 01.01.2022 -> 31.12.2024, 3 года: 1095 дней при 365 x 3 = 1095, високосный 2024 в календаре
    c, a = date(2022, 1, 1), date(2024, 12, 31)
    assert ddu_assignment_exempt(c, a, None, mode='calendar') is False
    assert ddu_assignment_exempt(c, a, None, mode='days') is True


def test_uranium_v2_2026_ветки_расходятся():
    # НК ст. 316 п. 2: новые блоки с начатой добычей 100, блоки до 2026 года 30, начатые 130, прошлые 20: A 110, Б 130
    args = (130.0, 20.0, 100.0, 30.0)
    assert v2_2026(*args, reading='A') == 110.0
    assert v2_2026(*args, reading='B') == 130.0
    # reading=None выбирает Б, когда new_blocks_started задан, и А, когда нет
    assert v2_2026(*args) == 130.0
    assert v2_2026(130.0, 20.0) == 110.0
    assert v2_2026(130.0, 20.0, None, 30.0, reading='B') == 160.0


def _workday_2026(d):
    return d.weekday() < 5


def test_paper_entry_deadline_nds_перенос_нерабочего_дня():
    # НК ст. 492 п. 1 и ст. 64 п. 2 ч. 2 (Р2-4-21): 07.02.2026 + 15 = 22.02.2026 (воскресенье): A 22.02, Б 23.02
    from nk.nds.invoice import paper_entry_deadline
    ended = date(2026, 2, 7)
    assert paper_entry_deadline('technical_errors', ended, is_workday=_workday_2026, reading='A') == date(2026, 2, 22)
    assert paper_entry_deadline('technical_errors', ended, is_workday=_workday_2026, reading='B') == date(2026, 2, 23)
    # рабочий последний день: ветки совпадают
    assert paper_entry_deadline('technical_errors', date(2026, 2, 8), is_workday=_workday_2026, reading='A') \
        == paper_entry_deadline('technical_errors', date(2026, 2, 8), is_workday=_workday_2026, reading='B') == date(2026, 2, 23)


def test_paper_entry_deadline_np_invoice_перенос_нерабочего_дня():
    # НК ст. 209 п. 1: тот же вход; ветка Б переносит на понедельник 23.02.2026
    from nk.admin.np_invoice import paper_entry_deadline
    ended = date(2026, 2, 7)
    assert paper_entry_deadline('technical_errors', ended, is_workday=_workday_2026, reading='A') == date(2026, 2, 22)
    assert paper_entry_deadline('technical_errors', ended, is_workday=_workday_2026, reading='B') == date(2026, 2, 23)


# --- вторая партия: функции, где мутация «переключатель = умолчанию» проходила при позиционных вызовах ---

def test_real_estate_gain_mode_расходится_на_двух_годах_владения():
    # НК ст. 382 п. 5 пп. 1): 01.01.2024 -> 31.12.2025, жильё, 2 года: календарь облагает 5 000 000, по дням (730 дней) освобождено
    from nk.ipn.property import real_estate_gain
    reg, sale = date(2024, 1, 1), date(2025, 12, 31)
    assert real_estate_gain(15e6, 10e6, reg, sale, kind='housing', mode='calendar') == 5e6
    assert real_estate_gain(15e6, 10e6, reg, sale, kind='housing', mode='days') == 0.0


def test_vehicle_gain_mode_расходится_на_годе_владения():
    # НК ст. 384 п. 1 пп. 1), ст. 382 п. 5 пп. 3): 01.01.2024 -> 31.12.2024, 1 год: календарь облагает 2 000 000, по дням (365) нет
    from nk.ipn.property import vehicle_gain
    reg, sale = date(2024, 1, 1), date(2024, 12, 31)
    assert vehicle_gain(8e6, 6e6, reg, sale, True, mode='calendar') == 2e6
    assert vehicle_gain(8e6, 6e6, reg, sale, True, mode='days') == 0.0


def test_vehicle_gain_taxable_mode_расходится_на_годе_владения():
    from nk.ipn.gains import vehicle_gain_taxable
    reg, sale = date(2024, 1, 1), date(2024, 12, 31)
    assert vehicle_gain_taxable(8e6, 6e6, 'kz', reg, sale, mode='calendar') == 2e6
    assert vehicle_gain_taxable(8e6, 6e6, 'kz', reg, sale, mode='days') == 0.0
    # иностранная регистрация: срок не действует, ветки совпадают
    assert vehicle_gain_taxable(8e6, 6e6, 'foreign', reg, sale, mode='days') == vehicle_gain_taxable(8e6, 6e6, 'foreign', reg, sale, mode='calendar') == 2e6


def test_ndpi_oil_mode_ceil_и_floor_расходятся_между_столбцами_таблицы():
    # НК ст. 778 п. 1 пп. 2), Р2-4-11: цена между столбцами; ceil берёт столбец сверху, floor снизу
    from nk.subsoil.ndpi_hc import ndpi_oil, oil_rate_2027
    vals = {'commodity': 1_000_000.0, 'refinery_sale': 0.0, 'tolling': 0.0, 'own_needs': 0.0, 'in_kind': 0.0}
    r_ceil, r_floor = oil_rate_2027(500_000, 47.0, 'ceil'), oil_rate_2027(500_000, 47.0, 'floor')
    assert r_ceil != r_floor
    assert ndpi_oil(vals, 500_000, 2027, 47.0, 1.0, mode='ceil') == pytest.approx(1_000_000 * r_ceil)
    assert ndpi_oil(vals, 500_000, 2027, 47.0, 1.0, mode='floor') == pytest.approx(1_000_000 * r_floor)
    assert ndpi_oil(vals, 500_000, 2027, 47.0, 1.0, mode='ceil') != ndpi_oil(vals, 500_000, 2027, 47.0, 1.0, mode='floor')


def test_org_tax_и_person_tax_coef_on_surcharge_расходятся_для_старого_легкового():
    # НК ст. 565 п. 4, 8 (Р2-2): легковой 3000 куб. см старше 10 лет; коэффициент 0,7 на всю сумму или только на ставку
    from nk.transport.tax import Vehicle, org_tax, person_tax
    v = Vehicle('car', engine_cc=3000, year_made=2010)
    a = org_tax([v], 2026, 'agri_legal', coef_on_surcharge=True)
    b = org_tax([v], 2026, 'agri_legal', coef_on_surcharge=False)
    assert a < b
    assert person_tax([v], 2026, False, coef_on_surcharge=True) == a
    assert person_tax([v], 2026, False, coef_on_surcharge=False) == b


def test_add_workdays_reading_one_и_two_расходятся_в_2026():
    # ст. 5 ч. 3 (Р-ч3): 2026, 25 марта рабочий день при 'one' и нерабочий при 'two'; счёт рабочих дней от 20.03.2026 на 3 дня
    from nk.core.calendar import add_workdays, is_workday
    assert is_workday(date(2026, 3, 25), 'one') != is_workday(date(2026, 3, 25), 'two')
    assert add_workdays(date(2026, 3, 20), 3, 'one') != add_workdays(date(2026, 3, 20), 3, 'two')


def test_fee_cat23_reading_ветки_расходятся_для_II_категории():
    # НК ст. 639 п. 2, Р2-2-5: для объектов II и III категорий вариант А считает по п. 2, вариант Б: таблицы нет (ValueError)
    from nk.fees.plata_eco import fee
    assert fee('air', '1', 10.0, 2026, 2, cat23_reading='A') > 0
    with pytest.raises(ValueError):
        fee('air', '1', 10.0, 2026, 2, cat23_reading='B')
    # I категория: ветки совпадают
    assert fee('air', '1', 10.0, 2026, 1, cat23_reading='A') == fee('air', '1', 10.0, 2026, 1, cat23_reading='B')


def test_mining_fee_reading_ветки_расходятся_при_возобновляемой_энергии_без_лицензии():
    # НК ст. 659 п. 2, Р2-3-8: возобновляемая энергия, нет лицензии, 1 000 000 кВт·ч: A 25 000 000, Б 1 000 000
    from nk.fees.plata_misc import mining_fee
    assert mining_fee(1_000_000, licensed=False, renewable_own_or_offgrid=True, reading='A') == 25_000_000
    assert mining_fee(1_000_000, licensed=False, renewable_own_or_offgrid=True, reading='B') == 1_000_000
