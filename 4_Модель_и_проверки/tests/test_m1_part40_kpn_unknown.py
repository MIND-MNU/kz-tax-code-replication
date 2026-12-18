"""М-1 часть 40 (исполнитель 15; обязательный список аудитора 5, № 47-51): «неизвестно» в результате от выбытия ценных бумаг (НК ст. 252 п. 2 пп. 3), п. 3),
доходе от списания обязательств (ст. 242), компенсациях (ст. 245), безвозмездно полученном имуществе (ст. 246 п. 3).
Каждая функция _3vl сверяется с исходной полным перебором доопределений незаданных фактов."""
from itertools import product

from nk.core.tri import UNKNOWN
from nk.kpn import gains as G, income_items as I

TF = (True, False)


def _check(fn3, fn, fixed: dict, facts: dict, adapt=None):
    """Полный перебор: каждый факт задан одним из своих значений или UNKNOWN. Вариант _3vl обязан дать известный исход тогда и только тогда, когда
    исходная функция даёт один исход на всех доопределениях незаданных фактов, и этот исход обязан совпасть. Возвращает (число сочетаний, число UNKNOWN)."""
    names = list(facts)
    n = unk = 0
    for vals in product(*[facts[k] + (UNKNOWN,) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN]
        outs = set()
        for comp in product(*[facts[k] for k in unknown]):
            kw = dict(given, **dict(zip(unknown, comp)))
            outs.add(fn(**fixed, **(adapt(kw) if adapt else kw)))
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and got == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
            unk += 1
        n += 1
    return n, unk


def test_252_disposal_result_unknown_part40():
    # НК ст. 252 п. 2 пп. 3): «положительная разница» при реорганизации (вариант А развилки Р-16)
    assert G.disposal_result_3vl('debt', 800_000, 1_000_000, debt_reorganization=False, reading='A') == -200_000
    assert G.disposal_result_3vl('debt', 800_000, 1_000_000, debt_reorganization=True, reading='A') == 0.0
    assert G.disposal_result_3vl('debt', 800_000, 1_000_000, reading='A') is UNKNOWN          # исходная функция дала бы -200 000
    assert G.disposal_result_3vl('debt', 1_200_000, 1_000_000, reading='A') == 200_000        # прирост: один ответ при любом факте
    assert G.disposal_result_3vl('debt', 800_000, 1_000_000) == -200_000                      # вариант Б: факт результата не меняет
    assert G.disposal_result_3vl('debt', None, 1_000_000, debt_reorganization=False) is UNKNOWN
    total = unknown = 0
    for reading, value, cost in product(('A', 'B'), (0.0, 800_000.0, 1_000_000.0, 1_200_000.0), (0.0, 1_000_000.0)):
        n, u = _check(G.disposal_result_3vl, G.disposal_result, {'kind': 'debt', 'value': value, 'cost': cost, 'reading': reading},
                      {'debt_reorganization': TF})
        total += n
        unknown += u
    assert total == 48 and unknown == 2     # UNKNOWN только при отрицательной разнице в варианте А
    # К-1.6: пп. 3) п. 2 ст. 252 относится только к долговым бумагам; для акции ('share') и иного актива факт результата не меняет
    assert G.disposal_result_3vl('share', 800_000, 1_000_000, reading='A') == -200_000
    assert G.disposal_result_3vl('debt_security', 800_000, 1_000_000, reading='A') is UNKNOWN
    total = unknown = 0
    for kind, reading, value, cost in product(('debt', 'debt_security', 'share', 'land'), ('A', 'B'), (0.0, 800_000.0, 1_000_000.0, 1_200_000.0),
                                              (0.0, 1_000_000.0)):
        n, u = _check(G.disposal_result_3vl, G.disposal_result, {'kind': kind, 'value': value, 'cost': cost, 'reading': reading},
                      {'debt_reorganization': TF})
        total += n
        unknown += u
    assert total == 4 * 48 and unknown == 2 * 2      # UNKNOWN только у долговых бумаг при отрицательной разнице в варианте А


def test_252_category_total_unknown_part40():
    # НК ст. 252 п. 3: «кроме льготируемых ценных бумаг»
    res = [500_000.0, -200_000.0]
    assert G.category_total_3vl(res, [False, False]) == (300_000.0, 0.0) == G.category_total(res)
    assert G.category_total_3vl(res, [False, True]) == (500_000.0, 0.0)
    assert G.category_total_3vl(res, [False, UNKNOWN]) is UNKNOWN       # 300 000 или 500 000
    assert G.category_total_3vl(res) is UNKNOWN                         # исходная функция дала бы (300 000, 0)
    assert G.category_total_3vl(res, None) is UNKNOWN
    assert G.category_total_3vl([500_000.0, 0.0], [False, UNKNOWN]) == (500_000.0, 0.0)   # нулевой результат суммы не меняет
    assert G.category_total_3vl([0.0, 0.0]) == (0.0, 0.0)
    assert G.category_total_3vl([]) == (0.0, 0.0)
    total = unknown = 0
    for results in product((-200_000.0, 0.0, 500_000.0), repeat=3):
        for flags in product((True, False, UNKNOWN), repeat=3):
            idx = [i for i, f in enumerate(flags) if f is UNKNOWN]
            outs = set()
            for comp in product(TF, repeat=len(idx)):
                full = list(flags)
                for i, c in zip(idx, comp):
                    full[i] = c
                outs.add(G.category_total(list(results), full))
            got = G.category_total_3vl(list(results), list(flags))
            if len(outs) == 1:
                assert got is not UNKNOWN and got == next(iter(outs)), (results, flags, got, outs)
            else:
                assert got is UNKNOWN, (results, flags, got, outs)
                unknown += 1
            total += 1
        # признак не задан вовсе: то же, что три UNKNOWN
        a, b = G.category_total_3vl(list(results)), G.category_total_3vl(list(results), [UNKNOWN] * 3)
        assert (a is UNKNOWN and b is UNKNOWN) or a == b
    assert total == 729 and unknown > 0


def test_242_writeoff_income_unknown_part40():
    # НК ст. 242 п. 1 пп. 3), п. 2: 1 160 000 с НДС 160 000, истёк срок исковой давности
    no = dict(creditor_released=False, unclaimed_at_liquidation=False, court_no_claim=False, doubtful=False, transferred_with_enterprise=False)
    assert I.writeoff_income_3vl(1_160_000, 160_000, limitation_expired=True, **no) == 1_000_000
    assert I.writeoff_income_3vl(1_160_000, 160_000, limitation_expired=True) is UNKNOWN              # сомнительность (п. 3) не установлена
    assert I.writeoff_income_3vl(1_160_000, 160_000) is UNKNOWN                                       # исходная функция дала бы 0
    assert I.writeoff_income_3vl(1_160_000, 160_000, doubtful=True) == 0.0                            # п. 3: при любых основаниях
    assert I.writeoff_income_3vl(1_160_000, 160_000, transferred_with_enterprise=True) == 0.0         # п. 4
    assert I.writeoff_income_3vl(1_160_000, 160_000, limitation_expired=False, creditor_released=False, unclaimed_at_liquidation=False,
                                 court_no_claim=False) == 0.0                                         # оснований п. 1 нет
    assert I.writeoff_income_3vl(0.0) == 0.0
    assert I.writeoff_income_3vl(None, limitation_expired=True, **no) is UNKNOWN
    # основание установлено, п. 3 и п. 4 «нет», вычитаемой суммы по пп. 2) нет: сумма известна и без ответа об остальных основаниях
    assert I.writeoff_income_3vl(1_160_000, 160_000, limitation_expired=True, doubtful=False, transferred_with_enterprise=False) == 1_000_000
    # есть сумма, удовлетворяемая до конца проверки (пп. 2) ч. 2): без ответа о ликвидации результат не определён
    assert I.writeoff_income_3vl(1_160_000, 160_000, to_be_satisfied=300_000, limitation_expired=True, doubtful=False,
                                 transferred_with_enterprise=False) is UNKNOWN
    # К-1.5 (развилка Р3.9-К242): факт liquidation_check (предусмотрены ли ликвидационная проверка или камеральный контроль, ч. 2 пп. 2))
    liq = dict(limitation_expired=False, creditor_released=False, unclaimed_at_liquidation=True, court_no_claim=False, doubtful=False,
               transferred_with_enterprise=False)
    assert I.writeoff_income_3vl(1_160_000, 160_000, **liq) == 1_000_000                              # вариант А: НДС исключается при любом ответе
    assert I.writeoff_income_3vl(1_160_000, 160_000, reading_242='B', **liq) is UNKNOWN               # вариант Б: 1 000 000 или 1 160 000
    assert I.writeoff_income_3vl(1_160_000, 160_000, reading_242='B', liquidation_check=False, **liq) == 1_160_000
    assert I.writeoff_income_3vl(1_160_000, 160_000, reading_242='B', liquidation_check=True, **liq) == 1_000_000
    assert I.writeoff_income_3vl(1_160_000, 160_000, to_be_satisfied=300_000, **liq) is UNKNOWN       # вычитание только при проверке: 700 000 или 1 000 000
    assert I.writeoff_income_3vl(1_160_000, 160_000, to_be_satisfied=300_000, liquidation_check=True, **liq) == 700_000
    facts = {k: TF for k in ('limitation_expired', 'creditor_released', 'unclaimed_at_liquidation', 'court_no_claim', 'doubtful',
                             'transferred_with_enterprise', 'liquidation_check')}
    total = unknown = 0
    for (amount, vat, tbs), reading in product(((1_160_000.0, 160_000.0, 0.0), (1_160_000.0, 160_000.0, 300_000.0), (0.0, 0.0, 0.0),
                                                (500.0, 0.0, 500.0)), ('A', 'B')):
        n, u = _check(I.writeoff_income_3vl, I.writeoff_income, {'amount': amount, 'vat': vat, 'to_be_satisfied': tbs, 'reading_242': reading},
                      facts)
        total += n
        unknown += u
    assert total == 4 * 2 * 3 ** 7 and unknown > 0


def test_245_compensation_income_unknown_part40():
    # НК ст. 245 п. 1 пп. 1), 3), 6)
    assert I.compensation_income_3vl(1_000_000, deducted_before=True, insurance_for_fixed_assets=False) == 1_000_000
    assert I.compensation_income_3vl(1_000_000) is UNKNOWN                              # исходная функция дала бы 1 000 000
    assert I.compensation_income_3vl(1_000_000, deducted_before=True) is UNKNOWN
    # было 0.0 в обоих случаях (оба факта действовали для всех видов); по норме (ст. 245 п. 1) условие о вычете только в пп. 1), 4)-6),
    # исключение страховых выплат только в пп. 3): подпункт не задан, исход UNKNOWN (пп. 2) даёт 1 000 000, пп. 6) 0)
    assert I.compensation_income_3vl(1_000_000, deducted_before=False) is UNKNOWN
    # было UNKNOWN; по норме страховая выплата это пп. 3), при утрате, порче застрахованного фиксированного актива 0 (ст. 245 п. 1 пп. 3), I11b)
    assert I.compensation_income_3vl(1_000_000, insurance_for_fixed_assets=True) == 0.0
    assert I.compensation_income_3vl(1_000_000, deducted_before=False, subitem=6) == 0.0
    assert I.compensation_income_3vl(1_000_000, insurance_for_fixed_assets=True, subitem=3) == 0.0
    assert I.compensation_income_3vl(0.0) == 0.0
    assert I.compensation_income_3vl(None, deducted_before=True, insurance_for_fixed_assets=False) is UNKNOWN
    # подпункт не задан: перебор подпунктов 1-6 как незаданного факта (было: сверка с основной функцией без подпункта, total 18, unknown 3)
    total = unknown = 0
    for amount in (0.0, 1_000_000.0):
        # I11b: страховая выплата (insurance_for_fixed_assets=True) сама называет пп. 3) (ст. 245 п. 1 пп. 3)): с другим подпунктом основная функция
        # даёт ValueError, без подпункта считает по пп. 3). Перебор подпунктов идёт при «страховой выплаты нет»; при выплате исход 0 при любом вычете
        # (было: перебор всех трёх фактов, total 2 * 3 * 3 * 7)
        n, u = _check(I.compensation_income_3vl, I.compensation_income, {'amount': amount, 'insurance_for_fixed_assets': False},
                      {'deducted_before': TF, 'subitem': (1, 2, 3, 4, 5, 6)})
        total += n
        unknown += u
        for db in (True, False, UNKNOWN):
            assert I.compensation_income_3vl(amount, deducted_before=db, insurance_for_fixed_assets=True) == 0.0
    assert total == 2 * 3 * 7 and unknown > 0
    # К-1.4: подпункт п. 1 назван (subitem): условие о вычете есть только в пп. 1), 4), 5), 6), исключение страховых выплат только в пп. 3)
    assert I.compensation_income_3vl(1_000_000, subitem=2) == 1_000_000                 # пп. 2): бюджетные средства, факты не нужны
    assert I.compensation_income_3vl(1_000_000, deducted_before=False, subitem=2) == 1_000_000
    assert I.compensation_income_3vl(1_000_000, subitem=3) is UNKNOWN                   # пп. 3): не задано, страховая ли выплата по фиксированным активам
    assert I.compensation_income_3vl(1_000_000, insurance_for_fixed_assets=False, subitem=3) == 1_000_000       # вычет в пп. 3) не нужен
    assert I.compensation_income_3vl(1_000_000, subitem=6) is UNKNOWN                   # пп. 6): вычет не задан
    assert I.compensation_income_3vl(1_000_000, deducted_before=True, subitem=6) == 1_000_000                   # страховой признак в пп. 6) не нужен
    total = unknown = 0
    for amount, sub in product((0.0, 1_000_000.0), (1, 2, 3, 4, 5, 6)):
        # I11b: страховая выплата (True) при подпункте не 3) противоречивый вход (ValueError в основной функции, ст. 245 п. 1 пп. 3)): перебираются
        # только False и UNKNOWN (было TF для всех подпунктов, total 2 * 6 * 9, unknown 4 * 3 + 0 + 3)
        ins = TF if sub == 3 else (False,)
        n, u = _check(I.compensation_income_3vl, I.compensation_income, {'amount': amount, 'subitem': sub},
                      {'deducted_before': TF, 'insurance_for_fixed_assets': ins})
        total += n
        unknown += u
    assert total == 2 * (5 * 6 + 9) and unknown == 4 * 2 + 0 + 3     # пп. 1), 4)-6) по 2; пп. 2) 0; пп. 3) 3 (без подпункта: перебор выше)


def test_246_free_property_income_unknown_part40():
    # НК ст. 246 п. 3: бухучёт 800 000, договор 1 000 000 + НДС 160 000: доход 1 160 000
    assert I.free_property_income_3vl(0.0, 800_000, 1_160_000) == 1_160_000 == I.free_property_income(0.0, 800_000, 1_160_000)
    assert I.free_property_income_3vl(0.0, 800_000) is UNKNOWN                          # документ не задан: исходная функция дала бы 800 000
    assert I.free_property_income_3vl(0.0, 800_000, False) == 800_000                   # установлено: документа со стоимостью нет
    assert I.free_property_income_3vl(1_000_000) is UNKNOWN                             # исходная функция дала бы 1 000 000
    assert I.free_property_income_3vl(1_000_000, False, False) == 1_000_000 == I.free_property_income(1_000_000)
    assert I.free_property_income_3vl(1_000_000, UNKNOWN, 1_160_000) is UNKNOWN
    assert I.free_property_income_3vl(None, False, False) is UNKNOWN
    # перебор: «нет основания» это False здесь и None в исходной функции. Неизвестная сумма не ограничена сверху, поэтому в наборе доопределений
    # неизвестного факта есть сумма 10**12, она выше любой заданной суммы другого факта
    def orig(value, accounting_value, document_value_with_vat):
        return I.free_property_income(value, None if accounting_value is False else accounting_value,
                                      None if document_value_with_vat is False else document_value_with_vat)
    small = (False, 0.0, 800_000.0, 1_160_000.0)
    total = unknown = 0
    for value, other in product((0.0, 1_000_000.0), small):
        n, u = _check(I.free_property_income_3vl, orig, {'value': value, 'document_value_with_vat': other},
                      {'accounting_value': small + (10.0 ** 12,)})
        total, unknown = total + n, unknown + u
        n, u = _check(I.free_property_income_3vl, orig, {'value': value, 'accounting_value': other},
                      {'document_value_with_vat': small + (10.0 ** 12,)})
        total, unknown = total + n, unknown + u
        assert I.free_property_income_3vl(value) is UNKNOWN
    assert total == 96 and unknown == 16     # UNKNOWN всегда, когда не задана хотя бы одна из двух сумм
