"""Правки ядра по итогам перепроверки (пачка p22): nk/kpn2/subsoil.py, nk/kpn2/subsoil_balances.py.
Ожидаемые значения по тексту норм (ссылки в комментариях)."""
from datetime import date

import pytest

from nk.kpn2 import subsoil as s
from nk.kpn2 import subsoil_balances as b

ZERO_CORR = dict(income_before_start=0, sale_of_subsoil_right=0, contributed_assets_value=0, gratuitous_assets_value=0, gratuitous_book_value=0)


# --- in_kind_tax_payment: НК ст. 299, ст. 272 ---

def test_in_kind_tax_payment_art272():
    # сохранение: доход 1 000 000, себестоимость 400 000, вычет по ст. 272 1 000 000
    assert s.in_kind_tax_payment(1_000_000, 400_000, 'A') == {'income': 1_000_000, 'deduction_cost': 400_000, 'deduction_art272': 1_000_000}
    # ст. 272 п. 1 пп. 1): «в пределах начисленных»: передано 1 000 000, начислено 800 000: 800 000
    assert s.in_kind_tax_payment(1_000_000, 400_000, 'A', accrued=800_000)['deduction_art272'] == 800_000
    # ст. 272 п. 1 пп. 2): передано в прошлом периоде, начислено только в следующем: в периоде передачи начислено 0, вычета нет
    assert s.in_kind_tax_payment(1_000_000, 400_000, 'A', accrued=0)['deduction_art272'] == 0
    # ст. 272 п. 2 пп. 1)-5): виды налогов вне вычета
    for kind in ('taxes_excluded_before_sgd', 'kpn_and_similar_abroad', 'low_tax_jurisdiction_taxes', 'windfall_tax', 'subsoil_alt_tax'):
        assert s.in_kind_tax_payment(1_000_000, 400_000, 'A', tax_kind=kind)['deduction_art272'] == 0
    # ст. 299 вводная часть: «на дату передачи полезных ископаемых»
    r = s.in_kind_tax_payment(1_000_000, 400_000, 'A', transfer_date=date(2026, 5, 20))
    assert r['recognition_date'] == date(2026, 5, 20) and r['income'] == 1_000_000 and r['deduction_art272'] == 1_000_000


# --- research_deduction: НК ст. 302, ст. 269 п. 3; развилка Р3.9-269-1 ---

def test_research_deduction_conditions():
    args = (50_000_000, 10_000_000_000, 0, True)
    assert s.research_deduction(*args) == 50_000_000                       # предел 1 % от 10 млрд = 100 000 000
    assert s.research_deduction(*args, paid_in_money=False) == 0           # «(перечисление денег)»
    assert s.research_deduction(*args, is_subsoil_user=False) == 0         # «Недропользователь»
    assert s.research_deduction(*args, contract_activity=False) == 0       # «по контрактной деятельности»
    assert s.research_deduction(*args, under_subsoil_law=False) == 0       # «в соответствии с законодательством ... о недрах»


def test_research_deduction_r3_9_269_1():
    # центр 150 000 000 и другая наука 50 000 000, доход 10 млрд: Б min(200 000 000; 100 000 000) = 100 000 000;
    # А: центр по ст. 269 п. 3, предел 100 000 000 - 150 000 000 < 0: 0
    assert s.research_deduction(200_000_000, 10_000_000_000, 0, True, science_center_financing=150_000_000) == 100_000_000
    assert s.research_deduction(200_000_000, 10_000_000_000, 0, True, science_center_financing=150_000_000, reading_269='A') == 0
    with pytest.raises(ValueError):
        s.research_deduction(200_000_000, 10_000_000_000, 0, True, reading_269='C')


# --- balance_adjustment_income: НК ст. 297, ст. 310 ---

def test_balance_adjustment_income_interest_and_items():
    assert s.balance_adjustment_income(12_000_000, 10_000_000, 0)['income'] == 2_000_000                     # сохранение
    # ст. 310 п. 1 вводная часть: вознаграждение 2 млн не уменьшается: 12 - (10 - 2) = 4 млн
    assert s.balance_adjustment_income(12_000_000, 10_000_000, 0, financing_interest_unpaid=2_000_000)['income'] == 4_000_000
    # пп. 1): доход после даты начала добычи корректировкой не является: корректировок 0, превышения нет
    assert s.balance_adjustment_income(0, 10_000_000, 0, corrections=ZERO_CORR)['income'] == 0
    # пп. 3): вклад по учредительным документам 15 млн: 15 - 10 = 5 млн
    assert s.balance_adjustment_income(12_000_000, 10_000_000, 0, corrections=dict(ZERO_CORR, contributed_assets_value=15_000_000))['income'] == 5_000_000
    # пп. 4): «не менее чем балансовая стоимость»: акт 12 млн, балансовая 13 млн: 13 - 10 = 3 млн
    c4 = dict(ZERO_CORR, gratuitous_assets_value=12_000_000, gratuitous_book_value=13_000_000)
    assert s.balance_adjustment_income(12_000_000, 10_000_000, 0, corrections=c4)['income'] == 3_000_000
    # п. 2: сложный морской проект, коэффициент 2,0: 6 × 2,0 = 12 млн > 10 млн: баланс 0, доход 2 млн (обычный проект: баланс 4 млн)
    c2 = dict(ZERO_CORR, gratuitous_assets_value=6_000_000, project='complex_offshore', previously_applied_coefficient=2.0)
    assert s.balance_adjustment_income(6_000_000, 10_000_000, 0, corrections=c2) == {'income': 2_000_000, 'balance_end': 0.0}
    assert s.balance_adjustment_income(6_000_000, 10_000_000, 0)['balance_end'] == 4_000_000


def test_balance_adjustment_income_contract_end():
    assert s.balance_adjustment_income(8_000_000, 10_000_000, 0)['balance_end'] == 2_000_000
    # ст. 310 п. 3: последний период: остаток 2 млн на вычеты, баланс 0
    r = s.balance_adjustment_income(8_000_000, 10_000_000, 0, contract_completed=True)
    assert r['balance_end'] == 0 and r['deduction_contract_end'] == 2_000_000
    # переоформление на лицензионный режим: вычета нет, баланс 2 млн остаётся
    r = s.balance_adjustment_income(8_000_000, 10_000_000, 0, contract_completed=True, re_registered_to_license_regime=True)
    assert r['balance_end'] == 2_000_000 and r['deduction_contract_end'] == 0


# --- misuse_income: НК ст. 301 п. 1 ч. 3 ---

def test_misuse_income_established_by_authority():
    assert s.misuse_income(100, 2020, 2025, 5, 'A')['income'] == 100
    assert s.misuse_income(100, 2020, 2025, 5, 'A', established_by_authority=False)['income'] == 0


# --- transfer_to_continuing_contracts: НК ст. 308 п. 3, 6 ---

def test_transfer_shares_and_reserves_guard():
    assert b.transfer_to_continuing_contracts(1_000_000, 1.0, [100, 100], [0.4, 0.6]) == [400_000, 600_000]    # сохранение
    assert b.transfer_to_continuing_contracts(1_000_000, 1.0, [300, 100]) == [750_000, 250_000]               # удельный вес 3/4 и 1/4
    # «величина переносимого ... баланса»: доли 0,6 и 0,6 перенесли бы 1 200 000 из 1 000 000
    with pytest.raises(ValueError):
        b.transfer_to_continuing_contracts(1_000_000, 1.0, [100, 100], [0.6, 0.6])
    # общий объём утверждённых запасов 0, метода нет: удельный вес не определён
    with pytest.raises(ValueError):
        b.transfer_to_continuing_contracts(1_000_000, 1.0, [0, 0])


def test_transfer_tax_register():
    # п. 6: «на основании налогового регистра»: без регистра переноса нет
    assert b.transfer_to_continuing_contracts(1_000_000, 1.0, [100]) == [1_000_000]
    assert b.transfer_to_continuing_contracts(1_000_000, 1.0, [100], tax_register=False) == [0]


# --- closing_balance: НК ст. 307 п. 2, ст. 309, 310, 311, 273 п. 4 ---

def test_closing_balance_art309_condition():
    assert b.closing_balance(1_000_000, art309_balances_and_losses=300_000) == 1_300_000                       # сохранение
    # ст. 309: контракт продолжается: включения нет
    assert b.closing_balance(1_000_000, art309_balances_and_losses=300_000, art309_contract_ended=False) == 1_000_000
    assert b.closing_balance(1_000_000, art309_balances_and_losses=300_000, art309_contract_ended=True, art309_production_started=True) == 1_300_000
    assert b.closing_balance(1_000_000, art309_balances_and_losses=300_000, art309_contract_ended=True, art309_production_started=False) == 1_000_000


def test_closing_balance_art310_not_less_than_book_value():
    assert b.closing_balance(1_000_000, art310_corrections=50_000) == 950_000                                   # сохранение
    # ст. 310 п. 1 пп. 4): акт 50 000, балансовая 80 000: уменьшение не менее 80 000: 920 000
    items = dict(ZERO_CORR, gratuitous_assets_value=50_000, gratuitous_book_value=80_000)
    assert b.closing_balance(1_000_000, art310_items=items) == 920_000


def test_closing_balance_contract_end():
    assert b.closing_balance(1_000_000) == 1_000_000
    # ст. 310 п. 3, ст. 311: завершение: баланс на вычеты, группа 0
    assert b.closing_balance(1_000_000, contract_completed=True) == 0
    # переоформление на лицензионный режим: вычета нет, баланс 1 000 000 остаётся
    assert b.closing_balance(1_000_000, contract_completed=True, re_registered_to_license_regime=True) == 1_000_000


def test_closing_balance_later_costs_period():
    assert b.closing_balance(1_000_000, later_capitalised_costs=100_000) == 1_100_000
    # ст. 273 п. 4: отнесены на балансовую стоимость в следующем периоде: в этом группу не увеличивают
    assert b.closing_balance(1_000_000, later_capitalised_costs=100_000, later_costs_capitalised_this_period=False) == 1_000_000
