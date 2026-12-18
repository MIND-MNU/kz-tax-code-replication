"""Пункт 11.6 PLAN3.md: 2000 «неудобных» субъектов (1200 домохозяйств и 800 хозяйствующих субъектов) для стресс-прогона.
Пороги берутся из nk/population/targeted.py (THRESHOLDS: числа из норм, МРП 4 325 и МЗП 85 000 по закону о бюджете на 2026 г.), другие числа
не придуманы, а выбраны вблизи этих порогов. Остальные размеры (дивиденды, пенсия, стипендия и т. д.) допущены, калибровка приблизительная
(ИСТОЧНИКИ.md, раздел 8). Схема та же, что у data/population/households.csv и subjects.csv, плюс колонки archetype, resident, side_status,
side_income_month, dependants, pensioners, students. Отдельное зерно: исходные 3000 субъектов не меняются."""
import pathlib
import numpy as np
import pandas as pd
from nk.population.generator import households, subjects
from nk.population.targeted import THRESHOLDS, MRP, MZP
from nk.ipn.worker import opv as _opv, vosms as _vosms, withhold_year

ROOT = pathlib.Path(__file__).resolve().parents[2]
SEED = 20260101 + 11000
N_PER = 100

HH_ARCH = ['spouses_regimes', 'large_family', 'pensioner_worker', 'ip_plus_hire', 'self_employed_threshold', 'many_assets',
           'dividends_owner', 'nonresident', 'disability', 'student', 'threshold_income', 'property_sale_term']
SUBJ_ARCH = ['ip_simplified_limit', 'too_simplified_limit', 'vat_threshold', 'farm_land', 'too_dividends_founder',
             'nonres_payments_import', 'social_tax_floor_wage', 'self_employed_and_disability_employer']
# Носители порогов (Е3-1): порог относится к базе после вычетов, поэтому зарплата подбирается так, чтобы база была у порога (±1 тг и ±1 МРП базы).
# Остальные пороги targeted.THRESHOLDS проверяют субъекты (vat_registration, simplified_limit, simplified_wage_trigger: архетипы субъектов) или
# не проверяются работником (base_deduction_month: вычет, не порог дохода; ipn_scale_ip_div: дивиденды; self_employed_month: самозанятый).
CARRIERS = ['ipn_scale_worker', 'social_tax_floor', 'so_cap', 'opv_cap', 'vosms_cap', 'oosms_cap', 'mzp_floor', 'ipn_scale_ip_div', 'self_employed_month']


def _solve(f, target, lo=0.0, hi=1e9):
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def thr_mzp() -> float:
    return {t[0]: t[2] for t in THRESHOLDS}['mzp_floor']


def carrier_row(code: str, d: float) -> dict:
    """Строка члена домохозяйства, у которой база порога code равна порогу плюс d (тг). Нормы порогов в targeted.THRESHOLDS."""
    thr = {t[0]: t[2] for t in THRESHOLDS}.get(code, 0.0)   # opvr_floor вне THRESHOLDS: порог тот же MZP (Соцкодекс ст. 251 ч. 2), не входит в CARRIERS (цикл генерации не меняется)
    if code == 'ipn_scale_worker':       # НК ст. 363 пп. 1): облагаемый доход за год (ст. 439 п. 1: доходы минус ОПВ, ВОСМС, базовый вычет)
        g = _solve(lambda g: withhold_year([g] * 12)[-1].taxable_cum, thr + d)
        return dict(status='worker', income_month=round(g, 2))
    if code == 'social_tax_floor':       # НК ст. 556 п. 3: объект = доход минус ОПВ и ВОСМС, 14 МРП
        g = _solve(lambda g: g - _opv(g) - _vosms(g), thr + d, hi=1e8)
        return dict(status='worker', income_month=round(g, 2))
    if code == 'opvr_floor':             # Соцкодекс ст. 251 ч. 2: доход для ОПВР не менее МЗП; порог лежит на доходе (не на доходе минус ОПВ)
        return dict(status='worker', income_month=round(thr_mzp() + d, 2))
    if code in ('so_cap', 'mzp_floor'):  # Соцкодекс ст. 245 п. 1: объект = доход минус ОПВ; потолок 7 МЗП, пол 1 МЗП
        g = _solve(lambda g: g - _opv(g), thr + d, hi=1e8)
        return dict(status='worker', income_month=round(g, 2))
    if code in ('opv_cap', 'vosms_cap', 'oosms_cap'):   # потолки на доход: 50, 20, 40 МЗП
        return dict(status='worker', income_month=round(thr + d, 2))
    if code == 'ipn_scale_ip_div':       # НК ст. 363 пп. 3), 4): дивиденды 5% до порога, 15% свыше
        return dict(status='inactive', dividends_year=round(thr + d, 2))
    return dict(status='self_employed', income_month=round(thr + d, 2))   # ст. 718 п. 2 пп. 3)


EXTRA_HH = {'archetype': '', 'resident': True, 'side_status': '', 'side_income_month': 0.0, 'dependants': 0, 'pensioners': 0, 'students': 0}


def _hh_base(hid, rows, **fam):
    out = []
    for k, r in enumerate(rows):
        d = {c: 0 for c in HH_COLS}
        d.update({'disability_group': np.nan, 'car1_engine_cc': 0, 'car1_age_years': 0, 'car2_engine_cc': 0, 'car2_age_years': 0})
        d.update(EXTRA_HH)
        d.update(r); d.update(fam)
        d['hh_id'] = hid; d['member'] = k
        out.append(d)
    n_ad = len(out)
    for d in out:
        d['size'] = n_ad + d['children']
    return out


def awkward_households(seed=SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    hid = 2000   # номера после исходных 2000
    thr = [t for t in THRESHOLDS]
    for arch in HH_ARCH:
        for _ in range(N_PER):
            w = float(max(rng.lognormal(np.log(330000), 0.6), MZP))
            if arch == 'spouses_regimes':
                m = [dict(status='worker', income_month=round(w)), dict(status=rng.choice(['ip_simplified', 'ip_general', 'self_employed']),
                     income_month=round(float(rng.lognormal(np.log(400000), 0.8))))]
                m[1]['income_month'] = min(m[1]['income_month'], 1_297_500) if m[1]['status'] == 'self_employed' else m[1]['income_month']
                fam = dict(children=int(rng.integers(0, 4)))
            elif arch == 'large_family':
                m = [dict(status='worker', income_month=round(w)), dict(status=rng.choice(['inactive', 'worker']), income_month=0)]
                if m[1]['status'] == 'worker':
                    m[1]['income_month'] = round(float(max(rng.lognormal(np.log(200000), 0.5), MZP)))
                fam = dict(children=int(rng.integers(4, 9)))
            elif arch == 'pensioner_worker':
                m = [dict(status='inactive', pension_year=round(float(rng.lognormal(np.log(150000), 0.4)) * 12)), dict(status='worker', income_month=round(w))]
                fam = dict(children=int(rng.integers(0, 3)), pensioners=1, dependants=1)
            elif arch == 'ip_plus_hire':
                m = [dict(status='ip_simplified', income_month=round(float(rng.lognormal(np.log(300000), 0.7))), side_status='worker',
                          side_income_month=round(w))]
                fam = dict(children=int(rng.integers(0, 3)))
            elif arch == 'self_employed_threshold':
                f = rng.choice([0.5, 0.9, 0.99, 1.0, 1.01, 1.1, 1.5])
                m = [dict(status='self_employed', income_month=round(300 * MRP * f))]
                fam = dict(children=int(rng.integers(0, 3)))
            elif arch == 'many_assets':
                m = [dict(status='worker', income_month=round(w), cars_count=int(rng.integers(2, 4)), car1_engine_cc=int(rng.choice([2500, 3500, 4500])),
                          car1_age_years=int(rng.choice([1, 3, 5])), car2_engine_cc=int(rng.choice([1600, 2500, 3500])), car2_age_years=int(rng.choice([3, 8, 12])),
                          dwelling_value=round(float(rng.lognormal(np.log(40e6), 0.6))), dwelling_area_m2=round(float(rng.uniform(60, 250)), 1),
                          second_property_value=round(float(rng.lognormal(np.log(30e6), 0.7))), land_area_ha=round(float(rng.uniform(0.05, 0.5)), 3))]
                fam = dict(children=int(rng.integers(0, 3)))
            elif arch == 'dividends_owner':
                m = [dict(status='worker', income_month=round(w), dividends_year=round(float(rng.lognormal(np.log(20e6), 1.0))))]
                fam = dict(children=int(rng.integers(0, 3)))
            elif arch == 'nonresident':
                m = [dict(status='worker', income_month=round(w))]
                fam = dict(children=0, resident=False)
            elif arch == 'disability':
                m = [dict(status=rng.choice(['worker', 'inactive']), income_month=0, disability_group=rng.choice(['inv12', 'other', 'inv3']))]
                if m[0]['status'] == 'worker':
                    m[0]['income_month'] = round(w)
                else:
                    m[0]['pension_year'] = round(float(rng.lognormal(np.log(120000), 0.3)) * 12)
                fam = dict(children=int(rng.integers(0, 3)), dependants=1)
            elif arch == 'student':
                m = [dict(status='inactive', scholarship_year=round(float(rng.lognormal(np.log(600000), 0.3))), students=1),
                     dict(status='worker', income_month=round(w))]
                fam = dict(children=0, students=1, dependants=1)
            elif arch == 'threshold_income':
                k = int(rng.integers(len(thr)))      # потоки случайных чисел прежние: остальные архетипы не меняются
                d = float(rng.choice([-MRP, -1, 0, 1, MRP]))
                code = CARRIERS[k % len(CARRIERS)]
                m = [carrier_row(code, d)]
                fam = dict(children=0, side_status=code)
            else:  # property_sale_term
                m = [dict(status='worker', income_month=round(w), property_gain=round(float(rng.lognormal(np.log(10e6), 0.7))),
                          property_held_years=float(rng.choice([1.0, 1.99, 2.0, 2.01, 3.0, 5.0, 5.01])))]
                fam = dict(children=int(rng.integers(0, 3)))
            rows += _hh_base(hid, m, archetype=arch, **fam)
            hid += 1
    return pd.DataFrame(rows)[HH_COLS + list(EXTRA_HH)]


def awkward_subjects(seed=SEED + 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = subjects()
    rows = []
    sid = 1000
    for arch in SUBJ_ARCH:
        for _ in range(N_PER):
            if arch == 'ip_simplified_limit':
                t, turn = 'ip_simplified', 600000 * MRP * float(rng.choice([0.5, 0.9, 0.99, 1.0, 1.01, 1.1]))
            elif arch == 'too_simplified_limit':
                t, turn = 'too_simplified', 24000 * MRP * float(rng.choice([0.9, 0.99, 1.0, 1.01, 1.1, 5.0]))
            elif arch == 'vat_threshold':
                t, turn = str(rng.choice(['ip_general', 'too_general_small'])), 10000 * MRP * float(rng.choice([0.9, 0.99, 1.0, 1.01, 1.1]))
            elif arch == 'farm_land':
                t, turn = 'farm', float(rng.lognormal(np.log(60e6), 0.8))
            elif arch == 'too_dividends_founder':
                t, turn = 'too_general_small', float(rng.lognormal(np.log(250e6), 0.8))
            elif arch == 'nonres_payments_import':
                t, turn = str(rng.choice(['ip_general', 'too_general_small', 'too_general_medium'])), float(rng.lognormal(np.log(300e6), 0.8))
            elif arch == 'social_tax_floor_wage':
                t, turn = 'too_general_small', float(rng.lognormal(np.log(80e6), 0.6))
            else:
                t, turn = str(rng.choice(['self_employed', 'too_general_small'])), float(rng.lognormal(np.log(20e6), 0.8))
                if t == 'self_employed':
                    turn = 300 * MRP * 12 * float(rng.choice([0.9, 1.0, 1.1]))
            pool = base[base.type == t]
            r = pool.iloc[int(rng.integers(len(pool)))].to_dict()
            r['subject_id'] = sid; sid += 1
            # Г3-57: признаки, посчитанные features.py от прежнего оборота строки пула, пересчитываются в масштабе нового оборота
            # (доли оборота остаются в диапазоне исходной популяции: экспорт до 0,4, имущество до 0,8, импорт ЕАЭС до 0,34)
            scale = turn / r['turnover'] if r['turnover'] else 1.0
            for c in ('import_purchases', 'export_turnover', 'fixed_assets_value', 'loss_prior_periods', 'property_book_value',
                      'payments_to_nonresidents', 'eaeu_import_purchases'):
                if c in r and r[c] == r[c]:
                    r[c] = round(float(r[c]) * scale)
            r['turnover'] = round(turn)
            margin = float(np.clip(rng.normal(0.12, 0.08), -0.15, 0.5))
            r['profit_before_tax'] = round(turn * margin)
            r['wage_bill'] = 0.0 if t == 'self_employed' else round(turn * 0.25 * float(rng.uniform(0.4, 1.6)))
            r['employees'] = 0 if r['wage_bill'] == 0 else max(1, int(round(r['wage_bill'] / 12 / 300000)))
            r['vat_registered'] = bool(turn > 10000 * MRP and t not in ('self_employed', 'ip_simplified', 'too_simplified', 'farm'))
            extra = dict(archetype=arch, resident=True, dividends_to_founder=0.0)
            if arch == 'farm_land':
                r['farm_land_ha'] = float(rng.choice([30, 100, 300, 1000, 5000]))
            elif arch == 'too_dividends_founder':
                extra['dividends_to_founder'] = round(max(r['profit_before_tax'], 0) * 0.5 * 0.8)
            elif arch == 'nonres_payments_import':
                r['payments_to_nonresidents'] = round(turn * float(rng.uniform(0.02, 0.2)))
                r['eaeu_import_purchases'] = round(turn * float(rng.uniform(0.02, 0.3)))
                extra['resident'] = bool(rng.random() > 0.2)
            elif arch == 'social_tax_floor_wage':
                n = int(rng.integers(1, 6))
                r['employees'] = n
                r['wage_bill'] = round(n * 12 * 14 * MRP * float(rng.choice([0.8, 0.99, 1.0, 1.01, 1.2])))
            elif arch == 'self_employed_and_disability_employer':
                r['disability_employer'] = bool(t != 'self_employed' and rng.random() < 0.5)
                if r['disability_employer']:
                    r['employees'] = max(r['employees'], 10)
            r.update(extra)
            rows.append(r)
    return pd.DataFrame(rows)


HH_COLS = list(households().columns)


def build(out=ROOT / 'data/population'):
    out = pathlib.Path(out)
    h, s = awkward_households(), awkward_subjects()
    h.to_csv(out / 'awkward_households.csv', index=False)
    s.to_csv(out / 'awkward_subjects.csv', index=False)
    return h, s


if __name__ == '__main__':
    h, s = build()
    print(len(h), h.hh_id.nunique(), len(s))
