"""В3-14 остаток: ссылки форм вида «подпунктом K пункта N статьи M Налогового кодекса»: есть ли в sources/nk/st_M.txt пункт N и в нём подпункт «K)».
Результат data/results/v3_formy_podpunkty.csv (статья, пункт, подпункт, строка файла форм, итог). Подпункты со знаком «-1» и перечни «2)-10)» берутся по первому номеру."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORMS = ROOT / 'sources/forms/formy_nalogovoy_otchetnosti_rus.txt'
REF = re.compile(r'подпункт\w*\s+(?P<sp>\d+(?:-\d+)?)\)?\s+пункт\w*\s+(?P<p>\d+(?:-\d+)?)\s+стать\w+\s+(?P<a>\d+(?:-\d+)?)\s+(?:настоящего\s+)?(?:Налогов\w+\s+кодекс\w+)')


def item(art, p):
    """текст пункта p статьи art: от строки «p. » до следующего пункта; None если статьи нет"""
    f = ROOT / 'sources/nk' / f'st_{int(art.split("-")[0]):04d}.txt'
    if not f.exists():
        return None
    lines = f.read_text(encoding='utf-8').splitlines()
    if not any(re.match(r'\d+(?:-\d+)?\.\s', ln) for ln in lines[1:]):
        return '\n'.join(lines[1:]) if p == '1' else ''     # статья без нумерованных пунктов (ст. 681): весь текст это пункт 1
    out, on = [], False
    for ln in lines[1:]:
        m = re.match(r'(\d+(?:-\d+)?)\.\s', ln)
        if m:
            on = (m.group(1) == p)
        if on:
            out.append(ln)
    return '\n'.join(out) if out else ('' if len(lines) > 1 else None)


def run(path=ROOT / 'data/results/v3_formy_podpunkty.csv'):
    lines = FORMS.read_text(encoding='utf-8').splitlines()
    rows = []
    for i, ln in enumerate(lines, 1):
        for m in REF.finditer(ln):
            sp, p, a = m.group('sp'), m.group('p'), m.group('a')
            body = item(a, p)
            if body is None:
                res = 'статьи нет в sources/nk'
            elif body == '':
                res = 'пункта нет'
            elif re.search(r'(?m)^' + re.escape(sp) + r'\)', body):
                res = 'есть'
            elif re.search(r'(?m)^\d+\)', body) is None:
                res = 'в пункте нет подпунктов'
            else:
                res = 'подпункта нет'
            rows.append({'строка_файла': i, 'статья': a, 'пункт': p, 'подпункт': sp, 'итог': res})
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['строка_файла', 'статья', 'пункт', 'подпункт', 'итог'])
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    import collections
    r = run()
    print(len(r), collections.Counter(x['итог'] for x in r))
    for x in r:
        if x['итог'] != 'есть':
            print(x)
