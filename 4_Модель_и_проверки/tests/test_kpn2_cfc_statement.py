"""Тесты НК ст. 336."""
from datetime import date
from nk.kpn2 import cfc_statement as s


def test_336():
    assert s.statement_required(False) and not s.statement_required(True)
    assert s.statement_deadline(2026) == date(2027, 3, 31)
    assert s.notice_response_deadline(date(2027, 5, 3)) == date(2027, 6, 16)
    assert s.appeal_deadline(date(2027, 5, 3)) == date(2027, 5, 26)
    assert s.provisions_apply_when_statement_without_cfc_info()


def test_336_recognition():
    assert not s.recognised_as_holder(False, False, False, False)
    assert s.recognised_as_holder(True, True, False, True)                      # согласие
    assert s.recognised_as_holder(True, False, False, False)                    # нет жалобы, не исполнено
    assert s.recognised_as_holder(True, False, True, False)                     # пояснения не опровергают
    assert not s.recognised_as_holder(True, False, True, True)                  # опровергнуто
    assert s.recognised_as_holder(True, False, True, True, complaint_rejected=True)   # жалоба отклонена, не исполнено


def test_336_p8_fork_b2_9():
    s_ = s.recognised_as_holder
    # пояснение с опровергающими документами, жалобы нет, уведомление не исполнено
    assert s_(True, False, False, True, explanations_filed=True, reading='A')         # A: буквально пп. 1)
    assert not s_(True, False, False, True, explanations_filed=True)                  # B по умолчанию (А2-59): пп. 2)
    assert s_(True, False, False, False, explanations_filed=True, reading='B')        # B: не опровергают: признан
    assert s_(True, False, False, False, reading='B')                                 # ни пояснений, ни жалобы: пп. 1)
