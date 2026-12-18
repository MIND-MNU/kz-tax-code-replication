"""В3-12 (исполнитель 7, запуск 8 от 08.12.2026, второй блок): свойства развилок, которых не было в docs/v3/svoystva.md
по имени функции.

- nk/nds/zero_rate.py::aircraft_fuel_is_zero_rate, reading A/B (Р-20, НК ст. 469 п. 1 и п. 3): вариант Б при форс-мажоре
  не требует документа пп. 1) п. 3. Свойства: вариант Б не строже варианта А; вне форс-мажора варианты совпадают;
  без признаков (продавец, иностранная авиакомпания, международный рейс) ставки нет ни в одном варианте.
- nk/ipn/ip_income.py::claim_assignment_gain, variant A/B (Р-10, НК ст. 391 п. 1): вариант Б ограничивает вычитаемое
  стоимостью приобретения, вариант А ограничивает доход. Свойства: оба неотрицательны и не больше цены уступки;
  вариант Б не меньше варианта А; без стоимости приобретения варианты совпадают; вариант Б не растёт с размером требования.

Тесты проверяют только свойства кода. Какой вариант верен по норме, решает аудит (docs/razvilki.md, Р-10, Р-20).
"""
import pytest
from hypothesis import given, settings, strategies as st, assume

from nk.nds.zero_rate import aircraft_fuel_is_zero_rate
from nk.ipn.ip_income import claim_assignment_gain


SETTINGS = settings(max_examples=300, deadline=None)

SELLERS = st.sampled_from(['airport', 'ground_handler', 'retail_fuel', 'producer', 'trader'])
DOC_KINDS = ['contract', 'request', 'fuel_order', 'payment_doc', 'aviation_conclusion']
docs_strategy = st.one_of(st.none(), st.frozensets(st.sampled_from(DOC_KINDS)))
money = st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)


@SETTINGS
@given(seller=SELLERS, foreign=st.booleans(), intl=st.booleans(), docs=docs_strategy,
       regular=st.booleans(), fm=st.booleans(), no_customs=st.booleans())
def test_авиатопливо_вариант_б_не_строже_варианта_а(seller, foreign, intl, docs, regular, fm, no_customs):
    """Р-20: если вариант А даёт нулевую ставку, вариант Б её тоже даёт (Б освобождает от документа только при форс-мажоре)."""
    a = aircraft_fuel_is_zero_rate(seller, foreign, intl, docs, regular, fm, no_customs, reading='A')
    b = aircraft_fuel_is_zero_rate(seller, foreign, intl, docs, regular, fm, no_customs, reading='B')
    if a:
        assert b


@SETTINGS
@given(seller=SELLERS, foreign=st.booleans(), intl=st.booleans(), docs=docs_strategy,
       regular=st.booleans(), no_customs=st.booleans())
def test_авиатопливо_варианты_совпадают_вне_форс_мажора(seller, foreign, intl, docs, regular, no_customs):
    """Вне форс-мажора варианты А и Б дают одно и то же решение."""
    a = aircraft_fuel_is_zero_rate(seller, foreign, intl, docs, regular, False, no_customs, reading='A')
    b = aircraft_fuel_is_zero_rate(seller, foreign, intl, docs, regular, False, no_customs, reading='B')
    assert a == b


@SETTINGS
@given(seller=SELLERS, foreign=st.booleans(), intl=st.booleans(), docs=docs_strategy,
       regular=st.booleans(), fm=st.booleans(), no_customs=st.booleans(), reading=st.sampled_from(['A', 'B']))
def test_авиатопливо_без_признаков_нет_ставки(seller, foreign, intl, docs, regular, fm, no_customs, reading):
    """Ставка 0% только для перечисленных продавцов, иностранной авиакомпании и международного рейса (ст. 469 п. 1)."""
    gate_ok = seller in ('airport', 'ground_handler', 'retail_fuel') and foreign and intl
    if not gate_ok:
        assert aircraft_fuel_is_zero_rate(seller, foreign, intl, docs, regular, fm, no_customs, reading=reading) is False


def test_авиатопливо_пример_форс_мажор_без_договора():
    """Форс-мажор, есть только документы пп. 2)-3) (заказ с отметкой таможни и платёжка), договора нет:
    вариант А не даёт ставки, вариант Б даёт (документ пп. 1) не нужен при форс-мажоре)."""
    docs = frozenset({'fuel_order', 'payment_doc'})
    assert aircraft_fuel_is_zero_rate('airport', True, True, docs, True, True, False, reading='A') is False
    assert aircraft_fuel_is_zero_rate('airport', True, True, docs, True, True, False, reading='B') is True


# --- claim_assignment_gain, variant ---

@SETTINGS
@given(price=money, claim=money, acquired=money, variant=st.sampled_from(['A', 'B']))
def test_уступка_требования_доход_неотрицателен_и_не_больше_цены(price, claim, acquired, variant):
    out = claim_assignment_gain(price, claim, acquired, variant)
    assert 0.0 <= out <= price + 1e-9


@SETTINGS
@given(price=money, claim=money, acquired=money)
def test_уступка_требования_вариант_б_не_меньше_варианта_а(price, claim, acquired):
    """Вариант Б вычитает меньшее из двух (требование или стоимость приобретения), поэтому доход не меньше варианта А."""
    a = claim_assignment_gain(price, claim, acquired, 'A')
    b = claim_assignment_gain(price, claim, acquired, 'B')
    assert b + 1e-9 >= a


@SETTINGS
@given(price=money, claim=money, variant=st.sampled_from(['A', 'B']))
def test_уступка_требования_без_стоимости_приобретения_варианты_совпадают(price, claim, variant):
    assert claim_assignment_gain(price, claim, None, variant) == pytest.approx(max(price - claim, 0.0))
    assert claim_assignment_gain(price, claim, None, 'A') == claim_assignment_gain(price, claim, None, 'B')


@SETTINGS
@given(price=money, claim1=money, claim2=money, acquired=money)
def test_уступка_требования_вариант_б_не_растёт_с_размером_требования(price, claim1, claim2, acquired):
    """Вариант Б: чем больше требование на дату уступки, тем меньше доход (вычитаемое растёт, но не выше стоимости приобретения)."""
    assume(claim1 <= claim2)
    assert claim_assignment_gain(price, claim2, acquired, 'B') <= claim_assignment_gain(price, claim1, acquired, 'B') + 1e-9


@SETTINGS
@given(price=money, claim=money, acquired=money)
def test_уступка_требования_вариант_а_не_выше_стоимости_приобретения(price, claim, acquired):
    """Вариант А ограничивает доход стоимостью приобретения."""
    assert claim_assignment_gain(price, claim, acquired, 'A') <= acquired + 1e-9
