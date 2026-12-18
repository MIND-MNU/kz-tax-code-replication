"""Дополнительные признаки популяции (пункт 7.12): виды доходов физлиц и признаки субъектов, которых требуют правила модулей nk/.
Отдельные потоки случайных чисел (зерно + смещение): добавление признаков не меняет уже построенные колонки и результаты прежних расчётов.
Калибровка ПРИБЛИЗИТЕЛЬНАЯ: опубликованных распределений для этих признаков в data/calibration нет; допущения и их основа записаны
в data/calibration/ИСТОЧНИКИ.md, раздел 6."""
import numpy as np
import pandas as pd

HH_SEED_OFFSET = 1000
SUBJ_SEED_OFFSET = 2000

# Допущения (вероятность признака; размер как доля годового дохода или медиана в тенге). Не данные, а допущения.
FEATURES = {
    'p_in_kind_worker': 0.10, 'in_kind_share': (0.01, 0.05),            # НК ст. 372: натуральные выплаты работнику, доля годового дохода
    'p_pension': 0.35, 'pension_month_median': 150_000.0,                 # НК ст. 375 и др.: пенсия неработающего; размер допущен
    'p_scholarship': 0.02, 'scholarship_year_median': 600_000.0,
    'p_insurance_payout': 0.03, 'insurance_year_median': 400_000.0,
    'p_deposit_interest': 0.20, 'deposit_interest_median': 120_000.0,     # вознаграждение по вкладам, НК ст. 12
    'p_securities': 0.02, 'securities_result_median': 500_000.0,
    'p_derivatives': 0.002, 'derivatives_result_median': 300_000.0,
    'p_digital_assets': 0.02, 'digital_gain_median': 400_000.0,
    'p_fx_deal': 0.04, 'fx_gain_median': 100_000.0,
    'p_foreign_account': 0.01, 'foreign_account_median': 6_000_000.0,   # порог декларации 1000 МРП, НК ст. 417 п. 1 пп. 4)
    'p_subject_tax_agent': 0.55, 'p_excise': 0.03, 'p_agri_processing': 0.05, 'p_disability_employer': 0.01,
    'import_share_of_purchases': (0.0, 0.6), 'export_share_of_turnover': (0.0, 0.4),
    'fixed_assets_share_of_turnover': (0.05, 0.6), 'p_leasing': 0.06, 'p_loss_prior': 0.15,
}


def _lognorm(rng, median, n, sigma=0.9):
    return np.round(rng.lognormal(np.log(median), sigma, n), 0)


def household_features(h: pd.DataFrame, seed: int, f: dict = FEATURES) -> pd.DataFrame:
    rng = np.random.default_rng(seed + HH_SEED_OFFSET)
    n = len(h)
    worker, inactive = (h.status == 'worker').to_numpy(), (h.status == 'inactive').to_numpy()
    year_inc = h.income_month.to_numpy() * 12
    out = h.copy()
    out['in_kind_year'] = np.round(np.where(worker & (rng.random(n) < f['p_in_kind_worker']),
                                            year_inc * rng.uniform(*f['in_kind_share'], n), 0.0), 0)
    out['pension_year'] = np.where(inactive & (rng.random(n) < f['p_pension']), _lognorm(rng, f['pension_month_median'], n, 0.4) * 12, 0.0)
    out['scholarship_year'] = np.where(rng.random(n) < f['p_scholarship'], _lognorm(rng, f['scholarship_year_median'], n), 0.0)
    out['insurance_payout_year'] = np.where(rng.random(n) < f['p_insurance_payout'], _lognorm(rng, f['insurance_year_median'], n), 0.0)
    out['deposit_interest_year'] = np.where(rng.random(n) < f['p_deposit_interest'], _lognorm(rng, f['deposit_interest_median'], n), 0.0)
    out['securities_result_year'] = np.where(rng.random(n) < f['p_securities'], _lognorm(rng, f['securities_result_median'], n) * rng.choice([-0.5, 1.0], n, p=[0.3, 0.7]), 0.0)
    out['derivatives_result_year'] = np.where(rng.random(n) < f['p_derivatives'], _lognorm(rng, f['derivatives_result_median'], n) * rng.choice([-0.5, 1.0], n, p=[0.4, 0.6]), 0.0)
    out['digital_gain_year'] = np.where(rng.random(n) < f['p_digital_assets'], _lognorm(rng, f['digital_gain_median'], n) * rng.choice([-0.5, 1.0], n, p=[0.3, 0.7]), 0.0)
    out['fx_gain_year'] = np.where(rng.random(n) < f['p_fx_deal'], _lognorm(rng, f['fx_gain_median'], n) * rng.choice([-0.5, 1.0], n, p=[0.3, 0.7]), 0.0)
    out['foreign_account_amount'] = np.where(rng.random(n) < f['p_foreign_account'], _lognorm(rng, f['foreign_account_median'], n), 0.0)
    for c in ('securities_result_year', 'derivatives_result_year', 'digital_gain_year', 'fx_gain_year'):
        out[c] = out[c].round(0)
    return out


def subject_features(s: pd.DataFrame, seed: int, f: dict = FEATURES) -> pd.DataFrame:
    rng = np.random.default_rng(seed + SUBJ_SEED_OFFSET)
    n = len(s)
    out = s.copy()
    legal = s.type.str.startswith('too').to_numpy()
    out['is_tax_agent'] = (legal | (rng.random(n) < f['p_subject_tax_agent'])) & (s.type != 'self_employed').to_numpy()   # допущение популяции: любое юрлицо агент (работодатель-агент: ст. 426; ст. 3 пп. 13) признаёт агентом только в случаях, установленных Кодексом)
    out['excise_activity'] = rng.random(n) < f['p_excise']
    out['agri_processing'] = (rng.random(n) < f['p_agri_processing']) | (s.type == 'farm').to_numpy()
    out['disability_employer'] = (rng.random(n) < f['p_disability_employer']) & (s.employees.to_numpy() >= 10)
    purchases = (s.turnover - s.profit_before_tax - s.wage_bill).clip(lower=0)
    out['import_purchases'] = np.round(purchases * rng.uniform(*f['import_share_of_purchases'], n), 0)
    out['export_turnover'] = np.round(s.turnover * rng.uniform(*f['export_share_of_turnover'], n) * (s.type != 'self_employed'), 0)
    out['fixed_assets_value'] = np.round(s.turnover * rng.uniform(*f['fixed_assets_share_of_turnover'], n) * (s.type != 'self_employed'), 0)
    out['finance_lease'] = rng.random(n) < f['p_leasing']
    out['loss_prior_periods'] = np.round(np.where(rng.random(n) < f['p_loss_prior'], s.turnover * rng.uniform(0.01, 0.1, n), 0.0), 0)
    return out
