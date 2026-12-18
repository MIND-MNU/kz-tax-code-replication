"""Сертификаты находок: теорема не должна быть тавтологией вида «X = X := rfl».

Такая теорема верна при любом X и ничего не говорит о норме, а её подпись («налог не зависит от прибыли») идёт
в приложение статьи как доказанное утверждение. Проверка только читает lean/Certificates/nahodki/*.lean.
"""
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
THEOREM = re.compile(r'^theorem\s+(\S+)\s*:\s*(.+?)\s*=\s*(.+?)\s*:=\s*(?:by\s+)?(?:rfl|decide)\s*$', re.M)


def tavtologii():
    out = []
    for p in sorted((ROOT / 'lean' / 'Certificates' / 'nahodki').glob('*.lean')):
        for m in THEOREM.finditer(p.read_text(encoding='utf-8')):
            if m.group(2).strip() == m.group(3).strip():
                out.append(f'{p.name}::{m.group(1)}')
    return out


def test_shablon_lovit_tavtologiyu():
    assert THEOREM.search('theorem t : nalog 5 = nalog 5 := rfl')
    m = THEOREM.search('theorem t : nalog 5 = 10 := by decide')
    assert m and m.group(2) != m.group(3)


@pytest.mark.xfail(strict=False, reason='найдено при пробах 10.12.2026 (docs/v4/metodika_predlozheniya_2026-12-10.md, '
                   'раздел «Найдено при пробах», строка П-5): N2_2_18.lean::ne_zavisit_ot_pribyli, N3_8_9.lean::varB_ne_zavisit; '
                   'дефект не чинится до перепрогона')
def test_net_tavtologiy():
    assert tavtologii() == []
