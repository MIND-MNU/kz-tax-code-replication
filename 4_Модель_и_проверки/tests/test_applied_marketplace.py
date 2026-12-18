"""12.6а: продавец физлицам, резидент и иностранная компания (НК ст. 826-827)."""
from nk.applied.marketplace.model import burden, SELLERS


def test_foreign_company_vat_only_two_readings():
    a, b = burden('foreign_A', 100_000), burden('foreign_B', 100_000)
    assert round(a['tax']) == 16_000 and round(b['tax']) == 13_793
    assert a['income'] == 0 and b['income'] == 0           # КПН и ИПН нет (допущение: нет постоянного учреждения)
    # порога НДС нет: доля цены не зависит от суммы (ст. 826 п. 1, ст. 827 п. 1)
    assert abs(burden('foreign_B', 3e6)['share'] - burden('foreign_B', 1e9)['share']) < 1e-12


def test_resident_forms_spread_and_vat_threshold():
    s3 = {s: burden(s, 3e6) for s in SELLERS}
    assert abs(s3['self_employed']['share'] - 0.04) < 1e-9
    assert abs(s3['too_simpl']['share'] - 0.088) < 1e-3
    assert round(s3['too_gen']['tax']) == 720_000          # КПН 20% и дивиденды 5%: 24% (ниже порога НДС)
    assert s3['too_gen']['vat'] == 0.0 and s3['ip_gen']['vat'] == 0.0
    # выше порога НДС 10 000 МРП = 43 250 000: НДС 16/116 цены, КПН и дивиденды с выручки без НДС
    t = burden('too_gen', 100e6)
    assert round(t['vat']) == 13_793_103 and round(t['tax']) == 34_482_759
    # на пороге (строго больше) НДС ещё нет
    assert burden('ip_gen', 43_250_000)['vat'] == 0.0 and burden('ip_gen', 43_250_001)['vat'] > 0
    # самозанятый недоступен выше 300 МРП в месяц, упрощёнка ТОО при 1 млрд ещё доступна (до 600 000 МРП)
    assert burden('self_employed', 24e6) is None and burden('too_simpl', 1e9) is not None
    # разброс по формам в 10 раз и более: 3,4% против 34,5%
    shares = [burden(s, 100e6)['share'] for s in SELLERS if burden(s, 100e6)]
    assert max(shares) / min(shares) > 3.5


def test_cashflow_dates_and_fx_rule():
    """12.6б: срок 25 числа второго месяца после квартала (ст. 827 п. 1), курс за день до срока, письмо-подтверждение через месяц (ст. 102 п. 3)."""
    from datetime import date
    from nk.applied.marketplace import cashflow as c
    assert [r['срок_уплаты'] for r in c.schedule(2026, 1e6)] == ['2026-05-25', '2026-08-25', '2026-11-25', '2027-02-25']
    assert c.pay_deadline(date(2026, 12, 31)) == date(2027, 2, 25)       # платёж покупателя в четвёртом квартале: срок переходит на следующий год
    assert c.rate_date(date(2026, 3, 10)) == date(2026, 5, 24)
    assert sum(r['сумма'] for r in c.schedule(2026, 13_793_103)) in (13_793_104, 13_793_103, 13_793_102)
    a = c.first_payment_actions(date(2026, 1, 31))
    assert a['письмо_подтверждение_до'] == '2026-02-28' and a['первый_срок_уплаты'] == '2026-05-25'
    assert round(c.fx_exposure(13_793_103, 0.05)) == 689_655
