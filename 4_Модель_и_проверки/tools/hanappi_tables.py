"""12.T6: разбор таблиц 2-15 из текста Hanappi (2018), OECD Taxation Working Papers No. 38 (pdftotext -layout).
Запуск: python3 tools/hanappi_tables.py <текст.txt> <выход.csv>. Заголовок таблицы стоит под её строками."""
import csv
import re
import sys

ASSETS = ['MAP', 'OFB', 'MAE', 'TRA', 'COM', 'POW', 'SOL', 'PC', 'RD', 'SW']


def parse(path):
    lines = open(path, encoding='utf-8').read().split('\n')
    rows, buf = [], []
    for ln in lines:
        m = re.search(r'Table (\d+): (.*?)(\s*$)', ln)
        if m and int(m.group(1)) <= 15 and ln.strip().startswith('Table'):
            tab, title = int(m.group(1)), m.group(2).strip()
            for name, vals in buf:
                rows.append([tab, title, name] + vals)
            buf = []
            continue
        m = re.match(r'\s+([A-Za-z][A-Za-z .]+?)\s{2,}((?:-?\d+\.\d\s+|-\s+)+)', ln + ' ')
        if m:
            toks = m.group(2).split()
            if len(toks) >= 9:
                buf.append((m.group(1).strip(), (toks + ['-'] * 10)[:10]))
    return rows


if __name__ == '__main__':
    rows = parse(sys.argv[1])
    with open(sys.argv[2], 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['таблица', 'название', 'страна'] + ASSETS)
        w.writerows(rows)
    print(len(rows))
