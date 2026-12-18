"""Закоммиченные таблицы нагрузки популяции равны свежему расчёту ядра.

nk/run.py::run и nk/run2.py::run2 пишут восемь таблиц data/results (нагрузка домохозяйств и субъектов, первая волна и обе
волны, сводки). Расчёт идёт во временную папку и сравнивается с закоммиченными файлами: состав строк и столбцов и нечисловые
значения точно, числа с допуском 0,005 тг (шум последнего знака float между машинами, README_REPRODUCE.md, ошибкой не считается).
Правка ядра без пересборки результатов (К-4: шесть таких правок) делает тест красным. Сам тест в репозиторий ничего не пишет.
"""
import pathlib
import warnings

import pandas as pd

from nk import run, run2

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / 'data' / 'results'
FILES = ('households_burden.csv', 'subjects_burden.csv', 'summary_households.csv', 'summary_subjects.csv',
         'households_burden_all.csv', 'subjects_burden_all.csv', 'summary_households_all.csv', 'summary_subjects_all.csv')


def ravny(a_path, b_path, tol: float = 0.005) -> bool:
    if a_path.read_bytes() == b_path.read_bytes():
        return True
    a, b = pd.read_csv(a_path), pd.read_csv(b_path)
    if a.shape != b.shape or list(a.columns) != list(b.columns):
        return False
    num = [c for c in a.columns if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c])]
    for c in a.columns:
        if c in num:
            if ((a[c].fillna(0) - b[c].fillna(0)).abs() > tol).any() or (a[c].isna() != b[c].isna()).any():
                return False
        elif not (a[c].fillna('').astype(str) == b[c].fillna('').astype(str)).all():
            return False
    return True


def test_dopusk_lovit_izmenenie_chisla(tmp_path):
    src = RES / 'summary_subjects.csv'
    d = pd.read_csv(src)
    col = next(c for c in d.columns if pd.api.types.is_numeric_dtype(d[c]))
    d.loc[0, col] = d.loc[0, col] + 1.0
    d.to_csv(tmp_path / 'x.csv', index=False)
    assert not ravny(tmp_path / 'x.csv', src)
    assert ravny(src, src)


def test_tablicy_nagruzki_ravny_svezhemu_raschetu(tmp_path):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        run.run(out=tmp_path)
        run2.run2(out=tmp_path)
    otstali = [f for f in FILES if not ravny(tmp_path / f, RES / f)]
    assert otstali == [], f'таблицы отстали от ядра, пересобрать: python3 -m nk.run; python3 -m nk.run2: {otstali}'
