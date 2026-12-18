"""В3-105 п. 1: тесты на выживших мутантов nk/kpn/fixed_assets.py (НК ст. 277-282) и nk/nds/turnover.py (НК ст. 452-453)."""
import pytest
from nk.kpn import fixed_assets as fa
from nk.nds import turnover as T


def test_ст280_п2_предельные_нормы_всех_групп():
    """НК ст. 280 п. 2: группы I, II, III, IV: 10, 25, 40, 15 процентов от баланса 1 000 000."""
    assert [fa.depreciation(g, 1_000_000.0) for g in ('I', 'II', 'III', 'IV')] == pytest.approx([100_000, 250_000, 400_000, 150_000])


def test_ст280_п2_норма_выше_предельной_обрезается_по_группам():
    assert fa.depreciation('III', 1_000_000.0, 0.9) == pytest.approx(400_000)
    assert fa.depreciation('IV', 1_000_000.0, 0.9) == pytest.approx(150_000)


def test_ст278_п3_месячные_нормы_всех_групп():
    """НК ст. 278 п. 3: 0,83; 2,08; 3,33; 1,25 процента в месяц от стоимости 1 000 000, один месяц."""
    got = [fa.transition_depreciation(1_000_000.0, g, 1) for g in ('I', 'II', 'III', 'IV')]
    assert got == pytest.approx([8300, 20800, 33300, 12500])


@pytest.mark.parametrize('kw', ['purchase', 'production', 'construction', 'installation', 'other_ifrs'])
def test_ст277_п3_каждое_слагаемое_первоначальной_стоимости_по_умолчанию_ноль(kw):
    """НК ст. 277 п. 3: затраты каждого вида складываются; остальные умолчания нулевые."""
    assert fa.initial_cost(**{kw: 100.0}) == 100.0


def test_ст277_п4_вычитаются_исключаемые_затраты_и_амортизация():
    assert fa.initial_cost(purchase=100.0, excluded_286_287_257=30.0) == 70.0
    assert fa.initial_cost(purchase=100.0, depreciation_included=30.0) == 70.0
    assert fa.initial_cost(purchase=100.0, excluded_286_287_257=30.0, depreciation_included=20.0) == 50.0


def test_ст277_стоимость_не_отрицательна():
    assert fa.initial_cost(purchase=10.0, excluded_286_287_257=30.0) == 0.0
    assert fa.initial_cost() == 0.0


def test_ст277_п7_безвозмездное_без_затрат():
    assert fa.initial_cost_free(100.0) == 100.0


def test_ст277_п9_вклад_без_затрат():
    assert fa.initial_cost_contribution(100.0, 80.0) == 80.0
    assert fa.initial_cost_contribution(70.0, 80.0) == 70.0


def test_ст276_п4_баланс_без_последующих_и_не_ниже_нуля():
    assert fa.balance_end(100.0, 50.0, 30.0) == 120.0
    assert fa.balance_end(10.0, 0.0, 30.0) == 0.0


def test_ст276_п6_остаточная_без_последующих_расходов():
    assert fa.residual_value_group1(100.0) == 100.0


def test_ст244_п1_результат_выбытия_без_последующих_расходов():
    assert fa.disposal_result_group1(100.0, 60.0) == 40.0


def test_ст282_п2_отрицательный_баланс_группы_вычета_не_даёт():
    assert fa.deduct_remaining_on_disposal(-5.0, group='II', all_group_assets=True) == 0.0
    assert fa.deduct_remaining_on_disposal(5.0, group='II', all_group_assets=True) == 5.0


def test_ст452_состав_видов_оборота():
    assert set(T.GOODS_SALE_KINDS) | set(T.SERVICE_KINDS) >= {'sale', 'export', 'rent_not_lease', 'balancing_fee'}
    assert all(T.is_sale_turnover(k) for k in list(T.GOODS_SALE_KINDS) if k != 'loss_in_free_zone')


def test_ст453_пп33_состав_и_ключ_33():
    assert T.NOT_SALE_453[33] == 'loan_principal_and_fx' and len(T.NOT_SALE_453) == 33
    assert T.is_not_sale_453('loan_principal_and_fx') is True


def test_ст454_п3_умолчания_суммы_и_года():
    """Для 2026 пп. 3) п. 3 действует: оказание лицам по ст. 17 не оборот; для 2029 уже нет."""
    assert T.nonresident_purchase_turnover(100.0) == 100.0
    assert T.nonresident_purchase_turnover(100.0, exempt_legal_art17=True) == 0.0
    assert T.nonresident_purchase_turnover(100.0, exempt_legal_art17=True, year=2029) == 100.0


def test_ст453_умолчания_нулевые():
    assert T.is_not_sale_453('ad_goods_gift') is True
    assert T.is_not_sale_453('returnable_container') is True
    assert T.is_not_sale_453('distribution_to_participant', charter_capital_limit=0.0) is True
    assert T.is_not_sale_453('distribution_to_participant', amount=1.0, charter_capital_limit=0.0) is False
