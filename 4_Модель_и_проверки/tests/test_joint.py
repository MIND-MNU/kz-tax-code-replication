from datetime import date
import pytest
from nk.admin.joint import *


def test_all():
    assert jip_responsible(True) == 'глава КХ' and jip_responsible(False) == 'уполномоченное лицо'
    assert jip_debt_split(900_000, 3) == 300_000
    assert jip_notice_deadline(date(2026, 3, 5)) == date(2026, 3, 10)      # четверг + 3 рабочих: вторник
    assert joint_allocation(1_000_000, {'A': 60, 'B': 40}) == {'A': 600_000, 'B': 400_000}
    assert joint_allocation(1_000_000, {'A': 60, 'B': 40}, {'A': 700_000, 'B': 300_000}) == {'A': 700_000, 'B': 300_000}
    assert joint_policy_required(False) and not joint_policy_required(True)
    assert consortium_taxpayer(['A', 'B']) == ['A', 'B']
    assert consortium_representative(True, 'X', 'Оператор') == 'Оператор' and consortium_representative(False, 'X', 'Оператор') == 'X'
    assert consortium_forms_filed_by(True) == 'оператор' and consortium_forms_filed_by(False) == 'участники самостоятельно'
    assert advocate_shares(10_000_000, {'A': 70, 'B': 30}) == {'A': 7_000_000, 'B': 3_000_000}
