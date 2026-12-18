from datetime import date
from nk.subsoil.in_kind import *


def test_all():
    assert royalty_in_kind_allowed(True, True) and not royalty_in_kind_allowed(True, False) and not royalty_in_kind_allowed(False, True)
    assert current_payments(1000, 40) == 960 and current_payments(10, 40) == 0
    assert periods() == {'subsoil_user': 'quarter', 'recipient_money': 'year'}
    assert user_return_due(2026, 4) == date(2027, 2, 15) and recipient_calc_due(2026, 1) == date(2026, 5, 15)
    assert recipient_return_due(2026) == date(2027, 3, 31) and current_payment_due(2026, 2) == date(2026, 8, 25)
    assert prior_period_sales_report(5)['report_quarter'] == 4
    assert year_settlement_due(2026) == date(2027, 4, 12)   # 10.04.2027 суббота, перенос по ст. 64 п. 2 (В4-57)
    assert unfulfilled_user(100, 70, 5) == 150 and unfulfilled_user(100, 120, 5) == 0
    assert unfulfilled_recipient(100, 80, 90, 100) == 2000 and unfulfilled_recipient(100, 80, 110, 100) == 2200
    assert ndpi_rent_in_kind_equivalent(60, 40, 90) == 10
    assert in_kind_terms_complete(True, True) and not in_kind_terms_complete(True, False)
    assert delivery_in_time(date(2026, 5, 25), date(2026, 5, 25)) and not delivery_in_time(date(2026, 5, 26), date(2026, 5, 25))
    assert liability_holder(True) != liability_holder(False)
