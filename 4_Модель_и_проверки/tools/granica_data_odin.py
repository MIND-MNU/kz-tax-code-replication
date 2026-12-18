"""М-3 часть 4 (В4-43 п. 3): даты с предлогом только в русском тексте и «со дня» против «бастап» (НК, СК, ОСМС).

а) Дата «число + месяц» с предлогом есть в русском пункте, а казахская пара (число + месяц + слово) не распознана:
   выписываем рядом дату по-русски и дату по-казахски (число и основа месяца) с соседними словами.
б) 77 пунктов, где число оборотов «со дня» (рус) и «бастап» (каз) разное: выписываем обороты с окружением.
Запуск из корня: python3 tools/granica_data_odin.py (пишет docs/v4/granica_data_odin.csv и granica_sodnya_odin.csv)"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rus_kaz_mech as M  # noqa: E402
import granica_data as G  # noqa: E402

KK_DATE = re.compile(r'(\d{1,2})\s+(' + '|'.join(G.MON.values()) + r')\w*((?:\s+\S+){0,3})', re.I)
SINCE_RU = re.compile(r'(?:со\s+дня|с\s+даты|с\s+момента|со\s+времени)((?:\s+\S+){0,6})', re.I)
SINCE_KK = re.compile(r'((?:\S+\s+){0,6})(?:күнінен|күннен|мезгілінен|сәтінен)\s+бастап', re.I)


def a_part():
    rows = []
    for name, ru_dir, kk_file, last in G.CORPORA:
        M.RU_DIR, M.KK_FILE, M._KK_CACHE = M.ROOT / ru_dir, M.ROOT / kk_file, None
        kk = M.kk_articles()
        for n in range(1, last + 1):
            ru, k = M.ru_article(n), kk.get(n, [])
            if not ru or not k:
                continue
            R, K = M.split(ru), M.split(k)
            for key in sorted(set(R) & set(K)):
                r, q = R[key], K[key].replace('i', 'і').replace('I', 'І')
                a, b = G.ru_dates(r), G.kk_dates(q)
                for d in sorted(set(a) - set(b)):
                    inv = G.MON[d[1]]
                    kz = [m.group(0).strip() for m in KK_DATE.finditer(q) if int(m.group(1)) == d[0] and m.group(2).lower() == inv]
                    ru_ctx = [m.group(0) for m in re.finditer(r'(?:до|по|после|позже|с|со|не\s+позднее|не\s+ранее)\s+%d\s+%s(?:\s+\S+){0,3}' % (d[0], d[1]), r, re.I)]
                    rows.append(dict(корпус=name, статья=n, ключ=key, дата=f'{d[0]} {d[1]}', рус_класс=','.join(sorted(a[d])), рус=' | '.join(ru_ctx)[:200],
                                     каз=' | '.join(kz)[:200], каз_дата_есть='да' if kz else 'нет'))
    return rows


def b_part():
    rows = []
    for name, ru_dir, kk_file, last in G.CORPORA:
        M.RU_DIR, M.KK_FILE, M._KK_CACHE = M.ROOT / ru_dir, M.ROOT / kk_file, None
        kk = M.kk_articles()
        for n in range(1, last + 1):
            ru, k = M.ru_article(n), kk.get(n, [])
            if not ru or not k:
                continue
            R, K = M.split(ru), M.split(k)
            RH, KH = {}, {}
            for d, src in ((RH, R), (KH, K)):
                for kk_, v in src.items():
                    d[kk_.split('.')[0]] = d.get(kk_.split('.')[0], '') + ' ' + v
            for key in sorted(set(RH) | set(KH)):
                rt, kt = RH.get(key, ''), KH.get(key, '').replace('i', 'і')
                x = [m.group(0) for m in SINCE_RU.finditer(rt)]
                y = [m.group(0) for m in SINCE_KK.finditer(kt)]
                if len(x) != len(y):
                    z = len(re.findall(r'кейін', kt))
                    rows.append(dict(корпус=name, статья=n, ключ=key, рус_число=len(x), каз_число=len(y), каз_кейін=z,
                                     рус=' || '.join(x)[:300], каз=' || '.join(y)[:300]))
    return rows


ANN = re.compile(r'\d\d\.\d\d\.\d{4} № [\w-]+ \([^)]*бастап')
EXT_RU = re.compile(r'со\s+дня|с\s+даты|с\s+момента|со\s+времени|с\s+первого\s+числа|начиная\s+с', re.I)


def klass(x, rt, kt):
    """Класс места после чтения обоих текстов (чтение: docs/v4/granica_data.md, часть 4)."""
    key = (x['корпус'], str(x['статья']), str(x['ключ']))
    if key == ('СК', '256', '8'):
        return 'известная находка Н3.6-27: срока шести месяцев в каз тексте нет'
    ann = len(ANN.findall(kt))
    if not int(x['каз_число']) and int(x['рус_число']):
        return 'перевод: «с момента, с даты, со дня» передано «кезден бастап», «күннен бері», «басталған»; смысл совпадает'
    if not int(x['рус_число']) and ann:
        return 'сноска о вводе поправки в действие (не норма кодекса); рус «по истечении 60 дней после дня опубликования», каз «жарияланған күнінен бастап ... өткен соң»'
    if len(re.findall(r'(?:күнінен|күннен|күні|мезгілінен|сәтінен)\s+бастап', kt)) - ann > len(EXT_RU.findall(rt)):
        return 'структура: оборот во вводной части рус текста (или «с даты ... до даты»), в каз тексте повторён по подпунктам; смысл совпадает'
    return 'число оборотов разное только из-за сносок и формы слов; смысл совпадает'


def b_part_classed():
    out = b_part()
    for x in out:
        name, ru_dir, kk_file, last = [c for c in G.CORPORA if c[0] == x['корпус']][0]
        M.RU_DIR, M.KK_FILE, M._KK_CACHE = M.ROOT / ru_dir, M.ROOT / kk_file, None
        R, K = M.split(M.ru_article(int(x['статья']))), M.split(M.kk_articles()[int(x['статья'])])
        rt = ' '.join(v for k, v in R.items() if k.split('.')[0] == x['ключ'])
        kt = ' '.join(v for k, v in K.items() if k.split('.')[0] == x['ключ']).replace('i', 'і')
        x['класс'] = klass(x, rt, kt)
    return out


def main():
    for fn, data in (('granica_data_odin.csv', a_part()), ('granica_sodnya_odin.csv', b_part_classed())):
        with (M.ROOT / 'docs/v4' / fn).open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
        print(fn, len(data))


if __name__ == '__main__':
    main()
