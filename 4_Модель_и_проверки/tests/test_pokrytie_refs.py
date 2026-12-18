"""Графа «где» реестров ссылается на существующие файлы, тесты и имена в модулях (чтобы реестр не врал о коде)."""
import csv
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = re.compile(r'(nk/[\w/]+\.py|tests/\w+\.py|tools/\w+\.py)(::(\w+))?')
NAME = re.compile(r'\b([A-Za-z_][A-Za-z_0-9]{3,})\b')
SKIP = {'nk', 'tests', 'tools', 'для', 'при', 'если', 'как', 'вне', 'модели'}


def _rows(name):
    with open(ROOT / 'docs' / name, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def _check(name):
    bad = []
    for r in _rows(name):
        g = r['где']
        pieces = [x for s in g.split(';') for x in re.split(r'(?=\b(?:nk|tests|tools)/)', s) if x.strip()]
        for seg in pieces:
            m = FILE.match(seg.strip())
            if not m:
                continue
            seg = seg.strip()
            path = ROOT / m.group(1)
            if not path.exists():
                bad.append((r['статья'], 'нет файла', m.group(1)))
                continue
            src = path.read_text(encoding='utf-8')
            if m.group(3):
                if f'def {m.group(3)}' not in src:
                    bad.append((r['статья'], 'нет теста', m.group(0)))
                continue
            after = seg[m.end():].split('(')[0]
            for n in NAME.findall(after):
                if n in SKIP or not re.search(r'[a-z_]', n) and not n.isupper():
                    continue
                if n not in src and not list((ROOT / 'nk').rglob(n + '.py')):
                    bad.append((r['статья'], 'нет имени ' + n, m.group(1)))
    return bad


def test_pokrytie_refs_exist():
    bad = _check('pokrytie.csv')
    assert not bad, f'ссылки «где» pokrytie.csv не найдены: {bad[:10]}'


def test_svyazi_refs_exist():
    bad = _check('svyazi.csv')
    assert not bad, f'ссылки «где» svyazi.csv не найдены: {bad[:10]}'
