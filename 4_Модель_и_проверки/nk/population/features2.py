"""Признаки популяции для второй волны (пункт 0.2): транспорт, земля, недвижимость, подакцизная продукция, игорный бизнес,
нерезиденты, импорт из ЕАЭС, недропользование. Отдельные потоки случайных чисел (зерно + 3000 / + 4000):
прежние колонки и результаты расчётов первой волны не меняются.
Калибровка ПРИБЛИЗИТЕЛЬНАЯ, кроме парка транспорта (см. data/calibration/ИСТОЧНИКИ.md, раздел 7)."""
import numpy as np
import pandas as pd

HH2_SEED_OFFSET = 3000
SUBJ2_SEED_OFFSET = 4000

FEATURES2 = {
    # домохозяйства (признаки на первого взрослого члена, member == 0; остальные 0)
    'p_car_1': 0.45, 'p_car_2': 0.12, 'engine_cc_choices': [1200, 1600, 2000, 2500, 3500, 4500], 'engine_probs': [.12, .33, .30, .12, .09, .04],
    'car_age_choices': [1, 3, 5, 8, 12, 20], 'car_age_probs': [.10, .15, .20, .20, .20, .15],
    'p_land_plot': 0.55, 'land_area_ha_median': 0.10,
    'p_dwelling': 0.80, 'dwelling_value_median': 25_000_000.0, 'dwelling_area_median': 60.0,
    'p_second_property': 0.10,
    # субъекты
    'p_fleet': 0.40, 'fleet_max': 6, 'p_land_subject': 0.35, 'land_area_ha_subject_median': 1.0,
    'p_subject_property': 0.50, 'property_value_share_of_turnover': (0.05, 0.8),
    'p_excise_goods': 0.03, 'excise_goods_choices': ['fuel', 'alcohol', 'tobacco', 'vehicles'], 'excise_goods_probs': [.35, .30, .20, .15],
    'p_gambling': 0.003, 'p_nonres_payments': 0.12, 'nonres_share_of_turnover': (0.01, 0.15),
    'p_eaeu_import': 0.10, 'eaeu_share_of_purchases': (0.05, 0.7),
    'p_subsoil': 0.08, 'p_nonres_subject': 0.0,
    'p_eshop_foreign_buyer': 0.10, 'foreign_eshop_purchase_median': 150_000.0,
}


def _ln(rng, median, n, sigma=0.8):
    return np.round(rng.lognormal(np.log(median), sigma, n), 0)


def household_features2(h: pd.DataFrame, seed: int, f: dict = FEATURES2) -> pd.DataFrame:
    rng = np.random.default_rng(seed + HH2_SEED_OFFSET)
    n = len(h)
    first = (h.member == 0).to_numpy()
    out = h.copy()
    u = rng.random(n)
    cars = np.where(first & (u < f['p_car_1']), 1, 0) + np.where(first & (u < f['p_car_1']) & (rng.random(n) < f['p_car_2'] / f['p_car_1'] * 2), 1, 0)
    out['cars_count'] = cars
    out['car1_engine_cc'] = np.where(cars >= 1, rng.choice(f['engine_cc_choices'], n, p=f['engine_probs']), 0)
    out['car1_age_years'] = np.where(cars >= 1, rng.choice(f['car_age_choices'], n, p=f['car_age_probs']), 0)
    out['car2_engine_cc'] = np.where(cars >= 2, rng.choice(f['engine_cc_choices'], n, p=f['engine_probs']), 0)
    out['car2_age_years'] = np.where(cars >= 2, rng.choice(f['car_age_choices'], n, p=f['car_age_probs']), 0)
    out['land_area_ha'] = np.where(first & (rng.random(n) < f['p_land_plot']), np.round(rng.lognormal(np.log(f['land_area_ha_median']), 0.7, n), 3), 0.0)
    has_dw = first & (rng.random(n) < f['p_dwelling'])
    out['dwelling_value'] = np.where(has_dw, _ln(rng, f['dwelling_value_median'], n, 0.7), 0.0)
    out['dwelling_area_m2'] = np.where(has_dw, np.round(rng.lognormal(np.log(f['dwelling_area_median']), 0.35, n), 1), 0.0)
    out['second_property_value'] = np.where(has_dw & (rng.random(n) < f['p_second_property']), _ln(rng, f['dwelling_value_median'] * 0.6, n, 0.7), 0.0)
    out['foreign_eshop_purchases_year'] = np.where(first & (rng.random(n) < f['p_eshop_foreign_buyer']), _ln(rng, f['foreign_eshop_purchase_median'], n, 1.0), 0.0)
    return out


def subject_features2(s: pd.DataFrame, seed: int, f: dict = FEATURES2) -> pd.DataFrame:
    rng = np.random.default_rng(seed + SUBJ2_SEED_OFFSET)
    n = len(s)
    out = s.copy()
    big = (s.type != 'self_employed').to_numpy()
    out['vehicles_count'] = np.where(big & (rng.random(n) < f['p_fleet']), rng.integers(1, f['fleet_max'] + 1, n), 0)
    out['vehicles_engine_cc_avg'] = np.where(out.vehicles_count > 0, rng.choice(f['engine_cc_choices'], n, p=f['engine_probs']), 0)
    out['land_area_ha'] = np.where(big & (rng.random(n) < f['p_land_subject']), np.round(rng.lognormal(np.log(f['land_area_ha_subject_median']), 1.0, n), 3), 0.0)
    out['farm_land_ha'] = np.where(s.type == 'farm', np.round(rng.lognormal(np.log(300.0), 0.8, n), 1), 0.0)
    out['property_book_value'] = np.round(np.where(big & (rng.random(n) < f['p_subject_property']), s.turnover * rng.uniform(*f['property_value_share_of_turnover'], n), 0.0), 0)
    excise = big & (rng.random(n) < f['p_excise_goods'])
    out['excise_good'] = np.where(excise, rng.choice(f['excise_goods_choices'], n, p=f['excise_goods_probs']), '')
    out['excise_volume_share'] = np.where(excise, np.round(rng.uniform(0.2, 1.0, n), 2), 0.0)
    out['gambling_activity'] = big & (rng.random(n) < f['p_gambling'])
    out['payments_to_nonresidents'] = np.round(np.where(big & (rng.random(n) < f['p_nonres_payments']), s.turnover * rng.uniform(*f['nonres_share_of_turnover'], n), 0.0), 0)
    out['eaeu_import_purchases'] = np.round(s.import_purchases * np.where(rng.random(n) < f['p_eaeu_import'] * 3, rng.uniform(*f['eaeu_share_of_purchases'], n), 0.0), 0) if 'import_purchases' in s else 0.0
    out['subsoil_user'] = big & (s.type.str.startswith('too_general').to_numpy()) & (rng.random(n) < f['p_subsoil'])
    return out
