"""Календарь нерабочих дней по закону «О праздниках в Республике Казахстан» (sources/v4/o_prazdnikah_rus.txt).
Праздничные дни: ст. 2 (25 октября), ст. 3 (1-2 января, 8 марта, 15 марта, 21-23 марта, 1 мая, 7 мая, 9 мая, 6 июля, 16 декабря);
до 01.07.2026 также 30 августа (прежний абзац девятый ст. 3, исключён законом № 306-VIII).
Ст. 5 ч. 2: праздничные дни нерабочие; ч. 3: при совпадении выходного и праздничного дней выходным является следующий после
праздничного рабочий день. Выходные: суббота и воскресенье.
Не учтены: перенос рабочих дней постановлением Правительства (акта в sources нет, NEED_SOURCES.md) и праздничные даты по ст. 4
(перечень устанавливает Правительство).
Прочтение ст. 5 ч. 3 для 21-22 марта 2026 (суббота, воскресенье) при праздничном 23 марта: 'two' (по умолчанию): каждое совпадение даёт
свой выходной, нерабочими становятся 24 и 25 марта; 'one': один перенос (24 марта). Это развилка, в sources не разрешена."""
import datetime as dt
from functools import lru_cache

CONSTITUTION_DAY_FROM = dt.date(2026, 7, 1)
# Прежний абзац девятый ст. 3 (между Днём Столицы 6 июля и Днём Независимости 16 декабря): День Конституции 30 августа
# (дата Конституции 1995 года, sources/konst/konstituciya_2026_rus.txt строка 586). Абзац исключён законом от 11.06.2026
# № 306-VIII (закон, ст. 1 п. 26 пп. 2), sources/v4/zakon_306_VIII_2026_rus.txt строка 789) с 01.07.2026 (ст. 2 п. 1, строка 1682);
# до этой даты праздник действовал. Текста прежнего абзаца в sources нет, дата выведена.
OLD_CONSTITUTION_DAY = (8, 30)
OLD_CONSTITUTION_DAY_UNTIL = CONSTITUTION_DAY_FROM
STATE_HOLIDAYS = [(1, 1), (1, 2), (3, 8), (3, 15), (3, 21), (3, 22), (3, 23), (5, 1), (5, 7), (5, 9), (7, 6), (10, 25), (12, 16)]


@lru_cache(maxsize=None)
def non_working_days(year: int, reading: str = 'two') -> frozenset:
    """Праздничные дни года и дни переноса по ст. 5 ч. 3 (без суббот и воскресений)."""
    if reading not in ('two', 'one'):
        raise ValueError(reading)
    hol = {dt.date(year, m, d) for m, d in STATE_HOLIDAYS}
    # В3-94: День Конституции 15 марта введён абзацем четвёртым ст. 3 законом от 11.06.2026 № 306-VIII (ст. 1 п. 26 пп. 2));
    # закон вводится в действие с 01.07.2026 (ст. 2 п. 1, п. 26 в исключениях не назван), поэтому 15.03.2026 праздником не был.
    if dt.date(year, 3, 15) < CONSTITUTION_DAY_FROM:
        hol.discard(dt.date(year, 3, 15))
    if dt.date(year, *OLD_CONSTITUTION_DAY) < OLD_CONSTITUTION_DAY_UNTIL:
        hol.add(dt.date(year, *OLD_CONSTITUTION_DAY))
    off = set(hol)
    coincide = sorted(d for d in hol if d.weekday() >= 5)
    if reading == 'one':
        # подряд идущие праздничные дни образуют один блок и дают один перенос
        blocks, prev = [], None
        for d in coincide:
            if prev is not None and (d - prev).days == 1:
                prev = d
                continue
            blocks.append(d)
            prev = d
        coincide = blocks
    for d in coincide:
        x = d + dt.timedelta(days=1)
        while x.weekday() >= 5 or x in off:
            x += dt.timedelta(days=1)
        off.add(x)
    return frozenset(off)


def is_workday(d: dt.date, reading: str = 'two') -> bool:
    return d.weekday() < 5 and d not in non_working_days(d.year, reading)


def next_workday(d: dt.date, reading: str = 'two') -> dt.date:
    """НК ст. 64 п. 2 ч. 2: срок, пришедшийся на нерабочий день, переносится на ближайший следующий рабочий."""
    while not is_workday(d, reading):
        d += dt.timedelta(days=1)
    return d


def add_workdays(start: dt.date, n: int, reading: str = 'two') -> dt.date:
    """Дата через n рабочих дней после start (сам start не считается)."""
    d, k = start, 0
    while k < n:
        d += dt.timedelta(days=1)
        if is_workday(d, reading):
            k += 1
    return d


READINGS_64 = ('A', 'B')


def shift_64(d: dt.date, reading_64: str = 'B') -> dt.date:
    """Перенос последнего дня срока, заданного датой или периодом, с нерабочего дня на ближайший следующий рабочий (задание I10, решение владельца
    10.12.2026 по развилке Р3.9-К22). Для срока исполнения налогового обязательства: НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7); для прочих сроков
    (органа, права, иных действий): закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205) «Если последний день срока приходится
    на нерабочий день, днем окончания срока считается ближайший следующий за ним рабочий день». reading_64 'B' перенос (по умолчанию у функций сроков),
    'A' без переноса; иное: ValueError (образец nk/social/sn.py::_shift_64)."""
    if reading_64 not in READINGS_64:
        raise ValueError(f"reading_64 {reading_64!r}: допустимы {READINGS_64} (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)")
    return next_workday(d) if reading_64 == 'B' else d
