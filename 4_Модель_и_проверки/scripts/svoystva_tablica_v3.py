"""В3-12: сводная таблица «развилка с переключателем -> тест ветки B -> строка каталога свойств».
Вход: docs/v3/perekljuchateli.csv, docs/v3/razvilki_obe_vetvi.csv, docs/v3/svoystva.md.
Выход: docs/v3/svoystva_tablica.csv. Запуск из корня: python3 scripts/svoystva_tablica_v3.py"""
import csv
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def build():
    reg = list(csv.DictReader((ROOT / 'docs/v3/perekljuchateli.csv').open(encoding='utf-8')))
    obe = {(r['модуль'], r['функция'], r['переключатель']): r
           for r in csv.DictReader((ROOT / 'docs/v3/razvilki_obe_vetvi.csv').open(encoding='utf-8'))}
    doc = (ROOT / 'docs/v3/svoystva.md').read_text(encoding='utf-8').split('\n')
    cut = next((i for i, l in enumerate(doc) if l.startswith('## Таблица развилок с переключателем')), len(doc))
    doc = doc[:cut]  # сам раздел с таблицей в поиск не входит
    out = []
    for r in reg:
        key = (r['модуль'], r['функция'], r['переключатель'])
        o = obe.get(key, {})
        pat = re.compile(r'\b' + re.escape(r['функция']) + r'\b')
        lines = [i + 1 for i, l in enumerate(doc) if pat.search(l)]
        out.append({
            'модуль': r['модуль'], 'функция': r['функция'], 'переключатель': r['переключатель'],
            'умолчание': r['умолчание'],
            'ветка B в тестах': o.get('альтернативная ветка', 'нет данных'),
            'файлы тестов': o.get('файлы', ''),
            'строки svoystva.md': ' '.join(map(str, lines)),
        })
    return out


def main():
    rows = build()
    with (ROOT / 'docs/v3/svoystva_tablica.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    n = len(rows)
    b = sum(r['ветка B в тестах'] == 'да' for r in rows)
    d = sum(bool(r['строки svoystva.md']) for r in rows)
    print(f'строк {n}, ветка B в тестах: да {b}, нет/не распознана {n - b}, названы в svoystva.md {d}, не названы {n - d}')


if __name__ == '__main__':
    main()
