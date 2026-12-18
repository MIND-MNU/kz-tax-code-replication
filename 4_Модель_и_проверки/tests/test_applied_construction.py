"""12.7: подрядчик на госзаказе, разрыв НДС (НК ст. 460 п. 3, 481, 504, 506)."""
from nk.applied.construction.model import vat_flows, peak_gap
from nk.applied.construction.run import breakeven_lag


def test_vat_totals_and_no_vat_on_advance():
    f = vat_flows()
    assert round(f['vat_out']) == 16_000_000 and round(f['vat_in']) == 6_800_000     # 100 млн x 16%; 85 x 50% x 16%
    # аванс не создаёт оборота: НДС в бюджет не зависит от аванса и срока оплаты
    assert round(sum(v for _, v in vat_flows(adv=0.3, lag_days=200)['paid'])) == 9_200_000


def test_quarterly_term_absorbs_payment_lag_until_86_days():
    assert peak_gap(lag_days=60)['gap'] == 0
    assert breakeven_lag(12, 0.0) == 86
    assert round(peak_gap(lag_days=120)['gap']) == 2_300_000
    assert round(peak_gap(lag_days=365)['gap']) == 7_866_667
    # аванс 30% сдвигает порог (12 месяцев работ) и разрыва при 180 днях нет
    assert peak_gap(lag_days=180, adv=0.3)['gap'] == 0 and breakeven_lag(12, 0.3) == 239


def test_payment_dates_follow_art_506():
    paid = vat_flows()['paid']
    assert [d.isoformat() for d, _ in paid] == ['2026-05-25', '2026-08-25', '2026-11-25', '2027-02-25']


def test_unpaid_correction_art465_three_years():
    from nk.applied.construction.model import unpaid_correction
    from datetime import date
    u = unpaid_correction()
    assert round(u['vat']) == 16_000_000
    # срок исполнения акта января 2026 приходится на I квартал 2026: право с 01.01.2029, эффект в сроке уплаты за I квартал 2029 (25.05.2029)
    assert u['first_right'] == date(2029, 1, 1) and u['rows'][0]['effect'] == date(2029, 5, 25) and u['rows'][0]['days'] == 1096
    assert u['last_effect'] == date(2030, 5, 27) and round(u['cost']) == 9_883_470  # было 25.05.2030 (суббота) и 9 875 434: срок уплаты и декларации без переноса с нерабочего дня; по НК ст. 64 п. 2 ч. 2 перенос (правка p26 payment_due, declaration_window)
    assert unpaid_correction(annual_rate=0.0)['cost'] == 0
