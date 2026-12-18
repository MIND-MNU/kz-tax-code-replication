"""12.11: НДС клиники, сниженная ставка и освобождение (НК ст. 503 п. 2, ст. 474 пп. 28), ст. 488 п. 1)."""
from nk.applied.medicine.model import clinic, breakeven_input_share, exempt_vs_taxed, excess_input


def test_rates_and_breakeven():
    assert abs(clinic(year=2026)['rate'] - 0.05) < 1e-12 and abs(clinic(year=2027)['rate'] - 0.10) < 1e-12
    assert round(breakeven_input_share(2026), 4) == 0.2976 and round(breakeven_input_share(2027), 4) == 0.5682
    # превышение не возвращается (НК ст. 510 п. 1): выше порога обложение равно освобождению, освобождение не хуже при любой доле затрат
    a = exempt_vs_taxed(100e6, 0.3, 2026)
    assert a['better'] == 'equal' and round(a['taxed']) == 65_200_000 and exempt_vs_taxed(100e6, 0.3, 2027)['better'] == 'exempt'
    b = exempt_vs_taxed(100e6, 0.4, 2026)
    assert round(b['exempt']) == 53_600_000 and round(b['taxed']) == 53_600_000
    assert all(exempt_vs_taxed(100e6, c / 100, y)['better'] != 'taxed' for c in range(0, 101) for y in (2026, 2027))
    # прежний расчёт с возвратом превышения (переключатель): обложение лучше выше порога
    assert exempt_vs_taxed(100e6, 0.3, 2026, refund_excess=True)['better'] == 'taxed'
    assert round(excess_input(100e6, 0.4, 2026)) == 1_638_095


def test_mixed_clinic_proportional_credit():
    r = clinic(100e6, 0.5, 0.3, 2026)
    assert round(r['payable']) == 39_489 and round(r['not_credited']) == 2_458_537 and round(r['burden']) == 2_498_026
    assert abs(r['credit'] + r['not_credited'] - r['input_vat']) < 1e-6                         # зачёт и невозвратная часть дают весь входной НДС
    # полностью освобождённая клиника: НДС к уплате нет, весь входной НДС 16% с затрат остаётся в затратах
    f = clinic(100e6, 1.0, 0.3, 2026)
    assert f['payable'] == 0 and round(f['not_credited']) == 4_800_000


def test_rate_doubling_2027():
    a, b = clinic(100e6, 0.0, 0.1, 2026), clinic(100e6, 0.0, 0.1, 2027)
    assert round(a['payable']) == 3_161_905 and round(b['payable']) == 7_490_909 and b['payable'] / a['payable'] > 2.3
    # полностью облагаемая клиника с затратами 30% при ставке 5%: превышение переносится (ст. 510 п. 1), к уплате 0, нагрузки нет
    z = clinic(100e6, 0.0, 0.3, 2026)
    assert z['payable'] == 0 and round(z['carryover']) == 38_095 and z['burden'] == 0
    assert clinic(100e6, 0.0, 0.3, 2026, refund_excess=True)['payable'] < 0


def test_mixed_with_excess_not_refunded():
    # e = 0,5, c = 0,4, 2026: зачёт больше начисленного, превышение переносится, нагрузка = невозвратный входной НДС
    r = clinic(100e6, 0.5, 0.4, 2026)
    assert r['payable'] == 0 and round(r['burden']) == 3_278_049 and r['carryover'] > 0
