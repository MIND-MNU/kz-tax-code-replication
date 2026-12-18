"""М-1 часть 60 (обязательный список аудитора 5, таблица ipn, строки 1-6): «неизвестно» в удержании с дивидендов по депозитарным распискам (НК ст. 354),
первоначальной стоимости имущества (ст. 383 п. 3-8, ст. 384 п. 5-6, ст. 385 п. 5), расходах на обучение без командировки (ст. 366 пп. 17)),
доходе от распределения имущества (ст. 13 п. 4)."""
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.ipn import agent_source as A, gains as G, non_income as N, other as O

TF = (True, False)
SUMS = (None, 0.0, 400_000.0, 1_000_000.0)      # None: установлено, что основания (документа, стоимости) нет


def _check(fn3, fn, fixed: dict, facts: dict):
    """Полный перебор: каждый факт задан одним из своих значений или UNKNOWN. Вариант _3vl обязан дать известный исход тогда и только тогда, когда
    исходная функция даёт один исход на всех доопределениях незаданных фактов, и этот исход обязан совпасть."""
    names = list(facts)
    n = 0
    for vals in product(*[facts[k] + (UNKNOWN,) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN]
        outs = set()
        for comp in product(*[facts[k] for k in unknown]):
            outs.add(fn(**fixed, **dict(given, **dict(zip(unknown, comp)))))
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and got == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
        n += 1
    return n


def test_354_dr_dividend_unknown_part60():
    # НК ст. 354 п. 1: «имеет право не облагать ... в случаях и порядке, которые предусмотрены настоящим Кодексом, или применить ... ставку ... подпунктом 1) статьи 363»
    assert A.dr_dividend_withheld_3vl(1_000_000, True) is UNKNOWN                      # исходная функция дала бы 100 000
    assert A.dr_dividend_withheld_3vl(1_000_000, True, exempt=False) == pytest.approx(100_000)
    assert A.dr_dividend_withheld_3vl(1_000_000, True, exempt=True) == 0.0
    assert A.dr_dividend_withheld_3vl(1_000_000, False) == pytest.approx(150_000)      # п. 3: ст. 682, освобождение не влияет
    assert A.dr_dividend_withheld_3vl(1_000_000) is UNKNOWN                            # не задано и применение п. 1
    assert A.dr_dividend_withheld_3vl(1_000_000, exempt=True) is UNKNOWN               # 0 или 150 000
    assert A.dr_dividend_withheld_3vl(0.0) == 0.0
    n = 0
    for div, duty, rv in product((0.0, 1_000_000.0), TF, ('p1', 'p3')):
        n += _check(A.dr_dividend_withheld_3vl, A.dr_dividend_withheld, {'div': div, 'applies_as_duty': duty, 'rate_variant': rv},
                    {'agent_applies_p1': TF, 'exempt': TF})
    assert n == 72


def test_383_384_385_gift_cost_unknown_part60():
    # НК ст. 383 п. 5: «Определение первоначальной стоимости имущества, полученного безвозмездно, осуществляется последовательно в порядке расположения подпунктов»
    assert G.gift_cost_3vl('vehicle') is UNKNOWN                                       # исходная функция дала бы 0
    assert G.gift_cost_3vl('vehicle', None, None) == 0.0                               # ст. 384 п. 5 пп. 3): нулевая стоимость во всех остальных случаях
    assert G.gift_cost_3vl('gold', 700_000.0) == 700_000.0                             # пп. 1) установлен: остальное не нужно
    assert G.gift_cost_3vl('real_estate', None, UNKNOWN, 5_000_000.0) is UNKNOWN       # наследование не установлено, а оно идёт раньше оценочной стоимости
    assert G.gift_cost_3vl('real_estate', None, None, 5_000_000.0) == 5_000_000.0
    assert G.gift_cost_3vl('vehicle', None, None, UNKNOWN, UNKNOWN) == 0.0             # оценочная и кадастровая стоимость к транспорту не относятся
    assert G.gift_cost_3vl('land', None, None, UNKNOWN, 3_000_000.0) == 3_000_000.0
    n = 0
    for kind in ('real_estate', 'land', 'vehicle', 'gold'):
        n += _check(G.gift_cost_3vl, G.gift_cost, {'kind': kind},
                    {'previously_taxed': SUMS, 'market_inherited': SUMS, 'assessed': SUMS, 'cadastre': SUMS})
    assert n == 4 * 5 ** 4


def test_383_real_estate_cost_unknown_part60():
    # НК ст. 383 п. 3: «Если иное не установлено пунктами 4 - 6 ... документально подтвержденная ... цена (стоимость) приобретения»; п. 6, п. 7: ноль
    assert G.real_estate_cost_3vl(20_000_000.0) is UNKNOWN                             # исходная функция дала бы 20 000 000
    assert G.real_estate_cost_3vl(20_000_000.0, None, False, special_case=None) == 20_000_000.0
    assert G.real_estate_cost_3vl(20_000_000.0, 35_000_000.0, False, special_case=2) == 35_000_000.0     # пример из исходной функции: ИЖС, пп. 2) п. 4
    assert G.real_estate_cost_3vl(20_000_000.0, 35_000_000.0, False) is UNKNOWN        # случай п. 4 не установлен: 20 или 35 млн
    assert G.real_estate_cost_3vl(20_000_000.0, 20_000_000.0, False) == 20_000_000.0   # оба порядка дают одну сумму
    assert G.real_estate_cost_3vl(preferential_jurisdiction=True) == 0.0               # п. 6: остальное не нужно
    assert G.real_estate_cost_3vl(None, None, special_case=None) == 0.0                # п. 7 и п. 6 дают ноль при любой юрисдикции
    assert G.real_estate_cost_3vl(None, None) == 0.0                                   # сумм нет: случай п. 4 не важен
    assert G.real_estate_cost_3vl(UNKNOWN, 5_000_000.0, False, special_case=4) is UNKNOWN   # пп. 4) только при отсутствии документов, а они не установлены
    assert G.real_estate_cost_3vl(UNKNOWN, 5_000_000.0, False, special_case=5) == 5_000_000.0   # цена ДДУ идёт раньше документов
    assert G.real_estate_cost_3vl(UNKNOWN, UNKNOWN, UNKNOWN, area_share=0.0) == 0.0
    n = 0
    for share in (1.0, 0.5, 0.0):
        n += _check(G.real_estate_cost_3vl, G.real_estate_cost, {'area_share': share},
                    {'documented': SUMS, 'fallback': SUMS, 'preferential_jurisdiction': TF, 'special_case': (None, 1, 4, 7)})
    assert n == 3 * 5 * 5 * 3 * 5


def test_384_vehicle_import_cost_unknown_part60():
    # НК ст. 384 п. 6 пп. 3): «таможенных и утилизационных платежей в случае ввоза транспортных средств с территории государства, не являющегося членом ЕАЭС»
    assert G.vehicle_import_cost_3vl(5_000_000, 800_000, 600_000) is UNKNOWN           # исходная функция дала бы 5 800 000
    assert G.vehicle_import_cost_3vl(5_000_000, 800_000, 600_000, from_eaeu=True) == 5_800_000
    assert G.vehicle_import_cost_3vl(5_000_000, 800_000, 600_000, from_eaeu=False) == 6_400_000
    assert G.vehicle_import_cost_3vl(5_000_000, 800_000) == 5_800_000                  # платежей нет: страна ввоза не важна
    for customs in (0.0, 600_000.0):
        _check(G.vehicle_import_cost_3vl, G.vehicle_import_cost, {'purchase': 5_000_000.0, 'vat_excise': 800_000.0, 'customs': customs}, {'from_eaeu': TF})


def test_366_training_unknown_part60():
    # НК ст. 366 пп. 17): 6 МРП за день в пределах РК, 8 МРП за пределами РК; МРП 4 325: за 3 дня 77 850 и 103 800
    assert N.training_no_trip_taxable_3vl(100_000, 3, related_to_activity=True) is UNKNOWN      # 22 150 или 0; исходная функция дала бы 22 150
    assert N.training_no_trip_taxable_3vl(100_000, 3, abroad=False, related_to_activity=True) == pytest.approx(22_150)
    assert N.training_no_trip_taxable_3vl(100_000, 3, abroad=True, related_to_activity=True) == 0.0
    assert N.training_no_trip_taxable_3vl(50_000, 3, related_to_activity=True) == 0.0           # ниже обоих пределов
    assert N.training_no_trip_taxable_3vl(50_000, 3) is UNKNOWN                                 # связь с деятельностью не задана: 0 или 50 000
    assert N.training_no_trip_taxable_3vl(50_000, 3, related_to_activity=False, tuition_paid=200_000) == 250_000   # вся сумма доход при любом месте и норме
    assert N.training_no_trip_taxable_3vl(50_000, 3, lodging_paid=30_000, abroad=False, related_to_activity=True) is UNKNOWN   # нормы проживания нет в sources
    assert N.training_no_trip_taxable_3vl(50_000, 3, lodging_paid=30_000, lodging_norm_per_day=8_000, abroad=False, related_to_activity=True) == 6_000
    assert N.training_no_trip_taxable_3vl(0.0, 0, related_to_activity=True) == 0.0
    n = 0
    for cash, days, lodging in product((0.0, 50_000.0, 100_000.0, 150_000.0), (0, 3), (0.0, 30_000.0)):
        n += _check(N.training_no_trip_taxable_3vl, N.training_no_trip_taxable,
                    {'cash_paid': cash, 'days': days, 'lodging_paid': lodging, 'tuition_paid': 200_000.0, 'travel_paid': 10_000.0},
                    {'lodging_norm_per_day': (0.0, 8_000.0, 10.0 ** 9), 'abroad': TF, 'related_to_activity': TF})
    assert n == 16 * 4 * 3 * 3


def test_13_distribution_dividend_unknown_part60():
    # НК ст. 13 п. 4: Д = Сп - Су; для доли «но не более первоначальной стоимости такой доли участия»
    assert O.distribution_dividend_3vl(10_000_000, 1_000_000, 'shares') == 9_000_000
    assert O.distribution_dividend_3vl(10_000_000, 1_000_000) is UNKNOWN               # вид участия не задан; исходная функция дала бы 9 000 000 (акции)
    assert O.distribution_dividend_3vl(10_000_000, 1_000_000, 'stake') is UNKNOWN      # первоначальная стоимость доли не задана: от 9 до 10 млн
    assert O.distribution_dividend_3vl(10_000_000, 1_000_000, 'stake', original_cost=400_000) == 9_600_000
    assert O.distribution_dividend_3vl(10_000_000, 1_000_000, 'stake', original_cost=None) == 9_000_000
    with pytest.raises(ValueError):                                                    # К-1.10 (исполнитель 15): исходная функция без первоначальной стоимости доли числа не даёт
        O.distribution_dividend(10_000_000, 1_000_000, 'stake')
    assert O.distribution_dividend_3vl(10_000_000, 1_000_000, 'stake', original_cost=1_000_000) == O.distribution_dividend(10_000_000, 1_000_000, 'stake', original_cost=1_000_000)
    assert O.distribution_dividend_3vl(10_000_000, 1_000_000, 'advocate', advocate_transferred=2_000_000) == 8_000_000   # для адвоката доля не нужна
    assert O.distribution_dividend_3vl(0.0, 1_000_000) == 0.0                          # распределять нечего: вид участия не важен
    assert O.distribution_dividend_3vl(10_000_000, 0.0, 'stake') == 10_000_000         # капитала на долю нет: предел не важен
    with pytest.raises(ValueError):
        O.distribution_dividend_3vl(1.0, 1.0, 'bond')
    n = 0
    for book, paid, extra, adv in product((0.0, 1_000_000.0, 10_000_000.0), (0.0, 1_000_000.0), (0.0, 500_000.0), (0.0, 1_000_000.0, 1_500_000.0)):
        n += _check(O.distribution_dividend_3vl, O.distribution_dividend,
                    {'book_value': book, 'paid_capital': paid, 'extra_paid_capital': extra, 'additional_contributions': extra, 'advocate_transferred': adv},
                    {'kind': ('shares', 'stake', 'advocate'), 'original_cost': (float('inf'), 0.0, 400_000.0, 10.0 ** 12)})    # К-1.10: «предел не связывает» это бесконечность: исходная функция без первоначальной стоимости доли отвечает ValueError
    assert n == 36 * 4 * 5
