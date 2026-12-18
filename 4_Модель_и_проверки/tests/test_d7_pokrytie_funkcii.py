"""Д-7: тесты на функции строк «код» таблиц покрытия, у которых в «где» не было теста."""
import datetime as dt

from nk.analysis import sroki
from nk.fees import plata_misc as M
from nk.fees import plata_prirodnye as P
from nk.fees import sbory as S
from nk.property import individual as I
from nk.property import legal as L
from nk.transport import tax as T


def test_monthly25_srok_25_chisla():
    # закон ОСМС ст. 30 п. 1, п. 6 пп. 1): не позднее 25 числа месяца, следующего за месяцем выплат
    ev = sroki.monthly25("ВОСМС", "закон ОСМС ст. 30", months=range(1, 4))
    assert [e[0] for e in ev] == [dt.date(sroki.Y, m, 25) for m in (1, 2, 3)]
    assert len(sroki.monthly25("x", "n")) == 12


def test_profile_ip_simplified_osms_i_ip_za_sebya():
    # закон ОСМС ст. 30 п. 3, п. 6 пп. 2): ежемесячно до 25 числа, 12 платежей
    ev = sroki.profile_ip_simplified()
    assert len([e for e in ev if e[1] == "ВОСМС" and e[3] == "платёж"]) == 12
    assert len([e for e in ev if e[1] == "ОПВ ИП за себя"]) == 12
    assert all(e[0].day == 25 for e in ev if e[1] in ("ВОСМС", "ОПВ ИП за себя"))


def test_benefit_target_nk_563_p5_p4():
    # п. 5: освобождение по ТС с наибольшей суммой налога; п. 4: исключённые не берутся
    assert T.benefit_target([10, 30, 20]) == 1
    assert T.benefit_target([10, 30, 20], [False, True, False]) == 2
    assert T.benefit_target([5], [True]) is None


def test_base_receivable_nk_591_p2():
    assert L.base_receivable([100.0] * 13) == 100.0
    assert L.base_receivable([0.0] * 12 + [1300.0]) == 100.0


def test_unregistered_transfer_months_nk_593_p9():
    assert L.unregistered_transfer_months(3, 7) == (3, 7)
    assert L.unregistered_transfer_months(3, None) == (3, None)


def test_condo_land_exempt_nk_597_p2_pp7():
    assert I.condo_land_exempt() is True


def test_object_value_share_nk_600_p10_603_p4():
    assert I.object_value_share(30_000_000, 0.5) == 15_000_000
    assert I.object_value_share(30_000_000, 1.0) == 30_000_000


def test_land_rate_after_category_change_nk_600_p11_603_p9_p10():
    # ставка прежней строки сохраняется до конца года
    assert I.land_rate_after_category_change(3) == 3.0


def test_land_area_base_nk_600_p13():
    assert I.land_area_base(12.5) == 12.5


def test_water_transport_fee_nk_627_631_p2():
    assert P.water_transport_fee(1000, 0.5) == 500.0
    assert P.water_transport_fee(0, 0.5) == 0.0


def test_radio_one_time_fee_not_credited_nk_643_p3():
    assert M.radio_one_time_fee_not_credited() == 'не засчитывается'


def test_radio_rates_nk_645_p2():
    assert M.RADIO_RATES['paging'] == {'cap': 10, 'oblast': 10}
    assert M.RADIO_RATES['cellular']['cap'] == 2300
    assert M.RADIO_RATES['hf_over_50w']['oblast'] == 20


def test_digital_tv_nk_645_p3():
    assert M.DIGITAL_TV['metre'][0] == (50, {'cap': 81, 'oblast': 15})
    assert M.digital_tv_rate('metre', 50, 'cap') == 81
    assert M.digital_tv_rate('metre', 51, 'oblast') == 65


def test_telecom_tax_period_nk_650():
    assert 'календарный год' in M.TELECOM_TAX_PERIOD and '650' in M.TELECOM_TAX_PERIOD


def test_ad_rates_nk_655_p3():
    assert M.AD_RATES['upto2'] == (2, 1, 0.5)
    assert M.AD_RATES['over70'] == (100, 50, 25)
    assert all(len(v) == 3 for v in M.AD_RATES.values())


def test_sbory_stavka_v_mrp_na_datu_uplaty_nk_613_614_616():
    # ст. 616 п. 1: ставка сбора за разрешительный документ кратна МРП на дату уплаты (параметр mrp, license_fee);
    # ст. 614 п. 1: сумма исчисляется по ставке до подачи документов
    code = next(iter(S.TABLES['license_activities']))
    k = S.TABLES['license_activities'][code]['mrp']
    assert S.license_fee(code) == k * S.MRP_2026
    assert S.license_fee(code, mrp=1000) == k * 1000
    # ст. 615 п. 1-2 (регистрационный сбор, кратность там)
    assert S.legal_registration_fee('1.1') == 6.5 * S.MRP_2026
    assert S.legal_registration_fee('1.1', mrp=1000) == 6500
    # ст. 613 п. 1-2: плательщик - лицо, в интересах которого совершается действие; освобождение по закону
    assert S.is_payer_labor_permit(False) is True and S.is_payer_labor_permit(True) is False
