"""М-3 часть 3: предлоги границы у календарных дат в обоих текстах НК (по пунктам и подпунктам).

Класс у даты «число + месяц»: до (kz: дейін), с/со дня (kz: бастап), после (kz: кейін), по (kz: дейін).
Русский текст: предлог перед датой («до 31 марта», «с 1 января»), «со дня», «с даты». Казахский текст: слово после даты
(«31 наурызға дейін», «1 қаңтардан бастап»). Флаг: у одной и той же даты в пункте классы не пересекаются
(до против бастап и т. п.). Места для чтения, не решение.
Запуск из корня: python3 tools/granica_data.py   (пишет docs/v4/granica_data_mesta.csv)"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rus_kaz_mech as M  # noqa: E402

MON = {'января': 'қаңтар', 'февраля': 'ақпан', 'марта': 'наурыз', 'апреля': 'сәуір', 'мая': 'мамыр', 'июня': 'маусым',
       'июля': 'шілде', 'августа': 'тамыз', 'сентября': 'қыркүйек', 'октября': 'қазан', 'ноября': 'қараша', 'декабря': 'желтоқсан'}
RU_RX = re.compile(r'(до|по|после|позже|с|со|не\s+позднее|не\s+ранее)\s+(\d{1,2})\s+(' + '|'.join(MON) + r')', re.I)
KK_RX = re.compile(r'(\d{1,2})\s+(' + '|'.join(MON.values()) + r')\w*\s+((?:\w+\s+){0,2}?)(дейін|бастап|кейін|кешіктір\w*мей|ерте\s+емес|қоса\s+алғанда)', re.I)
RU_CLASS = {'до': 'ДО', 'по': 'ДО', 'после': 'ПОСЛЕ', 'позже': 'ПОСЛЕ', 'с': 'С', 'со': 'С', 'не позднее': 'ДО', 'не ранее': 'С'}
KK_CLASS = {'дейін': 'ДО', 'бастап': 'С', 'кейін': 'ПОСЛЕ', 'кешіктірмей': 'ДО', 'ерте емес': 'С', 'қоса алғанда': 'ДО'}


def ru_dates(t):
    out = {}
    for m in RU_RX.finditer(t):
        key = (int(m.group(2)), m.group(3).lower())
        out.setdefault(key, set()).add(RU_CLASS[re.sub(r'\s+', ' ', m.group(1).lower())])
    return out


def kk_dates(t):
    inv = {v: k for k, v in MON.items()}
    out = {}
    for m in KK_RX.finditer(t):
        key = (int(m.group(1)), inv[m.group(2).lower()])
        out.setdefault(key, set()).add(KK_CLASS[re.sub(r'\s+', ' ', re.sub(r'кешіктір\w*мей', 'кешіктірмей', m.group(4).lower()))])
    return out


CORPORA = [('НК', 'sources/nk', 'sources/nk2025_kaz.txt', 848), ('СК', 'sources/social', 'sources/social_kaz.txt', 263),
           ('ОСМС', 'sources/osms', 'sources/osms_kaz.txt', 41)]
SINCE = {'со дня': (r'(?:со\s+дня|с\s+даты|с\s+момента|со\s+времени)', r'(?:күнінен|күннен|мезгілінен|сәтінен)\s+бастап')}


def corpus(name, ru_dir, kk_file, last):
    M.RU_DIR, M.KK_FILE, M._KK_CACHE = M.ROOT / ru_dir, M.ROOT / kk_file, None
    rows, stat, since = [], [0, 0, 0], []
    kk = M.kk_articles()
    for n in range(1, last + 1):
        ru, k = M.ru_article(n), kk.get(n, [])
        if not ru or not k:
            continue
        R, K = M.split(ru), M.split(k)
        RH, KH = {}, {}
        for d, src in ((RH, R), (KH, K)):      # «со дня»: счёт по пункту целиком, подпункты по-разному разбиты в двух текстах
            for kk_, v in src.items():
                d[kk_.split('.')[0]] = d.get(kk_.split('.')[0], '') + ' ' + v
        for key in sorted(set(RH) | set(KH)):
            x = len(re.findall(SINCE['со дня'][0], RH.get(key, ''), re.I))
            y = len(re.findall(SINCE['со дня'][1], KH.get(key, '').replace('i', 'і'), re.I))
            if x != y:
                since.append(dict(корпус=name, статья=n, ключ=key, рус=x, каз=y, рус_текст=RH.get(key, '')[:300], каз_текст=KH.get(key, '')[:300]))
        for key in sorted(set(R) & set(K)):
            r, q = R[key], K[key].replace('i', 'і').replace('I', 'І')
            a, b = ru_dates(r), kk_dates(q)
            stat[0] += len(a)
            stat[1] += len(b)
            for d in sorted(set(a) & set(b)):
                stat[2] += 1
                if not (a[d] & b[d]):
                    rows.append(dict(корпус=name, статья=n, ключ=key, дата=f'{d[0]} {d[1]}', рус=','.join(sorted(a[d])), каз=','.join(sorted(b[d])),
                                     рус_текст=r[:300], каз_текст=q[:300]))
    return rows, stat, since


def main():
    rows, since = [], []
    for c in CORPORA:
        r, st, sn = corpus(*c)
        rows += r
        since += sn
        print(c[0], 'дат с предлогом: рус', st[0], 'каз', st[1], 'в обоих', st[2], 'конфликтов', len(r), '; «со дня» против «бастап»: мест с разным числом', len(sn))
    for fn, data, cols in (('granica_data_mesta.csv', rows, ['корпус', 'статья', 'ключ', 'дата', 'рус', 'каз', 'рус_текст', 'каз_текст']),
                           ('granica_sodnya_mesta.csv', since, ['корпус', 'статья', 'ключ', 'рус', 'каз', 'рус_текст', 'каз_текст'])):
        with (M.ROOT / 'docs/v4' / fn).open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(data)


if __name__ == '__main__':
    main()
