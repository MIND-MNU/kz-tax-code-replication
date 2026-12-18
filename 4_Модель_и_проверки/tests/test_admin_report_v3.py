"""Отчёт reports/v3/admin.md сверяется с данными (аудит 1, А3-88): пересборка популяции не должна оставлять числа устаревшими."""
import collections
import pathlib
import re

import pandas as pd

from nk.analysis import admin_load as a

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEXT = (ROOT / 'reports/v3/admin.md').read_text(encoding='utf-8')
FORM = 'расчёт текущих платежей по имуществу'


def _population():
    from nk.population.generator import subjects
    return pd.concat([subjects(), pd.read_csv(ROOT / 'data/population/awkward_subjects.csv')], ignore_index=True)


def test_current_payments_counts_in_report():
    c = collections.Counter(r.type for r in _population().itertuples() if FORM in a.obligations(r)['forms'])
    exp = (f"текущие платежи у {c['too_general_small']} малых, {c['too_general_medium']} средних и {c['too_general_large']} крупных ТОО на ОУР, "
           f"{c['too_simplified']} ТОО на упрощёнке, {c['ip_general']} ИП на ОУР")
    assert exp in TEXT, exp


def test_table_both_waves_matches_csv():
    d = pd.read_csv(ROOT / 'data/results/v3_admin.csv')
    x = d[d.type == 'too_general_small'].cost_to_tax_high_both_waves
    med, p90 = f'{x.median() * 100:.1f}%'.replace('.', ','), f'{x.quantile(.9) * 100:.1f}%'.replace('.', ',')
    row = [l for l in TEXT.splitlines() if l.startswith('| ТОО малое на ОУР |')][-1]
    assert f'| {med} | {p90} |' in row, (row, med, p90)


def test_csv_matches_current_model():
    old = pd.read_csv(ROOT / 'data/results/v3_admin.csv')
    new = a.run()
    assert len(old) == len(new)
    assert (old.cost_to_tax_high_both_waves.fillna(-1) - new.cost_to_tax_high_both_waves.fillna(-1)).abs().max() < 1e-9
