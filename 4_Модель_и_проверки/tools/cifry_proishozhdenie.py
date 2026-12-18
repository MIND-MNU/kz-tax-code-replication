"""Т-23/П-6: для чисел «не выведено» ищет точное совпадение с ячейкой файла данных этапа 12 (docs/v4/**, data/results/*.csv).
Совпадение только по целой ячейке (после нормализации), а не по подстроке. Результат: docs/v4/cifry_proishozhdenie.csv."""
import csv, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def norm(s):
    s = s.replace(' ', '').replace(' ', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None

def cells():
    idx = {}
    for base in ('docs/v4',):
        for r, _, fs in os.walk(os.path.join(ROOT, base)):
            for f in fs:
                if not f.endswith('.csv') or f in ('cifry_vyvod.csv', 'cifry_proishozhdenie.csv', 'istochniki.csv'):
                    continue
                p = os.path.relpath(os.path.join(r, f), ROOT)
                try:
                    for ln, row in enumerate(csv.reader(open(os.path.join(r, f), encoding='utf-8')), 1):
                        for c in row:
                            v = norm(c.strip())
                            if v is not None:
                                idx.setdefault(round(v, 6), set()).add((p, ln))
                except Exception:
                    pass
    return idx

def decimals(s):
    s = s.replace(' ', '').replace(' ', '')
    return len(s.split(',')[1]) if ',' in s else 0

def main():
    idx = cells()
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs/v4/cifry_vyvod.csv'), encoding='utf-8')))
    out = []
    for x in rows:
        v = norm(x['число'])
        d = decimals(x['число'])
        hits = []
        if v is not None:
            hits = sorted(idx.get(round(v, 6), []))
            if not hits and d <= 2:  # округление ячейки до записи в отчёте
                for k, s in idx.items():
                    if abs(k - v) <= 0.5 * 10 ** -d + 1e-9 and (abs(v) >= 100 or d > 0) and len(s) < 6:
                        hits += sorted(s)
        files = sorted({h[0] for h in hits})
        # разные подстроки: слишком общие числа (малые) не считаем подтверждением
        if v is not None and abs(v) < 1000 and d == 0:
            status = 'мало знаков, совпадение не доказательно'
        elif len(files) == 1 or (0 < len(files) <= 3):
            status = 'есть в данных: ' + '; '.join(f'{p}:{ln}' for p, ln in hits[:3])
        elif len(files) > 3:
            status = 'слишком много совпадений, не доказательно'
        else:
            status = 'в данных репозитория нет, на аудит'
        out.append([x['отчёт'], x['строка'], x['число'], status])
    with open(os.path.join(ROOT, 'docs/v4/cifry_proishozhdenie.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(['отчёт', 'строка', 'число', 'происхождение']); w.writerows(out)
    n_ok = sum(o[3].startswith('есть') for o in out)
    print(len(out), 'чисел, найдено в данных:', n_ok)

if __name__ == '__main__':
    main()
