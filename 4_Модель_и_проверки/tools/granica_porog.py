"""М-3 часть 2: граница порога (строго больше / не больше / не меньше) по числам обоих текстов НК.

Для каждого числа пункта берётся оператор рядом с ним: в русском перед числом («свыше», «не более»,
«не менее», «менее», «до ... включительно»), в казахском после числа («астам», «асатын», «аспайтын»,
«кем емес», «қоса алғанда»). Флаг: у одного и того же числа в двух текстах оба оператора найдены и
они разные (строгое против нестрогого). Не решает, есть ли дефект: места для чтения.
Запуск из корня: python3 tools/granica_porog.py  (пишет docs/v4/granica_porog_mesta.csv)"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rus_kaz_mech as M  # noqa: E402

NUMRE = r'(\d[\d  ]*\d|\d)(?:[,.]\d+)?'
RU = [
    ('LE', re.compile(r'(?:не\s+более|не\s+превышающ\w+|не\s+превышает|не\s+выше)\s+(?:\w+\s+){0,2}?' + NUMRE, re.I)),
    ('GE', re.compile(r'(?:не\s+менее|не\s+ниже|не\s+меньше)\s+(?:\w+\s+){0,2}?' + NUMRE, re.I)),
    ('GT', re.compile(r'(?<!не\s)(?:свыше|более|превышающ\w+|превышает|выше)\s+(?:\w+\s+){0,2}?' + NUMRE, re.I)),
    ('LT', re.compile(r'(?<!не\s)(?:менее|ниже|меньше)\s+(?:\w+\s+){0,2}?' + NUMRE, re.I)),
    ('LE', re.compile(r'до\s+' + NUMRE + r'(?:\s+\w+){0,4}?\s+включительно', re.I)),
]
KK = [
    ('LE', re.compile(NUMRE + r'[^\d.;:]{0,60}?(?:аспайтын|аспаса|асырмай|артық\s+емес|жоғары\s+емес|қоса\s+алғанда|қоса\s+алғанға)', re.I)),
    ('GE', re.compile(NUMRE + r'[^\d.;:]{0,60}?(?:кем\s+емес|кемінде|төмен\s+емес|аз\s+емес|кем\s+болмайтын)', re.I)),
    ('GT', re.compile(NUMRE + r'[^\d.;:]{0,40}?(?:астам|асатын|асқан|асса|артық(?!\s+емес)|жоғары(?!\s+емес))', re.I)),
    ('LT', re.compile(NUMRE + r'[^\d.;:]{0,40}?(?:төмен(?!\s+емес|дет)|кем(?!\s+емес|\s+болма))', re.I)),
]


def norm(s):
    return re.sub(r'[  ]', '', s)


def ops(text, table):
    out = {}
    for name, rx in table:
        for m in rx.finditer(text):
            out.setdefault(norm(m.group(1)), set()).add(name)
    return out


def main():
    kk = M.kk_articles()
    rows, tot = [], 0
    for n in range(1, 849):
        ru, k = M.ru_article(n), kk.get(n, [])
        if not ru or not k:
            continue
        R, K = M.split(ru), M.split(k)
        for key in sorted(set(R) & set(K)):
            r, q = R[key], K[key].replace('i', 'і').replace('I', 'І')
            a, b = ops(r, RU), ops(q, KK)
            for num in sorted(set(a) & set(b)):
                tot += 1
                # LE в каз включает «қоса алғанда» вместе с кандидатами; считаем конфликт, когда множества не пересекаются
                if not (a[num] & b[num]):
                    rows.append(dict(статья=n, ключ=key, число=num, рус=','.join(sorted(a[num])), каз=','.join(sorted(b[num])),
                                     рус_текст=r[:300], каз_текст=q[:300]))
    out = M.ROOT / 'docs/v4/granica_porog_mesta.csv'
    with out.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['статья', 'ключ', 'число', 'рус', 'каз', 'рус_текст', 'каз_текст'])
        w.writeheader()
        w.writerows(rows)
    print('чисел с оператором в обоих текстах', tot, 'конфликтов', len(rows))


if __name__ == '__main__':
    main()
