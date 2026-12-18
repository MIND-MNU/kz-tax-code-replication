"""В3-74: таблица раздела «nk/ipn: gains, ...» в reports/v3/mutanty_polnye.md сверена с data/results/v3_mutants_ipn2.csv."""
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_ipn2_csv_matches_report():
    d = pd.read_csv(ROOT / 'data/results/v3_mutants_ipn2.csv')
    до = d[d.прогон == 'до']
    после = d[d.прогон == 'после']
    assert len(до) == 413 and (до.итог == 'выжил').sum() == 57 and len(после) == 57
    assert (после.итог == 'выжил').sum() == 37
    assert after_by_module(после) == {'reductions': 9, 'other': 12, 'ip_income': 6, 'gains': 3, 'income_kinds': 3, 'non_income': 3, 'asset_declaration': 1}
    text = (ROOT / 'reports/v3/mutanty_polnye.md').read_text(encoding='utf-8')
    assert 'выживших 37 из 413 (9,0%): reductions 9, other 12, ip_income 6' in text


def after_by_module(df):
    s = df[df.итог == 'выжил'].модуль.str.replace('nk/ipn/', '').str.replace('.py', '', regex=False).value_counts()
    return {k: int(v) for k, v in s.items()}
