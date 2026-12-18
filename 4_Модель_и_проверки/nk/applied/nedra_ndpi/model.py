"""12.16: база НДПИ и рентный налог на экспорт (подраздел 9.9 статьи).

Модуль только собирает готовые функции ядра (nk/subsoil/ndpi_hc.py, ndpi_min.py, rent_export.py, royalty.py) в расчёт
нагрузки на одну и ту же тонну нефти и хромового концентрата. Ядро не меняется. Чего в ядре нет (прочтение А исключения
ст. 746 по происхождению объёма, прочтение Б базы хромового концентрата), считается здесь со ссылкой на норму.
Внешние числа: docs/v4/nedra_ndpi/istochniki.csv; допущения: docs/v4/nedra_ndpi/dopushcheniya.csv (коды 16-1 ... 16-6)."""
from typing import Optional

from nk.subsoil import ndpi_hc, ndpi_min, rent_export, royalty
from nk.kpn.rates import RATE_OTHER

# Внешние данные (istochniki.csv)
BRENT_2025 = 69.14       # EIA, Europe Brent Spot Price FOB, среднее за 2025 год, долл. за баррель
BRENT_2024 = 80.52       # то же за 2024 год
FX = 456.93              # НБРК, официальный курс тенге за доллар по итогам ноября 2026
CHROME_PRICE = 290.0     # USGS MCS 2026, хромитовая руда (gross weight), долл. за тонну, 2025e
# Допущения (dopushcheniya.csv)
K_BBL = 7.3              # 16-1: баррелей в тонне (как F-17 в nk/applied/intl/fari.py), диапазон 7,0-7,5
CHROME_COST = 150.0      # 16-2: производственная себестоимость добычи и обогащения, долл. за тонну концентрата, 100-220
CHROME_YIELD = 0.5       # 16-3: выход концентрата из руды (тонн концентрата на тонну руды), 0,35-1,0
CHROME_T = 1_000_000.0   # 16-4: концентрата в год, тонн, 0,1-3 млн
SIZES = (200_000, 1_500_000, 12_000_000)   # 16-5: годовая добыча нефти по контракту, тонн (три строки шкал ст. 778)
EXPORT_T = 1_000_000.0   # 16-6: экспорт за год, тонн (масштаб примера; выводы в долях не зависят)


def oil_value(tonnes: float, price: float, k: float = K_BBL, fx: float = FX) -> float:
    """НК ст. 776 п. 2, 3; ст. 748 п. 1: стоимость = объём (т) x коэффициент баррелизации x мировая цена (долл./барр.) x средний курс."""
    return tonnes * k * price * fx


def ndpi_export_oil(tonnes: float, price: float, annual_tonnes: float, year: int, mode: str = 'ceil', k: float = K_BBL, fx: float = FX) -> float:
    """НДПИ на экспортируемую (товарную) нефть: НК ст. 774 п. 2 пп. 9), ст. 776 п. 2-3, ст. 778 п. 1 пп. 1) (2026) и пп. 2) (с 2027).
    Ядро: ndpi_hc.split_volume, value_of_parts, ndpi_oil. Цена между столбцами таблицы 2027 года: mode (развилка Р2-4-11)."""
    parts = ndpi_hc.split_volume(total=tonnes)
    values = ndpi_hc.value_of_parts(parts, world_price_per_unit=price * k * fx)
    return ndpi_hc.ndpi_oil(values, annual_tonnes, year, price_usd_bbl=price, mode=mode)


def rent_taxable(exported: float, year: int, producer: str, channel: str, reading_746: str = 'A') -> float:
    """Облагаемый рентным налогом объём (НК ст. 746 ч. 1 абз. 2-3, ст. 835, ст. 747 ч. 1).
    producer: 'ndpi' (недропользователь - плательщик НДПИ по углеводородам), 'ant' (плательщик АНН), 'none' (нефть не из исключённых
    объёмов, например добыта за рубежом). channel: 'direct' (экспортирует сам недропользователь), 'trader' (покупатель-экспортёр).
    reading_746 (развилка Р4.16-1): 'A' исключение по происхождению объёма: «объемов экспорта ..., добытых: ... недропользователями,
    являющимися плательщиками» (ст. 746, строки 2 и 6), кто бы ни экспортировал; 'B' исключение только для экспорта собственной
    добычи (так считает ядро: rent_export.taxable_volume берёт признаки экспортёра). Для 'direct' прочтения совпадают."""
    if reading_746 not in ('A', 'B'):
        raise ValueError(f"reading_746: допустимо 'A' или 'B', получено {reading_746!r}")
    if producer not in ('ndpi', 'ant', 'none') or channel not in ('direct', 'trader'):
        raise ValueError((producer, channel))
    origin_flags = {'ndpi_hydrocarbons_payer': producer == 'ndpi', 'ant_payer': producer == 'ant'}
    if channel == 'trader' and reading_746 == 'B':
        origin_flags = {'ndpi_hydrocarbons_payer': False, 'ant_payer': False}   # трейдер не недропользователь
    return rent_export.taxable_volume(exported, ndpi_or_ant_own_volume=exported, year=year, **origin_flags)


def oil_case(price: float, year: int, annual_tonnes: float, exported: float = EXPORT_T, producer: str = 'ndpi', channel: str = 'direct',
             reading_746: str = 'A', marginal: bool = False, mode: str = 'ceil', k: float = K_BBL, fx: float = FX) -> dict:
    """Нагрузка на экспортную нефть: НДПИ недропользователя (если он плательщик НДПИ) плюс рентный налог экспортёра.
    marginal: развилка Р2-4-5 (ставка ст. 749 ко всей стоимости, False, или по ступеням, True)."""
    value = oil_value(exported, price, k, fx)
    ndpi = ndpi_export_oil(exported, price, annual_tonnes, year, mode, k, fx) if producer == 'ndpi' else 0.0
    taxable = rent_taxable(exported, year, producer, channel, reading_746)
    rent = rent_export.tax(oil_value(taxable, price, k, fx), price, marginal)
    return {'стоимость': value, 'НДПИ': ndpi, 'облагаемый_экспорт_т': taxable, 'рентный': rent, 'всего': ndpi + rent,
            'доля_НДПИ': ndpi / value if value else 0.0, 'доля_рентного': rent / value if value else 0.0,
            'доля_всего': (ndpi + rent) / value if value else 0.0}


# --- твёрдые полезные ископаемые: хромовый концентрат (ст. 780 п. 3 пп. 3), п. 7; ст. 781 п. 1 пп. 1) строка «Хромовая руда (концентрат)») ---

def chrome_ndpi_sale(tonnes: float, sale_price_usd: float, cost_usd: float = CHROME_COST, fx: float = FX) -> dict:
    """НДПИ по средневзвешенной цене фактической реализации (ст. 780 п. 7) с нижней границей «себестоимость x 1,2» (там же, строка 78).
    Хромовой руды нет в котировках LME/LBMA (ст. 780 п. 4), поэтому пп. 3) п. 3, а не биржевая цена. Ядро: ndpi_min.weighted_sale_price, ndpi."""
    price_kzt = ndpi_min.weighted_sale_price([(tonnes, sale_price_usd * fx)], cost_per_unit=cost_usd * fx)
    base = tonnes * price_kzt
    return {'цена_базы_тг': price_kzt, 'база': base, 'НДПИ': ndpi_min.ndpi('chrome_ore', base, tonnes)}


def chrome_royalty_sale(tonnes: float, sale_price_usd: float, market_price_usd: float, cost_usd: float = CHROME_COST, fx: float = FX,
                        tp_adjusts: bool = True) -> dict:
    """Роялти (лицензии с 2027 года, ст. 791 п. 1) на тот же концентрат: ст. 793 п. 1 «исходя из цены их реализации с учетом соблюдения
    законодательства Республики Казахстан о трансфертном ценообразовании», ставка 10% на концентраты (ст. 794). tp_adjusts: допущение,
    что контроль трансфертных цен доводит цену сделки со связанным покупателем до рыночной (закона о ТЦ в sources нет)."""
    price = market_price_usd if tp_adjusts else sale_price_usd
    base = royalty.product_value(price * fx, tonnes, cost_usd * fx)
    return {'база': base, 'роялти': royalty.royalty('concentrates_primary', base, year=2027)}


def related_trader(tonnes: float = CHROME_T, market_usd: float = CHROME_PRICE, cost_usd: float = CHROME_COST, fx: float = FX,
                   related_price_usd: Optional[float] = None) -> dict:
    """Продажа концентрата связанному трейдеру по цене related_price_usd (по умолчанию нижняя граница ст. 780 п. 7: себестоимость x 1,2)
    против продажи независимому покупателю по рыночной цене. Нефть для сравнения: база НДПИ и рентного налога по мировой цене
    (ст. 776 п. 2-3, ст. 748 п. 1) от цены сделки не зависит."""
    rp = cost_usd * ndpi_min.COST_UPLIFT if related_price_usd is None else related_price_usd
    m = chrome_ndpi_sale(tonnes, market_usd, cost_usd, fx)
    r = chrome_ndpi_sale(tonnes, rp, cost_usd, fx)
    saving = m['НДПИ'] - r['НДПИ']
    return {'цена_связанному_долл': rp, 'НДПИ_рынок': m['НДПИ'], 'НДПИ_связанному': r['НДПИ'], 'экономия_НДПИ': saving,
            'экономия_после_КПН': saving * (1 - RATE_OTHER),   # НДПИ относится на вычеты (НК ст. 272 п. 1), ставка КПН nk.kpn.rates.RATE_OTHER
            'роялти_рынок': chrome_royalty_sale(tonnes, market_usd, market_usd, cost_usd, fx)['роялти'],
            'роялти_связанному_ТЦ': chrome_royalty_sale(tonnes, rp, market_usd, cost_usd, fx, tp_adjusts=True)['роялти']}


def chrome_ore_base(ore_tonnes: float, yield_: float = CHROME_YIELD, conc_price_usd: float = CHROME_PRICE, cost_usd: float = CHROME_COST,
                    fx: float = FX, reading: str = 'A', losses_actual: float = 0.0, losses_norm: float = 0.0) -> dict:
    """База НДПИ, когда добыта руда, а продаётся только концентрат (развилка Р4.16-3).
    Объект: «физический объем добытых ... минерального сырья» в единицах балансов запасов (ст. 779 ч. 1, ч. 5), с потерями сверх нормы
    (ndpi_min.taxable_volume). Цена: «средневзвешенной цены реализации минерального сырья и (или) твердого полезного ископаемого, в том
    числе прошедших только первичную переработку (обогащение)» (ст. 780 п. 3 пп. 3)); правила пересчёта цены концентрата на тонну руды нет.
    reading 'A': цена тонны концентрата к тонне руды (буква); 'B': цена приводится к тонне руды через выход концентрата (выручка / руда)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    vol = ndpi_min.taxable_volume(ore_tonnes, losses_actual, losses_norm)
    conc = ore_tonnes * yield_
    p = chrome_ndpi_sale(conc, conc_price_usd, cost_usd, fx)['цена_базы_тг']
    price = p if reading == 'A' else p * yield_
    base = vol * price
    revenue = conc * conc_price_usd * fx
    tax = ndpi_min.ndpi('chrome_ore', base, vol)
    return {'объём_облагаемый': vol, 'концентрат_т': conc, 'выручка': revenue, 'база': base, 'НДПИ': tax, 'НДПИ_к_выручке': tax / revenue if revenue else 0.0}


def common_minerals(volume_m3: float, kind: str = 'sedimentary') -> float:
    """Общераспространённые ПИ: объём x ставка в МРП (ст. 785, 786 п. 1); цена в базе не участвует. Ядро: ndpi_min.common_tax."""
    return ndpi_min.common_tax(kind, volume_m3)
