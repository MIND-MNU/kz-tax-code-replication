"""М-1 часть 54 (исполнитель 16): «неизвестно» в nk/admin, кандидат в обязательные из таблицы обоснований admin: сумма превышения НДС к возврату (НК ст. 126 п. 1, 2).
Исходная функция refundable_excess вызывается из nk/applied (impvat, pererabotchik, zerno) с умолчанием «не международные перевозки».
Незаданный удельный вес может быть любым от 0 до 1, незаданный зачёт за период любой неотрицательной суммой: в сетках доопределений есть 0, промежуточные значения и число
больше всех заданных сумм."""
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.admin import vat_refund as V

BIG = 10.0 ** 12
TB = (True, False)
SHARES = (0.0, 0.25, 1.0)
CREDITS = (0.0, 40.0, 120.0, BIG)


def _orig(excess, credit_zero, constant, intl, share, credit_period):
    """Исходная функция на полностью определённых фактах: не перевозчик: удельный вес None (её значение по умолчанию)."""
    if not intl:
        return V.refundable_excess(excess, credit_zero, constant)
    return V.refundable_excess(excess, credit_zero, constant, share, credit_period)


def test_126_refundable_excess_unknown_full_enumeration():
    """Полный перебор: каждый из четырёх фактов задан или UNKNOWN. Вариант _3vl даёт число тогда и только тогда, когда исходная функция даёт одну сумму на всех
    доопределениях незаданных фактов, и это та же сумма."""
    n = 0
    for excess, credit_zero in product((-5.0, 0.0, 100.0), (0.0, 60.0, 150.0)):
        for constant, intl, share, cp in product(TB + (UNKNOWN,), TB + (UNKNOWN,), SHARES + (UNKNOWN,), CREDITS + (UNKNOWN,)):
            if intl is False and share is not UNKNOWN:
                continue                                   # противоречивый вход проверяется отдельно
            if intl is UNKNOWN and share is not UNKNOWN:
                continue                                   # заданный удельный вес уже означает перевозчика: совпадает со случаем intl=True
            outs = set()
            for c, i in product(TB if constant is UNKNOWN else (constant,), TB if intl is UNKNOWN else (intl,)):
                if not i:
                    outs.add(_orig(excess, credit_zero, c, False, None, 0.0))
                    continue
                for s, k in product(SHARES if share is UNKNOWN else (share,), CREDITS if cp is UNKNOWN else (cp,)):
                    outs.add(_orig(excess, credit_zero, c, True, s, k))
            got = V.refundable_excess_3vl(excess, credit_zero, constant, share, cp, intl)
            if len(outs) == 1:
                assert got is not UNKNOWN and got == next(iter(outs)), (excess, credit_zero, constant, intl, share, cp, got, outs)
            else:
                assert got is UNKNOWN, (excess, credit_zero, constant, intl, share, cp, got, outs)
            n += 1
    assert n == 9 * 3 * (1 * 5 + 4 * 5 + 1 * 5)            # intl=False: вес не задан; intl=True: 4 значения веса; intl не задан: вес не задан


def test_126_refundable_excess_3vl_examples():
    f = V.refundable_excess_3vl
    assert f(100.0, 60.0) is UNKNOWN                                           # ничего не задано
    assert f(100.0, 60.0, True, intl_transport=False) == 100.0                 # п. 1 пп. 1): постоянная реализация, всё превышение
    assert f(100.0, 60.0, False, intl_transport=False) == 60.0                 # п. 1 пп. 2): часть зачёта по обороту с нулевой ставкой
    assert f(100.0, 60.0, intl_transport=False) is UNKNOWN                     # постоянная ли реализация, не задано: 100 или 60
    assert f(100.0, 150.0, intl_transport=False) == 100.0                      # оба порядка п. 1 дают всё превышение
    assert f(100.0, 60.0, True) is UNKNOWN                                     # не задано, перевозчик ли (в исходной функции: нет)
    assert f(100.0, 60.0, False, 0.4, 120.0) == 48.0                           # п. 2 ч. 3: 0,4 x 120
    assert f(100.0, 60.0, intl_transport_volume_share=0.4, credit_period=120.0) == 48.0   # признак постоянной реализации перевозчику не нужен
    assert f(100.0, 60.0, False, 0.4) is UNKNOWN                               # зачёт за период не задан (в исходной функции: 0)
    assert f(100.0, 60.0, False, 0.0) == 0.0                                   # удельный вес 0: возврата нет при любом зачёте
    assert f(100.0, 60.0, intl_transport=True) is UNKNOWN
    assert f(-5.0, 60.0) == 0.0                                                # превышения нет: 0 при любых фактах
    assert f(100.0, 0.0, False, credit_period=0.0) == 0.0                      # не перевозчик 0, перевозчик с нулевым зачётом 0
    with pytest.raises(ValueError):
        f(100.0, 60.0, True, 0.4, 120.0, intl_transport=False)
    # исходная функция: умолчания «не перевозчик» и «зачёт за период 0»
    assert V.refundable_excess(100.0, 60.0, True) == 100.0 and V.refundable_excess(100.0, 60.0, True, 0.4) == 0.0


def test_126_applied_calls_match_known_branch():
    """Вызовы nk/applied идут с признаком постоянной реализации и без международных перевозок (условие сценариев: импортёр, переработчик, зерновой трейдер):
    на этих входах вариант _3vl с intl_transport=False даёт ту же сумму, что исходная функция."""
    for excess, credit_zero, constant in product((0.0, 30.0, 100.0), (0.0, 60.0, 150.0), TB):
        assert V.refundable_excess_3vl(excess, credit_zero, constant, intl_transport=False) == V.refundable_excess(excess, credit_zero, constant)
