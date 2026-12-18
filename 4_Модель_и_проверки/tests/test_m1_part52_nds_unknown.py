"""М-1 часть 52 (исполнитель 16): «неизвестно» в НДС, обязательный список аудитора 5, строки 91-96: размер оборота по реализации (НК ст. 461 п. 1-2, 4),
уступка права требования (ст. 462 п. 6), исламский банк (ст. 462 п. 8), безвозмездные работы, услуги (ст. 462 п. 5 ч. 2), размер облагаемого импорта (ст. 466).
Незаданная сумма может быть любой неотрицательной: в сетках доопределений есть None (значение исходной функции «основания нет»), ноль и числа больше всех заданных сумм."""
from itertools import product

from nk.core.tri import UNKNOWN
from nk.nds import turnover_size as S

TB = (True, False)
BIG = 10.0 ** 12      # больше любой суммы в сетках


def _check(fn3, fn, fixed: dict, facts: dict):
    """Полный перебор: каждый факт задан одним из своих значений или UNKNOWN. Вариант _3vl обязан дать известный исход тогда и только тогда, когда
    исходная функция даёт один исход на всех доопределениях незаданных фактов, и этот исход обязан совпасть. Возвращает число проверенных сочетаний."""
    names = list(facts)
    n = 0
    for vals in product(*[tuple(facts[k]) + (UNKNOWN,) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN]
        outs = {fn(**fixed, **dict(given, **dict(zip(unknown, comp)))) for comp in product(*[facts[k] for k in unknown])}
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and got == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
        n += 1
    return n


def test_461_sale_size_unknown():
    """НК ст. 461 п. 1 ч. 2 (рассрочка: с учётом всех платежей по договору), п. 2 (проплата за третьих лиц: комиссионное вознаграждение)."""
    n = 0
    for price in (0.0, 1_000_000.0):
        facts = {'installment_payments_total': (None, 0.0, price, 1_200_000.0, BIG), 'payment_for_third_party_commission': (None, 0.0, 50_000.0, price, BIG)}
        n += _check(S.sale_size_3vl, S.sale_size, {'price_excl_vat': price}, facts)
    assert n == 2 * 6 * 6
    f = S.sale_size_3vl
    assert f(1_000_000.0) is UNKNOWN                                   # не задано, рассрочка ли это и не проплата ли за третьих лиц
    assert f(1_000_000.0, None, None) == 1_000_000.0                   # установлено: обычная реализация
    assert f(1_000_000.0, 1_200_000.0, None) == 1_200_000.0            # рассрочка: все платежи по договору
    assert f(1_000_000.0, payment_for_third_party_commission=50_000.0) == 50_000.0   # п. 2: рассрочка не нужна
    assert f(1_000_000.0, payment_for_third_party_commission=None) is UNKNOWN        # рассрочка не задана
    assert f(1_000_000.0, 1_200_000.0) is UNKNOWN                      # не задано, проплата ли за третьих лиц
    assert S.sale_size(1_000_000.0) == 1_000_000.0                     # исходная функция: оба основания по умолчанию «нет»


def test_461_p4_remainder_goods_unknown():
    """НК ст. 461 п. 4: при снятии с учёта в связи с реорганизацией стоимость по разделительному балансу, «но не ниже балансовой стоимости»."""
    n = 0
    for book in (0.0, 1_000_000.0):
        n += _check(S.remainder_goods_turnover_3vl, S.remainder_goods_turnover, {'book_value': book}, {'split_doc_value': (None, 0.0, 800_000.0, book, 1_300_000.0, BIG)})
    assert n == 2 * 7
    f = S.remainder_goods_turnover_3vl
    assert f(1_000_000.0) is UNKNOWN
    assert f(1_000_000.0, None) == 1_000_000.0                         # не реорганизация: балансовая стоимость
    assert f(1_000_000.0, 1_300_000.0) == 1_300_000.0                  # по разделительному балансу
    assert f(1_000_000.0, 800_000.0) == 1_000_000.0                    # не ниже балансовой
    assert S.remainder_goods_turnover(1_000_000.0) == 1_000_000.0      # исходная функция: по умолчанию не реорганизация


def test_462_p6_claim_assignment_unknown():
    """НК ст. 462 п. 6: по товарам, работам, услугам положительная разница цены уступки и стоимости требования; по кредитам положительная разница вознаграждения
    в цене уступки и вознаграждения к получению."""
    n = 0
    for price, claim in ((0.0, 0.0), (1_100_000.0, 1_000_000.0), (900_000.0, 1_000_000.0)):
        # вознаграждение в цене уступки может быть больше любого вознаграждения к получению: в сетке есть 2 х BIG
        facts = {'loan_interest_in_price': (None, 0.0, 300_000.0, 2 * BIG), 'interest_receivable': (None, 0.0, 100_000.0, 300_000.0, BIG)}
        n += _check(S.claim_assignment_size_3vl, S.claim_assignment_size, {'assignment_price': price, 'claim_value': claim}, facts)
    assert n == 3 * 5 * 6
    f = S.claim_assignment_size_3vl
    assert f(1_100_000.0, 1_000_000.0) is UNKNOWN                      # не задано, по кредиту ли требование
    assert f(1_100_000.0, 1_000_000.0, None) == 100_000.0              # не по кредиту: 1 100 000 - 1 000 000
    assert f(900_000.0, 1_000_000.0, None) == 0.0                      # отрицательная разница: оборота нет
    assert f(1_100_000.0, 1_000_000.0, 300_000.0, 100_000.0) == 200_000.0   # по кредиту: 300 000 - 100 000
    assert f(1_100_000.0, 1_000_000.0, 300_000.0) is UNKNOWN           # вознаграждение к получению не задано
    assert f(1_100_000.0, 1_000_000.0, 0.0) == 0.0                     # вознаграждения в цене уступки нет: 0 при любом вознаграждении к получению
    assert f(1_100_000.0, 1_000_000.0, 300_000.0, None) == 300_000.0   # None: как в исходной функции, вознаграждение к получению 0
    assert S.claim_assignment_size(1_100_000.0, 1_000_000.0) == 100_000.0   # исходная функция: по умолчанию не по кредиту


def test_466_import_size_unknown():
    """НК ст. 466 п. 1-2: таможенная стоимость плюс налоги и пошлины (кроме НДС на импорт) либо стоимость операций по переработке."""
    n = 0
    for customs, duties, cost in ((1_000_000.0, 50_000.0, 200_000.0), (1_000_000.0, 50_000.0, 1_050_000.0), (0.0, 0.0, 0.0), (1_000_000.0, 0.0, 0.0)):
        n += _check(S.import_size_3vl, S.import_size, {'customs_value': customs, 'taxes_duties': duties, 'vat_on_import': 168_000.0, 'processing_cost': cost},
                    {'processing_products': TB})
    assert n == 4 * 3
    f = S.import_size_3vl
    assert f(1_000_000.0, 50_000.0, processing_cost=200_000.0) is UNKNOWN            # 1 050 000 либо 200 000
    assert f(1_000_000.0, 50_000.0, processing_products=False, processing_cost=200_000.0) == 1_050_000.0
    assert f(1_000_000.0, 50_000.0, processing_products=True, processing_cost=200_000.0) == 200_000.0
    assert f(1_000_000.0, 50_000.0, processing_cost=1_050_000.0) == 1_050_000.0      # оба порядка дают одну сумму
    assert f(1_000_000.0, 50_000.0) is UNKNOWN
    assert S.import_size(1_000_000.0, 50_000.0) == 1_050_000.0         # исходная функция: по умолчанию не продукт переработки


def test_462_p8_islamic_bank_unknown():
    """НК ст. 462 п. 8: оборот равен наценке; «не распространяются на случаи реализации исламским банком товара третьему лицу при отказе покупателя»."""
    n = 0
    for markup, resale in ((150_000.0, 1_000_000.0), (150_000.0, 150_000.0), (0.0, 0.0), (150_000.0, 0.0)):
        n += _check(S.islamic_bank_size_3vl, S.islamic_bank_size, {'markup_receivable': markup, 'resale_price_excl_vat': resale}, {'buyer_refused_resale': TB})
    assert n == 4 * 3
    f = S.islamic_bank_size_3vl
    assert f(150_000.0, resale_price_excl_vat=1_000_000.0) is UNKNOWN  # наценка 150 000 либо цена продажи третьему лицу 1 000 000
    assert f(150_000.0, False, 1_000_000.0) == 150_000.0
    assert f(150_000.0, True, 1_000_000.0) == 1_000_000.0
    assert f(150_000.0, UNKNOWN, 150_000.0) == 150_000.0               # суммы равны: исход один
    assert S.islamic_bank_size(150_000.0) == 150_000.0                 # исходная функция: отказа по умолчанию нет


def test_462_p5_gratuitous_works_unknown():
    """НК ст. 462 п. 5 ч. 2: три условия одновременно; товары 400 000 и работы 600 000: оборот 1 000 000 либо 0."""
    facts = {'used_for_free_works': TB, 'vat_credited': TB, 'in_expenses': TB}
    n = 0
    for goods, works in ((400_000.0, 600_000.0), (0.0, 0.0), (400_000.0, 0.0)):
        n += _check(S.gratuitous_works_size_3vl, S.gratuitous_works_size, {'goods_book_value': goods, 'works_cost': works}, facts)
    assert n == 3 * 27
    f = S.gratuitous_works_size_3vl
    assert f(400_000.0, 600_000.0) is UNKNOWN
    assert f(400_000.0, 600_000.0, True, True, True) == 1_000_000.0
    assert f(400_000.0, 600_000.0, vat_credited=False) == 0.0          # одно условие не выполнено: остальные не нужны
    assert f(400_000.0, 600_000.0, True, True) is UNKNOWN              # третье условие не задано
    assert f(0.0, 0.0) == 0.0                                          # нулевая сумма
    assert S.gratuitous_works_size(400_000.0, 600_000.0) == 1_000_000.0   # исходная функция: три условия по умолчанию выполнены
