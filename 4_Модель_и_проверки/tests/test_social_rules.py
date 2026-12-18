from datetime import date
import pytest
from nk.social import rules as R
from nk.social.contrib import ip_self_contrib


def test_pension_age():
    assert R.pension_age('m', 2026) == 63 and R.pension_age('f', 2026) == 61
    assert R.pension_age('f', 2028) == 61.5 and R.pension_age('f', 2031) == 63


def test_opv_exemptions():
    assert R.opv_exempt(63, 'm') and not R.opv_exempt(62.9, 'm')
    assert R.opv_exempt(61, 'f') and not R.opv_exempt(60.5, 'f')
    assert R.opv_exempt(40, 'm', disability12_indefinite=True)
    assert R.opv_exempt(40, 'm', military=True)
    assert R.opv_exempt(40, 'm', service_pension=True)


def test_opvr_born_before_1975():
    assert R.opvr_exempt(50, 'm', date(1974, 12, 31))
    assert not R.opvr_exempt(50, 'm', date(1975, 1, 1))
    assert R.opvr_exempt(63, 'm', date(1990, 1, 1)) is True


def test_so_subject_age():
    assert R.so_subject('worker', 40, 'm') and not R.so_subject('worker', 63, 'm')
    with pytest.raises(ValueError):
        R.so_subject('student', 20, 'm')


def test_oppv():
    assert R.oppv(300000, True) == pytest.approx(15000)
    assert R.oppv(300000, False) == 0
    assert R.oppv(300000, True, age_exempt=True) == 0
    assert R.oppv(40000, True) == pytest.approx(2000)                       # А: без пределов (ст. 250)
    assert R.oppv(5_000_000, True) == pytest.approx(250_000)
    assert R.oppv(40000, True, limits='B') == pytest.approx(4250)           # Б: пределы ст. 249 п. 1
    assert R.oppv(5_000_000, True, limits='B') == pytest.approx(212_500)


def test_opvr_rate():
    assert R.opvr_rate(2026) == 0.035 and R.opvr_rate(2028) == 0.05


def test_self_employed_cap_case():
    r = R.self_employed_contrib(1297500)
    assert r['opv'] == pytest.approx(12975) and r['opvr'] == pytest.approx(12975)
    assert r['so'] == pytest.approx(5950) and r['osms'] == pytest.approx(12975)
    assert r['opv'] + r['opvr'] + r['so'] + r['osms'] == pytest.approx(44875)


def test_so_gph_and_osms():
    assert R.so_gph(100000, 10000) == pytest.approx(4500)
    assert R.so_gph(10000000, 1000000) == pytest.approx(0.05 * 7 * 85000)
    assert R.osms_ip() == pytest.approx(5950) == pytest.approx(ip_self_contrib(1e6)['osms'])
    assert R.osms_ip(suspended=True) == pytest.approx(4250)
    assert R.osms_self_payer() == pytest.approx(4250)
    assert R.osms_exempt('military') and not R.osms_exempt('worker')
    assert R.osms_payer_foreigner(True) and not R.osms_payer_foreigner(False)
    assert R.osms_payer_foreigner(False, kandas=True)  # ОСМС ст. 14 п. 2, последняя часть: кандасы


def test_deadline():
    # было 25.04.2026 (суббота) без переноса; с I9 перенос по умолчанию (развилка Р3.9-К22, решение владельца 10.12.2026: закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется, задание I9): 27.04.2026
    assert R.payment_deadline(date(2026, 3, 31)) == date(2026, 4, 27)
    assert R.payment_deadline(date(2026, 3, 31), reading_social_due='A') == date(2026, 4, 25)
    assert R.payment_deadline(date(2026, 12, 31)) == date(2027, 1, 25)


def test_osms_helper_and_art29_p4():
    assert R.osms_helper(200000) == 4000
    assert R.osms_payment_base(100000, True, 'worker') == 0.0
    assert R.osms_payment_base(100000, True, 'helper') == 100000
    assert R.osms_payment_base(100000, True, 'unified_payment') == 100000
    assert R.osms_payment_base(100000, True, 'self_employed') == 100000
    assert R.osms_payment_base(100000, False, 'worker') == 100000
    assert R.diplomat_income_base(500000, abroad_extra=300000) == 500000


def test_osms_exempt_employer_vs_employee():
    assert R.osms_exempt('state_paid_category', 'employee')
    assert not R.osms_exempt('state_paid_category', 'employer', 3)
    assert R.osms_exempt('state_paid_category', 'employer', 12)
    assert R.osms_exempt('civil_protection', 'employer') and R.osms_exempt('civil_protection', 'employee')
    assert not R.osms_exempt('military', reserve_training_order=True)
    assert R.osms_exempt('law_enforcement', 'employer')


def test_248_conscript_judge_disabled_optin():
    b = date(1990, 1, 1)
    assert not R.opv_exempt(30, 'm', military=True, conscript=True)
    assert R.opv_exempt(30, 'm', military=True)
    assert R.opv_exempt(40, 'm', disability12_indefinite=True)
    assert not R.opv_exempt(40, 'm', disability12_indefinite=True, disabled_opts_in=True)
    assert R.opvr_exempt(50, 'm', b, judge_pension=True)
    assert R.opvr_exempt(40, 'm', b, disability12_indefinite=True)
    assert not R.oppv_exempt(40, 'm') and R.oppv_exempt(63, 'm') and R.oppv_exempt(30, 'm', military=True)


def test_so_payment_base_art245_p7():
    assert R.so_payment_base(100000, True, 'worker') == 0.0
    assert R.so_payment_base(100000, True, 'unified_payment') == 100000
    assert R.so_payment_base(100000, True, 'self_employed') == 100000
    assert R.so_payment_base(100000, True, 'helper') == 0.0
    assert R.so_payment_base(100000, True, 'helper', helper_for_disabled_group1=True) == 100000
    assert R.so_helper(200000) == 10000


def test_so_subject_foreigner_art243():
    assert R.so_subject('worker', 30, 'm')
    assert not R.so_subject('worker', 30, 'm', foreigner=True, permanent_resident=False)
    assert R.so_subject('worker', 30, 'm', foreigner=True, permanent_resident=True)
    assert R.so_subject('worker', 30, 'm', foreigner=True, permanent_resident=False, kandas=True)


def test_a58_object_worker_exclusions_429():
    from nk.social import contrib as C
    hub = {3: 1_000_000}                                   # участник «Астана Хаб», ст. 429 пп. 3)
    assert C.osms_object_worker(1_000_000, reductions_429=hub) == 0
    assert C.osms_employer_worker(1_000_000, reductions_429=hub) == 0 and C.vosms_worker(1_000_000, reductions_429=hub) == 0
    assert C.so_contrib_worker(1_000_000, reductions_429=hub) == pytest.approx(29_750)       # 5% x min(900 000, 595 000)
    # пп. 2) ст. 429 не уменьшает объект ни для ОСМС, ни для СО
    assert C.osms_object_worker(500_000, reductions_429={2: 500_000}) == 500_000
    # пп. 1) (воинская служба): уменьшает объект ОСМС, но остаётся в объекте СО
    assert C.osms_object_worker(300_000, reductions_429={1: 300_000}) == 0
    assert C.so_object_worker(300_000, reductions_429={1: 300_000}) == pytest.approx(270_000)
    assert C.exclusions_429_table() == {'osms': [2, 4], 'so': [1, 2, 3, 7], 'sn': [2, 3]}
    # без исключений совпадает с прежними функциями
    assert C.osms_employer_worker(400_000) == pytest.approx(C.osms_employer(400_000))
    assert C.so_contrib_worker(400_000) == pytest.approx(C.social_contrib(400_000))


def test_so_subject_kfh_member_18():
    assert not R.so_subject('ip', 16, 'm', kfh_member=True) and R.so_subject('ip', 18, 'm', kfh_member=True)
    assert R.so_subject('ip', 16, 'm')                        # обычный ИП: нижнего возраста в норме нет


def test_so_subject_art207_reading_r28():
    assert R.so_subject('worker', 55, 'f', children5=True)
    assert not R.so_subject('worker', 55, 'f', reading='B', children5=True)
    assert not R.so_subject('worker', 46, 'f', reading='B', radiation_zone=True) and R.so_subject('worker', 46, 'f', radiation_zone=True)
    assert R.so_subject('worker', 49, 'm', reading='B', radiation_zone=True) and not R.so_subject('worker', 50, 'm', reading='B', radiation_zone=True)


def test_osms_restore_fee_and_unpaid_reading():
    """В-37: ОСМС ст. 5 п. 3, п. 3-2 (5% МЗП в месяц, не более 12 месяцев) и развилка Р-30 (ст. 5 п. 2 ч. 1, ст. 31 п. 1)."""
    assert R.osms_restore_fee(1) == pytest.approx(4250)
    assert R.osms_restore_fee(12) == pytest.approx(51000)
    assert R.osms_restore_fee(60) == pytest.approx(51000)       # потолок 12 месяцев
    assert R.osms_restore_fee(-3) == 0
    assert R.osms_self_payer_unpaid(60, 'A') == pytest.approx(255000)
    assert R.osms_self_payer_unpaid(60, 'B') == pytest.approx(51000)
    assert R.osms_self_payer_unpaid(60, 'A') - R.osms_self_payer_unpaid(60, 'B') == pytest.approx(204000)
    assert R.osms_self_payer_unpaid(12, 'A') == R.osms_self_payer_unpaid(12, 'B')
    with pytest.raises(ValueError):
        R.osms_self_payer_unpaid(1, 'C')
