"""Правки ядра, пачка p10: nk/fees/plata_misc.py, plata_prirodnye.py, sbory.py (платы за рекламу, майнинг, природные ресурсы; сбор за проезд).
Ожидаемые числа посчитаны по норме (формула в комментарии), а не вызовом той же функции. МРП 4 325."""
from datetime import date

import pytest

from nk.fees import plata_misc as PM
from nk.fees import plata_prirodnye as PP
from nk.fees import sbory as SB

M = 4325


# ---------- ad_monthly_fee: НК ст. 655 п. 3 ч. 2, 3 ----------
def test_ad_oblast_road_keeps_oblast_adjust():
    # ст. 655 п. 3 ч. 2: маслихат области корректирует ставки и в полосе отвода дорог областного значения: столбец 4, 2-5 кв. м: 3 МРП x (1 + 100%) = 6 МРП
    assert PM.ad_monthly_fee('2_5', 'oblast_city', M, 1.0, 'oblast', False, True) == 6 * M
    assert PM.ad_monthly_fee('2_5', 'oblast_city', M, 1.0, 'oblast', False, False) == 6 * M


def test_ad_district_road_no_adjust_kept():
    # районная дорога вне населённого пункта (столбец 5): права корректировать нет: 1 МРП; в райцентре +100%: 2 МРП (совпало, сохранение)
    assert PM.ad_monthly_fee('2_5', 'small', local_adjust=1.0, road_oblast_or_district=True) == M
    assert PM.ad_monthly_fee('2_5', 'small', local_adjust=1.0) == 2 * M


def test_ad_capital_adjust_levels():
    # ст. 655 п. 3 ч. 3: маслихат столицы, +100%: 5 x 2 = 10 МРП; маслихат области к столбцу «в столице» права не имеет (ч. 2)
    assert PM.ad_monthly_fee('2_5', 'cap', M, 1.0, 'cap') == 10 * M
    with pytest.raises(ValueError):
        PM.ad_monthly_fee('2_5', 'cap', M, 1.0, 'oblast')
    with pytest.raises(ValueError):
        PM.ad_monthly_fee('2_5', 'oblast_city', M, 1.0, 'cap')
    assert PM.ad_monthly_fee('2_5', 'cap') == 5 * M      # без поправки уровень не важен


# ---------- ad_is_payer: НК ст. 653 п. 1, ст. 654 п. 2 ----------
def test_ad_payer_subdivision_decision():
    # ст. 654 п. 2 ч. 2: решение 10.05.2026 вводится с 01.01.2027
    assert PM.ad_is_payer(False, False, False, None, 'B', subdivision_decision=date(2026, 5, 10), on_date=date(2027, 1, 1)) is True
    assert PM.ad_is_payer(False, False, False, None, 'B', subdivision_decision=date(2026, 5, 10), on_date=date(2026, 7, 1)) is False
    assert PM.ad_is_payer(False, False, False, None, 'B') is False       # решения нет: не плательщик (сохранение)
    with pytest.raises(ValueError):
        PM.ad_is_payer(False, False, subdivision_decision=date(2026, 5, 10))


def test_ad_payer_new_subdivision():
    # ст. 654 п. 2 ч. 3: вновь созданное 01.07.2026: со дня создания или с 01.01.2027
    kw = dict(subdivision_decision=date(2026, 7, 1), subdivision_created=date(2026, 7, 1))
    assert PM.ad_is_payer(False, False, on_date=date(2026, 7, 1), from_creation=True, **kw) is True
    assert PM.ad_is_payer(False, False, on_date=date(2026, 6, 30), from_creation=True, **kw) is False
    assert PM.ad_is_payer(False, False, on_date=date(2026, 7, 1), **kw) is False
    assert PM.ad_is_payer(False, False, on_date=date(2027, 1, 1), **kw) is True


def test_ad_payer_empty_board():
    # ст. 653 п. 1: плата за размещение; пустой щит: не плательщик
    assert PM.ad_is_payer(True, False, ad_placed=False) is False
    assert PM.ad_is_payer(True, False, ad_placed=True) is True
    assert PM.ad_is_payer(True, False) is True and PM.ad_is_payer(True, False, True) is False   # сохранение (п. 1, п. 3)


# ---------- mining_rate, mining_fee: НК ст. 657 п. 1, ст. 659 п. 1-3 ----------
def test_mining_switch_values():
    with pytest.raises(ValueError):
        PM.mining_rate(False, True, True, 'a', 'A')
    with pytest.raises(ValueError):
        PM.mining_rate(False, True, False, 'A', 'b')
    with pytest.raises(ValueError):
        PM.mining_fee(1000, False, True, True, 'C', 'A')
    with pytest.raises(ValueError):
        PM.mining_fee(1000, False, True, False, 'A', 'C')
    assert PM.mining_rate(False, True, True, 'A', 'A') == 25 and PM.mining_fee(1000, False, True, True, 'A', 'A') == 25_000   # сохранение


def test_mining_rate_split_signs():
    # ст. 659 п. 2 ч. 1: 1 тг: возобновляемая энергия собственных станций на территории РК, либо установка вне единой энергосистемы; иначе п. 1: 2 тг
    assert PM.mining_rate(renewable=True, own_station=True, in_rk=True) == 1
    assert PM.mining_rate(renewable=True, own_station=False, in_rk=True) == 2      # куплена у чужой станции
    assert PM.mining_rate(renewable=True, own_station=True, in_rk=False) == 2      # собственная станция за рубежом
    assert PM.mining_rate(renewable=False, offgrid=True) == 1                      # дизель вне единой системы
    assert PM.mining_rate(renewable=False, offgrid=False) == 2
    with pytest.raises(ValueError):
        PM.mining_rate(renewable=True)
    assert PM.mining_fee(1000, renewable=True, own_station=False, in_rk=True, offgrid=False) == 2000
    assert PM.mining_rate(True, True, True) == 1                                   # общий флаг: прежнее поведение


def test_mining_fee_other_use_and_no_meter():
    # ст. 657 п. 1: объект только энергия при майнинге: (1 000 - 400) x 2 = 1 200
    assert PM.mining_fee(1000, other_kwh=400) == 1200
    # ст. 659 п. 3: прибор неисправен: 10 кВт x 2 184 ч x 25 тг = 546 000
    assert PM.mining_fee(1000, True, False, False, 'A', 'A', max_power_kw=10, hours=2184) == 546_000
    assert PM.mining_fee(1000, True, False, False, 'A', 'A') == 25_000            # kwh уже расчётный
    assert PM.mining_fee(1000) == 2000                                             # сохранение


# ---------- _row, hunting_rate, hunting_fee: НК ст. 629 п. 2, ст. 625 п. 3, ст. 632 п. 1 ----------
def test_row_red_book_note():
    # ст. 629 п. 2 примечание «*»: строки 2.6, 2.7 не относятся к видам из Красной книги
    assert PP._row('hunting', '2.6')['vals'] == [0.020, 0.045]
    with pytest.raises(ValueError):
        PP._row('hunting', '2.6', red_book=True)
    assert PP._row('hunting', '2.8', red_book=True)['vals'] == [0.005, 0.01]     # без «*»: строка отдаётся (решает hunting_rate)


def test_hunting_rate_kind_and_exclusions():
    assert PP.hunting_rate('1.19', 'trade', 'amateur') == 4 and PP.hunting_rate('1.19', 'sport') == 5
    with pytest.raises(ValueError):
        PP.hunting_rate('1.19', 'fishing', 'amateur')
    with pytest.raises(ValueError):
        PP.hunting_rate('1.10', 'amateur', 'x')
    # строки «кроме ...»: исключённый подвид ставки не имеет; обычный вид: ставка таблицы
    for rid, v in (('1.21', 14), ('1.22', 2), ('1.24', 0.12), ('1.29', 0.45)):
        assert PP.hunting_rate(rid, 'amateur', 'amateur') == v
        with pytest.raises(ValueError):
            PP.hunting_rate(rid, 'amateur', 'amateur', excluded_subspecies=True)
    with pytest.raises(ValueError):
        PP.hunting_rate('1.19', 'amateur', excluded_subspecies=True)
    assert PP.hunting_rate('2.6', 'amateur', 'amateur') == 0.045 and PP.hunting_rate('2.7', 'trade', 'amateur') == 0.01
    for rid, kind in (('2.6', 'amateur'), ('2.7', 'trade'), ('1.19', 'amateur')):
        with pytest.raises(ValueError):
            PP.hunting_rate(rid, kind, 'amateur', red_book=True)


def test_hunting_fee_kind_red_book_stateless():
    assert PP.hunting_fee('1.19', 1, 'amateur', False, M, 'amateur') == 5 * M          # 21 625
    with pytest.raises(ValueError):
        PP.hunting_fee('1.19', 1, 'trad', False, M, 'amateur')
    assert PP.hunting_fee('2.6', 100, 'amateur', False, M, 'amateur') == pytest.approx(0.045 * 100 * M)   # 19 462,5
    with pytest.raises(ValueError):
        PP.hunting_fee('2.6', 100, 'amateur', False, M, 'amateur', red_book=True)
    # ст. 632 п. 1 ч. 2: иностранный гражданин 5 x 10 x 4 325 = 216 250; лицо без гражданства 5 x 4 325 = 21 625
    assert PP.hunting_fee('1.19', 1, 'amateur', True, M, 'amateur') == 216_250
    assert PP.hunting_fee('1.19', 1, 'amateur', True, M, 'amateur', stateless=True) == 21_625


# ---------- water_fee: НК ст. 625 п. 1, 2, ст. 627 п. 1 пп. 1), ст. 628 п. 1, ст. 631 п. 3 ----------
def test_water_fee_object_and_use():
    assert PP.water_fee(1000, 50.0, None, True) == 50_000                      # специальное, поверхностные: 1 000 x 50 (сохранение)
    assert PP.water_fee(1000, 50.0, None, True, special_use=False) == 0        # ст. 625 п. 2: общее водопользование
    assert PP.water_fee(1000, 50.0, None, True, surface=False) == 0            # ст. 625 п. 1 пп. 1): подземные воды


def test_water_fee_monthly_excess():
    # ст. 628 п. 1 ч. 2, ст. 631 п. 3: 1 200 x 50 + 100 x 50 x 5 = 85 000; превышения ни в одном месяце нет: 1 300 x 50 = 65 000
    assert PP.water_fee(1300, 50.0, 1400, True, monthly=[(600, 500), (700, 900)]) == 85_000
    assert PP.water_fee(1300, 50.0, 1400, True, monthly=[(600, 700), (700, 700)]) == 65_000
    assert PP.water_fee(1300, 50.0, 1400, True) == 65_000
    # форма 860.01: лимит 2 000 в месяц, факт 1 800, 3 000, 2 000: 5 800 + 1 000 x 5 = 10 800
    assert PP.water_fee(6800, 1.0, monthly=[(1800, 2000), (3000, 2000), (2000, 2000)]) == 10_800
    with pytest.raises(ValueError):
        PP.water_fee(1000, 1.0, monthly=[(600, 500)])


def test_water_fee_exempt_volumes():
    # ст. 627 п. 1 пп. 1): 1 000 - 200 (плотина) = 800 x 50 = 40 000
    assert PP.water_fee(1000, 50.0, None, True, exempt={'reservoir_accumulated': 200}) == 40_000
    # с превышением: забор 1 000, установлено 900 (превышение 100), исключено 200: within 700 x 50 + 100 x 250 = 60 000; excess 800 x 50 = 40 000
    assert PP.water_fee(1000, 50.0, 900, exempt={'reservoir_accumulated': 200}) == 60_000
    assert PP.water_fee(1000, 50.0, 900, exempt={'reservoir_accumulated': 200}, exempt_first='excess') == 40_000
    assert PP.water_fee(1000, 2.0, limit=800) == 800 * 2 + 200 * 10           # сохранение
    with pytest.raises(ValueError):
        PP.water_fee(1000, 2.0, exempt_first='x')


# ---------- tax_period: НК ст. 634, ст. 358 ----------
def test_tax_period_358():
    assert PP.tax_period() == 'ст. 358'                                                                   # сохранение
    assert PP.tax_period(2026) == (date(2026, 1, 1), date(2026, 12, 31), 0)                               # п. 1
    assert PP.tax_period(2026, created=date(2026, 4, 1)) == (date(2026, 4, 1), date(2026, 12, 31), 0)     # п. 2: со дня госрегистрации
    assert PP.tax_period(2026, liquidated=date(2026, 9, 30)) == (date(2026, 1, 1), date(2026, 9, 30), 0)  # п. 3
    assert PP.tax_period(2026, date(2026, 4, 1), date(2026, 9, 30)) == (date(2026, 4, 1), date(2026, 9, 30), 0)   # п. 4
    assert PP.tax_period(2026, simplified_months=3) == (date(2026, 1, 1), date(2026, 12, 31), 3)          # п. 5


# ---------- axle_fee: НК ст. 616 п. 3 пп. 1)-3) ----------
def test_axle_fee_50_boundary():
    # строка 5 «от 40,0 % до 50,0% включительно» и строка 6 «свыше 50,0%» не перекрываются: 50% в обоих вариантах 0,500 x 100 x 4 325 = 216 250
    assert SB.axle_fee(50, 100, M, 'older_group') == pytest.approx(216_250)
    assert SB.axle_fee(50, 100, M, 'younger_group') == pytest.approx(216_250)
    assert SB.axle_fee(50.5, 100, M, 'older_group') == pytest.approx(432_500)
    assert SB.axle_fee(40, 100, M, 'older_group') == pytest.approx(0.5 * 100 * M)      # 40: общая граница, старшая строка (Р2-8)
    assert SB.axle_fee(10, 100, M, 'older_group') == pytest.approx(6055)


def test_axle_fee_axles_mass_dimensions():
    # пп. 2) «за каждые перегруженные ... оси»: две оси по 15%: 2 x 0,014 x 100 x 4 325 = 12 110
    assert SB.axle_fee(15, 100, M, 'younger_group', axles=2) == pytest.approx(2 * 0.014 * 100 * M)
    assert SB.axle_fee(15, 100, M, 'younger_group') == pytest.approx(0.014 * 100 * M)           # 6 055, сохранение
    # пп. 1): + 0,005 x 2 т x 100 км x 4 325 = 4 325
    assert SB.axle_fee(15, 100, M, excess_t=2) == pytest.approx(0.014 * 100 * M + 0.005 * 2 * 100 * M)
    # пп. 3): высота 4,2 м: + 0,009 x 100 x 4 325 = 3 892,5
    dims = dict(height_m=4.2, width_m=2.5, extra_length_m=0)
    assert SB.axle_fee(15, 100, M, dimensions=dims) == pytest.approx(0.014 * 100 * M + 0.009 * 100 * M)
    assert SB.axle_fee(0, 100, M, excess_t=2) == pytest.approx(0.005 * 2 * 100 * M)
