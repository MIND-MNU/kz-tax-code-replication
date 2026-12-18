"""Карта воспроизводимости reports/v3: какой модуль пишет каждый выход.

Для каждого файла в reports/v3 (включая img/) ищем в nk/, tools/, scripts/ модуль,
в котором имя файла стоит в кавычках (как путь или как имя внутри IMG/ROOT) рядом
с записью (write_text, savefig, to_csv, open(..., 'w')). Результат: docs/v3/reproduce_map.csv.

Файлы без такого модуля помечаются «вручную» (записаны редактором, генератора в репозитории нет).
Скрипт ничего не запускает: только читает исходники.

Запуск: python3 tools/reproduce_map.py
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT / 'reports' / 'v3'
OUT = ROOT / 'docs' / 'v3' / 'reproduce_map.csv'
SRC_DIRS = ['nk', 'tools', 'scripts']
WRITE_RE = re.compile(r"write_text|savefig|to_csv|to_excel|open\([^)]*['\"]w['\"]|\.write\(")
# Скрипты, которые называют отчёт и пишут в файл, но отчёт не создают: правят несколько строк в готовом тексте.
# Генератором такой скрипт не считается (К-4; та же ошибка метода, что Г4-49 у карты публикации 2).
NOT_GENERATORS = {
    'tools/citaty_pravki_p1.py': 'П-1: заменяет цитаты в готовых отчётах на дословные, сам отчёт не собирает',
}


def outputs():
    files = []
    for p in sorted(V3.rglob('*')):
        if p.is_file() and p.name != '.keep':
            files.append(p.relative_to(ROOT).as_posix())
    return files


def sources():
    for d in SRC_DIRS:
        for p in sorted((ROOT / d).rglob('*.py')):
            if '__pycache__' in p.parts:
                continue
            yield p


def main(out_path=OUT):
    outs = outputs()
    src = [(p, p.read_text(encoding='utf-8', errors='replace')) for p in sources()]
    rows = []
    for out in outs:
        base = out.split('/')[-1]
        rel = out[len('reports/v3/'):]  # путь внутри v3, например img/v3_graf.png
        found = []
        for p, text in src:
            quoted = re.compile(
                r"['\"](?:reports/v3/" + re.escape(rel) + r"|" + re.escape(rel) + r"|" + re.escape(base) + r")['\"]"
            )
            if not quoted.search(text):
                continue
            # запись должна быть в том же файле
            if not WRITE_RE.search(text):
                continue
            if p.relative_to(ROOT).as_posix() in NOT_GENERATORS:
                continue
            found.append(p.relative_to(ROOT).as_posix())
        if found:
            status = 'генератор найден'
            gen = '; '.join(found)
        else:
            status = 'вручную'
            gen = ''
        rows.append({'выход': out, 'статус': status, 'модуль': gen})
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['выход', 'статус', 'модуль'])
        w.writeheader()
        w.writerows(rows)
    auto = sum(1 for r in rows if r['статус'] == 'генератор найден')
    print(f'выходов: {len(rows)}, с генератором: {auto}, без генератора: {len(rows) - auto}')
    print(f'записано: {out_path}')
    return rows


if __name__ == '__main__':
    main()
