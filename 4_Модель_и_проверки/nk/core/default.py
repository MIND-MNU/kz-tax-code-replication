"""Мини-библиотека «общее правило плюс исключения» (запасной вариант вместо Catala).

Правило: условие, значение, приоритет и ссылка на норму. Из применимых правил побеждает
более специальное (больший приоритет). Два применимых правила одного приоритета с разными
значениями: конфликт (возможное противоречие кодекса), поднимается Conflict.
Ни одно правило не применимо: NoRule (возможный пробел).
"""
from dataclasses import dataclass
from typing import Any, Callable, List


class Conflict(Exception):
    pass


class NoRule(Exception):
    pass


@dataclass(frozen=True)
class Rule:
    ref: str                      # например «НК ст. 361 п. 1 пп. 2)»
    when: Callable[[Any], bool]
    value: Callable[[Any], Any]
    priority: int = 0             # исключение имеет приоритет выше общего правила


class Variable:
    def __init__(self, name: str):
        self.name = name
        self.rules: List[Rule] = []

    def rule(self, ref, when=lambda ctx: True, priority=0):
        def deco(fn):
            self.rules.append(Rule(ref, when, fn, priority))
            return fn
        return deco

    def explain(self, ctx):
        """Возвращает (значение, ссылка на норму)."""
        ok = [r for r in self.rules if r.when(ctx)]
        if not ok:
            raise NoRule(self.name)
        top = max(r.priority for r in ok)
        win = [r for r in ok if r.priority == top]
        vals = {repr(r.value(ctx)) for r in win}
        if len(vals) > 1:
            raise Conflict(f"{self.name}: {[r.ref for r in win]}")
        return win[0].value(ctx), win[0].ref

    def __call__(self, ctx):
        return self.explain(ctx)[0]
