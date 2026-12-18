"""Правки ядра по итогам перепроверки (пачка p22): nk/kpn2/provisions.py. Ожидаемые значения по тексту норм (ссылки в комментариях)."""
from datetime import date

import pytest

from nk.kpn2 import provisions as p

FULL = {'issued_before_2009_10_01': True, 'in_list_2019': True, 'within_list_amount': True, 'has_required_document': True, 'credit_bureau': True,
        'primary_doc': True, 'credit_register': True, 'not_insider': True}


def _c(**kw):
    d = dict(FULL)
    d.update(kw)
    return d


# --- bank_provision_deduction: НК ст. 323 п. 1 пп. 1), 2) ---

def test_bank_provision_interest_before_2013():
    # сохранение: провизии против депозитов и кредитов вычитаются
    assert p.bank_provision_deduction(1_000_000, 'deposits') == 1_000_000 and p.bank_provision_deduction(1_000_000, 'loans') == 1_000_000
    # «вознаграждений по таким депозитам (кредитам), начисленных после 31 декабря 2012 года»: против вознаграждения 2012 года вычета нет
    assert p.bank_provision_deduction(1_000_000, 'deposits', against_interest_accrued_before_2013=True) == 0
    assert p.bank_provision_deduction(1_000_000, 'loans', against_interest_accrued_before_2013=True) == 0


# --- holding_provision_deduction: НК ст. 323 п. 4 ---

def test_holding_provision_separate_signs():
    base = (1_000_000, 'deposits', 2_000_000, True, False, False, 0, True)
    assert p.holding_provision_deduction(*base) == 1_000_000                                   # сохранение
    assert p.holding_provision_deduction(*base, main_activity_lending_or_claims=False) == 0     # иной основной вид деятельности
    assert p.holding_provision_deduction(*base, holding_owns_100_percent=False) == 0           # у холдинга 99 %
    assert p.holding_provision_deduction(*base, in_government_list=False) == 0                 # вне перечня Правительства
    assert p.holding_provision_deduction(*base, main_activity_lending_or_claims=True, holding_owns_100_percent=True, in_government_list=True) == 1_000_000
    # сам национальный управляющий холдинг: признаки дочернего лица не нужны
    assert p.holding_provision_deduction(1_000_000, 'deposits', 2_000_000, False, is_national_holding=True) == 1_000_000


def test_holding_provision_limit_order():
    # расходы 1 000 000, предел 800 000, гарантия 300 000: А min(1 000 000 - 300 000; 800 000) = 700 000; Б min(1 000 000; 800 000) - 300 000 = 500 000
    args = (1_000_000, 'deposits', 800_000, True, False, False, 300_000, True)
    assert p.holding_provision_deduction(*args) == 700_000
    assert p.holding_provision_deduction(*args, limit_order='B') == 500_000
    with pytest.raises(ValueError):
        p.holding_provision_deduction(*args, limit_order='C')


# --- former_bank_forgiveness_not_income, former_bank_forgiveness_amounts: НК ст. 320 п. 4 ---

def test_former_bank_switch_guards():
    assert p.former_bank_forgiveness_not_income({}, 2026, 'A', 'principal') is True
    with pytest.raises(ValueError):
        p.former_bank_forgiveness_not_income({}, 2026, 'C', 'principal')
    assert p.former_bank_forgiveness_not_income(FULL, 2026, 'B', 'principal') is True
    with pytest.raises(ValueError):
        p.former_bank_forgiveness_not_income(FULL, 2026, 'B', 'xyz')


def test_former_bank_insider_exclusion_in_reading_a():
    # «Положения настоящего пункта не распространяются на кредиты (займы), выданные работнику банка» относится ко всему пункту
    assert p.former_bank_forgiveness_not_income({'not_insider': True}, 2026, 'A', 'principal') is True
    assert p.former_bank_forgiveness_not_income({'not_insider': False}, 2026, 'A', 'principal') is False


def test_former_bank_only_former_bank():
    assert p.former_bank_forgiveness_not_income(FULL, 2026, 'B', 'principal', is_former_bank=False) is False
    assert p.former_bank_forgiveness_not_income({}, 2026, 'A', 'principal', is_former_bank=False) is False


def test_former_bank_list_dates():
    # пп. 2): утверждён «до 1 июля 2019 года», представлен «не позднее 1 августа 2019 года»
    assert p.former_bank_forgiveness_not_income(_c(list_approved_on=date(2019, 6, 30), list_submitted_on=date(2019, 8, 1)), 2026, 'B', 'principal') is True
    assert p.former_bank_forgiveness_not_income(_c(list_approved_on=date(2019, 7, 2)), 2026, 'B', 'principal') is False
    assert p.former_bank_forgiveness_not_income(_c(list_approved_on=date(2019, 7, 1)), 2026, 'B', 'principal') is False
    assert p.former_bank_forgiveness_not_income(_c(list_submitted_on=date(2019, 8, 2)), 2026, 'B', 'principal') is False


def test_former_bank_documents_by_residency():
    # резиденту годятся только заявление в правоохранительный орган РК и документ о мерах; иск в суд назван только для нерезидента
    assert p.former_bank_forgiveness_not_income(_c(borrower_resident=True, documents=['lawsuit']), 2026, 'B', 'principal') is False
    assert p.former_bank_forgiveness_not_income(_c(borrower_resident=True, documents=['kz_police_application']), 2026, 'B', 'principal') is True
    assert p.former_bank_forgiveness_not_income(_c(borrower_resident=False, documents=['lawsuit']), 2026, 'B', 'principal') is True
    with pytest.raises(ValueError):
        p.former_bank_forgiveness_not_income(_c(borrower_resident=True, documents=['letter']), 2026, 'B', 'principal')


@pytest.mark.parametrize('case', p.NO_DOCS_NONRESIDENT)
def test_former_bank_no_documents_exceptions_nonresident(case):
    nodoc = _c(has_required_document=False)
    assert p.former_bank_forgiveness_not_income(nodoc, 2026, 'B', 'principal') is False
    assert p.former_bank_forgiveness_not_income(dict(nodoc, borrower_resident=False, **{case: True}), 2026, 'B', 'principal') is True
    # исключения названы только для кредитов нерезидентам
    assert p.former_bank_forgiveness_not_income(dict(nodoc, borrower_resident=True, **{case: True}), 2026, 'B', 'principal') is False


def test_former_bank_amounts():
    # пп. 3): прощено 1 000 000, в перечне 600 000: не доход 600 000, доход 400 000
    assert p.former_bank_forgiveness_amounts(_c(within_list_amount=False), 1_000_000, list_amount=600_000) == {'not_income': 600_000, 'income': 400_000}
    # пп. 4) последний абзац: долг 1 000 000, рыночная стоимость права требования 300 000: не доход 1 000 000 - 300 000 = 700 000
    c = _c(has_required_document=False, borrower_resident=False, nonres_partial_forgiveness_remainder_conditions=True)
    assert p.former_bank_forgiveness_amounts(c, 1_000_000, debt_total=1_000_000, claim_market_value=300_000) == {'not_income': 700_000, 'income': 300_000}
    # условия не выполнены: всё доход
    assert p.former_bank_forgiveness_amounts(_c(not_insider=False), 1_000_000) == {'not_income': 0, 'income': 1_000_000}
