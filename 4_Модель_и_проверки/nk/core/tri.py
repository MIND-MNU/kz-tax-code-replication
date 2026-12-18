"""Третье значение «неизвестно» (М-1, docs/v4/metodika_izmeneniya_2026-12-09.md): если существенный факт для нормы не задан,
функция возвращает UNKNOWN, а не значение по умолчанию. Остальные функции ядра не меняются: рядом добавлены варианты с суффиксом _3vl."""
from datetime import date
from typing import Optional


class _Unknown:
    """Единственное значение «неизвестно»: не истина и не ложь, в условие if его ставить нельзя."""
    _inst = None

    def __new__(cls):
        if cls._inst is None:
            cls._inst = super().__new__(cls)
        return cls._inst

    def __bool__(self):
        raise TypeError('UNKNOWN нельзя использовать как булево значение: проверяйте is UNKNOWN')

    def __repr__(self):
        return 'UNKNOWN'


UNKNOWN = _Unknown()


def is_unknown(x) -> bool:
    return x is UNKNOWN


def and3(*xs):
    """Логическое И с «неизвестно» (Клини): есть False: False; иначе есть UNKNOWN: UNKNOWN; иначе True."""
    if any(x is False for x in xs):
        return False
    return UNKNOWN if any(x is UNKNOWN or x is None for x in xs) else True


def or3(*xs):
    """Логическое ИЛИ с «неизвестно» (Клини): есть True: True; иначе есть UNKNOWN: UNKNOWN; иначе False."""
    if any(x is True for x in xs):
        return True
    return UNKNOWN if any(x is UNKNOWN or x is None for x in xs) else False


_OBJECTS_599 = ('dwelling', 'building', 'dacha', 'garage', 'parking', 'other_structure', 'premises', 'land')


def property_object_599_3vl(in_kazakhstan, owned_by_individual, category):
    """НК ст. 599 пп. 1), 2): объект налога на имущество физических лиц: находится на территории РК И принадлежит физическому лицу на праве собственности
    И относится к закрытому перечню (жилища, здания, дачные постройки, гаражи, парковочные места, иные строения, сооружения, помещения; земельные участки).
    in_kazakhstan, owned_by_individual: True, False или UNKNOWN. category: название вида, None или UNKNOWN (вид не установлен), иное название: вне перечня.
    Возвращает True (объект), False (не объект), UNKNOWN. Установленное отрицание по любому условию исключает объект, даже если другой факт неизвестен."""
    if category is None or category is UNKNOWN:
        in_list = UNKNOWN
    else:
        in_list = category in _OBJECTS_599
    return and3(in_kazakhstan, owned_by_individual, in_list)


def by_cases3(fn, cases: dict, **known):
    """Правило М-1 «все значения неизвестного факта дают один исход: исход известен»: перебирает значения фактов, заданных как None или UNKNOWN
    (cases: имя факта -> кортеж его возможных значений, обычно (True, False)), вызывает fn(**known, **значения) и возвращает общий исход или UNKNOWN.
    Факт из cases с заданным значением (не None и не UNKNOWN) передаётся как есть."""
    from itertools import product
    names = [n for n, v in cases.items() if known.get(n) is None or known.get(n) is UNKNOWN]
    outcomes = set()
    for vals in product(*[cases[n] for n in names]):
        outcomes.add(fn(**dict(known, **dict(zip(names, vals)))))
        if len(outcomes) > 1:
            return UNKNOWN
    return outcomes.pop()
