"""Имущественный доход физлица от прироста стоимости: недвижимость (НК ст. 383), транспортные средства (ст. 384),
исключения ст. 382 п. 5. Доход включается в облагаемый доход по шкале ст. 363 пп. 1).
Развилка Р-3 (docs/razvilki.md): как считать срок «два года и более»: по календарным датам (A) или по числу дней (B)."""
from datetime import date, timedelta
from typing import Optional
from nk.core.tri import UNKNOWN


def _add_years(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:            # 29 февраля
        return d.replace(year=d.year + n, day=28)


def held_at_least(reg: date, sale: date, years: int, mode: str = 'calendar', transition_841: bool = False,
                  boundary: str = 'A') -> bool:
    """Срок владения «N лет и более с даты регистрации права» (НК ст. 382 п. 5 пп. 1), 3)).
    mode: 'calendar' (по календарным датам) или 'days' (365 x N дней), развилка Р-3; иное значение: ValueError.
    transition_841: срок по переходной редакции НК ст. 841 (sources/nk/st_0841.txt строки 2-27, приостановка до 1 января 2028 года)
    для жилья, земли, ДДУ и уступки по ДДУ (ст. 382 п. 5 пп. 1), 2), 4), п. 6): дата начала срока (регистрация, договор, приобретение
    права уступкой) до 1 января 2026 года и реализация до 1 января 2028 года: срок на год короче основного (два года: один год, три года:
    два года); years задаётся по основной норме. Для транспорта (пп. 3)) ст. 841 не применяется: флаг не передавать.
    boundary: дата начала ровно 01.01.2026 в ст. 841 не названа ни «до», ни «после» (Р2-4-20): 'A' (по умолчанию) как «после»
    (основной срок), 'B' как «до» (короткий срок); как в nk/transition.py.
    Пример: регистрация 01.03.2025, продажа 01.03.2026, years=2: без флага False, с transition_841 True."""
    if mode not in ('calendar', 'days'):
        raise ValueError(f"mode={mode!r}: допустимо 'calendar' или 'days'")
    if boundary not in ('A', 'B'):
        raise ValueError(f"boundary={boundary!r}: допустимо 'A' или 'B'")
    if transition_841:
        from nk.transition import _before_start, suspended
        if suspended(sale) and _before_start(reg, boundary):
            years = years - 1      # НК ст. 841 пп. 1), 2): «один год» вместо «двух лет», «два года» вместо «трёх лет»
    if mode == 'days':
        return (sale - reg).days >= 365 * years
    return sale >= _add_years(reg, years)


def real_estate_gain(price: float, cost: float, reg: date, sale: date, kind: str = 'housing',
                     in_kz: bool = True, mode: str = 'calendar',
                     spouses_joint_reg: Optional[date] = None, parking_land: bool = False,
                     parking_land_variant: str = 'A', transition_841: bool = False, boundary: str = 'A') -> float:
    """spouses_joint_reg: для жилья и земли (пп. 1), 2)) в общей совместной собственности супругов, перешедших при дарении
    в случае расторжения брака или наследовании прав одним из супругов: срок считается с этой даты регистрации права
    общей совместной собственности (НК ст. 383 п. 1 ч. 3); reg при этом игнорируется.
    parking_land: участок под парковочные места, развилка Р-9 (docs/razvilki.md).
    kind: 'housing' (жильё, дача, гараж, парковка, кладовая, ЛПХ, ст. 383 п. 1 пп. 1)), 'land_private' (участки под ИЖС
    и т. п., пп. 2)), 'other' (прочая недвижимость в РК, пп. 3): без срока). Вне РК: всегда доход (пп. 4)).
    Доход = max(цена - первоначальная стоимость, 0) (п. 2 пп. 1)).
    transition_841, boundary (по умолчанию False, 'A': прежний результат): передаются в held_at_least: переходная редакция ст. 382 п. 5 пп. 1), 4) по НК ст. 841
    пп. 1) (sources/nk/st_0841.txt строки 4-6, 16-18): регистрация до 1 января 2026 года и реализация до 1 января 2028 года: «один год и более»
    вместо двух. Пример: жильё, регистрация 01.03.2025, продажа 01.03.2026, прирост 2 000 000: без флага 2 000 000, с transition_841 0."""
    gain = max(price - cost, 0.0)
    if not in_kz or kind == 'other':
        return gain
    if spouses_joint_reg is not None and kind in ('housing', 'land_private'):
        reg = spouses_joint_reg
    if parking_land and parking_land_variant == 'B':
        return gain        # Развилка Р-9, вариант Б: в ст. 382 п. 5 пп. 4) парковочных мест нет
    if kind in ('housing', 'land_private') and held_at_least(reg, sale, 2, mode, transition_841, boundary):
        return 0.0        # НК ст. 382 п. 5 пп. 1), 4); ст. 841 пп. 1) при transition_841
    return gain


def vehicle_gain(price: float, cost: float, reg: date, sale: date, registered_in_kz: bool = True,
                 mode: str = 'calendar') -> float:
    """НК ст. 384 п. 1 пп. 1): регистрация в РК и владение менее 1 года; иностранная регистрация: всегда (пп. 2)."""
    gain = max(price - cost, 0.0)
    if registered_in_kz and held_at_least(reg, sale, 1, mode):
        return 0.0        # ст. 382 п. 5 пп. 3)
    return gain


def _known(x) -> bool:
    return x is not None and x is not UNKNOWN


def real_estate_gain_3vl(price: float, cost: float, reg=None, sale=None, kind: str = 'housing',
                         in_kz: bool = True, mode: str = 'calendar', spouses_joint_reg=None,
                         parking_land: bool = False, parking_land_variant: str = 'A', transition_841: bool = False, boundary: str = 'A'):
    """НК ст. 383 п. 1, ст. 382 п. 5 пп. 1), 4) с «неизвестно» (М-1): для жилья и земли в РК срок два года и более
    считается от даты регистрации (или от spouses_joint_reg, если она задана, п. 1 ч. 3). Нужной даты нет (None или UNKNOWN):
    если доход по расчёту равен нулю, исход 0.0 при любой дате, иначе UNKNOWN. Прочая недвижимость, имущество вне РК и
    вариант Б развилки Р-9: даты не нужны. При заданных датах совпадает с real_estate_gain."""
    gain = max(price - cost, 0.0)
    if not in_kz or kind == 'other':
        return gain
    if parking_land and parking_land_variant == 'B':
        return gain
    if kind not in ('housing', 'land_private'):
        return gain
    if spouses_joint_reg is UNKNOWN:
        return 0.0 if gain == 0 else UNKNOWN  # дата регистрации совместной собственности неизвестна (п. 1 ч. 3)
    start = spouses_joint_reg if _known(spouses_joint_reg) else reg
    if not (_known(start) and _known(sale)):
        return 0.0 if gain == 0 else UNKNOWN
    return real_estate_gain(price, cost, start, sale, kind, in_kz, mode, None, parking_land, parking_land_variant, transition_841, boundary)


def vehicle_gain_3vl(price: float, cost: float, reg=None, sale=None, registered_in_kz=UNKNOWN, mode: str = 'calendar'):
    """Вариант vehicle_gain с «неизвестно» (М-1 часть 61, НК ст. 384 п. 1 пп. 1), 2), ст. 382 п. 5 пп. 3)): регистрация в РК (registered_in_kz) по умолчанию
    не задана (None или UNKNOWN); даты регистрации и реализации могут быть не заданы (None или UNKNOWN). Нулевой прирост: 0.0 при любых фактах.
    Иностранная регистрация установлена: доход «независимо от срока», даты не нужны. Регистрация в РК установлена, дат нет: UNKNOWN. Регистрация не
    задана: владение менее года даёт доход при любой регистрации, владение год и более: UNKNOWN (0 в РК, весь прирост при иностранной регистрации).
    Пример: продажа за 5 000 000, стоимость 3 000 000, регистрация 10.01.2024, продажа 01.06.2026, место регистрации не задано: UNKNOWN
    (исходная функция дала бы 0)."""
    gain = max(price - cost, 0.0)
    if gain == 0:
        return 0.0
    if registered_in_kz is False:
        return gain
    if not (_known(reg) and _known(sale)):
        return UNKNOWN
    in_kz = vehicle_gain(price, cost, reg, sale, True, mode)
    if registered_in_kz is None or registered_in_kz is UNKNOWN:
        return gain if in_kz == gain else UNKNOWN
    return in_kz
