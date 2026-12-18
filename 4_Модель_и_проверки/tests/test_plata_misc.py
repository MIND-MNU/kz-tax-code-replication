from datetime import date
import pytest
from nk.fees.plata_misc import *

M = 4325


def test_radio_payer_and_rates():
    assert radio_is_payer(True) and not radio_is_payer(False) and not radio_is_payer(True, state_body_main_functions=True)
    assert not radio_is_payer(True, cb_station_27mhz=True, cb_stations=1) and radio_is_payer(True, cb_station_27mhz=True, cb_stations=2)
    assert radio_free_stations(3) == 1
    assert radio_annual_fee('cellular', 'cap', 3) == 2300 * 3 * M and radio_annual_fee('trunking', 'other', 2) == 20 * M
    assert radio_unit_rate('tv_cable', 'over200') == 300 and radio_unit_rate('hf_over_50w', 'oblast') == 20
    with pytest.raises(ValueError):
        radio_unit_rate('marine', 'cap')
    assert digital_tv_rate('metre', 50, 'cap') == 81 and digital_tv_rate('metre', 50.1, 'cap') == 361 and digital_tv_rate('decimetre', 1001, 'oblast') == 269


def test_radio_band_and_period():
    assert radio_annual_fee('vhf_duplex', 'cap', 1, actual_band_khz=12.5) == 40 * M          # половина полосы
    assert radio_annual_fee('wireless_access', 'over50', 1, spread_spectrum=True) == 25 * 80 * M
    assert radio_annual_fee('wireless_access_spread', 'cap', 1, spread_spectrum=True) == 140 * M
    assert radio_fee_for_months(1200, 5) == 500
    assert radio_event_fee(1200, 0.5) == 100 and radio_event_fee(1200, 3) == 300 and radio_event_fee(1200, 7) == 700
    amt, due = radio_nonresident_fee(1200, 0)
    assert amt == 100 and '25' in due


def test_schedule():
    assert [a for _, a in quarterly_schedule(1000, 2026)] == [250] * 4
    s = quarterly_schedule(1000, 2026, date(2026, 7, 10))
    assert [d for d, _ in s] == [date(2026, 9, 25), date(2026, 12, 25)] and s[0][1] == 500
    assert quarterly_schedule(1000, 2026, date(2026, 12, 26)) == []
    assert notice_date_limit(2026, date(2026, 1, 10)) == date(2026, 2, 20) and notice_date_limit(2026, date(2026, 12, 5)) == date(2027, 1, 20)
    assert radio_reporting_deadline(2026, date(2026, 3, 1)) == date(2026, 4, 27)   # было 25.04.2026 (суббота) без переноса; с I10 перенос
    assert radio_reporting_deadline(2026, date(2026, 3, 1), reading_64='A') == date(2026, 4, 25) and radio_reporting_deadline(2026, None) == date(2026, 2, 25)
    assert radio_structural_unit_start(2026) == date(2027, 1, 1)


def test_telecom():
    assert telecom_is_payer(True, True) and not telecom_is_payer(False, True)
    assert telecom_annual_fee(1_000_000_000, 0.01) == 10_000_000 and telecom_fee_for_months(1200, 3) == 300


def test_advertising():
    assert ad_monthly_fee('2_5', 'cap') == 5 * M and ad_monthly_fee('upto2', 'small') == 0.5 * M and ad_monthly_fee('tent_upto5', 'small') == 0
    assert ad_monthly_fee('2_5', 'cap', local_adjust=2, local_level='cap') == 15 * M
    with pytest.raises(ValueError):
        ad_monthly_fee('2_5', 'cap', local_adjust=1.5, local_level='oblast')
    assert ad_monthly_fee('2_5', 'oblast_city', no_notice=True) == 6 * M
    assert ad_monthly_fee('2_5', 'small', local_adjust=1.0) == 2 * M and ad_monthly_fee('2_5', 'small', local_adjust=1.0, road_oblast_or_district=True) == M
    assert ad_size_class('plain', 5) == '2_5' and ad_size_class('plain', 5.01) == '5_10' and ad_size_class('plain', 71) == 'over70'
    assert ad_size_class('kiosk', 2) == 'kiosk_upto2'
    assert ad_monthly_fee_road('I_II', 3) == 7 * M and ad_monthly_fee_road('IV', 6) == 4 * M and ad_monthly_fee_road('approach', 2) == 8 * M
    assert ad_fee_total(M, 0) == M and ad_fee_total(M, 3) == 3 * M
    assert ad_is_payer(True, False) and not ad_is_payer(False, False) and not ad_is_payer(True, False, True)
    assert ad_payment_deadline(2026, 3, reading_64='A') == '2026-03-25'  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert ad_payment_deadline(2026, 3) == '2026-03-26'   # 24-25.03.2026 выходные (закон «О праздниках» ст. 5)


def test_mining():
    assert mining_fee(1000) == 2000 and mining_fee(1000, renewable_own_or_offgrid=True) == 1000 and mining_fee(1000, licensed=False) == 25_000
    assert mining_fee(1000, meter_ok=False) == 25_000
    assert mining_rate(licensed=False, renewable_own_or_offgrid=True) == 25 and mining_rate(licensed=False, renewable_own_or_offgrid=True, reading='B') == 1
    assert mining_consumption_kwh(None, 100, 24 * 91, meter_ok=False) == 100 * 24 * 91 and mining_consumption_kwh(5000, 100, 2184) == 5000
    assert mining_deadlines(2026, 1) == (date(2026, 5, 15), date(2026, 5, 25)) and mining_deadlines(2026, 4) == (date(2027, 2, 15), date(2027, 2, 25))
    assert mining_is_payer(False, True) and not mining_is_payer(False, False)


def test_ad_days_and_mining_readings():
    mf = 3 * 4325
    assert ad_fee_for_days(mf, 1, 5) == pytest.approx(mf + mf * 5 / 31)
    assert ad_fee_for_days(mf, 1, 5, reading='B') == 2 * mf == 25_950
    assert ad_fee_for_days(mf, 0, 3) == mf == ad_fee_for_days(mf, 0, 3, reading='B')
    assert mining_fee_with_faulty_meter(1000, 2184, 24, 480_000) == 54_600_000
    assert mining_fee_with_faulty_meter(1000, 2184, 24, 480_000, reading='B') == 24_000 * 25 + 480_000 * 2
    assert mining_payers_for_object(True, True) == ['miner', 'provider']
    assert mining_payers_for_object(True, True, 'B') == ['miner']
    assert mining_payers_for_object(True, True, 'B', 'provider') == ['provider']
    assert mining_payers_for_object(False, True, 'B') == ['provider']



def test_ad_size_class_upto2_and_fee():
    assert ad_size_class('plain', 1.5) == 'upto2' and ad_size_class('plain', 2) == 'upto2' and ad_size_class('plain', 2.01) == '2_5'
    assert ad_monthly_fee(ad_size_class('plain', 1.5), 'cap') == 2 * M


def test_radio_structural_unit_start_from_creation():
    from datetime import date
    assert radio_structural_unit_start(2026, 2026, date(2026, 7, 1), from_creation=True) == date(2026, 7, 1)
    assert radio_structural_unit_start(2026, 2026, date(2026, 7, 1)) == date(2027, 1, 1)
    assert radio_structural_unit_start(2025, 2026) == date(2027, 1, 1) and radio_structural_unit_start(2026) == date(2027, 1, 1)


def test_ad_size_class_boundary_switch_b386():
    """Б3-86 п. 2-3, развилка Р3.2-10: площадь ровно на границе строк таблицы ст. 655 п. 3 (столица): младшая строка по умолчанию, старшая при boundary='older_row'; разности аудитора 2."""
    for a, lo, hi, d in ((2, 'upto2', '2_5', 3), (5, '2_5', '5_10', 5), (10, '5_10', '10_20', 10), (20, '10_20', '20_30', 10), (30, '20_30', '30_50', 20), (50, '30_50', '50_70', 20)):
        assert ad_size_class('plain', a) == lo and ad_size_class('plain', a, boundary='older_row') == hi
        assert (ad_monthly_fee(hi, 'cap') - ad_monthly_fee(lo, 'cap')) == d * M
    assert ad_size_class('plain', 30.01, boundary='older_row') == '30_50' and ad_size_class('plain', 29.99) == '20_30'
    assert ad_size_class('tent', 5) == 'tent_upto5' and ad_size_class('tent', 5, 'older_row') == 'tent_5_10'
    assert ad_monthly_fee('tent_5_10', 'cap') - ad_monthly_fee('tent_upto5', 'cap') == M
    assert ad_monthly_fee('kiosk_2_5', 'cap') == ad_monthly_fee('kiosk_upto2', 'cap') and ad_monthly_fee('kiosk_5_10', 'cap') - ad_monthly_fee('kiosk_2_5', 'cap') == M
    assert 20 * M * 12 == 1_038_000


def test_ad_size_class_older_row_only_shared_boundaries_b391():
    """Б3-91 п. 1: older_row сдвигает только границы, где значение стоит в двух строках (ст. 655 п. 3); 70, 30 крыша, 10 тент и киоск, 20 видео остаются в младшей строке."""
    o = 'older_row'
    assert ad_size_class('plain', 70, o) == '50_70' and ad_size_class('plain', 70) == '50_70'
    assert ad_size_class('roof', 30, o) == 'roof_upto30' and ad_size_class('tent', 10, o) == 'tent_5_10'
    assert ad_size_class('kiosk', 10, o) == 'kiosk_5_10' and ad_size_class('video', 20, o) == 'video_upto20'
    assert ad_size_class('plain', 50, o) == '50_70' and ad_size_class('kiosk', 2, o) == 'kiosk_2_5' and ad_size_class('kiosk', 5, o) == 'kiosk_5_10'
    assert ad_monthly_fee('over70', 'cap') - ad_monthly_fee('50_70', 'cap') == 30 * M   # 100 вместо 70 МРП при ошибочном сдвиге: теперь не возникает


def test_mining_trigger_r39_136():
    """Р3.9-136: ст. 659 п. 2 ч. 2: А любое событие даёт 25 тг, Б только сочетание «нет лицензии» и «нет прибора или неисправен»."""
    from nk.fees.plata_misc import mining_fee, mining_rate
    # лицензии нет, приборы исправны, 1 000 000 кВт·ч
    assert mining_fee(1_000_000, licensed=False, meter_ok=True) == 25_000_000
    assert mining_fee(1_000_000, licensed=False, meter_ok=True, trigger='B') == 2_000_000
    # лицензия есть, прибор неисправен: А 25, Б ставка п. 1
    assert mining_rate(licensed=True, meter_ok=False) == 25
    assert mining_rate(licensed=True, meter_ok=False, trigger='B') == 2
    # оба события: 25 в обоих вариантах
    assert mining_rate(licensed=False, meter_ok=False) == mining_rate(licensed=False, meter_ok=False, trigger='B') == 25
    # без нарушений переключатель ничего не меняет
    assert mining_rate(trigger='B') == mining_rate() == 2
