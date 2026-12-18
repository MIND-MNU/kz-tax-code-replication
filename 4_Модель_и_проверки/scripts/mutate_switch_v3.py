"""В3-106: плагин pytest. Подменяет функцию так, что переключатель всегда равен умолчанию (если вызов его не передаёт, ничего не меняется).
Задание: переменная окружения NK_MUTATE_SWITCH = «модуль|функция|переключатель|умолчание» (модуль как путь nk/..../файл.py).
Если после подмены тесты падают, альтернативная ветка тестами действительно отличается от умолчания.
Запуск: PYTHONPATH=scripts NK_MUTATE_SWITCH=... python3 -m pytest -p mutate_switch_v3 -x -q <файлы>"""
import ast
import functools
import importlib
import inspect
import os


def _parse(raw):
    mod, fn, sw, dflt = raw.split('|', 3)
    dflt = dflt.strip().strip("'\"")
    try:
        dflt = ast.literal_eval(dflt)
    except Exception:
        pass
    return mod[:-3].replace('/', '.'), fn, sw, dflt


def pytest_configure(config):
    raw = os.environ.get('NK_MUTATE_SWITCH')
    if not raw:
        return
    mod_name, fn, sw, dflt = _parse(raw)
    m = importlib.import_module(mod_name)
    orig = getattr(m, fn)
    sig = inspect.signature(orig)

    @functools.wraps(orig)
    def wrapped(*a, **kw):
        if sw in sig.parameters:
            bound = sig.bind_partial(*a, **kw)
            if sw in bound.arguments:
                bound.arguments[sw] = dflt
            return orig(*bound.args, **bound.kwargs)
        return orig(*a, **kw)

    setattr(m, fn, wrapped)
