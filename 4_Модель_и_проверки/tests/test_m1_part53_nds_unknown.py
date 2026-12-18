"""М-1 часть 53 (исполнитель 16): «неизвестно» в НДС, обязательный список аудитора 5, строки 97-98: международная перевозка несколькими перевозчиками
(НК ст. 468 п. 2-3, развилка Р3.5-10), нулевая ставка у поставщика товаров собственного производства недропользователю (ст. 473 п. 1, 4)."""
from itertools import combinations, product

from nk.core.tri import UNKNOWN
from nk.nds import zero_rate as Z

TB = (True, False)
DOCS = sorted(Z.SUBSOIL_SUPPLIER_DOCS)
ALL_DOC_SETS = tuple(frozenset(c) for r in range(len(DOCS) + 1) for c in combinations(DOCS, r))     # 8 наборов документов п. 4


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


def test_468_carrier_leg_unknown():
    """НК ст. 468 п. 2-3: четыре факта, оба варианта развилки Р3.5-10."""
    facts = {k: TB for k in ('carrier_to_kz_border_or_importer', 'rail_ferry_or_water_combo', 'carrier_in_combo', 'transit')}
    for reading in ('A', 'B'):
        assert _check(Z.intl_carrier_leg_is_international_3vl, Z.intl_carrier_leg_is_international, {'transit_reading': reading}, facts) == 81
    f = Z.intl_carrier_leg_is_international_3vl
    assert f() is UNKNOWN
    assert f(True) is UNKNOWN                                          # не задано, не сообщение ли это п. 3
    assert f(True, False) is True                                      # п. 2: перевозчик до границы РК или ввёзший
    assert f(False, False) is False                                    # вариант А: транзит не влияет
    assert f(False, False, transit_reading='B') is UNKNOWN             # вариант Б: решает транзит
    assert f(False, False, transit=True, transit_reading='B') is True
    assert f(rail_ferry_or_water_combo=True, carrier_in_combo=True) is True     # п. 3: железнодорожный или водный перевозчик прямого сообщения
    assert f(True, True) is UNKNOWN                                    # п. 3: перевозчик из сообщения или нет, не задано
    assert f(True, carrier_in_combo=True) is True                      # оба порядка дают «да»
    assert f(False, carrier_in_combo=False) is False                   # оба порядка дают «нет» (вариант А)
    assert f(transit=True, transit_reading='B') is True                # вариант Б: транзит установлен
    assert Z.intl_carrier_leg_is_international(True) is True           # исходная функция: по умолчанию обычное сообщение


def test_473_subsoil_supplier_unknown_full_enumeration():
    """НК ст. 473 п. 1, 4: четыре условия п. 1, перечень контракта (нет перечня, товар в перечне, не в перечне), документы п. 4 (не проверяются либо любой из 8 наборов)."""
    facts = {'own_production': TB, 'origin_certificate': TB, 'buyer_in_subsoil_list': TB, 'buyer_import_exempt_by_contract': TB,
             'goods_in_contract_list': (None, True, False), 'docs': (None,) + ALL_DOC_SETS}
    assert _check(Z.subsoil_supplier_zero_rate_3vl, Z.subsoil_supplier_zero_rate, {}, facts) == 3 ** 4 * 4 * 10


def test_473_subsoil_supplier_unknown_examples():
    f = Z.subsoil_supplier_zero_rate_3vl
    full = set(Z.SUBSOIL_SUPPLIER_DOCS)
    assert f() is UNKNOWN
    assert f(own_production=False) is False                            # п. 1 ч. 3: товар не произведён налогоплательщиком
    assert f(True, False) is False                                     # нет сертификата происхождения
    assert f(True, True, True, True) is UNKNOWN                        # перечень контракта и документы не заданы
    assert f(True, True, True, True, goods_in_contract_list=False) is False        # п. 1 ч. 2: товар не из перечня контракта
    assert f(True, True, True, True, goods_in_contract_list=None) is UNKNOWN       # перечня нет, документы не заданы
    assert f(True, True, True, True, None, full) is True
    assert f(True, True, True, True, True, full) is True
    assert f(True, True, True, True, docs=full) is UNKNOWN             # не задано, есть ли перечень и входит ли в него товар
    assert f(True, True, True, True, None, {'contract', 'shipping_docs'}) is False  # п. 4 пп. 3): нет документов о получении
    assert f(True, True, True, True, docs={'contract'}) is False       # документов не хватает: перечень уже не важен
    assert f(True, True, True, True, None, None) is True               # None: как в исходной функции, документы не проверяются
    assert f(None, True, True, True, None, full) is UNKNOWN            # для условий п. 1 None и UNKNOWN равнозначны
    assert Z.subsoil_supplier_zero_rate(True, True, True, True) is True   # исходная функция: перечня нет и документы не проверяются по умолчанию
