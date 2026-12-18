"""Обёртка явных фактов (О-3, раздел 8.3 docs/v4/metodika_predlozheniya_2026-12-10.md).

yavno(функция, *args, **kwargs) вызывает функцию ядра и падает, если хотя бы один параметр, у которого есть значение по
умолчанию, не передан явно (ни позиционно, ни по имени). Так в исполняемом примере находки названы все факты и все варианты
развилок: умолчание не может молча решить число.

Пример: yavno(nk.kpn2.cfc_profit.single_cfc_profit, 10_000_000, 'reductions_and_losses', loss_prev_two_periods=6_000_000,
haven_registered=True) падает со списком непереданных параметров с умолчанием.
Предел: проверяются только параметры самой вызываемой функции; умолчания функций, которые она вызывает внутри, и константы
модулей (например переключатели вида *_READING) обёртка не видит: их называют строкой «прочитано» или отдельным вызовом.

Командная строка (проверка вызова): python3 tools/pereprogon_yavno.py "yavno(nk.kpn.deduct_general.general_deduction, 1_000_000, True, True)"
"""
import inspect
import sys
from pathlib import Path


class NeYavno(TypeError):
    """Параметр с умолчанием не передан явно."""


def ne_peredany(func, args, kwargs):
    """Список имён параметров с умолчанием, не переданных явно."""
    target = func.__init__ if inspect.isclass(func) else func
    sig = inspect.signature(target)
    params = list(sig.parameters.values())
    if inspect.isclass(func) and params and params[0].name == "self":
        params = params[1:]
    pos = [p for p in params if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    covered = {p.name for p in pos[:len(args)]} | set(kwargs)
    return [p.name for p in params
            if p.default is not inspect.Parameter.empty and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
            and p.name not in covered]


def yavno(func, *args, **kwargs):
    miss = ne_peredany(func, args, kwargs)
    if miss:
        name = getattr(func, "__qualname__", repr(func))
        raise NeYavno(f"{name}: не переданы явно параметры с умолчанием: {', '.join(miss)}")
    return func(*args, **kwargs)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from pereprogon_lib import run_call
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    print(repr(run_call(sys.argv[1])))
