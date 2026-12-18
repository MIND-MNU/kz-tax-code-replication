"""Метка скорости (Т-28, исполнитель 7, 08.12.2026). Замер: `python3 -m pytest --durations=80`, полный прогон 3328 passed
за 325 с. Файлы ниже занимают около 240 с из 325 с; их тесты получают метку `slow`. `make test-fast` запускает
остальные (`-m "not slow"`), `make test` запускает всё, как раньше. Тела тестов не меняются, результаты те же.

Воспроизводимость тестов свойств (К-2, исполнитель 17, 10.12.2026). Раньше поиск Hypothesis был случайным, а база найденных
примеров (.hypothesis/) лежит вне git: один и тот же коммит мог быть зелёным на одной машине и красным на другой
(так нашлось падение test_r357_fx_gain_variants). Профиль `nk` ниже действует по умолчанию: derandomize=True (примеры
выводятся из кода теста и одинаковы на любой машине при той же версии hypothesis, база примеров не используется),
deadline=None (скорость машины не влияет на результат). Профиль действует и на тесты со своим @settings(max_examples=...):
незаданные поля берутся из профиля. Усиленный случайный поиск: переменная NK_HYP_SEARCH=<число примеров>
(`make test-search`, параметры N и SEED): только тесты с @given, рандомизированно, seed через --hypothesis-seed.
Найденный контрпример закрепляется @example в самом тесте."""
import os

import pytest
from hypothesis import HealthCheck, settings

settings.register_profile('nk', derandomize=True, deadline=None)
settings.load_profile('nk')
HYP_SEARCH = int(os.environ.get('NK_HYP_SEARCH', '0') or 0)

SLOW_FILES = {
    'test_razvilki_tablica_v3.py',   # 85 с
    'test_formy_otsylki_vse.py',     # 43 с
    'test_predelnye.py',             # 35 с
    'test_nagruzka.py',              # 21 с
    'test_formy_perenos.py',         # 16 с
    'test_admin_hh.py',              # 12 с
    'test_gorizont.py',              # 10 с
    'test_opredelennost.py',         # 9 с
    'test_mutants_runner.py',        # 6 с
    'test_chuvstvitelnost.py',       # 5 с
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        if item.path.name in SLOW_FILES:
            item.add_marker(pytest.mark.slow)
    if HYP_SEARCH:
        keep, drop = [], []
        for item in items:
            fn = getattr(item, 'obj', None)
            fn = getattr(fn, '__func__', fn)
            if not getattr(fn, 'is_hypothesis_test', False):
                drop.append(item)
                continue
            keep.append(item)
            old = fn._hypothesis_internal_use_settings
            # тесты с малым max_examples (4, 6, 15) дорогие: их объём растёт пропорционально, а не до HYP_SEARCH
            n = HYP_SEARCH if old.max_examples >= 60 else max(old.max_examples * 10, old.max_examples * HYP_SEARCH // 300)
            fn._hypothesis_internal_use_settings = settings(
                old, max_examples=n, deadline=None, derandomize=False, database=None,
                suppress_health_check=list(HealthCheck))
        if drop:
            config.hook.pytest_deselected(items=drop)
            items[:] = keep
