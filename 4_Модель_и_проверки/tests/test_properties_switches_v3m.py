"""В3-12 (исполнитель 7, 08.12.2026, запуск Haiku): свойства развилок, для которых в docs/v3/perekljuchateli.csv
стоит «файлов тестов 0» или «1»: вода без раздельного учёта (ndpi_min.water_tax, Р2-4-23), превышение налога при
снятии с учёта (nds/payment.excess_written_off_on_deregistration, Р-13), транзитная перевозка у нескольких перевозчиков
(zero_rate.intl_carrier_leg_is_international, Р3.5-10), аффинированное золото (zero_rate.refined_gold_is_zero_rate, Р-21).
Проверяются только соотношения между прочтениями (вариант Б не шире варианта А либо совпадает на общей области),
сами нормы и числа здесь не подтверждаются: развилки открыты, см. docs/razvilki.md."""
import itertools

import pytest

from nk.nds.payment import excess_written_off_on_deregistration
from nk.nds.zero_rate import intl_carrier_leg_is_international, refined_gold_is_zero_rate
from nk.subsoil.ndpi_min import WATER_MRP, MRP, water_tax


# --- Р2-4-23: вода без раздельного учёта (ст. 786 п. 3)

KINDS = list(WATER_MRP.keys())


def _subsets(items):
    for r in range(1, len(items) + 1):
        for combo in itertools.combinations(items, r):
            yield list(combo)


def test_вода_пример_из_докстринга_оба_прочтения():
    """Пример из докстринга water_tax: водоканал, 1 000 000 м3, виды 0,001 и 0,003 МРП.
    Вариант А: наибольшая ставка из таблицы п. 2 (1,000 МРП): 4 325 000 000 тг. Вариант Б: по видам, которые добываются: 12 975 000 тг."""
    vol = {'natural_monopoly': 1_000_000.0}
    kinds = ['natural_monopoly', 'general']
    a = water_tax(vol, separate_accounting=False, no_separate_reading='A', kinds_produced=kinds)
    b = water_tax(vol, separate_accounting=False, no_separate_reading='B', kinds_produced=kinds)
    assert a == pytest.approx(4_325_000_000.0)
    assert b == pytest.approx(12_975_000.0)
    assert a == pytest.approx(1_000_000 * WATER_MRP['other_loss'] * MRP)
    assert b == pytest.approx(1_000_000 * WATER_MRP['natural_monopoly'] * 3 * MRP)


@pytest.mark.parametrize('kinds', list(_subsets(KINDS)))
def test_вода_вариант_Б_не_выше_варианта_А(kinds):
    """При любом наборе добываемых видов вариант Б (максимум по добываемым) не больше варианта А (максимум по всей таблице)."""
    vol = {'general': 500_000.0}
    a = water_tax(vol, separate_accounting=False, no_separate_reading='A', kinds_produced=kinds)
    b = water_tax(vol, separate_accounting=False, no_separate_reading='B', kinds_produced=kinds)
    assert 0 <= b <= a + 1e-9


def test_вода_вариант_Б_совпадает_с_А_если_добывается_самый_дорогой_вид():
    """Если среди добываемых видов есть вид с наибольшей ставкой (потери сверх нормы или прочие потери), прочтения совпадают."""
    vol = {'other_loss': 10.0, 'general': 5.0}
    kinds = ['other_loss']
    a = water_tax(vol, separate_accounting=False, no_separate_reading='A', kinds_produced=kinds)
    b = water_tax(vol, separate_accounting=False, no_separate_reading='B', kinds_produced=kinds)
    assert a == pytest.approx(b)


def test_вода_вариант_Б_растёт_при_добавлении_вида():
    """Добавление вида в перечень добываемых не уменьшает налог по варианту Б (максимум по большему множеству)."""
    vol = {'general': 1_000.0}
    prev = -1.0
    chain = []
    for k in ['natural_monopoly', 'general', 'monopoly_loss_over_norm', 'other_loss']:
        chain.append(k)
        cur = water_tax(vol, separate_accounting=False, no_separate_reading='B', kinds_produced=list(chain))
        assert cur >= prev - 1e-9
        prev = cur


@pytest.mark.parametrize('reading', ['A', 'B'])
def test_вода_с_раздельным_учётом_прочтение_не_действует(reading):
    """С раздельным учётом (separate_accounting=True) налог считается по ставке каждого вида; прочтение без раздельного учёта не используется."""
    vol = {'general': 100.0, 'mineral_for_food_alcohol': 7.0}
    base = water_tax(vol, separate_accounting=True)
    assert water_tax(vol, separate_accounting=True, no_separate_reading=reading, kinds_produced=['general']) == pytest.approx(base)


# --- Р-13: превышение налога при снятии с учёта (ст. 510 п. 3)

@pytest.mark.parametrize('c,d', list(itertools.product([False, True], repeat=2)))
def test_превышение_списание_таблица_истинности(c, d):
    """Вариант А: списывается, если условия п. 2 ст. 496 не выполнены ИЛИ выполнены требования ст. 439; вариант Б: только при невыполнении ст. 496 п. 2.
    Прочтения расходятся ровно в одном случае: условия ст. 496 выполнены и требования ст. 439 выполнены (А: списать, Б: нет)."""
    a = excess_written_off_on_deregistration(c, d, reading='A')
    b = excess_written_off_on_deregistration(c, d, reading='B')
    assert a == ((not c) or d)
    assert b == (not c)
    assert (a != b) == (c and d)


@pytest.mark.parametrize('c,d', list(itertools.product([False, True], repeat=2)))
def test_превышение_вариант_Б_не_шире_варианта_А(c, d):
    """Вариант Б списывает не больше варианта А: если Б списывает, то и А списывает."""
    if excess_written_off_on_deregistration(c, d, reading='B'):
        assert excess_written_off_on_deregistration(c, d, reading='A')


def test_превышение_неизвестное_прочтение_вызывает_ошибку():
    """Прочтение вне набора 'A'/'B' отклоняется (ValueError), молчаливого выбора варианта нет."""
    with pytest.raises(ValueError):
        excess_written_off_on_deregistration(True, True, reading='C')


# --- Р3.5-10: международная перевозка у перевозчика при транзите (ст. 468 п. 1 пп. 2), прочтения A и B

@pytest.mark.parametrize('border,combo,carrier_in_combo,rail', list(itertools.product([False, True], repeat=4)))
def test_транзит_вариант_Б_не_уже_варианта_А(border, combo, carrier_in_combo, rail):
    """Вариант Б (транзит весь по нулевой ставке у каждого перевозчика) даёт «международная» везде, где даёт вариант А."""
    a = intl_carrier_leg_is_international(border, rail_ferry_or_water_combo=rail, carrier_in_combo=carrier_in_combo,
                                          transit=True, transit_reading='A')
    b = intl_carrier_leg_is_international(border, rail_ferry_or_water_combo=rail, carrier_in_combo=carrier_in_combo,
                                          transit=True, transit_reading='B')
    assert b is True
    assert (not a) or b


@pytest.mark.parametrize('border,combo,carrier_in_combo,rail', list(itertools.product([False, True], repeat=4)))
def test_без_транзита_прочтение_не_действует(border, combo, carrier_in_combo, rail):
    """Без транзита прочтение не влияет: результат совпадает у A и B."""
    a = intl_carrier_leg_is_international(border, rail_ferry_or_water_combo=rail, carrier_in_combo=carrier_in_combo,
                                          transit=False, transit_reading='A')
    b = intl_carrier_leg_is_international(border, rail_ferry_or_water_combo=rail, carrier_in_combo=carrier_in_combo,
                                          transit=False, transit_reading='B')
    assert a == b


def test_средний_перевозчик_транзита_вариант_А_не_международный():
    """Вариант А (буква п. 2): средний перевозчик транзитного груза не «до границы» и не ввозивший, не международный;
    вариант Б делает его международным."""
    assert intl_carrier_leg_is_international(False, transit=True, transit_reading='A') is False
    assert intl_carrier_leg_is_international(False, transit=True, transit_reading='B') is True


# --- Р-21: аффинированное золото, переработчик-собственник (ст. 472)

@pytest.mark.parametrize('producer,own_raw,nb,docs', list(itertools.product([False, True], repeat=4)))
def test_золото_вариант_Б_не_уже_варианта_А(producer, own_raw, nb, docs):
    """Вариант Б (переработчик-собственник тоже вправе) добавляет продавцов; никого из варианта А не исключает."""
    for refiner in (False, True):
        a = refined_gold_is_zero_rate(producer, own_raw, nb, docs_ok=docs, refiner_owner=refiner, reading='A')
        b = refined_gold_is_zero_rate(producer, own_raw, nb, docs_ok=docs, refiner_owner=refiner, reading='B')
        assert (not a) or b


def test_золото_прочтения_расходятся_только_для_переработчика_без_производства():
    """Прочтения различаются только если продавец не производитель, но переработчик-собственник, сырьё собственное, покупатель НБ, документы в порядке."""
    args = dict(own_raw_material=True, buyer_is_national_bank=True, docs_ok=True)
    assert refined_gold_is_zero_rate(False, refiner_owner=True, reading='A', **args) is False
    assert refined_gold_is_zero_rate(False, refiner_owner=True, reading='B', **args) is True
    # производитель: прочтение не влияет
    assert refined_gold_is_zero_rate(True, refiner_owner=False, reading='A', **args) is True
    assert refined_gold_is_zero_rate(True, refiner_owner=False, reading='B', **args) is True
    # без собственного сырья или без документов переработчик не помогает
    assert refined_gold_is_zero_rate(False, own_raw_material=False, buyer_is_national_bank=True, refiner_owner=True, reading='B') is False
    assert refined_gold_is_zero_rate(False, own_raw_material=True, buyer_is_national_bank=True, docs_ok=False, refiner_owner=True, reading='B') is False
