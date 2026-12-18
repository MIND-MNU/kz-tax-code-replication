"""Генератор синтетической популяции: 2000 домохозяйств и 1000 хозяйствующих субъектов. Фиксированное зерно.
Параметры по умолчанию приблизительные (calibration='приблизительная'), если нет data/calibration/params.json
(см. data/calibration/ИСТОЧНИКИ.md). Деньги: тенге в год, если не указано иное."""
import json
import pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
SEED = 20260101

DEFAULTS = {
    'calibration': 'приблизительная',
    'hh_size_probs': [0.16, 0.22, 0.22, 0.20, 0.10, 0.10],       # 1..6 человек
    'adult_status_probs': {'worker': 0.55, 'ip_simplified': 0.04, 'self_employed': 0.03, 'ip_general': 0.01, 'inactive': 0.37},
    'wage_median_month': 280000.0, 'wage_sigma': 0.65, 'wage_floor': 85000.0,
    'ip_income_median_month': 400000.0, 'ip_sigma': 0.9,
    'self_income_median_month': 220000.0, 'self_sigma': 0.6,
    'p_property_sale': 0.03, 'p_dividends': 0.01, 'p_vehicle_sale': 0.02,
    'subject_type_probs': {'self_employed': 0.22, 'ip_simplified': 0.32, 'ip_general': 0.08, 'too_simplified': 0.10,
                           'too_general_small': 0.14, 'too_general_medium': 0.07, 'too_general_large': 0.03, 'farm': 0.04},
    'turnover_median': {'self_employed': 6e6, 'ip_simplified': 40e6, 'ip_general': 90e6, 'too_simplified': 150e6,
                        'too_general_small': 250e6, 'too_general_medium': 1.5e9, 'too_general_large': 12e9, 'farm': 60e6},
    'turnover_sigma': 0.8,
    'wage_share_of_turnover': 0.25, 'margin_median': 0.12,
}


def load_params():
    p = dict(DEFAULTS)
    f = ROOT / 'data/calibration/params.json'
    if f.exists():
        p.update(json.loads(f.read_text(encoding='utf-8')))
        p['calibration'] = p.get('calibration', 'по данным data/calibration')
    return p


def _choice(rng, probs: dict, n):
    keys = list(probs); w = np.array([probs[k] for k in keys], float); w /= w.sum()
    return rng.choice(keys, size=n, p=w)


def households(p=None, n=2000, seed=SEED) -> pd.DataFrame:
    p = p or load_params()
    rng = np.random.default_rng(seed)
    sizes = rng.choice(np.arange(1, len(p['hh_size_probs']) + 1), size=n, p=np.array(p['hh_size_probs']) / sum(p['hh_size_probs']))
    rows = []
    for hid, s in enumerate(sizes):
        adults = 1 if s == 1 else (2 if s < 5 else 3)
        children = int(s - adults)
        for a in range(adults):
            st = _choice(rng, p['adult_status_probs'], 1)[0]
            if st == 'worker':
                inc = max(rng.lognormal(np.log(p['wage_median_month']), p['wage_sigma']), p['wage_floor'])
            elif st == 'ip_simplified' or st == 'ip_general':
                inc = rng.lognormal(np.log(p['ip_income_median_month']), p['ip_sigma'])
            elif st == 'self_employed':
                inc = min(rng.lognormal(np.log(p['self_income_median_month']), p['self_sigma']), 1_297_500)
            else:
                inc = 0.0
            sale = rng.random() < p['p_property_sale'] if a == 0 else False
            gain = float(rng.lognormal(np.log(8e6), 0.8)) if sale else 0.0
            held_years = float(rng.choice([0.5, 1.0, 1.5, 2.0, 3.0, 5.0], p=[.15, .15, .15, .1, .2, .25])) if sale else 0.0
            div = float(rng.lognormal(np.log(3e6), 1.0)) if rng.random() < p['p_dividends'] else 0.0
            rows.append({'hh_id': hid, 'size': int(s), 'children': children, 'member': a, 'status': st,
                         'income_month': round(float(inc), 0), 'property_gain': round(gain, 0),
                         'property_held_years': held_years, 'dividends_year': round(div, 0),
                         'disability_group': 'inv12' if rng.random() < 0.01 else ('other' if rng.random() < 0.02 else '')})
    from .features import household_features
    from .features2 import household_features2
    return household_features2(household_features(pd.DataFrame(rows), seed), seed)


def subjects(p=None, n=1000, seed=SEED + 1) -> pd.DataFrame:
    p = p or load_params()
    rng = np.random.default_rng(seed)
    types = _choice(rng, p['subject_type_probs'], n)
    rows = []
    for sid, t in enumerate(types):
        turnover = float(rng.lognormal(np.log(p['turnover_median'][t]), p['turnover_sigma']))
        if t == 'self_employed':
            turnover = min(turnover, 12 * 1_297_500)
        wage_bill = 0.0 if t == 'self_employed' else turnover * p['wage_share_of_turnover'] * float(rng.uniform(0.4, 1.6))
        margin = float(np.clip(rng.normal(p['margin_median'], 0.08), -0.15, 0.5))
        profit = turnover * margin
        employees = 0 if wage_bill == 0 else max(1, int(round(wage_bill / 12 / 300000)))
        rows.append({'subject_id': sid, 'type': t, 'turnover': round(turnover, 0), 'wage_bill': round(wage_bill, 0),
                     'employees': employees, 'profit_before_tax': round(profit, 0),
                     'vat_registered': bool(turnover > 43_250_000 and t not in ('self_employed', 'ip_simplified', 'too_simplified', 'farm'))})
    from .features import subject_features
    from .features2 import subject_features2
    return subject_features2(subject_features(pd.DataFrame(rows), seed), seed)


def build(out=ROOT / 'data/population'):
    p = load_params()
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    h, s = households(p), subjects(p)
    h.to_csv(out / 'households.csv', index=False)
    s.to_csv(out / 'subjects.csv', index=False)
    (out / 'README.md').write_text(f"Синтетическая популяция, зерно {SEED}. Калибровка: {p['calibration']}.\n"
                                   f"Домохозяйств {h.hh_id.nunique()}, членов-взрослых {len(h)}, субъектов {len(s)}.\n", encoding='utf-8')
    return h, s


if __name__ == '__main__':
    build()
