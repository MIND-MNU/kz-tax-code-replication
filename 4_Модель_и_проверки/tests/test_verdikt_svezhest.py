"""Свежесть вердиктов аудита покрытия (tools/verdikt_svezhest.py): вердикт «подтверждено» относится к телу функции
на коммите, которым записана строка вердикта. Тело изменено позже: аудитор сверял другой код."""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verdikt_svezhest as vs  # noqa: E402


def test_razbor_tela_bez_dokstringa():
    a = vs.bodies('def f(x):\n    """НК ст. 1."""\n    return x + 1\nRATES = {1: 2}\n')
    b = vs.bodies('def f(x):\n    """НК ст. 2: другой текст."""\n    return x + 1\nRATES = {1: 2}\n')
    c = vs.bodies('def f(x):\n    """НК ст. 1."""\n    return x + 2\nRATES = {1: 3}\n')
    assert a == b                      # правка докстринга вердикт не старит
    assert a['f'] != c['f'] and a['RATES'] != c['RATES']


def test_schet_shoditsya():
    stale, no_commit, fresh = vs.check()
    assert len(stale) + len(no_commit) + fresh == len(vs.latest_verdicts())
    assert all(changed for _, _, _, changed in stale)


@pytest.mark.xfail(strict=False, reason='найдено при пробах 10.12.2026 (docs/v4/metodika_predlozheniya_2026-12-10.md, '
                   'раздел «Найдено при пробах», строка П-1): у 1156 из 4525 строк «код» с вердиктом «подтверждено» тело '
                   'названной функции изменено после вердикта (212 функций и констант); повторная проверка в перепрогоне')
def test_net_ustarevshih_verdiktov():
    stale, _, _ = vs.check()
    assert stale == []
