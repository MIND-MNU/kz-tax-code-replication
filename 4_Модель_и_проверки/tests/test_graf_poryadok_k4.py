"""К-4 (PLAN4.md): nk/analysis/graf.py не зависит от PYTHONHASHSEED.

Две сборки с разными значениями совпадают побайтно между собой и с закоммиченными reports/v3/graf.md и
data/results/v3_graf.csv. Раньше рёбра графа добавлялись в порядке обхода множества, и от запуска к запуску менялись
порядок строк и состав первых 25 строк при равном показателе. Сборка идёт во временную папку.
"""
import os
import pathlib
import subprocess
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _build_graf(tmp, seed):
    out = tmp / f'seed{seed}'
    out.mkdir()
    prog = ('import sys; sys.path.insert(0, %r); from nk.analysis import graf; '
            'graf.write(%r, %r, %r)') % (str(ROOT), str(out / 'graf.md'), str(out / 'v3_graf.csv'), str(out / 'v3_graf.png'))
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    res = subprocess.run([sys.executable, '-c', prog], cwd=ROOT, env=env, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    return out


def test_graf_ne_zavisit_ot_pythonhashseed(tmp_path):
    a = _build_graf(tmp_path, 1)
    b = _build_graf(tmp_path, 4242)
    for name in ('graf.md', 'v3_graf.csv'):
        assert (a / name).read_bytes() == (b / name).read_bytes(), name
    assert (a / 'graf.md').read_bytes() == (ROOT / 'reports/v3/graf.md').read_bytes()
    assert (a / 'v3_graf.csv').read_bytes() == (ROOT / 'data/results/v3_graf.csv').read_bytes()


def test_graf_poryadok_pri_ravnom_pokazatele_po_nomeru_stati():
    df = pd.read_csv(ROOT / 'data/results/v3_graf.csv', dtype=str)
    from nk.analysis.graf import nkey
    prev = None
    for r in df.itertuples():
        cur = (-int(r.зависящих_расчётных), nkey(r.статья))
        assert prev is None or prev < cur, (prev, cur)
        prev = cur
    assert nkey('37') < nkey('37-1') < nkey('38')
