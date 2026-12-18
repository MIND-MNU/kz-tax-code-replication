"""11.4 (углубить): знаки сравнения «не более / не менее / менее / более (свыше)» рядом с числом в русском и казахском текстах НК.
Для каждой статьи множество пар (число, знак) должно совпасть. Расхождение = кандидат: граница включена в одном тексте и не включена в другом (Н3.5-14)."""
import re
import pathlib
import pandas as pd
from collections import Counter
from nk.analysis import rus_kaz as R

ROOT = pathlib.Path(__file__).resolve().parents[2]
N = r'(\d+(?:[  ]\d{3})*(?:,\d+)?)'
RU = [  # (знак, регулярка с числом в группе 1); проверяются по порядку, найденный участок второй раз не берётся
    ('LE', r'не\s+(?:(?:долж|мож)\w+\s+)?(?:более|превышать|превышает|превышающ\w+)\s+(?:чем\s+)?' + N),
    ('GE', r'не\s+менее\s+' + N),
    ('GE', N + r'[^.;\d]{0,30}?или\s+более'),
    ('LT', r'менее\s+' + N),
    ('GT', r'(?:более|свыше|превыш\w+)\s+' + N),
]
KZ = [  # число стоит перед знаком: «50 пайыздан аз», «50 пайыздан аспайды»; допускаем до 40 знаков между
    ('LE', N + r'[^.;\d]{0,40}?(?:аспа\w+|аспағанда|аспауы)'),
    ('GE', N + r'[^.;\d]{0,40}?(?:кем\s+емес|кем\s+болмай\w+|кем\s+болмағанда)'),
    ('GE', N + r'[^.;\d]{0,30}?(?:немесе|және)\s+одан\s+(?:жоғары|көп|артық)'),
    ('LT', N + r'[^.;\d]{0,40}?\b(?:аз|кем|төмен)\b(?!\s+емес)(?!\s+болмай)'),
    ('GT', N + r'[^.;\d]{0,40}?(?:астам|артық|асатын|асқан|жоғары|көп)'),
]


def norm(x):
    return x.replace(' ', '').replace(' ', '')


def pairs(text, spec):
    c = Counter()
    for sign, rx in spec:
        used = []
        for m in re.finditer(rx, text, re.I):
            c[(norm(m.group(1)), sign)] += 1
            used.append((m.start(), m.end()))
        # участок, взятый знаком, закрывается для следующих знаков (замена на пробелы)
        text = ''.join(' ' if any(a <= i < b for a, b in used) else ch for i, ch in enumerate(text)) if used else text
    return c


FILES = {'НК': ('nk2025_rus.txt', 'nk2025_kaz.txt'), 'СК': ('social_rus.txt', 'social_kaz.txt')}


def compare(act='НК'):
    ru = R.split_articles(R.SRC / FILES[act][0], False)
    kz = R.split_articles(R.SRC / FILES[act][1], True)
    out = []
    for n in ru:
        if n not in kz:
            continue
        a, b = pairs(ru[n], RU), pairs(kz[n], KZ)
        only_r = a - b
        # у обоих текстов число могло получить другой знак: ищем то же число с другим знаком в казахском
        for (num, sign), k in only_r.items():
            other = [s for (nb, s) in b if nb == num and s != sign]
            if other:
                out.append(dict(акт=act, статья=n, число=num, рус=sign, каз=','.join(sorted(set(other))), вид='знак различается'))
    return pd.DataFrame(out)


if __name__ == '__main__':
    d = pd.concat([compare(a) for a in FILES], ignore_index=True)
    d.to_csv(ROOT / 'data/results/v3_znak_sravneniya.csv', index=False)
    print(len(d)); print(d.to_string())
