"""В3-34 (11.32), выжившие мутанты nk/kpn/source.py, deductions.py, rates.py из reports/v3/mutanty_polnye.md: границы и значения по умолчанию, с нормами."""
from datetime import date
import pytest
from nk.kpn import source, deductions, rates


def test_return_deadline_month_wrap_art356():
    """НК ст. 356: 15 число второго месяца после периода; переход года: квартал на ноябре даёт 15.01, на декабре 15.02, октябрь даёт 15.12 того же года."""
    assert source.return_deadline(date(2026, 3, 31)) == date(2026, 5, 15)
    assert source.return_deadline(date(2026, 10, 31)) == date(2026, 12, 15)
    assert source.return_deadline(date(2026, 11, 30)) == date(2027, 1, 15)
    assert source.return_deadline(date(2026, 12, 31)) == date(2027, 2, 15)


def test_cash_purchase_threshold_art286_p13():
    """НК ст. 286 пп. 13): наличные «в сумме, превышающей» 1000 МРП (4 325 000 тг с НДС): ровно на пороге вычет полный, выше порога вычет 1000 МРП с НДС."""
    p = deductions.purchase_deduction
    assert p(4_325_000, 'GEN', cash=True, vat_rate=0.0) == 4_325_000                    # ровно 1000 МРП, не превышает
    assert p(4_325_001, 'GEN', cash=True, vat_rate=0.0) == 4_325_000                    # превышение на 1 тг: вычет не более 1000 МРП
    assert p(3_000_000, 'GEN', cash=True) == 3_000_000                                  # 3 000 000 x 1,16 = 3 480 000 < 4 325 000
    assert p(4_000_000, 'GEN', cash=True) == pytest.approx(4_325_000 / 1.16)            # 4 640 000 с НДС > порога: 3 728 448,28 без НДС
    assert p(4_000_000, 'GEN', cash=True, cash_variant='A') == 0.0                      # вариант A (Р-12): весь расход не вычитается
    assert p(4_000_000, 'GEN', cash=False) == 4_000_000                                 # безналичные: порога нет


def test_depreciation_negative_balance_art280():
    """НК ст. 280 п. 2: стоимостный баланс не отрицателен; выбытие выше остатка даёт баланс 0 и амортизацию 0 ровно."""
    r = deductions.depreciation_group('II', 0.0, 0.0, 100.0)
    assert r.depreciation == 0.0 and r.closing_balance == 0.0
    assert deductions.depreciation_group('II', 100.0, 0.0, 40.0).depreciation == pytest.approx(15.0)      # (100 - 40) x 25%


def test_kpn_rates_default_year_2026_art357():
    """НК ст. 357 п. 2 пп. 3): социальная сфера 5% за 2026 год (по умолчанию) и 10% с 2027."""
    assert rates.kpn_by_activity(100.0, 'social') == pytest.approx(5.0)
    assert rates.kpn_by_activity(100.0, 'social', year=2027) == pytest.approx(10.0)
    assert rates.social_org_kpn(100.0, 100.0, reading='B') == pytest.approx(5.0)                # доля 100%, год по умолчанию 2026
    assert rates.social_org_kpn(100.0, 100.0, year=2027, reading='B') == pytest.approx(10.0)
    assert rates.social_org_kpn(100.0, 90.0, reading='B') == pytest.approx(5.0)                 # ровно 90%: признана (ст. 15 п. 1, не менее 90%)
    assert rates.social_org_kpn(100.0, 89.99, reading='B') == pytest.approx(20.0)


def test_bank_kpn_clamps_art357_p2_pp4():
    """НК ст. 357 п. 2 пп. 4): банки 25%, доход от кредитования субъектов предпринимательства по пп. 5) 20%; доля кредитования ограничена [0; налогооблагаемый доход]."""
    assert rates.bank_kpn(100.0, 0.0) == pytest.approx(25.0)
    assert rates.bank_kpn(100.0, 40.0) == pytest.approx(60 * 0.25 + 40 * 0.20)
    assert rates.bank_kpn(100.0, 150.0) == pytest.approx(20.0)           # доля больше дохода: ограничена доходом
    assert rates.bank_kpn(100.0, -5.0) == pytest.approx(25.0)            # отрицательная доля: 0
    assert rates.bank_kpn(-10.0, 5.0) == 0.0                             # убыток: налога нет


def test_cash_threshold_variant_a_exact_art286_p13():
    """Вариант A (Р-12): на пороге и ниже вычет полный (в варианте B порча границы даёт то же значение: эквивалентный мутант)."""
    p = deductions.purchase_deduction
    assert p(4_325_000, 'GEN', cash=True, vat_rate=0.0, cash_variant='A') == 4_325_000
    assert p(3_000_000, 'GEN', cash=True, cash_variant='A') == 3_000_000
    assert p(4_325_001, 'GEN', cash=True, vat_rate=0.0, cash_variant='A') == 0.0


def test_negative_taxable_gives_zero_kpn():
    """Налогооблагаемый доход не отрицателен для ставки: убыток даёт 0 ровно (ст. 357 п. 2)."""
    assert rates.kpn_by_activity(-100.0, 'other') == 0.0
    assert rates.social_org_kpn(-100.0, 0.0, reading='B') == 0.0
    assert rates.social_org_kpn(-100.0, 0.0) == 0.0


def test_social_org_defaults_art15_p3_p4():
    """Б3-93 п. 1, ст. 15 п. 3, 4: по умолчанию доходов п. 3 и подакцизных нет: доля 89,9995% не признаётся (порча значения по умолчанию 0,001 признала бы), доля 100% признаётся."""
    s = rates.social_org_kpn
    assert s(20e6, 10e6, gross_income=100.0, social_gross=89.9995, reading='B') == pytest.approx(20e6 * 0.20)
    assert s(20e6, 10e6, gross_income=100.0, social_gross=100.0, reading='B') == pytest.approx(20e6 * 0.05)
