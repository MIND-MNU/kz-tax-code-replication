"""В3-12 (исполнитель 7, 08.12.2026, Haiku-запуск): свойства развилок kpn2/provisions (прощение задолженности банком
Р2-3-13, бывший банк Р2-3-19) и kpn/reduction_337 (сроки ст. 848 п. 2, Р-18). Проверяются соотношения между прочтениями
и пример из докстринга; нормы и даты здесь не подтверждаются, развилки открыты (docs/razvilki.md)."""
import itertools

import pytest

from nk.kpn.reduction_337 import sunset_active
from nk.kpn2.provisions import FORGIVENESS_RATIO_BANK, FORMER_BANK_UNTIL, forgiveness_pp8_pp9, former_bank_forgiveness_not_income

GRID = [0.0, 1.0, 5_000.0, 10_000.0, 20_000.0, 500_000.0]


# --- Р2-3-13: прощение безнадёжной задолженности, пределы пп. 8) и 9) ст. 320 п. 2

def test_прощение_пример_из_докстринга():
    """Организация п. 3 ст. 323, база 100 000 по каждому подпункту, прощено 8 000 (пп. 8)) и 7 000 (пп. 9)):
    вариант А: необлагаемо 15 000, доход 0; вариант Б: необлагаемо 10 000, доход 5 000."""
    a = forgiveness_pp8_pp9(8000, 7000, 100_000, 100_000, 'A')
    b = forgiveness_pp8_pp9(8000, 7000, 100_000, 100_000, 'B')
    assert a == {'not_income': 15_000, 'excess': 0}
    assert b['not_income'] == pytest.approx(10_000) and b['excess'] == pytest.approx(5_000)


@pytest.mark.parametrize('f8,f9,b8,b9', list(itertools.product(GRID, repeat=4)))
def test_прощение_сохранение_суммы_в_обоих_прочтениях(f8, f9, b8, b9):
    """Прощённая сумма делится без остатка: необлагаемое + доход = прощено; обе части неотрицательны; необлагаемое не больше прощённого."""
    for reading in ('A', 'B'):
        r = forgiveness_pp8_pp9(f8, f9, b8, b9, reading)
        assert r['not_income'] >= -1e-9 and r['excess'] >= -1e-9
        assert r['not_income'] + r['excess'] == pytest.approx(f8 + f9)
        assert r['not_income'] <= f8 + f9 + 1e-9


@pytest.mark.parametrize('f8,f9,b8,b9', list(itertools.product(GRID, repeat=4)))
def test_прощение_вариант_Б_не_выше_предела_по_пп_8(f8, f9, b8, b9):
    """Вариант Б: необлагаемое не больше предела 0,1 от базы пп. 8) на всё прощённое. Вариант А: не больше суммы двух пределов."""
    b = forgiveness_pp8_pp9(f8, f9, b8, b9, 'B')['not_income']
    a = forgiveness_pp8_pp9(f8, f9, b8, b9, 'A')['not_income']
    assert b <= FORGIVENESS_RATIO_BANK * max(b8, 0.0) + 1e-9
    assert a <= FORGIVENESS_RATIO_BANK * (max(b8, 0.0) + max(b9, 0.0)) + 1e-9


@pytest.mark.parametrize('f8,b8,b9', list(itertools.product(GRID, repeat=3)))
def test_прощение_без_пп_9_прочтения_совпадают(f8, b8, b9):
    """Если прощения по пп. 9) нет, оба прочтения дают одно и то же необлагаемое (предел только пп. 8))."""
    a = forgiveness_pp8_pp9(f8, 0.0, b8, b9, 'A')
    b = forgiveness_pp8_pp9(f8, 0.0, b8, b9, 'B')
    assert a['not_income'] == pytest.approx(b['not_income'])


def test_прощение_отрицательные_суммы_зажимаются_нулём():
    """Отрицательное прощение или база трактуются как ноль (поведение кода, pin)."""
    r = forgiveness_pp8_pp9(-5_000, 7_000, -100, 100_000, 'A')
    assert r['not_income'] == pytest.approx(min(7_000, FORGIVENESS_RATIO_BANK * 100_000))
    assert r['excess'] == pytest.approx(7_000 - r['not_income'])


# --- Р2-3-19: бывший банк, прощение долга (ст. 320 п. 4)

def test_бывший_банк_пример_из_докстринга():
    """Бывший банк прощает 1 000 000 основного долга по кредиту 2015 года (выдан после 01.10.2009): вариант А дохода нет, вариант Б доход (условия не выполнены)."""
    cond = {'in_list_2019': True, 'within_list_amount': True, 'has_required_document': True,
            'credit_bureau': True, 'primary_doc': True, 'credit_register': True, 'not_insider': True,
            'issued_before_2009_10_01': False}
    assert former_bank_forgiveness_not_income(cond, 2026, 'A', 'principal') is True
    assert former_bank_forgiveness_not_income(cond, 2026, 'B', 'principal') is False


@pytest.mark.parametrize('kind', ['principal', 'interest_after_2012', 'related'])   # было и 'other': по норме иной долг пунктом 4 не охвачен, теперь ValueError (ст. 320 п. 4)
def test_бывший_банк_вариант_Б_не_шире_варианта_А(kind):
    """Если освобождение есть по варианту Б (все условия), то есть и по варианту А."""
    keys = ('issued_before_2009_10_01', 'in_list_2019', 'within_list_amount', 'has_required_document',
            'credit_bureau', 'primary_doc', 'credit_register', 'not_insider')
    full = {k: True for k in keys}
    for year in (2026, 2029, FORMER_BANK_UNTIL, FORMER_BANK_UNTIL + 1):
        if former_bank_forgiveness_not_income(full, year, 'B', kind):
            assert former_bank_forgiveness_not_income(full, year, 'A', kind)


def test_бывший_банк_вариант_А_для_прочих_видов_долга_как_Б():
    """Вариант А освобождает только основной долг, вознаграждение после 31.12.2012 и связанную задолженность; для других видов поведение как у Б."""
    keys = ('issued_before_2009_10_01', 'in_list_2019', 'within_list_amount', 'has_required_document',
            'credit_bureau', 'primary_doc', 'credit_register', 'not_insider')
    empty = {}
    full = {k: True for k in keys}
    # было: для 'other' А и Б давали False (пусто) и True (все условия); по норме п. 4 охватывает только основной долг, вознаграждение после 31.12.2012
    # и связанную задолженность (ст. 320 п. 4), значение вне перечня теперь ValueError при обоих чтениях
    for reading in ('A', 'B'):
        for cond in (empty, full):
            with pytest.raises(ValueError):
                former_bank_forgiveness_not_income(cond, 2026, reading, 'other')


@pytest.mark.parametrize('reading', ['A', 'B'])
def test_бывший_банк_срок_действия_до_2030(reading):
    """Освобождение действует до FORMER_BANK_UNTIL (01.01.2030, ст. 848 п. 2 пп. 4)): в 2030 году не действует ни при одном прочтении."""
    full = {k: True for k in ('issued_before_2009_10_01', 'in_list_2019', 'within_list_amount', 'has_required_document',
                              'credit_bureau', 'primary_doc', 'credit_register', 'not_insider')}
    assert FORMER_BANK_UNTIL == 2030
    assert former_bank_forgiveness_not_income(full, 2029, reading, 'principal') is True
    assert former_bank_forgiveness_not_income(full, 2030, reading, 'principal') is False


# --- Р-18: действие нормы ст. 337 п. 2 (ст. 848 п. 2)

# было (2025, True, True), по норме (2025, False, False): кодекс вводится в действие с 1 января 2026 года (ст. 848 п. 1)
@pytest.mark.parametrize('year,a,b', [(2025, False, False), (2026, True, True), (2027, False, True),
                                      (2028, False, True), (2029, False, False), (2030, False, False)])
def test_сроки_пп13_по_вариантам(year, a, b):
    """Пп. 13) ч. 1 ст. 337 п. 2: вариант А до 01.01.2027, вариант Б до 01.01.2029 (ст. 848 п. 2 пп. 3))."""
    assert sunset_active('sub13', year, 'A') is a
    assert sunset_active('sub13', year, 'B') is b


@pytest.mark.parametrize('year', range(2026, 2034))
def test_сроки_часть_третья_не_зависит_от_прочтения(year):
    """Часть третья (правило 50% по ГЦБ): прочтение не влияет (ст. 252 п. 4), действует до 01.01.2031."""
    assert sunset_active('part3', year, 'A') is sunset_active('part3', year, 'B')
    assert sunset_active('part3', year, 'A') is (year < 2031)


def test_сроки_вариант_Б_не_короче_варианта_А_для_пп13():
    """Вариант Б продлевает норму до 01.01.2029 при варианте А до 01.01.2027: если А действует, то и Б действует."""
    for year in range(2020, 2040):
        if sunset_active('sub13', year, 'A'):
            assert sunset_active('sub13', year, 'B')


def test_сроки_неизвестный_пункт_вызывает_ошибку():
    with pytest.raises(ValueError):
        sunset_active('sub99', 2026, 'A')
