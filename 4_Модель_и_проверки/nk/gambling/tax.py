"""Налог на игорный бизнес (НК ст. 605-611, глава 68). Деньги: тенге; ставки в МРП в месяц на единицу объекта."""
from datetime import date

MRP_2026 = 4325
ACTIVITIES = ('casino', 'slot_hall', 'totalizator', 'bookmaker')                    # НК ст. 605
OBJECT_RATE_MRP = {'game_table': 1660, 'slot_machine': 60, 'totalizator_desk': 300, 'totalizator_electronic_desk': 4000,
                   'bookmaker_desk': 300, 'bookmaker_electronic_desk': 3000}         # НК ст. 607 п. 1 пп. 1)-6)
OBJECT_ACTIVITY = {'game_table': 'casino', 'slot_machine': 'slot_hall', 'totalizator_desk': 'totalizator',
                   'totalizator_electronic_desk': 'totalizator', 'bookmaker_desk': 'bookmaker', 'bookmaker_electronic_desk': 'bookmaker'}


def is_payer(is_legal_entity: bool, activity: str) -> bool:
    """НК ст. 605: плательщики: юридические лица (организаторы), осуществляющие казино, зал игровых автоматов, тотализатор, букмекерскую контору (ИП и физлица не плательщики)."""
    return is_legal_entity and activity in ACTIVITIES


def monthly_tax(obj: str, mrp_on_period_start: float = MRP_2026) -> float:
    """НК ст. 607 п. 1, 2: ставка с единицы в месяц = кратность × МРП на 1 число налогового периода (квартала)."""
    return OBJECT_RATE_MRP[obj] * mrp_on_period_start


def month_fraction(day: int, event: str) -> float:
    """НК ст. 609 п. 2: ввод объекта в эксплуатацию до 15 числа включительно: полная ставка за месяц, после 15: 1/2; выбытие до 15 включительно: 1/2, после 15: полная ставка.
    event: 'commissioned' | 'retired'."""
    early = day <= 15
    if event == 'commissioned':
        return 1.0 if early else 0.5
    if event == 'retired':
        return 0.5 if early else 1.0
    raise ValueError(event)


def quarter_tax(obj: str, months_full: int = 3, commission: tuple[int, int] | None = None, retirement: tuple[int, int] | None = None,
                mrp_on_period_start: float = MRP_2026, same_month: str = 'overlap') -> float:
    """НК ст. 609: налог за квартал по единице объекта. months_full: число месяцев квартала, когда объект числился весь месяц (по умолчанию 3);
    commission/retirement: (месяц квартала 1..3, день): месяц ввода и месяц выбытия начисляются долей по п. 2; месяцы до ввода и после выбытия не начисляются.
    Объект введён и выбыл в одном месяце: развилка Р3.9-A95 (НК ст. 609 п. 2 ч. 1 и 2 даёт две доли и не говорит, как их сложить).
    same_month='overlap' (вариант А, по умолчанию): доля месяца = доля ввода + доля выбытия - 1, не больше месячной ставки (Н2-12);
    same_month='sum' (вариант Б): доли ввода и выбытия складываются буквально, месяц может стоить до двух ставок.
    Значение same_month вне перечня и months_full вне 0..3 дают ValueError (налоговый период квартал, НК ст. 608, sources/nk/st_0608.txt:2: полных месяцев не больше трёх).
    Месяц ввода или выбытия вне 1..3 (месяц квартала, ст. 608) и выбытие раньше ввода (месяц, день) дают ValueError: такой объект в квартале не определён,
    молчаливый 0 скрывал бы ошибку входа."""
    if same_month not in ('overlap', 'sum'):
        raise ValueError(f"same_month={same_month!r}: допустимо 'overlap' | 'sum'")
    if not 0 <= months_full <= 3:
        raise ValueError(f'months_full={months_full!r}: в квартале (НК ст. 608) от 0 до 3 полных месяцев')
    for name, ev in (('commission', commission), ('retirement', retirement)):
        if ev is not None and not 1 <= ev[0] <= 3:
            raise ValueError(f'{name}={ev!r}: месяц квартала (НК ст. 608) от 1 до 3')
    if commission is not None and retirement is not None and tuple(retirement) < tuple(commission):
        raise ValueError(f'retirement={retirement!r} раньше commission={commission!r} (НК ст. 609 п. 2)')
    r = monthly_tax(obj, mrp_on_period_start)
    if commission is None and retirement is None:
        return round(r * months_full, 2)
    c_m, c_d = commission if commission else (1, 1)
    r_m, r_d = retirement if retirement else (3, 31)
    total = 0.0
    for m in range(1, 4):
        if commission and m < c_m or retirement and m > r_m:
            continue
        f = 1.0
        if commission and m == c_m:
            f = month_fraction(c_d, 'commissioned')
        if retirement and m == r_m:
            if commission and m == c_m:
                f = (f + month_fraction(r_d, 'retired') - (1.0 if same_month == 'overlap' else 0.0))
            else:
                f = month_fraction(r_d, 'retired')
        total += f
    return round(r * total, 2)


def period_end_dates(year: int, quarter: int) -> dict:
    """НК ст. 608, 610, 611: налоговый период квартал; декларация не позднее 15 числа второго месяца после квартала; уплата не позднее 25 числа второго месяца."""
    last_month = quarter * 3
    y, m = year, last_month + 2
    if m > 12:
        y, m = year + 1, m - 12
    return {'declaration': date(y, m, 15), 'payment': date(y, m, 25)}
