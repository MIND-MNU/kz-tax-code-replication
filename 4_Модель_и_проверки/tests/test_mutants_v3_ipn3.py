"""В3-34 п. 3: выжившие мутанты nk/ipn/params.py и property.py (прогон 06.12.2026): константы норм и граница срока владения."""
from datetime import date
from nk.ipn.params import Params
P = Params()
from nk.ipn.property import held_at_least


def test_params_constants_by_norms():
    assert P.base_deduction_year_mrp == 360 and P.base_deduction_month_mrp == 30        # НК ст. 403
    assert P.social_deduction_disability12_mrp == 5000 and P.social_deduction_other_mrp == 882   # НК ст. 404 п. 1 пп. 1)-3)


def test_held_at_least_modes():
    """НК ст. 382 п. 5 пп. 1): ровно N лет владения входит в срок (>=); режим days: 365 дней на год."""
    assert held_at_least(date(2024, 1, 15), date(2026, 1, 15), 2)
    assert not held_at_least(date(2024, 1, 15), date(2026, 1, 14), 2)
    assert held_at_least(date(2025, 1, 1), date(2026, 1, 1), 1, mode='days')
    assert not held_at_least(date(2025, 1, 2), date(2026, 1, 1), 1, mode='days')
    assert held_at_least(date(2025, 1, 1), date(2027, 1, 1), 2, mode='days') is True
