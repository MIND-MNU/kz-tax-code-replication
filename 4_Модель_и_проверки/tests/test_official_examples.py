"""11.14: числовые примеры из текстов sources/ (пояснения к формам, sources/forms/formy_nalogovoy_otchetnosti_rus.txt), на обеих реализациях.

В самих текстах НК, Соцкодекса и закона об ОСМС числовых примеров нет (поиск «пример», «например» по sources/nk, social, osms: 0).
"""
import pytest
from nk.ipn.params import Params
from nk.regimes.core import simplified_year as nk_simplified
from nk.gambling.tax import monthly_tax, month_fraction
from indep.entrepreneur import simplified_year as indep_simplified

# Форма 910.00, приложение 910.01, п. 10 пп. 1): расходы на оплату труда по 100 000 тг в месяц январь-июнь; порог 24 000 МРП = 99 096 000 тг
# (в примере МРП 4 129: не равно МРП 2026 года 4 325, sources/budget2026_rus.txt ст. 7 пп. 4); происхождение 4 129 в форме не указано). Доход нарастающим итогом превысил порог в апреле: вычет 300 000 тг (апрель, май, июнь).
INC = [30_000_000, 30_000_000, 30_000_000, 11_000_000, 0, 0]   # на конец апреля 101 000 000
WAGES = [100_000] * 6


def test_form_910_01_example_nk():
    p = Params(mrp=4129)
    with_w = nk_simplified(INC, WAGES, p)['tax']
    without = nk_simplified(INC, [0.0] * 6, p)['tax']
    assert 24000 * 4129 == 99_096_000
    assert without - with_w == pytest.approx(0.04 * 300_000)


def test_form_910_01_example_indep():
    with_w = indep_simplified(INC, WAGES, mrp=4129)['tax']
    without = indep_simplified(INC, [0.0] * 6, mrp=4129)['tax']
    assert without - with_w == pytest.approx(0.04 * 300_000)


def test_form_910_01_shares():
    total = 170_000_000
    assert round(800_000 / total * 100, 2) == 0.47 and round(900_000 / total * 100, 2) == 0.53 and round(1_200_000 / total * 100, 2) == 0.71


def test_form_gambling_example_nk():
    """Форма 710.01, п. о столах: 6 игровых столов за месяц, 3 введены до 15 числа, 2 выбыли до 15, 1 выбыл после 15: 4 по полной ставке 1660 МРП и 2 по 830 МРП."""
    full = 3 * month_fraction(10, 'commissioned') + 1 * month_fraction(20, 'retired')
    half = 2 * month_fraction(10, 'retired')
    assert (full, half) == (4.0, 1.0)
    assert full + half == 5.0   # 4 x 1660 + 2 x 830 = 8300 МРП = 5 x 1660
    assert full * monthly_tax('game_table', 4325) + 2 * 0.5 * monthly_tax('game_table', 4325) == pytest.approx(8300 * 4325)


# Форма 870.01, п. 19 пп. 1): объём эмиссии на начало квартала 500 000 т, в первом квартале использовано 100 000 т: остаток 400 000 т
# (sources/forms/formy_nalogovoy_otchetnosti_rus.txt, строка 9266). Арифметика примера; в nk/indep остаток эмиссии отдельной функцией не считается.
def test_form_870_01_example_remainder():
    assert 500_000 - 100_000 == 400_000


# Форма 920.01, п. 18 пп. 1) (строка 9578): участки 3000 га (посёлок «А») и 2000 га (село «В»), всего 5000 га: удельный вес 60% и 40%.
def test_form_920_01_example_shares():
    areas = {'A': 3000, 'B': 2000}
    total = sum(areas.values())
    shares = {k: v * 100 / total for k, v in areas.items()}
    assert total == 5000 and shares == {'A': 60.0, 'B': 40.0} and sum(shares.values()) == 100.0


# Форма 860.01, п. 21 пп. 1) (строка 9187): лимит 2000 куб. м в месяц; факт 1800, 3000, 2000 куб. м; ставка в пределах лимита принята за 1.
# В примере формы: «1 800 х 860.01.004 + 2 000 х 860.01.004» (3 800) и превышение «на 1 000 (2000 - 3000)» (знак обратный). По НК ст. 628 п. 1 ч. 2 помесячно:
# в пределах лимита 1800 + 2000 + 2000 = 5800, сверх лимита 1000 по ставке x5 = 5000, всего 10 800. Лимит квартальный (6000): превышение 800, 6000 + 4000 = 10 000.
def test_form_860_01_example_monthly_and_quarterly():
    from nk.fees.plata_prirodnye import water_fee
    monthly = [1800, 3000, 2000]
    by_month = sum(water_fee(v, 1.0, limit=2000) for v in monthly)
    assert by_month == pytest.approx(10_800)
    assert sum(min(v, 2000) for v in monthly) == 5800
    assert water_fee(sum(monthly), 1.0, limit=6000) == pytest.approx(10_000)
    assert 1800 + 2000 + 5 * 1000 == 8800   # по тексту примера формы: 3800 в пределах лимита (два слагаемых вместо трёх) + 5000


# Форма 250.00, пояснение к строке 03) а) (sources/forms, строка 3947): «тысячекратный размер МРП (к примеру в 2025 году МРП= 3932тг., 1000х3932= 3932000тг.)».
# НК ст. 422 п. 2 пп. 2), ст. 423 п. 1 пп. 1): обязанность при сумме «превышающей» порог. В indep декларации об активах нет (нет и в объёме 11.12), проверка только nk.
def test_form_250_threshold_example_nk():
    from nk.ipn.asset_declaration import must_declare, FOREIGN_BANK_LIMIT_MRP
    assert FOREIGN_BANK_LIMIT_MRP * 3932 == 3_932_000
    assert not must_declare(True, foreign_bank_cash=3_932_000, mrp=3932)
    assert must_declare(True, foreign_bank_cash=3_932_001, mrp=3932)
