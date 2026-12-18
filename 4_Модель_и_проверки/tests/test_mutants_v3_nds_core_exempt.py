"""В3-34 (запуск 27 исполнителя 7): выжившие мутанты nk/nds/core.py (7 из 40) и nk/nds/exempt.py (12 из 97), прогон 07.12.2026."""
import pytest

from nk.nds import exempt as E
from nk.nds.core import credit_allowed, vat_period, vat_rate


def test_reduced_rate_years():
    # НК ст. 503 п. 2: 5% в 2026, 10% с 2027 бессрочно
    assert vat_rate('reduced', 2026) == 0.05
    # было vat_rate('reduced', 2025) == 0.05; по норме ставка п. 2 действует «с 1 января 2026 года» (ст. 503 п. 2, ст. 848 п. 1): ValueError
    with pytest.raises(ValueError):
        vat_rate('reduced', 2025)
    assert vat_rate('reduced', 2027) == 0.10 and vat_rate('reduced', 2028) == 0.10 and vat_rate('reduced', 2040) == 0.10


def test_vat_period_accrued_and_years():
    # ст. 502: 100 x 16% + 50 x 5% + нулевая ставка 200 x 0 = 18,5; в 2027: 16 + 5 = 21
    assert vat_period(100, 50, 200).accrued == pytest.approx(18.5)
    assert vat_period(100, 50, 200, year=2027).accrued == pytest.approx(21.0)
    assert vat_period(0, 0, 1000).accrued == 0.0       # нулевая ставка ничего не начисляет


def test_vat_period_proportional_credit():
    # ст. 488 п. 1: облагаемый 100+100+100 = 300, освобождённый 300: зачёт 100 x 300 / 600 = 50
    r = vat_period(100, 100, 100, exempt_turnover=300, credit=100)
    assert r.credit_allowed == pytest.approx(50) and r.credit_not_allowed == pytest.approx(50)
    assert r.payable == pytest.approx(100 * 0.16 + 100 * 0.05 - 50)
    assert credit_allowed(90, 100, 200) == pytest.approx(30) and credit_allowed(90, 0, 0) == 90


def test_exempt_catalog_bounds():
    assert E.is_exempt(48, year=2028) and not E.is_exempt(48, year=2029)      # пп. 48) до 01.01.2029
    with pytest.raises(ValueError):
        E.is_exempt(49)
    with pytest.raises(ValueError):
        E.is_exempt(0)
    assert E.is_exempt(11)            # год по умолчанию 2026: ограничения срока не действуют


def test_subitem_7_does_not_use_condition_met():
    assert not E.is_exempt(7, condition_met=True)                    # без периодов пп. 7) не выполнен
    P = (11, 21, 52, 100)
    assert E.is_exempt(7, periods=[P] * 5, condition_met=False)      # пп. 7) считается по периодам, не по condition_met


def test_disabled_boundaries_exact():
    ok = [(10, 20, 51, 100)] * 5                                      # численность 50%? 10/20 = 0,5 < 0,51: не проходит
    assert not E.disabled_employer_exempt(ok)
    P = (11, 21, 52, 100)                                              # 11/21 = 0,5238, 52% оплаты
    assert E.disabled_employer_exempt([P] * 5)
    assert E.disabled_employer_exempt([(51, 100, 51, 100)] * 5)        # ровно 51% и 51 человек: проходит
    assert not E.disabled_employer_exempt([(51, 100, 50, 100)] * 5)    # оплата 50% < 51%
    assert not E.disabled_employer_exempt([(50, 100, 51, 100)] * 5)    # численность 50% < 51%
    assert E.disabled_employer_exempt([(10, 10, 100, 100)] * 5)        # ровно 10 работников
    assert not E.disabled_employer_exempt([(9, 9, 100, 100)] * 5)      # 9 < 10
    assert not E.disabled_employer_exempt([(0, 0, 0, 0)] * 5) and not E.disabled_employer_exempt([(10, 10, 100, 0)] * 5)
    assert not E.disabled_employer_exempt([(10, 10, 100, 100)] * 4)    # менее 5 периодов
    assert E.disabled_employer_exempt([(10, 10, 100, 100)] * 5, with_disabled_participation=True)
    assert not E.disabled_employer_exempt([(10, 10, 100, 100)] * 5, with_disabled_participation=False)
    assert not E.disabled_employer_exempt([(10, 10, 100, 100)] * 5, excise_goods=True)


def test_disabled_lookback_window():
    bad = (1, 10, 10, 100)
    good = (10, 10, 100, 100)
    assert E.disabled_employer_exempt([bad] + [good] * 5)             # старейший период вне окна 1 + 4
    assert not E.disabled_employer_exempt([bad] + [good] * 5, long_term_contract=True)   # ч. 5: все периоды контракта
    assert not E.disabled_employer_exempt([good] * 4 + [bad, good][:1])


def test_specific_conditions_conjunctions():
    c = E._specific_conditions
    assert c(8, {'free_of_charge': True, 'in_warranty_period': True, 'warranty_in_deal': True}) is True
    for k in ('free_of_charge', 'in_warranty_period', 'warranty_in_deal'):
        d = {'free_of_charge': True, 'in_warranty_period': True, 'warranty_in_deal': True}
        d[k] = False
        assert c(8, d) is False
    assert c(9, {'on_exchange': True, 'art_472_applies': True}) is False
    assert c(9, {'special_party': True}) is True and c(9, {'on_exchange': True}) is True and c(9, {'special_party': False}) is False
    assert c(29, {'materials_exempt_479': True, 'imported_by_seller': True, 'in_list': False}) is False
    assert c(36, {'bought_from_producer_no_vat': True, 'in_rep_list': False}) is False
    assert c(36, {'bought_from_producer_no_vat': True, 'in_rep_list': True}) is True
    assert c(40, {'seller_role': 'producer', 'in_list': True, 'materials_exempt': True}) is True
    assert c(40, {'seller_role': 'producer', 'in_list': False, 'materials_exempt': True}) is False
    assert c(40, {'seller_role': 'representative', 'in_list': True, 'bought_no_vat': True, 'in_rep_list': False}) is False
    assert c(40, {'seller_role': 'other', 'in_list': True, 'bought_no_vat': False, 'in_rep_list': True}) is False
    assert c(40, {'seller_role': 'other', 'in_list': True, 'bought_no_vat': True, 'in_rep_list': True}) is True
    assert c(40, {'seller_role': 'x', 'in_list': True}) is False


def test_input_vat_offset():
    assert E.input_vat_offset_allowed(False) is True and E.input_vat_offset_allowed(True) is False


def test_defaults_year_2026_and_no_exempt():
    assert vat_rate('reduced') == 0.05                          # год по умолчанию 2026
    assert vat_period(0, 100).accrued == pytest.approx(5.0)     # пониженная ставка в 2026 по умолчанию
    r = vat_period(100, 0, 0, credit=50)                        # без освобождённого оборота зачёт полный
    assert r.credit_allowed == 50 and r.payable == pytest.approx(16 - 50) and r.credit_not_allowed == 0


def test_unknown_seller_role_false():
    assert E._specific_conditions(40, {'seller_role': 'x', 'in_list': True, 'bought_no_vat': True, 'in_rep_list': True, 'materials_exempt': True}) is False
    assert E._specific_conditions(40, {'seller_role': 'representative', 'in_list': True, 'bought_no_vat': True, 'in_rep_list': True}) is True


def test_disabled_window_inside_five_periods_and_small_totals():
    good, bad = (10, 10, 100, 100), (1, 10, 10, 100)
    assert not E.disabled_employer_exempt([good, bad, good, good, good, good])     # плохой период третий с конца: внутри окна из 5
    assert E.disabled_employer_exempt([(10, 10, 1, 1)] * 5)                        # общая оплата труда 1 > 0
    assert E.disabled_employer_exempt([(10, 1, 1, 1)] * 5)                         # общая численность 1 > 0 (вырожденный вход)


def test_zero_defaults_and_zero_headcount():
    assert vat_period(100).payable == pytest.approx(16.0)                  # кредит по умолчанию 0
    assert vat_period().accrued == 0 and vat_period().payable == 0
    assert not E.disabled_employer_exempt([(0, 0, 5, 5)] * 5)             # нулевая численность при ненулевой оплате: отказ, не деление на ноль
