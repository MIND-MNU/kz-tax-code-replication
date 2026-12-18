"""М-3 часть 1: сплошной поиск класса «граница одного дня» по обоим текстам НК (по пунктам и подпунктам).

Классы границы: не позднее, не ранее, включительно (по день), не более, не менее. Для каждого пункта или подпункта
считается число оборотов в русском и государственном тексте; расхождение числа = место для чтения (не решение).
Запуск из корня: python3 tools/granica_dnya.py   (пишет docs/v4/granica_dnya_mesta.csv)"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rus_kaz_mech as M  # noqa: E402

ROOT = M.ROOT
CLASSES = {
    'не позднее': (r'не позднее', r'кешіктір\w*мей|кешіктір\w*мейтін'),
    'не ранее': (r'не ранее', r'ерте емес|бұрын емес'),
    'включительно': (r'включительно', r'қоса алғанда|қоса алғанға'),
    'не более': (r'не более|не превышающ\w+|не превышает|не выше', r'аспайтын|артық емес|аспауға|аспаса|жоғары емес'),
    'не менее': (r'не менее|не ниже|не меньше', r'кем емес|кемінде|төмен емес|кем болма\w*|аз емес'),
}


def main():
    rows, per = [], {k: [0, 0, 0] for k in CLASSES}
    kk = M.kk_articles()
    for n in range(1, 849):
        ru = M.ru_article(n)
        k = kk.get(n, [])
        if not ru or not k:
            continue
        R, K = M.split(ru), M.split(k)
        for key in sorted(set(R) | set(K)):
            r, q = R.get(key, ''), K.get(key, '').replace('i', 'і').replace('I', 'І')
            for name, (rr, kr) in CLASSES.items():
                a, b = len(re.findall(rr, r, flags=re.I)), len(re.findall(kr, q, flags=re.I))
                per[name][0] += a
                per[name][1] += b
                if a != b:
                    per[name][2] += 1
                    rows.append(dict(статья=n, ключ=key, класс=name, рус=a, каз=b, рус_текст=r[:400], каз_текст=q[:400]))
    out = ROOT / 'docs/v4/granica_dnya_mesta.csv'
    with out.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['статья', 'ключ', 'класс', 'рус', 'каз', 'рус_текст', 'каз_текст'])
        w.writeheader()
        w.writerows(rows)
    for name, (a, b, c) in per.items():
        print(f'{name}: рус {a}, каз {b}, мест с расхождением числа {c}')
    print('строк', len(rows))


if __name__ == '__main__':
    main()
