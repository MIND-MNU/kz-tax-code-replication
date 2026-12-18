"""Земельный налог: земли населённых пунктов (ст. 577) по большим городам, посёлкам, селам, площадь x ставка (ст. 575, 583).

Не реализовано (11.12г3): ст. 576 (с/х земли), 578-581 (промышленность и особые земли), 582 (корректировка ставок),
расчёт за неполный год кроме ст. 583 п. 2-3 (месяцы).
"""

# НК ст. 577: (прочие земли, земли жилищного фонда), тг за кв. м
SETTLEMENT_RATES = {
    "Алматы": (28.95, 0.96), "Шымкент": (9.17, 0.58), "Астана": (19.30, 0.96), "Актау": (9.65, 0.58),
    "Актобе": (6.75, 0.58), "Атырау": (8.20, 0.58), "Жезказган": (8.20, 0.58), "Кокшетау": (5.79, 0.58),
    "Караганда": (9.65, 0.58), "Қонаев": (9.17, 0.58), "Костанай": (6.27, 0.58), "Кызылорда": (8.68, 0.58),
    "Уральск": (5.79, 0.58), "Усть-Каменогорск": (9.65, 0.58), "Павлодар": (9.65, 0.58),
    "Петропавловск": (5.79, 0.58), "Семей": (8.68, 0.58), "Талдыкорган": (9.17, 0.58), "Тараз": (9.17, 0.58),
    "Туркестан": (7.79, 0.39), "поселок": (0.96, 0.13), "село": (0.48, 0.09),
}


# НК ст. 577, строки 22-26 (города областного и районного значения двух областей): (прочие земли, жилищный фонд)
OBLAST_ROWS = {
    22: (6.75, 0.39), 23: (5.79, 0.39), 25: (5.79, 0.39), 26: (5.02, 0.39),
}


def other_cities_rate(row: int, oblast_center_rate: float) -> tuple:
    """НК ст. 577, строки 27, 28: остальные города областного значения 85%, районного 75% от ставки областного центра
    (графа 3), жилищный фонд 0,39 и 0,19 тг за кв. м."""
    if row == 27:
        return (0.85 * oblast_center_rate, 0.39)
    if row == 28:
        return (0.75 * oblast_center_rate, 0.19)
    raise ValueError(row)


def land_tax_settlement(place: str, area_sqm: float, housing: bool = False, months: int = 12) -> float:
    """НК ст. 575: база площадь; ст. 577: ставка по категории населённого пункта и назначению земли; ст. 583 п. 3: месяцы."""
    other, house = SETTLEMENT_RATES[place]
    return (house if housing else other) * area_sqm / 12 * months


# ---- ст. 576: земли сельскохозяйственного назначения, тг за гектар по баллу бонитета ----
from .land_tables import BONITET_STEPPE, BONITET_DESERT


def agri_base_rate(bonitet: int, zone: str = "steppe") -> float:
    """НК ст. 576 п. 2 (степная и сухостепная зоны), п. 3 (полупустынная, пустынная, предгорно-пустынная).

    Балл свыше 100: отдельная строка таблицы. Таблицы разобраны из текста нормы (scripts/gen_indep_land_tables.py).
    """
    t = BONITET_STEPPE if zone == "steppe" else BONITET_DESERT
    if bonitet > 100:
        return t["over100"]
    return t[int(bonitet)]


def land_tax_agri(area_ha: float, bonitet: int, zone: str = "steppe", months: int = 12) -> float:
    """База ст. 575 (площадь), ставка ст. 576 на гектар; ст. 583 п. 3: за фактический период. Корректировка ст. 582 не учтена."""
    return agri_base_rate(bonitet, zone) * area_ha / 12 * months


# ---- ст. 578-580, 582 ----
from .land_tables import BONITET_ART578


def industry_base_rate_outside(bonitet: int) -> float:
    """НК ст. 578 п. 1: земли промышленности вне населённых пунктов, тг за га по баллу бонитета (0-100 и свыше 100).

    Земли обороны (п. 2) облагаются так же; п. 3, 4 (оборона во временном с/х пользовании, защитные лесополосы
    железных дорог) считаются по ст. 576 (agri_base_rate). Ст. 580 п. 2: прочие цели на землях ООПТ, лесного и водного
    фонда считаются по ст. 578; п. 1: с/х цели по ст. 576.
    """
    if bonitet > 100:
        return BONITET_ART578["over100"]
    return BONITET_ART578[int(bonitet)]


def adjusted_rate(base_rate: float, local_factor: float = 1.0, zero: bool = False) -> float:
    """НК ст. 582 п. 1: маслихат вправе менять ставки не более чем на 50% (коэффициент от 0,5 до 1,5), п. 2: коэффициент 0.

    Для ст. 581 корректировка не применяется (в этом расчётчике ст. 581 пока не реализована).
    """
    if zero:
        return 0.0
    if not 0.5 <= local_factor <= 1.5:
        raise ValueError("корректировка не более 50% (ст. 582 п. 1)")
    return base_rate * local_factor


# ---- ст. 581 ----
def special_land_rate(kind: str, place: str, parking_local_factor: float = 1.0, base_other: float = None) -> float:
    """НК ст. 581: ставка тг за кв. м на земли населённого пункта (графа 3 таблицы ст. 577, прочие земли).

    kind: 'gas_station' (п. 1: x10), 'casino' (п. 2: x10), 'parking' (п. 3: базовая, маслихат вправе повысить
    до x10: parking_local_factor от 1 до 10), 'unused_construction' (п. 4: x10 к ставкам ст. 577-579 и ст. 581; кроме
    строк 27-30 таблицы ст. 577, то есть остальных городов, посёлков и сёл: здесь только перечисленные города),
    'agri_violation' считается отдельно (п. 5: x40 к ставке ст. 576, land_tax_agri_violation).
    Уменьшение маслихатом (п. 1, 2) не ниже ставок ст. 577 здесь не моделируется. Развилка: для казино п. 2 говорит
    «базовым ставкам ... установленным статьей 577» без указания графы; принята графа 3 (как для земель других категорий).
    """
    # base_other: графа 3 строки, которой нет в SETTLEMENT_RATES (строки 22, 23, 25, 26: OBLAST_ROWS), В3-87 п. 3
    other = base_other if base_other is not None else SETTLEMENT_RATES[place][0]
    if kind == "unused_construction":
        # п. 4: «кроме ставок, указанных в строках 27 - 30 таблицы статьи 577»: поселки и села (строки 29, 30) без увеличения
        return other if place in ("поселок", "село") else 10 * other
    if kind in ("gas_station", "casino"):
        return 10 * other
    if kind == "parking":
        if not 1 <= parking_local_factor <= 10:
            raise ValueError("повышение не более чем в десять раз (ст. 581 п. 3)")
        return other * parking_local_factor
    raise ValueError(kind)


def land_tax_agri_violation(area_ha: float, bonitet: int, zone: str = "steppe", months_after_notice: int = 12) -> float:
    """НК ст. 581 п. 5: ставки ст. 576 увеличиваются в сорок раз с даты вручения предписания (месяцы после вручения;
    остальные месяцы года по обычной ставке не доначисляются здесь: передайте месяцы после вручения)."""
    return 40 * agri_base_rate(bonitet, zone) * area_ha / 12 * months_after_notice


def industry_unused_construction_rate(bonitet: int) -> float:
    """НК ст. 581 п. 4: ставки ст. 578 для участков под строительство, не используемых по назначению, увеличиваются в десять раз."""
    return 10 * industry_base_rate_outside(bonitet)


# ---- ст. 602 п. 3, 4: земли физлиц ----
def yard_plot_tax_person(area_m2: float, big_city: bool, reduced_above: bool = False) -> float:
    """НК ст. 602 п. 3: придомовой участок. Столица, города республиканского и областного значения: до 1000 кв. м
    включительно 0,20 тг за кв. м, свыше 6,00 (маслихат вправе снизить до 0,20). Остальные пункты: до 5000 кв. м 0,20, свыше 1,00
    (снижение до 0,20)."""
    lim, hi = (1000, 6.0) if big_city else (5000, 1.0)
    if reduced_above:
        hi = 0.20
    return 0.20 * min(area_m2, lim) + hi * max(area_m2 - lim, 0.0)


def lph_land_tax_person(area_ha: float) -> float:
    """НК ст. 602 п. 4: с/х земли и земли населённых пунктов для ЛПХ, садоводства, дач: до 0,50 га включительно 20 тг за 0,01 га,
    свыше 0,50 га 100 тг за 0,01 га."""
    first = min(area_ha, 0.5)
    rest = max(area_ha - 0.5, 0.0)
    return 20 * first / 0.01 + 100 * rest / 0.01


def adjusted_rate_industry_inside(base_rate: float, local_factor: float) -> float:
    """НК ст. 579 п. 2: земли промышленности в черте населённых пунктов (кроме аэродромов, аэропортов и ст. 581): общее снижение
    с учётом ст. 582 п. 1 не более 30% базовой ставки; повышение до +50% (ст. 582 п. 1)."""
    if local_factor < 0.70:
        raise ValueError("снижение более 30% (ст. 579 п. 2)")
    return adjusted_rate(base_rate, local_factor)
