"""Сертификат и запись находки называют одни и те же числа (CLAUDE.md, «Сертификат на каждую находку», п. 4б:
«числа совпадают с реестром находки»).

Проверка в одну сторону: каждое число от 1000 из поля «Утверждение» шапки сертификата со статусом «готово» должно стоять
в записи действующей находки (docs/nahodki.md, docs/v2/nahodki.md, docs/v3/nahodki.md). «10 млн» и «10 000 000» считаются
одним числом, годы 1990-2035 не проверяются. Сигнал слабый: число может быть производным (МРП, сумма двух чисел записи),
поэтому срабатывание значит «прочитать и сверить», а не «ошибка». Не проверяет: что число получается по норме и ядром.
"""
import csv
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nk.analysis.nahodki_status import is_snyata  # noqa: E402

REGISTRY = ('docs/nahodki.md', 'docs/v2/nahodki.md', 'docs/v3/nahodki.md')
UNIT = {'тыс': 1e3, 'млн': 1e6, 'млрд': 1e9}


def chisla(text: str) -> set:
    t = text.replace(' ', ' ').replace(' ', ' ')
    out = set()
    for m in re.finditer(r'(\d+(?:[,.]\d+)?)\s*(тыс|млн|млрд)', t):
        out.add(int(round(float(m.group(1).replace(',', '.')) * UNIT[m.group(2)])))
    for m in re.finditer(r'(?<![\d.,])(\d{1,3}(?: \d{3})+|\d{4,})(?!\d)', t):
        out.add(int(m.group(1).replace(' ', '')))
    return {v for v in out if v >= 1000 and not 1990 <= v <= 2035}


def zapisi() -> dict:
    out, cur = {}, None
    for path in REGISTRY:
        for line in (ROOT / path).read_text(encoding='utf-8').split('\n'):
            if line.startswith('## '):
                m = re.match(r'## (Н\S*?)\.?\s+(.*)', line)
                cur = m.group(1).rstrip('.') if m else None
                if cur:
                    out[cur] = [m.group(2), '']
            if cur:
                out[cur][1] += line + '\n'
    return out


def rashozhdeniya():
    reg, bad, total = zapisi(), [], 0
    with open(ROOT / 'docs/v3/sertifikaty_spisok.csv', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            n = r['находка']
            if not r['статус'].startswith('готово') or n not in reg or is_snyata(reg[n][0]):
                continue
            p = ROOT / r['файл сертификата']
            if not p.exists():
                continue
            head = re.search(r'/-!(.*?)-/', p.read_text(encoding='utf-8'), re.S)
            stmt = re.search(r'Утверждение:(.*?)(?:\n\s*Данные:|$)', head.group(1), re.S) if head else None
            if not stmt:
                continue
            total += 1
            extra = sorted(chisla(stmt.group(1)) - chisla(reg[n][1]))
            if extra:
                bad.append((n, p.name, extra))
    return bad, total


def test_razbor_chisel():
    assert chisla('налог 1 398 665 тг, база 10 млн, 2026 год, ст. 600') == {1398665, 10000000}


def test_sertifikaty_chitayutsya():
    bad, total = rashozhdeniya()
    assert total > 350


@pytest.mark.xfail(strict=False, reason='найдено при пробах 10.12.2026 (docs/v4/metodika_predlozheniya_2026-12-10.md, '
                   'раздел «Найдено при пробах», строка П-6): у 68 из 407 сертификатов в «Утверждении» есть число, которого '
                   'нет в записи находки; сигнал слабый, каждое срабатывание читается в перепрогоне')
def test_chisla_utverzhdeniya_est_v_zapisi():
    bad, _ = rashozhdeniya()
    assert bad == []
