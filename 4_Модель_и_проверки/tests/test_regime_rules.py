from datetime import date
import pytest
from nk.regimes import rules as R

MRP = 4325


def test_transitions():
    assert R.transition_allowed('LEGAL_GEN', 'SIMPL') and R.transition_allowed('IP_FARM', 'SIMPL')
    assert not R.transition_allowed('LEGAL_GEN', 'FARM') and not R.transition_allowed('IP_SIMPL', 'SIMPL')


def test_dates():
    assert R.start_date('ip_registration', registration=date(2026, 3, 2)) == date(2026, 3, 2)
    assert R.start_date('other', notice=date(2026, 5, 5)) == date(2026, 5, 5)
    assert R.start_date('self_employed', first_receipt=date(2026, 3, 5)) == date(2026, 3, 5)
    assert R.start_date('self_employed', payment_document_period=date(2026, 3, 1)) == date(2026, 3, 1)       # места без сети
    assert R.end_date(date(2026, 7, 1)) == date(2026, 6, 30)
    assert R.prior_regime_end_after_mismatch('SIMPL', date(2026, 7, 10)) == date(2026, 7, 9)
    assert R.prior_regime_end_after_mismatch('SE', date(2026, 7, 10)) == date(2026, 7, 10)


def test_notice_deadline_five_working_days():
    assert R.notice_deadline(date(2026, 7, 6)) == date(2026, 7, 13)      # понедельник +5 рабочих дней
    assert R.notice_deadline(date(2026, 7, 10)) == date(2026, 7, 17)
    assert R.notice_deadline(date(2026, 7, 6), holidays=frozenset({date(2026, 7, 8)})) == date(2026, 7, 14)


def test_self_employed():
    assert R.self_employed_conditions(True, True, False, 300 * MRP)
    assert not R.self_employed_conditions(True, True, False, 300 * MRP + 1)
    assert not R.self_employed_conditions(True, True, True, 1000)
    assert not R.self_employed_conditions(True, False, False, 1000)
    assert not R.self_employed_conditions(False, True, False, 1000)
    assert R.self_employed_removed(0) and not R.self_employed_removed(1)
    assert R.self_employed_deadlines(date(2026, 2, 28), reading_64='A') == date(2026, 3, 25)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert R.self_employed_deadlines(date(2026, 2, 28)) == date(2026, 3, 26)   # 24-25.03.2026 выходные по закону «О праздниках» ст. 5 (21-22.03 сб, вс)
    assert R.self_employed_deadlines(date(2026, 2, 28), platform_agent=True) == date(2026, 3, 16)   # было 15.03.2026 (воскресенье); с I10 перенос
    assert R.self_employed_object(1000, 300) == 700


def test_simplified_conditions():
    lim = 600000 * MRP
    assert R.simplified_conditions(lim)
    assert not R.simplified_conditions(lim + 1)
    assert R.simplified_conditions(lim + 100, farm_income=100)
    assert not R.simplified_conditions(1, forbidden_activity=True)
    # НК ст. 723 п. 2 (Е4-15): пп. 1)-3), 5) запреты юридических лиц, пп. 4) запрет ИП (физического лица), пп. 6) для всех
    for flag in ('legal_share_over_25', 'founder_in_other_regime_entity', 'founder_uses_regime', 'nonprofit'):
        assert not R.simplified_conditions(1, **{flag: True}, is_ip=False)
        assert R.simplified_conditions(1, **{flag: True}, is_ip=True)
    assert not R.simplified_conditions(1, founder_of_regime_entity=True, is_ip=True)
    assert R.simplified_conditions(1, founder_of_regime_entity=True, is_ip=False)
    assert not R.simplified_conditions(1, sez_participant=True, is_ip=True) and not R.simplified_conditions(1, sez_participant=True, is_ip=False)
    assert not R.simplified_conditions(1, resident=False)


def test_simplified_income_and_rate():
    assert R.simplified_income(sales=1000, budget_funds=200, adjustments=-100) == 1100
    assert R.simplified_income(sales=10_000_000) == 10_000_000              # переданное безвозмездно имущество выручку не уменьшает
    assert R.simplified_income(sales=10, ad_goods_items=((5 * MRP, 3),)) == 10                      # реклама до 5 МРП не включается
    assert R.simplified_income(sales=10, ad_goods_items=((5 * MRP + 1, 2),)) == 10 + 2 * (5 * MRP + 1)
    assert R.simplified_income(debt_writeoff=500, penalties_written_off=200) == 300
    assert R.simplified_income(debt_writeoff=100, penalties_written_off=200) == 0
    assert R.simplified_rate() == pytest.approx(0.04)
    assert R.simplified_rate(local_change=-0.5) == pytest.approx(0.02)
    assert R.simplified_rate(local_change=0.5) == pytest.approx(0.06)
    with pytest.raises(ValueError):
        R.simplified_rate(local_change=0.6)
    assert R.simplified_deadlines(date(2026, 6, 30), reading_64='A') == {'declaration': date(2026, 8, 15), 'payment': date(2026, 8, 25)}  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert R.simplified_deadlines(date(2026, 6, 30)) == {'declaration': date(2026, 8, 17), 'payment': date(2026, 8, 25)}   # 15.08.2026 суббота
    assert R.simplified_deadlines(date(2026, 12, 31)) == {'declaration': date(2027, 2, 15), 'payment': date(2027, 2, 25)}


def test_farm_land():
    assert R.farm_land_ok({1: 5000})
    assert not R.farm_land_ok({1: 5001})
    assert R.farm_land_ok({4: 500})
    assert not R.farm_land_ok({4: 501})
    assert R.farm_land_ok({1: 4000, 4: 500})          # 4500 <= 5000, по зонам в пределах
    assert not R.farm_land_ok({1: 4600, 4: 500})      # 5100 > 5000
    assert R.farm_land_ok({4: 400, 3: 200})
    assert R.farm_land_ok({4: 400, 3: 1000})          # 1400 <= 1500
    assert not R.farm_land_ok({})


def test_farm_deadlines():
    assert R.farm_payment_deadlines(2026, reading_64='A') == {'first': date(2026, 11, 10), 'second': date(2027, 4, 10), 'declaration': date(2027, 3, 31)}  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert R.farm_payment_deadlines(2026)['second'] == date(2027, 4, 12)   # 10.04.2027 суббота
    assert R.farm_min_period_years() == 1


def test_commission_agent_income():
    assert R.commission_agent_income(200_000_000, 10_000_000) == 200_000_000
    assert R.commission_agent_income(200_000_000, 10_000_000, fee_included=False) == 210_000_000
    assert 0.04 * 200_000_000 / 10_000_000 == pytest.approx(0.8)      # налог 80% вознаграждения


def test_recognition_725():
    d = date
    assert R.recognition_date_725('service', act=d(2026, 3, 1), other=d(2026, 3, 9)) == d(2026, 3, 1)
    assert R.recognition_date_725('service', other=d(2026, 3, 9)) == d(2026, 3, 9)
    assert R.recognition_date_725('surplus', inventory_act=d(2026, 12, 20)) == d(2026, 12, 20)
    assert R.recognition_date_725('penalty', court=d(2026, 5, 1), debtor_recognized=d(2026, 4, 1)) == d(2026, 5, 1)
    # Р3.9-A109: события в разных периодах, А раннее, Б позднее
    assert R.recognition_date_725('surplus', inventory_end=d(2026, 12, 28), inventory_act=d(2027, 1, 12), reading_67='A') == d(2026, 12, 28)
    assert R.recognition_date_725('surplus', inventory_end=d(2026, 12, 28), inventory_act=d(2027, 1, 12)) == d(2027, 1, 12)
    assert R.recognition_date_725('penalty', court=d(2027, 2, 15), debtor_recognized=d(2026, 12, 20), reading_67='A') == d(2026, 12, 20)
    assert R.recognition_date_725('penalty', court=d(2027, 2, 15), debtor_recognized=d(2026, 12, 20), reading_67='B') == d(2027, 2, 15)
    assert R.recognition_date_725('penalty', court=d(2026, 5, 1), reading_67='A') == d(2026, 5, 1)
    assert R.recognition_date_725('penalty', reading_67='A') is None
    with pytest.raises(ValueError):
        R.recognition_date_725('penalty', reading_67='C')
    assert R.recognition_date_725('free_property', receipt=d(2026, 5, 1), registration=d(2026, 6, 1), real_estate=True) == d(2026, 6, 1)
    assert R.recognition_date_725('free_property', receipt=d(2026, 5, 1)) == d(2026, 5, 1)
    assert R.recognition_date_725('writeoff_limitation', limitation_expiry=d(2026, 8, 1)) == d(2026, 8, 1)
    with pytest.raises(ValueError):
        R.recognition_date_725('x')


def test_farm_must_leave_on_vat_registration():
    """НК ст. 728 п. 7: учёт по НДС по деятельности вне режима КФХ, значит общеустановленный порядок."""
    from nk.regimes.transitions import State, farm_step
    assert farm_step(State('FARM'), 2027, True).regime == 'GEN'
    assert farm_step(State('FARM'), 2027, False).regime == 'FARM'


def test_a107_simplified_carryback_724_p7():
    from nk.regimes.rules import simplified_income_with_carryback, simplified_rate
    assert simplified_income_with_carryback(0.0, -1000000.0) == (0.0, 1000000.0)
    assert simplified_income_with_carryback(300000.0, -1000000.0) == (0.0, 700000.0)
    assert simplified_income_with_carryback(500000.0, -100000.0) == (400000.0, 0.0)
    assert simplified_income_with_carryback(0.0, -1000000.0)[1] * simplified_rate() == 40000


def test_joint_activity_does_not_remove_regime_b15():
    assert R.simplified_conditions(1, joint_activity=True)
    lim = 600000 * MRP
    assert R.simplified_conditions(lim + 5_000_000, joint_activity_income=5_000_000)
    assert R.simplified_income(sales=55_000_000, joint_activity_part=5_000_000) == 50_000_000


def test_barter_claim_and_offset_b16():
    from datetime import date
    assert R.barter_income_725(1_000_000, 600_000) == 400_000 and R.barter_income_725(500_000, 600_000) == 0
    assert R.claim_acquirer_income_725(1_200_000, 900_000) == 300_000
    assert R.recognition_date_725('rent_offset', offset=date(2026, 5, 1)) == date(2026, 5, 1)
    assert R.recognition_date_725('claim_acquirer', claim_repaid=date(2026, 9, 1)) == date(2026, 9, 1)
    assert R.recognition_date_725('claim_assignor', assignment=date(2026, 2, 1)) == date(2026, 2, 1)


def test_simplified_resident_reading_145():
    """Р3.9-145, НК ст. 723 п. 1 вводная часть: ИП-нерезидент проходит по государственному тексту (Б) и не проходит по русскому (А)."""
    assert R.simplified_conditions(1_000_000, resident=False, is_ip=True) is False
    assert R.simplified_conditions(1_000_000, resident=False, is_ip=True, reading_145='A') is False
    assert R.simplified_conditions(1_000_000, resident=False, is_ip=True, reading_145='B') is True
    # юрлицо-нерезидент не проходит ни по одному чтению
    assert R.simplified_conditions(1_000_000, resident=False, is_ip=False, reading_145='B') is False
    # резидент проходит по обоим
    assert R.simplified_conditions(1_000_000, resident=True, reading_145='B') is True
