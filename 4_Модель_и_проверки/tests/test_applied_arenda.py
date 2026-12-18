import math
from nk.applied.arenda.model import FORMS, burden, property_tax
from nk.property import individual as pi
from nk.nds.core import REG_THRESHOLD_MRP
from nk.ipn.params import Params


def test_fiz_ipn_is_10_percent_below_8500_mrp():
    b = burden('fiz', 40e6, 2.4e6)
    assert math.isclose(b['income_tax_and_social'], 240_000)
    assert math.isclose(b['property'], pi.progressive_tax(40e6))


def test_property_tax_fiz_no_exemption_and_too_rate():
    assert property_tax('too_gen', 40e6, 1) == 0.015 * 40e6
    assert property_tax('ip_gen', 40e6, 1, 'B') == 0.005 * 40e6
    assert property_tax('ip_gen', 40e6, 1, 'A') == pi.progressive_tax(40e6)


def test_vat_cliff_at_threshold_ip_gen():
    thr = REG_THRESHOLD_MRP * Params().mrp
    n_below = int(thr // 2.4e6)
    assert n_below * 2.4e6 <= thr < (n_below + 1) * 2.4e6
    lo = burden('ip_gen', 40e6, 2.4e6, n_below)
    hi = burden('ip_gen', 40e6, 2.4e6, n_below + 1)
    assert lo['vat'] == 0 and hi['vat'] > 0
    assert hi['total'] - lo['total'] > 2 * 2.4e6      # прирост налога больше 2 годовых аренд при приросте аренды 1 (обрыв)
    assert burden('ip_gen', 40e6, 2.4e6, n_below + 1, vat_reading='B')['vat'] == 0
    assert burden('fiz', 40e6, 2.4e6, n_below + 1)['vat'] == 0


def test_all_forms_run():
    for f in FORMS:
        assert burden(f, 20e6, 1.2e6)['total'] > 0


def test_g4_1_too_simpl_property_half_percent():
    # НК ст. 592 п. 2 пп. 2): юрлицо на упрощённой декларации 0,5%, не 1,5%
    assert property_tax('too_simpl', 10_000_000, 1) == 50_000
    assert property_tax('too_gen', 10_000_000, 1) == 150_000
    b = burden('too_simpl', 10_000_000, 600_000)
    # А4-2: дивиденды из чистой прибыли после налога на имущество: КПН 24 000 + имущество 50 000 + 5% x (600 000 - 24 000 - 50 000)
    assert round(b['total']) == 100_300 and abs(b['share_of_rent'] - 0.1672) < 1e-3
    assert round(b['income_tax_and_social']) == 24_000 + 26_300


def test_a4_2_too_simpl_dividend_base_after_expense():
    from nk.compare import too_simpl
    base = too_simpl(600_000)
    cut = too_simpl(600_000, expense=50_000)
    assert round(base['tax']) == 24_000 + 5 * (600_000 - 24_000) // 100
    assert round(cut['tax']) == 24_000 + 26_300
    assert round(cut['net']) == 600_000 - 24_000 - 26_300 - 50_000
    # расход выше чистой прибыли: дивидендов нет, КПН упрощёнки не уменьшается
    z = too_simpl(600_000, expense=1_000_000)
    assert round(z['tax']) == 24_000
    # V = 160 000 000, аренда 9 600 000: 384 000 + 800 000 + 5% x 8 416 000
    b = burden('too_simpl', 160e6, 9.6e6)
    assert round(b['total']) == 1_604_800


def test_g4_2_cliff_450m_aggregate_base():
    # НК ст. 600 п. 12 пп. 2), ст. 602 п. 1: 11 -> 12 квартир по 40 млн
    d = burden('fiz', 40e6, 2.4e6, 12)['total'] - burden('fiz', 40e6, 2.4e6, 11)['total']
    assert round(d) == 2_174_000


def test_12_8b_potok_sums_equal_burden_and_lag_order():
    from nk.applied.arenda.potok import schedule, metrics
    for f in FORMS:
        tot = sum(a for _, _, a in schedule(f, 40e6, 2.4e6))
        assert abs(tot - burden(f, 40e6, 2.4e6)['total']) < 1.0
    # физлицо платит позже всех (ИПН 25 сентября и имущество 1 октября следующего года)
    assert metrics('fiz', 10e6, 6e5)['share_paid_in_year'] == 0.0
    assert metrics('fiz', 10e6, 6e5)['avg_lag_days'] > metrics('ip_simpl', 10e6, 6e5)['avg_lag_days']


def test_12_8b_admin_hours_order():
    from nk.applied.arenda.potok import admin
    assert admin('fiz')['filings_per_year'] == 1
    assert admin('too_gen', True)['filings_per_year'] == admin('too_gen')['filings_per_year'] + 4
    assert admin('fiz')['hours_per_year'] < admin('ip_simpl')['hours_per_year'] < admin('ip_gen')['hours_per_year']


def test_a4_3_current_payments_above_300_mrp():
    """НК ст. 596 п. 1 (порог 300 МРП = 1 297 500), ст. 593 п. 6 (25 февраля, мая, августа, ноября): ТОО с налогом на имущество 2 400 000."""
    import datetime as dt
    from nk.applied.arenda.potok import schedule, metrics
    ev = schedule('too_gen', 160e6, 9.6e6)
    cur = [(d, a) for d, k, a in ev if k == 'текущий платёж по налогу на имущество']
    assert [d for d, _ in cur] == [dt.date(2026, 2, 25), dt.date(2026, 5, 25), dt.date(2026, 8, 25), dt.date(2026, 11, 25)]
    assert all(round(a) == 600_000 for _, a in cur)
    m = metrics('too_gen', 160e6, 9.6e6)
    assert (m['avg_lag_days'], m['share_paid_in_year'], m['peak_month_tenge']) == (124, 0.581, 1_728_000)
    # ниже порога: 10 апреля (V = 40 000 000 одна квартира: 600 000 < 1 297 500)
    assert [d for d, k, a in schedule('too_gen', 40e6, 2.4e6) if k == 'налог на имущество'] == [dt.date(2027, 4, 10)]
    # портфель по 40 000 000: ТОО общий с 3 квартир (1 800 000), упрощёнка с 7 (1 400 000 выше порога), с 2 (400 000 ниже)
    assert any(k.startswith('текущий') for _, k, _ in schedule('too_gen', 40e6, 2.4e6, 3))
    assert any(k.startswith('текущий') for _, k, _ in schedule('too_simpl', 40e6, 2.4e6, 7))
    assert not any(k.startswith('текущий') for _, k, _ in schedule('too_simpl', 40e6, 2.4e6, 2))
    # ИП на упрощённой декларации плательщиком текущих платежей не является при любом объёме
    assert not any(k.startswith('текущий') for _, k, _ in schedule('ip_simpl', 160e6, 9.6e6, 5, 'B'))


def test_a4_3_ip_variant_b_dates_and_forms():
    import datetime as dt
    from nk.applied.arenda.potok import schedule, admin
    # вариант A: имущество 1 октября (ст. 603 п. 7); вариант B (глава 66): 10 апреля (ст. 593 п. 8) и декларация 700 (ст. 596 п. 3 пп. 2))
    a = [d for d, k, _ in schedule('ip_gen', 40e6, 2.4e6, 1, 'A') if k == 'налог на имущество']
    b = [d for d, k, _ in schedule('ip_gen', 40e6, 2.4e6, 1, 'B') if k == 'налог на имущество']
    assert a == [dt.date(2027, 10, 1)] and b == [dt.date(2027, 4, 10)]
    assert admin('ip_gen', ip_property='B')['filings_per_year'] == admin('ip_gen')['filings_per_year'] + 1
    # ИП общий режим вариант B выше порога: текущие платежи и форма 701: 3 квартиры по 40 000 000 при ставке 0,5% = 600 000 < порога, 10 квартир 2 000 000 выше
    hi = admin('ip_gen', V=40e6, n=10, ip_property='B')
    assert hi['current_payments'] and hi['filings_per_year'] == admin('ip_gen', ip_property='B', V=40e6, n=10, reading='A')['filings_per_year']


def test_a4_3_forms_270_and_200_reading():
    """Физлицо: форма 270 (45 показателей: 1 + 2 x 45 / 60 = 2,5 ч). ИП: 200 четыре раза по варианту А развилки Р3.4-3, по варианту Б нет."""
    from nk.applied.arenda.potok import admin, indicators
    ind = indicators()
    assert ind['270'] == 45 and ind['701'] >= 1
    assert admin('fiz')['hours_per_year'] == 2.5
    ips, ipsb = admin('ip_simpl', reading='A'), admin('ip_simpl', reading='B')
    assert (ips['filings_per_year'], ips['hours_per_year']) == (6, 13.1)
    assert (ipsb['filings_per_year'], ipsb['hours_per_year']) == (2, 2.7)
    ipg = admin('ip_gen', reading='A')
    assert (ipg['filings_per_year'], ipg['hours_per_year']) == (5, 14.5)
    # ТОО выше порога: плюс расчёт текущих платежей 701 (ст. 596 п. 1 ч. 2)
    assert admin('too_gen', V=160e6)['filings_per_year'] == admin('too_gen')['filings_per_year'] + 1
