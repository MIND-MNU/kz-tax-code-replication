"""Ж2-5: отсылки-перечни ст. 735, 754, 756, 757, 802, 803, 805, 819, 848 не теряют цели после первой."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLES = ['735', '754', '756', '757', '802', '803', '805', '819', '848', '66', '84', '99', '100', '125', '204', '209', '213', '216', '514', '518', '524', '530', '531', '578', '580', '590', '593', '597', '601', '672', '69', '687', '772']
WORD = re.compile(r'стат(?:ь[яеи]|ьей|ьями|ьях|ей|ью)\s+((?:\d+(?:-\d+)?(?:\s*[–-]\s*\d+)?[,и\s]*)+)')
NUM = re.compile(r'\d+(?:-\d+)?(?:\s*[–-]\s*\d+)?')


def test_every_article_in_list_has_row():
    rows = list(csv.DictReader(open(ROOT / 'docs/v2/svyazi.csv', encoding='utf-8')))
    for a in ARTICLES:
        text = (ROOT / f'sources/nk/st_{a.zfill(4)}.txt').read_text(encoding='utf-8')
        have = ' | '.join(r['цель статья'] for r in rows if r['статья'] == a)
        for m in WORD.finditer(text):
            for n in NUM.findall(m.group(1)):
                assert n in have, f'ст. {a}: цель «{n}» из перечня не в реестре связей'


def test_svyazi_every_row_has_13_fields():
    """Ж2-19 п. 1: у каждой строки docs/v2/svyazi.csv 13 полей (поле «где» с запятыми в кавычках)."""
    with open(ROOT / 'docs' / 'v2' / 'svyazi.csv', encoding='utf-8', newline='') as f:
        bad = [i + 1 for i, r in enumerate(csv.reader(f)) if len(r) != 13]
    assert not bad, bad


def test_svyazi_where_functions_exist():
    """Ж2-20: каждая «файл.py::функция» из «где» строк «учтено» существует в файле."""
    with open(ROOT / 'docs' / 'v2' / 'svyazi.csv', encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    col = [k for k in rows[0] if k.startswith('где')][0]
    bad = []
    for r in rows:
        if r.get('статус') != 'учтено':
            continue
        for path, fn in re.findall(r'(nk/[\w/]+\.py)::(\w+)', r[col]):
            fp = ROOT / path
            if not fp.exists() or not re.search(rf'\b(def|class)\s+{fn}\b|^{fn}\s*=|\b{fn}\b', fp.read_text(encoding='utf-8')):
                bad.append((r['статья'], path, fn))
    assert not bad, bad


def test_svyazi_chapters_in_list_have_row():
    """Ж2-21 п. 7: «главы N», «главой N» из статей перечня есть в целях реестра связей (ст. 848 п. 1)."""
    rows = list(csv.DictReader(open(ROOT / 'docs/v2/svyazi.csv', encoding='utf-8')))
    for a in ['848', '772']:
        text = (ROOT / f'sources/nk/st_{a.zfill(4)}.txt').read_text(encoding='utf-8')
        have = ' | '.join(r['цель статья'] for r in rows if r['статья'] == a)
        for n in re.findall(r'глав(?:ы|ой|е|ам|ами|ах)?\s+(\d+)', text):
            assert f'глава {n}' in have, f'ст. {a}: глава {n} не в реестре связей'
