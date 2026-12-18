"""М-1 часть 51 (исполнитель 16): «неизвестно» в НДС, обязательный список аудитора 5, строки 87-90: оборот по приобретению работ, услуг от нерезидента
(НК ст. 454 п. 1, 3), обороты поверенного (ст. 455) и комиссионера (ст. 456), операции, не являющиеся оборотом по реализации (ст. 453 пп. 2), 4), 5))."""
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.nds import turnover as T

TB = (True, False)
KINDS = ('sale_for_principal', 'transfer_to_principal', 'third_party_for_principal')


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


def test_454_nonresident_purchase_unknown_full_enumeration():
    """НК ст. 454 п. 1, 3: семь фактов; 2026 год и 2029 год (пп. 3) п. 3 действует до 01.01.2029, ст. 848 п. 2 пп. 3))."""
    facts = {k: TB for k in ('place_in_kz', 'excluded_474', 'in_customs_value', 'exempt_legal_art17', 'in_taxable_import', 'nonresident_branch_turnover',
                             'vat_included_by_foreign_company')}
    n = 0
    # К-1.8 (исполнитель 15): у исходной функции и у варианта _3vl появились два факта самого п. 1 (покупатель плательщик НДС, возмездная основа).
    # Семь прежних фактов перебираются полностью при каждом заданном сочетании двух новых (при «нет» ответ 0 при любых остальных фактах)
    for value in (0.0, 1_000_000.0):
        for year in (2026, 2029):
            for payer, paid in product(TB, TB):
                n += _check(T.nonresident_purchase_turnover_3vl, T.nonresident_purchase_turnover,
                            {'value': value, 'year': year, 'buyer_vat_payer': payer, 'for_consideration': paid}, facts)
    assert n == 16 * 3 ** 7
    # все девять фактов вместе: полный перебор для стоимости 1 000 000 в 2026 году
    facts9 = dict(facts, buyer_vat_payer=TB, for_consideration=TB)
    assert _check(T.nonresident_purchase_turnover_3vl, T.nonresident_purchase_turnover, {'value': 1_000_000.0, 'year': 2026}, facts9) == 3 ** 9


def test_454_nonresident_purchase_unknown_examples():
    """Пример: услуги нерезидента на 1 000 000 тенге. Оборот 1 000 000, только если место реализации РК и нет ни одного исключения п. 3."""
    f = T.nonresident_purchase_turnover_3vl
    no = dict(excluded_474=False, in_customs_value=False, exempt_legal_art17=False, in_taxable_import=False, nonresident_branch_turnover=False,
              vat_included_by_foreign_company=False)
    # К-1.8 (исполнитель 15): условия самого п. 1 «на возмездной основе» и «при приобретении их плательщиком налога на добавленную стоимость»
    assert f(1_000_000.0, place_in_kz=True, **no) is UNKNOWN                   # не задано, плательщик ли НДС покупатель и возмездны ли услуги
    assert f(1_000_000.0, place_in_kz=True, buyer_vat_payer=True, **no) is UNKNOWN
    assert f(1_000_000.0, buyer_vat_payer=False) == 0.0                        # покупатель не плательщик НДС: оборота нет при любом остальном
    assert f(1_000_000.0, for_consideration=False) == 0.0                      # безвозмездно: оборота нет при любом остальном
    no = dict(no, buyer_vat_payer=True, for_consideration=True)                # дальше оба условия п. 1 установлены
    assert f(1_000_000.0) is UNKNOWN                                   # ничего не задано
    assert f(1_000_000.0, place_in_kz=False) == 0.0                    # п. 1: место реализации не РК
    assert f(1_000_000.0, excluded_474=True) == 0.0                    # п. 3 пп. 1): исключение установлено, место не нужно
    assert f(1_000_000.0, vat_included_by_foreign_company=True) == 0.0  # п. 3 пп. 6)
    assert f(1_000_000.0, place_in_kz=True) is UNKNOWN                 # исключения не заданы
    assert f(1_000_000.0, place_in_kz=True, **no) == 1_000_000.0
    assert f(1_000_000.0, **no) is UNKNOWN                             # место реализации не задано
    assert f(0.0) == 0.0                                               # нулевая стоимость
    part = dict(no, exempt_legal_art17=None)
    assert f(1_000_000.0, place_in_kz=True, **part) is UNKNOWN                 # 2026: пп. 3) п. 3 действует
    assert f(1_000_000.0, place_in_kz=True, year=2029, **part) == 1_000_000.0  # 2029: пп. 3) не действует, факт не нужен
    assert T.nonresident_purchase_turnover(1_000_000.0) == 1_000_000.0  # исходная функция: место РК и исключений нет по умолчанию


def test_455_attorney_unknown():
    """НК ст. 455 п. 1-2: три вида операции, три факта."""
    facts = {'nonresident_principal_not_payer': TB, 'operator_art_507': TB, 'is_goods': TB}
    assert sum(_check(T.attorney_turnover_3vl, T.attorney_turnover, {'kind': k}, facts) for k in KINDS) == 3 * 27
    f = T.attorney_turnover_3vl
    assert f('sale_for_principal') is UNKNOWN
    assert f('sale_for_principal', operator_art_507=True) is True                       # п. 2 пп. 2): оператор по ст. 507 п. 3
    assert f('sale_for_principal', nonresident_principal_not_payer=False, operator_art_507=False) is False   # товар или услуга: уже не важно
    assert f('sale_for_principal', True, False) is UNKNOWN                              # п. 2 пп. 1) только о товарах: решает is_goods
    assert f('sale_for_principal', True, False, True) is True
    assert f('sale_for_principal', True, False, False) is False
    assert f('transfer_to_principal', operator_art_507=False) is False                  # п. 2 пп. 1) только о реализации: доверитель не важен
    assert f('transfer_to_principal') is UNKNOWN                                        # оператор не задан
    with pytest.raises(ValueError):
        f('other')
    assert T.attorney_turnover('sale_for_principal') is False                           # исходная функция: по умолчанию исключений нет


def test_456_commission_unknown():
    """НК ст. 456 п. 1-2: три вида операции, три факта."""
    facts = {'principal_nonresident_not_payer': TB, 'nonresident_service_exception': TB, 'is_goods': TB}
    assert sum(_check(T.commission_turnover_3vl, T.commission_turnover, {'kind': k}, facts) for k in KINDS) == 3 * 27
    f = T.commission_turnover_3vl
    assert f('sale_for_principal') is UNKNOWN
    assert f('sale_for_principal', principal_nonresident_not_payer=False) is False      # п. 2 не применяется
    assert f('sale_for_principal', is_goods=False) is False                             # п. 2 только о товаре
    assert f('sale_for_principal', True) is UNKNOWN and f('sale_for_principal', True, is_goods=True) is True
    assert f('transfer_to_principal') is False                                          # п. 1 пп. 2): факты не нужны
    assert f('third_party_for_principal') is UNKNOWN                                    # п. 1 пп. 3): оборот по приобретению от нерезидента или нет
    assert f('third_party_for_principal', nonresident_service_exception=True) is True
    assert f('third_party_for_principal', nonresident_service_exception=False) is False
    with pytest.raises(ValueError):
        f('other')
    assert T.commission_turnover('third_party_for_principal') is False                  # исходная функция: по умолчанию «нет»


def test_453_not_sale_unknown_full_enumeration():
    """НК ст. 453 пп. 2), 4), 5): доопределения срока договора и предела уставного капитала берутся из сетки с None (значение исходной функции)."""
    f3, f = T.is_not_sale_453_3vl, T.is_not_sale_453
    n = _check(f3, f, {'kind': 'tolling_shipment'}, {'exported_in_tolling_procedure': TB, 'processing_outside_eaeu': TB})
    assert n == 9
    terms = (None, 0.0, 1.0, 3.0, 6.0, 12.0)
    for months in (0.0, 1.0, 3.0, 6.0, 6.5, 12.0):
        n += _check(f3, f, {'kind': 'returnable_container', 'container_months': months}, {'contract_months': terms})
    # было: в сетке пределов None (исходная функция предел не проверяла); по норме предел есть у всех случаев пп. 2) (ст. 453 пп. 2)),
    # исходная функция без предела отказывает ValueError, вариант _3vl считает None неизвестным; вместо None предел больше любой суммы сетки
    limits = (0.0, 100.0, 500.0, 1000.0, 5000.0, 100_000.0)
    for amount in (0.0, 100.0, 1000.0, 10_000.0):
        n += _check(f3, f, {'kind': 'distribution_to_participant', 'amount': amount}, {'charter_capital_limit': limits})
    assert n == 9 + 6 * 7 + 4 * 7
    # остальные виды операций от незаданных фактов не зависят: ответ исходной функции
    for kind in T.NOT_SALE_453.values():
        if kind not in ('tolling_shipment', 'returnable_container', 'distribution_to_participant'):
            for unit_value in (0.0, 21_625.0, 21_626.0):
                assert f3(kind, unit_value=unit_value) is f(kind, unit_value=unit_value)


def test_453_not_sale_unknown_examples():
    """Примеры по норме: пп. 3) 5 МРП = 5 х 4 325 = 21 625 тенге; пп. 5) возвратная тара не более шести месяцев; пп. 2) в пределах оплаченного уставного капитала."""
    f = T.is_not_sale_453_3vl
    assert f('tolling_shipment') is UNKNOWN
    assert f('tolling_shipment', processing_outside_eaeu=False) is True                 # пп. 4) первое предложение: условия о процедуре нет
    assert f('tolling_shipment', exported_in_tolling_procedure=True) is True            # вывоз в процедуре: «да» при любом месте переработки
    assert f('tolling_shipment', exported_in_tolling_procedure=False) is UNKNOWN
    assert f('tolling_shipment', exported_in_tolling_procedure=False, processing_outside_eaeu=True) is False
    assert f('tolling_shipment', processing_outside_eaeu=None) is UNKNOWN               # для признаков None и UNKNOWN равнозначны
    assert f('returnable_container', container_months=7.0) is False                     # дольше шести месяцев: срок договора не нужен
    assert f('returnable_container', container_months=4.0) is UNKNOWN                   # договор мог установить срок короче
    assert f('returnable_container', container_months=4.0, contract_months=3.0) is False
    assert f('returnable_container', container_months=4.0, contract_months=5.0) is True
    assert f('returnable_container', container_months=4.0, contract_months=None) is True   # None: срок договором не задан, предел шесть месяцев
    assert f('returnable_container') is True                                            # тара только что отгружена
    assert f('distribution_to_participant', amount=1_500_000.0) is UNKNOWN              # оплаченный уставный капитал на долю не задан
    assert f('distribution_to_participant', amount=1_500_000.0, charter_capital_limit=1_000_000.0) is False
    assert f('distribution_to_participant', amount=1_000_000.0, charter_capital_limit=1_000_000.0) is True
    # было: None как в исходной, предел не проверяется (True); по норме предел есть у всех случаев (ст. 453 пп. 2)): неизвестно
    assert f('distribution_to_participant', amount=1_500_000.0, charter_capital_limit=None) is UNKNOWN
    assert f('ad_goods_gift', unit_value=21_625.0) is True and f('ad_goods_gift', unit_value=21_626.0) is False
    with pytest.raises(ValueError):
        f('other')
    # было: исходная функция предел по умолчанию не проверяла (True); по норме без предела ответа нет (ст. 453 пп. 2) «в пределах ...»)
    with pytest.raises(ValueError):
        T.is_not_sale_453('distribution_to_participant', amount=1_500_000.0)
    assert T.is_not_sale_453('tolling_shipment') is True                                # исходная функция: вывоз в процедуре по умолчанию «да»
