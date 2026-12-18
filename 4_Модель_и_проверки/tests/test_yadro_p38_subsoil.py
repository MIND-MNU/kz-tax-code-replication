"""Правки ядра p38: nk/subsoil/accounting.py, ant.py, bonus.py (НК ст. 757, 759-764, 756 п. 4, 812-816, ст. 64 п. 2)."""
from datetime import date

import pytest

from nk.subsoil import accounting as A
from nk.subsoil import ant as T
from nk.subsoil import bonus as B


# --- accounting.separate_accounting_required (НК ст. 757) ---

def test_sep_accounting_tax_list_p4():
    f = A.separate_accounting_required
    assert f('hydrocarbons', False, False, 'excess_profit') is True    # п. 4 пп. 5)
    assert f('hydrocarbons', False, False, 'vat') is False             # НДС не в п. 4, п. 5 пп. 2): в целом по деятельности
    with pytest.raises(ValueError):
        f('hydrocarbons', False, False, 'кпн')


def test_sep_accounting_contract_kind_typo():
    assert A.separate_accounting_required('hydrocarbons', False, False, 'kpn') is True
    with pytest.raises(ValueError):
        A.separate_accounting_required('groundwaters', False, False, 'kpn')


def test_sep_accounting_field_group_one_contract():
    # п. 1: группа или часть месторождения только «в рамках одного контракта»
    assert A.separate_accounting_required('other_special', True, True, 'kpn') is True
    assert A.separate_accounting_required('other_special', True, True, 'kpn', field_group_one_contract=False) is False
    # оценка «высоковязкое» и т. п. это факт (критериев в кодексе нет)
    assert A.separate_accounting_required('other_special', False, True, 'kpn') is False


def test_sep_accounting_groundwater_part_of_main():
    # п. 2 ч. 2: воды в составе деятельности по контракту на УВ учитываются в его раздельном учёте
    assert A.separate_accounting_required('groundwater', False, False, 'kpn', part_of_main_contract=True) is True
    assert A.separate_accounting_required('groundwater', False, False, 'kpn') is False
    assert A.separate_accounting_required('groundwater', tax='ndpi') is True     # п. 2 ч. 1: кроме НДПИ


# --- ant.eligible (НК ст. 812) ---

def test_eligible_contract_type_and_mineral():
    assert T.eligible(caspian_fully=True) is True
    assert T.eligible(caspian_fully=True, contract_type='exploration') is False     # п. 1 пп. 1): добыча, разведка и добыча
    assert T.eligible(caspian_fully=True, mineral='solid') is False                 # «углеводородов»
    assert T.eligible(complex_project=True, contract_type='exploration') is False   # п. 4
    with pytest.raises(ValueError):
        T.eligible(caspian_fully=True, contract_type='razvedka')


def test_eligible_depth_from_allotment():
    # п. 1 пп. 2): глубина по горному отводу, контракт только при его отсутствии
    assert T.eligible(top_depth_m=4600, bottom_depth_m=5200) is True
    assert T.eligible(top_depth_m=4600, bottom_depth_m=5200, allotment_top_m=4400, allotment_bottom_m=5200) is False


def test_eligible_complex_from_addendum():
    # п. 4 ч. 2: сложный с даты регистрации дополнения; до неё без участка пп. 1)-3) права нет
    kw = dict(complex_project=True, complex_from=date(2027, 7, 1))
    assert T.eligible(on_date=date(2027, 7, 1), **kw) is True
    assert T.eligible(on_date=date(2027, 6, 30), **kw) is False


def test_eligible_contract_period():
    # п. 1 ч. 2: с даты заключения до окончания контракта
    kw = dict(caspian_fully=True, contract_from=date(2020, 1, 1), contract_end=date(2045, 12, 31))
    assert T.eligible(on_date=date(2045, 12, 31), **kw) is True
    assert T.eligible(on_date=date(2046, 1, 1), **kw) is False


def test_eligible_notification():
    # п. 1 ч. 3, п. 3: уведомление не позднее 30 календарных дней, иначе главы 88, 89, 91
    assert T.eligible(caspian_fully=True, notified=True, days_after_registration=30) is True
    assert T.eligible(caspian_fully=True, notified=True, days_after_registration=31) is False
    assert T.eligible(caspian_fully=True, notified=False, days_after_registration=5) is False
    # п. 2: контракт пп. 1) до 01.01.2018: уведомление до 01.03.2018
    assert T.eligible(caspian_fully=True, notified=False, days_after_registration=800, signed_before_2018=True, notified_by_1_march_2018=True) is True
    assert T.eligible(caspian_fully=True, notified=False, days_after_registration=800, signed_before_2018=True) is False


# --- ant.right_period_ok ---

def test_right_period_workday_transfer():
    # регистрация 06.03.2026; 30-й день 05.04.2026 воскресенье -> 06.04.2026 (ст. 64 п. 2 ч. 2)
    kw = dict(registered_on=date(2026, 3, 6))
    assert T.right_period_ok(True, 30) is True
    assert T.right_period_ok(True, 31, notified_on=date(2026, 4, 6), **kw) is True
    assert T.right_period_ok(True, 31, notified_on=date(2026, 4, 6), reading_2421='A', **kw) is False
    assert T.right_period_ok(True, 32, notified_on=date(2026, 4, 7), **kw) is False
    # вариант Б развилки Р3.9-163 сохраняется
    assert T.right_period_ok(True, 10, True, False, addendum=True, reading_163='B') is True


def test_right_period_subparagraph_and_end():
    assert T.right_period_ok(True, 10, subparagraph=1) is True
    assert T.right_period_ok(True, 10, subparagraph=0) is False        # не пп. 1)-3)
    # п. 2 только пп. 1), 2): истощающееся (пп. 3)) 2016 года уведомляет по п. 1
    assert T.right_period_ok(False, 800, True, True) is True
    assert T.right_period_ok(False, 800, True, True, subparagraph=3) is False
    assert T.right_period_ok(True, 10, on_date=date(2040, 1, 2), contract_end=date(2040, 1, 1)) is False


# --- ant.rate (ст. 814, ст. 756 п. 4) ---

def test_rate_complex_window():
    assert T.rate(65, True) == 0.04
    assert T.rate(65) == 0.12
    # 20 лет с начала экспорта 01.03.2030: до 01.03.2050 включительно ч. 2, после ч. 1
    assert T.rate(65, True, on_date=date(2050, 3, 1), export_start=date(2030, 3, 1)) == 0.04
    assert T.rate(65, True, on_date=date(2050, 6, 1), export_start=date(2030, 3, 1)) == 0.12
    # контракт до 31.12.2022 без дополнения о новой редакции: ч. 1
    assert T.rate(65, True, on_date=date(2026, 6, 1), concluded_before_2023=True) == 0.12
    assert T.rate(65, True, on_date=date(2026, 6, 1), concluded_before_2023=True, addendum_registered_on=date(2025, 1, 10)) == 0.04
    # до даты регистрации контракта по сложному проекту: ч. 1
    assert T.rate(65, True, on_date=date(2026, 6, 1), registered_on=date(2026, 7, 1)) == 0.12


# --- ant.ant_form_600 ---

def test_ant_form_600_line_005_with_carry():
    # Н3.7-50: (1 500 - 1 000 - 200) млн x 4% = 12 000 000 (строка 005 «в соответствии со статьей 813»)
    assert T.ant_form_600(1_500_000_000, 1_000_000_000, 65.0, True, 200_000_000.0, 2027) == pytest.approx(300_000_000 * 0.04)
    assert T.ant_form_600(1_500_000_000, 1_000_000_000, 65.0, True, 0.0, 2027) == pytest.approx(500_000_000 * 0.04)
    # обычный контракт: переноса нет, 500 млн x 12%
    assert T.ant_form_600(1_500_000_000, 1_000_000_000, 65.0, False, 200_000_000.0, 2027) == pytest.approx(500_000_000 * 0.12)
    # прежний расчёт 003 x 004
    assert T.ant_form_600(1_500_000_000, 1_000_000_000, 65.0, True, 200_000_000.0, 2027, form_line='product') == pytest.approx(20_000_000)


# --- ant.carry_forward ---

def test_carry_forward_switch_and_window():
    f = T.carry_forward
    assert f(500.0, {2039: 100.0}, 2049, True, date(2049, 6, 1), date(2040, 3, 15), 'A')['base'] == 400.0
    with pytest.raises(ValueError):
        f(500.0, {2039: 100.0}, 2049, True, date(2049, 6, 1), date(2040, 3, 15), 'C')
    # вариант Б после окна: остаток 2039 года (10 лет) остаётся, 2030 года (19 лет) не переносится
    assert f(0.0, {2039: 100.0}, 2049, True, date(2049, 6, 1), date(2040, 3, 15), 'B') == {'base': 0.0, 'carry': {2039: 100.0}}
    assert f(0.0, {2030: 100.0}, 2049, True, date(2049, 6, 1), date(2040, 3, 15), 'B') == {'base': 0.0, 'carry': {}}


def test_carry_forward_window_start():
    f = T.carry_forward
    assert f(-100.0, {}, 2026, True, None, None, 'A') == {'base': 0.0, 'carry': {2026: 100.0}}
    # превышение до даты регистрации контракта по сложному проекту не переносится (ст. 756 п. 4)
    assert f(-100.0, {}, 2026, True, date(2026, 12, 31), None, 'A', window_start=date(2027, 2, 1)) == {'base': 0.0, 'carry': {}}
    # контракт до 31.12.2022 без дополнения: не переносится; с дополнением, превышение после его регистрации: переносится
    assert f(-100.0, {}, 2022, True, None, None, 'A', concluded_before_2023=True) == {'base': 0.0, 'carry': {}}
    assert f(-100.0, {}, 2023, True, date(2023, 12, 31), None, 'A', concluded_before_2023=True,
             addendum_registered_on=date(2023, 5, 1)) == {'base': 0.0, 'carry': {2023: 100.0}}


# --- ant.payment_due (ст. 816, Р2-4-21) ---

def test_payment_due_transfer_switch():
    assert T.payment_due(2026) == date(2027, 4, 12)                    # 10.04.2027 суббота -> понедельник
    assert T.payment_due(2026, reading_2421='A') == date(2027, 4, 10)
    with pytest.raises(ValueError):
        T.payment_due(2026, reading_2421='C')


# --- bonus.tax_period (ст. 763, 764, ст. 64 п. 2) ---

def test_bonus_tax_period_workday_transfer():
    assert B.tax_period(date(2029, 3, 30)) == (2029, 1)
    assert B.tax_period(date(2029, 3, 31)) == (2029, 2)                # 31.03.2029 суббота -> 02.04.2029


@pytest.mark.parametrize('kind', ['winner_or_protocol', 'expansion', 'common_minerals_permit', 'groundwater_permit', 'auction_license'])
def test_bonus_tax_period_event_20_days(kind):
    # ст. 764 ч. 1: 20 рабочих дней с 17.09.2027 истекают 14.10.2027: IV квартал
    assert B.tax_period(date(2027, 9, 30), event=date(2027, 9, 16), event_kind=kind) == (2027, 4)


def test_bonus_tax_period_event_license_10_days():
    # ст. 764 п. 2: 10 рабочих дней со дня выдачи 16.09.2027: 30.09.2027, III квартал
    assert B.tax_period(date(2027, 9, 30), event=date(2027, 9, 16), event_kind='license') == (2027, 3)
    assert B.tax_period(date(2027, 9, 30)) == (2027, 3)
    with pytest.raises(ValueError):
        B.tax_period(date(2027, 9, 30), event=date(2027, 9, 16), event_kind='licence')


# --- bonus.is_payer (ст. 759, 760) ---

def test_bonus_is_payer_instrument_and_expansion():
    assert B.is_payer(contract_or_license=True) is True
    assert B.is_payer(contract_or_license=True, instrument='license_artisanal') is True
    assert B.is_payer(contract_or_license=True, instrument='license_production') is False      # вне перечня пп. 3)
    assert B.is_payer(auction_winner=True, contract_or_license=True, instrument='license_production') is True
    assert B.is_payer() is False
    assert B.is_payer(territory_expansion=True) is True                                          # ст. 759


# --- bonus.add_workdays ---

def test_bonus_add_workdays_switches():
    assert B.add_workdays(date(2026, 3, 20), 1) == date(2026, 3, 26)           # Р3.5-15 'two'
    assert B.add_workdays(date(2026, 3, 20), 1, 'one') == date(2026, 3, 25)    # 'one'
    assert B.add_workdays(date(2027, 3, 19), 1) == date(2027, 3, 25)           # Р2-4-9 Б: календарь праздников
    assert B.add_workdays(date(2027, 3, 19), 1, weekends_only=True) == date(2027, 3, 22)   # А: только выходные
