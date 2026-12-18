"""Налог на игорный бизнес, НК ст. 605-609 (независимая реализация, только по тексту норм)."""
from indep.constants import MRP

# НК ст. 607 п. 1: ставка с единицы объекта, кратность МРП в месяц
RATES_MRP = {
    "table": 1660,         # пп. 1) игровой стол
    "machine": 60,         # пп. 2) игровой автомат
    "totalizator": 300,    # пп. 3) касса тотализатора
    "e_totalizator": 4000, # пп. 4) электронная касса тотализатора
    "bookmaker": 300,      # пп. 5) касса букмекерской конторы
    "e_bookmaker": 3000,   # пп. 6) электронная касса букмекерской конторы
}
# НК ст. 605: плательщик - юридическое лицо; вид деятельности соответствует объекту (ст. 606)
ACTIVITY_OBJECTS = {
    "casino": {"table"},
    "slot_hall": {"machine"},
    "totalizator": {"totalizator", "e_totalizator"},
    "bookmaker": {"bookmaker", "e_bookmaker"},
}


def is_payer(is_legal_entity: bool, activity: str) -> bool:
    """НК ст. 605: юридические лица, осуществляющие казино, зал игровых автоматов, тотализатор, букмекерскую контору."""
    return is_legal_entity and activity in ACTIVITY_OBJECTS


def monthly_rate(obj: str, mrp: float = MRP) -> float:
    """НК ст. 607 п. 1, п. 2: МРП на 1 число налогового периода (квартала)."""
    return RATES_MRP[obj] * mrp


def month_factor(commissioned_day=None, retired_day=None) -> float:
    """НК ст. 609 п. 2: ввод до 15 числа включительно: полная ставка, после 15: 1/2;
    выбытие до 15 включительно: 1/2, после 15: полная. Нет события в месяце: 1.
    Ввод и выбытие объекта в одном месяце в тексте не урегулированы: берётся меньшее из двух коэффициентов
    по каждому событию (ввод-после-15 и выбытие-до-15 дают 1/2 каждый, их произведение не берётся)."""
    f = 1.0
    if commissioned_day is not None:
        f = min(f, 1.0 if commissioned_day <= 15 else 0.5)
    if retired_day is not None:
        f = min(f, 0.5 if retired_day <= 15 else 1.0)
    return f


def quarter_tax(objects, mrp: float = MRP) -> float:
    """НК ст. 608 (квартал), ст. 609 п. 1: ставка к каждому объекту.
    objects: список (вид объекта, [коэффициенты трёх месяцев квартала])."""
    return sum(monthly_rate(o, mrp) * sum(months) for o, months in objects)


def year_tax(objects_full_year, mrp: float = MRP) -> float:
    """Объекты, действовавшие весь год: 12 месяцев по полной ставке."""
    return sum(monthly_rate(o, mrp) * n * 12 for o, n in objects_full_year)
