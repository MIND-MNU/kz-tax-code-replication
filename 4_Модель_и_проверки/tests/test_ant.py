from datetime import date
import pytest
from nk.subsoil.ant import *


def test_eligible():
    assert eligible(caspian_fully=True) and eligible(depleting_field=True) and eligible(top_depth_m=4600, bottom_depth_m=5200)
    assert not eligible(top_depth_m=4600, bottom_depth_m=5200, top_at_least=False)
    assert not eligible() and not eligible(caspian_fully=True, is_legal_entity=False) and eligible(complex_project=True)


def test_notice():
    assert right_period_ok(True, 30) and not right_period_ok(True, 31) and not right_period_ok(False, 1)
    assert right_period_ok(False, 99, complex_project=True)
    assert right_period_ok(False, 0, signed_before_2018=True, notified_by_1_march_2018=True) and not right_period_ok(True, 1, signed_before_2018=True)


def test_base():
    assert tax_base(1000, 600) == 400
    assert tax_base(1000, 600, fx_gain_excess=50) == 350
    assert tax_base(1000, 700, interest_in_deductions=30, fx_loss_excess_in_deductions=20, kpn_in_deductions=50) == 1000 - 600
    assert tax_base(1000, 600, art255_reduction=40) == 440 and tax_base(1000, 600, overlap=10) == 410
    assert tax_base(1000, 600, art256_288_adj=-15) == 385


def test_carry():
    assert carry_forward(-100, {}, 2026) == {'base': 0.0, 'carry': {}}
    assert carry_forward(-100, {}, 2026, complex_marine=True) == {'base': 0.0, 'carry': {2026: 100}}
    r = carry_forward(150, {2016: 40, 2017: 100}, 2027, complex_marine=True)
    assert r == {'base': 50, 'carry': {}}
    r = carry_forward(150, {2015: 40, 2017: 100}, 2027, complex_marine=True)       # 2015: прошло 12 лет, истёк
    assert r['base'] == 50 and 2015 not in r['carry']
    assert carry_forward(150, {2017: 100}, 2027)['base'] == 150               # не морской: переноса нет


def test_rate():
    assert rate(50) == 0 and rate(50.01) == 0.06 and rate(100) == 0.30 and rate(150) == 0.40 and rate(150.01) == 0.42
    assert rate(50.01, complex_marine=True) == 0.02 and rate(110, True) == 0.107 and rate(200, True) == 0.14
    assert ant(1000, 60) == 60 and ant(-5, 60) == 0 and ant(1000, 50) == 0
    # Н2-4-29: на 1 цент выше порога 50 долларов налог скачет с 0 до 6% от всей базы
    assert ant(1e9, 50.01) - ant(1e9, 50) == pytest.approx(60e6)
    v = vs_ndpi_route(1000, 60, 50, 20, 10)
    assert v['ant'] == 60 and v['other'] == 80 and v['diff'] == -20


def test_period_dates():
    assert tax_period(date(2026, 5, 1), None, 2026) == (date(2026, 5, 1), date(2026, 12, 31))
    assert tax_period(date(2020, 1, 1), date(2026, 8, 1), 2026) == (date(2026, 1, 1), date(2026, 8, 1))
    assert tax_period(date(2027, 1, 1), None, 2026) is None
    assert return_due(2026) == date(2027, 3, 31) and payment_due(2026) == date(2027, 4, 12)   # 10.04.2027 суббота, перенос по ст. 64 п. 2 (Е4-14, Р3.9-A139)


def test_e4_2_loss_after_window_not_carried_in_both_readings():
    from datetime import date
    for rd in ('A', 'B'):
        r = carry_forward(-50, {}, 2041, True, claim_on=date(2041, 12, 31), window_end=date(2040, 3, 15), window_reading=rd)
        assert r == {'base': 0.0, 'carry': {}}
        r = carry_forward(-50, {}, 2039, True, claim_on=date(2039, 12, 31), window_end=date(2040, 3, 15), window_reading=rd)
        assert r == {'base': 0.0, 'carry': {2039: 50}}
