from datetime import date
from nk.admin.tax_accounting import *


def test_all():
    assert accounting_documents(True, True)[:2] == ['бухгалтерская документация', 'стандартный файл проверки']
    assert accounting_documents(False, simplified_ip_without_accounting=True)[0] == 'первичные учётные документы' and len(accounting_documents(True)) == 6
    assert policy_clauses_required(True) == 10 and policy_clauses_required(False) == 6
    assert policy_min_term_years('cit_deduction_methods') == 1 and policy_min_term_years('vat_credit_methods') == 1
    assert policy_min_term_years('vat_credit_methods', True) is None
    assert policy_change_allowed() and not policy_change_allowed(period_under_complex_or_thematic_audit=True)
    assert not policy_change_allowed(period_under_appeal=True) and not policy_change_allowed(period_audited=True)
    assert accrual_recognition_date(date(2026, 3, 1), date(2026, 5, 1)) == date(2026, 3, 1)
    assert inventory_tax_value(80, 20) == 100 and inventory_tax_value(80, 20, 5) == 95 and inventory_tax_value(80) == 80
    assert inventory_method_change_start(date(2026, 6, 1), 2026) == date(2026, 1, 1)
    assert fx_adjustment_treatment(True) == 'по МСФО' and fx_adjustment_treatment(True, art256=True) == 'специальные правила НК'
    assert tax_currency() == 'KZT'


def test_retention():
    assert retention_end(2026, 3) == date(2031, 12, 31)                        # период 2027 + 5 лет: не менее пяти лет
    assert retention_end(2026, 5) == date(2031, 12, 31)
    assert retention_end(2026, 3, 'preference') == date(2031, 12, 31)          # п. 5 не короче общего срока п. 3
    assert retention_end(2026, 3, 'preference', agreement_end_year=2035) == date(2040, 12, 31)   # договор до 2035 + пять лет
    assert retention_end(2026, 3, 'asset_group_1', last_depreciation_year=2040) == date(2045, 12, 31)
    assert retention_end(2026, 5, 'asset_group_2_4', inclusion_year=2030) == date(2035, 12, 31)
    assert retention_end(2026, 3, 'non_depreciable', disposal_year=2035) == date(2040, 12, 31)
    assert retention_end(2026, 3, 'non_depreciable', disposal_year=2020) == date(2031, 12, 31)
    import pytest
    with pytest.raises(ValueError):
        retention_end(2026, 3, 'asset_group_1')
    assert retention_duty_after_reorganization(['A', 'B']) == ['A', 'B']
    assert documentation_language_ok(['kk', 'ru']) and not documentation_language_ok(['en'])


def test_separate_accounting():
    assert separate_accounting_duty('activity', True) and not separate_accounting_duty('activity', False) and not separate_accounting_duty('other', True)
    assert simplified_regime_split(100, 30) == {'special_regime_base': 100, 'general_order_base': 30}
    assert declarations_required(True, False, True, False, False) == ['декларация по упрощённому режиму', 'декларация КПН или ИПН по прочим доходам']
    assert declarations_required(categories_with_separate_accounting=3) == ['единая декларация КПН или ИПН с 3 приложениями']
    assert declarations_required(vat_art_490_activity=True, vat_other_activity=True) == ['декларация по НДС по деятельности ст. 490', 'декларация по НДС по иной деятельности']
    assert declarations_required(has_farm_regime_income=True) == ['декларация по режиму КФХ']
    assert default_allocation_method(None) == 'direct_income' and default_allocation_method('headcount') == 'headcount'
    assert not derivative_ops_are_subsoil()


def test_allocate_common_art211_p3():
    from nk.admin.tax_accounting import allocate_common_art211_p3
    r = allocate_common_art211_p3({'a': 0.8, 'b': 0.2}, fixed_asset_expenses=1000, interest_deduction_art263=500, positive_fx=100, negative_fx=70, taxes=50)
    assert round(r['a']['fx'], 6) == 24 and round(r['b']['fx'], 6) == 6
    assert r['a']['assets'] == 800 and r['b']['interest'] == 100 and r['a']['taxes'] == 40
    r2 = allocate_common_art211_p3({'a': 0.5, 'b': 0.5}, direct_fx={'a': 10.0})   # positive_fx, negative_fx: только не отнесённая прямо часть
    assert r2['a']['fx'] == 10 and r2['b']['fx'] == 0


def test_allocate_art211_p3_direct_and_balance():
    from nk.admin.tax_accounting import allocate_common_art211_p3
    r = allocate_common_art211_p3({'A': 0.8, 'B': 0.2}, positive_fx=100, negative_fx=70, direct_fx={'A': 10})
    assert abs(r['A']['fx'] - 34) < 1e-9 and abs(r['B']['fx'] - 6) < 1e-9
