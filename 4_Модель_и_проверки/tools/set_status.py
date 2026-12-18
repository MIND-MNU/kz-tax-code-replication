"""Проставляет статусы в реестрах волны 2: python tools/set_status.py 'Глава 59' правила.json
Правила: список [статья, пункт|*, подпункт|*, статус, где, примечание]; применяется первое подходящее; уже проставленные не трогаются."""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def apply(name, key_fields, rules, chapters):
    path = ROOT / 'docs' / 'v2' / name
    rows = list(csv.DictReader(open(path, encoding='utf-8', newline='')))
    n = 0
    for r in rows:
        if r['глава'] not in chapters or r['статус']:
            continue
        for rule in rules:
            if all(x == '*' or x == r[k] for x, k in zip(rule[:len(key_fields)], key_fields)):
                r['статус'], r['где'], r['примечание'] = rule[len(key_fields)], rule[len(key_fields)+1], rule[len(key_fields)+2] if len(rule) > len(key_fields)+2 else r['примечание']
                n += 1
                break
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    return n, sum(1 for r in rows if r['глава'] in chapters and not r['статус'])
if __name__ == '__main__':
    spec = json.load(open(sys.argv[1], encoding='utf-8'))
    chapters = set(spec['главы'])
    for name, kf in (('pokrytie.csv', ['статья', 'пункт', 'подпункт']), ('svyazi.csv', ['статья', 'пункт', 'подпункт', 'упоминание'])):
        if name in spec:
            print(name, apply(name, kf, spec[name], chapters))
