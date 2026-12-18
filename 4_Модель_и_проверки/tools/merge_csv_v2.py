"""Слияние реестров docs/v2/*.csv при конфликте rebase: python3 tools/merge_csv_v2.py <версия_upstream> <моя_версия>.
Берётся версия upstream, поверх неё переносятся статусы из моей версии там, где у upstream статус пуст."""
import csv, io, subprocess, sys

KEYS = {'pokrytie.csv': ['глава', 'статья', 'пункт', 'подпункт', 'начало текста'],
        'svyazi.csv': ['глава', 'статья', 'пункт', 'подпункт', 'упоминание'], 'instituty.csv': ['понятие', 'определено']}


def load(rev, name):
    s = subprocess.run(['git', 'show', f'{rev}:docs/v2/{name}'], capture_output=True, text=True).stdout
    rd = csv.DictReader(io.StringIO(s, newline=''))
    return rd.fieldnames, list(rd)


def main(up_rev, my_rev):
    for name, k in KEYS.items():
        f, up = load(up_rev, name)
        _, mine = load(my_rev, name)
        m, seen = {}, {}
        for r in mine:
            kk = tuple(r[c] for c in k); n = seen.get(kk, 0); seen[kk] = n + 1; m[kk + (n,)] = r
        out, seen, ch = [], {}, 0
        for r in up:
            kk = tuple(r[c] for c in k); n = seen.get(kk, 0); seen[kk] = n + 1
            mr = m.get(kk + (n,))
            if mr and mr['статус'] and not r['статус']:
                r = dict(r); r['статус'], r['где'], r['примечание'] = mr['статус'], mr['где'], mr.get('примечание', '')
                ch += 1
            out.append(r)
        up_keys = set()
        seen2 = {}
        for r in up:
            kk = tuple(r[c] for c in k); n = seen2.get(kk, 0); seen2[kk] = n + 1; up_keys.add(kk + (n,))
        extra = [r for kk, r in m.items() if kk not in up_keys]       # строки, добавленные только в моей версии
        out.extend(extra)
        ch += len(extra)
        w = csv.DictWriter(open('docs/v2/' + name, 'w', encoding='utf-8', newline=''), fieldnames=f)
        w.writeheader(); w.writerows(out)
        print(name, ch)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
