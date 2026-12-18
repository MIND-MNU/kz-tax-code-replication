"""Правки ядра по итогам перепроверки (пачка p22): nk/kpn2/derivatives.py, nk/kpn2/longterm.py.
Ожидаемые значения по тексту норм (ссылки в комментариях)."""
from nk.kpn2 import derivatives as d
from nk.kpn2 import longterm as l


# --- is_long_term: НК ст. 291 п. 1 ---

def test_is_long_term_two_separate_signs():
    # сохранение: срок 13 месяцев, платежи до окончания срока, размер от показателя: длительный
    assert d.is_long_term(13, False, True, False) is True
    # «платежей до окончания срока», «размер которых зависит от ... показателя»: оба признака нужны
    assert d.is_long_term(13, False, True, False, payments_before_end=False, payment_size_depends_on_indicator=True) is False
    assert d.is_long_term(13, False, True, False, payments_before_end=True, payment_size_depends_on_indicator=False) is False
    assert d.is_long_term(13, False, True, False, payments_before_end=True, payment_size_depends_on_indicator=True) is True
    # срок 12 месяцев не «превышает двенадцать месяцев»
    assert d.is_long_term(12, False, True, False, payments_before_end=True, payment_size_depends_on_indicator=True) is False


# --- actual_method_income: НК ст. 295 п. 1, 2; ст. 294 п. 1 ч. 2 ---

def test_actual_method_income_after_contract_term():
    # п. 2 «в течение срока действия»: в сроке накопленный 100 + 10 > 100: доход 100 - 100 = 0
    assert l.actual_method_income(10, 0, 100, 100, 'B')['income'] == 0
    # после окончания срока п. 2 не действует: по п. 1 доход периода 10
    assert l.actual_method_income(10, 0, 100, 100, 'B', after_contract_term=True)['income'] == 10
