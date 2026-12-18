import pandas as pd
from nk.population.generator import households, subjects, load_params


def test_sizes_and_seed():
    h, s = households(), subjects()
    assert h.hh_id.nunique() == 2000 and len(s) == 1000
    assert households().equals(h) and subjects().equals(s)        # фиксированное зерно


def test_ranges():
    h, s = households(), subjects()
    assert (h[h.status == 'worker'].income_month >= 85000).all()
    assert (h[h.status == 'self_employed'].income_month <= 1_297_500).all()
    assert set(s.type) <= set(load_params()['subject_type_probs'])
    assert (s.turnover > 0).all()


def test_targeted():
    from nk.population.targeted import targeted
    t = targeted()
    assert len(t) == 13 * 5 and (t.value == t.threshold_value + t.offset).all()
    assert t[t.threshold == 'vat_registration'].threshold_value.iloc[0] == 43250000


def test_calibration_match():
    """Проверка совпадения с калибровкой: медиана зарплаты работников и размеры домохозяйств."""
    import numpy as np
    h, s = households(), subjects()
    med = h[h.status == 'worker'].income_month.median()
    assert abs(med - 330000) / 330000 < 0.15
    sz = h.drop_duplicates('hh_id')['size'].value_counts(normalize=True).sort_index()
    p = load_params()['hh_size_probs']
    for i, q in enumerate(p, start=1):
        assert abs(sz.get(i, 0) - q) < 0.04
    share = s.type.value_counts(normalize=True)
    assert abs(share['ip_simplified'] - 0.47) < 0.06


def test_features_7_12():
    """Пункт 7.12: новые признаки есть, детерминированы, не меняют прежние колонки и согласованы по смыслу."""
    h, s = households(), subjects()
    for c in ('in_kind_year', 'pension_year', 'scholarship_year', 'insurance_payout_year', 'deposit_interest_year', 'securities_result_year',
              'derivatives_result_year', 'digital_gain_year', 'fx_gain_year', 'foreign_account_amount'):
        assert c in h.columns
    for c in ('is_tax_agent', 'excise_activity', 'agri_processing', 'disability_employer', 'import_purchases', 'export_turnover',
              'fixed_assets_value', 'finance_lease', 'loss_prior_periods'):
        assert c in s.columns
    assert (h.in_kind_year >= 0).all() and (h.in_kind_year[h.status != 'worker'] == 0).all()
    assert (h.pension_year[h.status != 'inactive'] == 0).all() and h.pension_year.gt(0).any()
    assert (h.foreign_account_amount >= 0).all() and h.foreign_account_amount.gt(0).any()
    assert s.is_tax_agent[s.type.str.startswith('too')].all() and not s.is_tax_agent[s.type == 'self_employed'].any()
    assert (s.import_purchases >= 0).all() and (s.export_turnover <= s.turnover).all()
    assert (s.employees[s.disability_employer] >= 10).all()
    assert households().equals(h) and subjects().equals(s)
