"""11.1: сверка графа отсылок docs/v3/graf_otsylok.csv с реестрами связей docs/svyazi.csv и docs/v2/svyazi.csv (пары статья НК -> статья НК)."""
import re
import pathlib
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]


def nums(x):
    out = []
    for m in re.finditer(r'(\d+(?:-\d+)?)(?:\s*[–-]\s*(\d+))?', x):
        a, b = m[1], m[2]
        if b and '-' not in a:
            out += [str(i) for i in range(int(a), int(b) + 1)]
        else:
            out.append(a)
    return out


def pairs():
    g = pd.read_csv(ROOT / 'docs/v3/graf_otsylok.csv', dtype=str).fillna('')
    g = g[(g.акт_откуда == 'НК') & (g.тип == 'статья') & (g.акт_куда == 'НК')]
    gst = {p for p in zip(g.статья_откуда, g.статья_куда) if p[0] != p[1]}
    r = pd.concat([pd.read_csv(ROOT / f, dtype=str).fillna('') for f in ('docs/svyazi.csv', 'docs/v2/svyazi.csv')])
    r = r[~r.акт.str.contains('Социал|Предприним|Бюджет|Гражд|Закон|об |Об ')]
    rst = set()
    for a, b in zip(r['статья'], r['цель статья']):
        if re.match(r'\d', b):
            rst |= {(a, t) for t in nums(b) if t != a}
    return gst, rst


if __name__ == '__main__':
    gst, rst = pairs()
    k = lambda x: (int(x[0].split('-')[0]), x[1])
    print(len(gst), len(rst), 'граф без реестра:', sorted(gst - rst, key=k), 'реестр без графа:', len(rst - gst))
