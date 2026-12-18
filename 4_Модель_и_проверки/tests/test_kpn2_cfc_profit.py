"""Тесты НК ст. 335 п. 1-4."""
import pytest
from nk.kpn2 import cfc_profit as p


def test_formula_and_single():
    assert p.cfc_profit_formula_by_passive_share(True) == 'passive_share' and p.cfc_profit_formula_by_passive_share(False) == 'reductions_and_losses'
    assert p.single_cfc_profit(1000, 'reductions_and_losses', 200, 300) == 500
    assert p.single_cfc_profit(1000, 'reductions_and_losses', 2000, 0) == 0
    assert p.single_cfc_profit(1000, 'reductions_and_losses', 200, 300, haven_registered=True) == 1000
    assert p.single_cfc_profit(1000, 'passive_share', passive_share=0.3) == 300
    assert p.single_cfc_profit(1000, 'passive_share', passive_share=0.3, haven_registered=True) == 1000
    assert p.single_cfc_profit(-5, 'passive_share', passive_share=0.3) == 0
    with pytest.raises(ValueError):
        p.single_cfc_profit(1, 'x')


def test_total_and_loss():
    assert p.total_cfc_profit([1000, 500], [0.5, 0.25]) == 625
    assert p.total_cfc_profit([1000, 500], [0.5, 0.25], [True, False]) == 125
    assert not any(p.loss_effects().values())
    assert p.taxable_total(0, 100, 200) == {'non_haven_taxable': 200, 'haven_taxable': 100, 'total': 300}


def test_adjustments():
    assert p.consolidated_adjustment(1000, 300, 50, 20) == 1000 - 250 + 20
    assert p.consolidated_adjustment(1000, 300, audit_conclusion=False) == 1000
    assert p.exclude_art238_art257(1000, 100, 30) == 930 and p.exclude_art238_art257(1000, 100, 30, False) == 1000


def test_no_statements():
    assert p.no_statements_profit('code_taxable_income', taxable_income_by_code=400) == 400
    assert p.no_statements_profit('cash_half', bank_receipts=1000, internal_transfers=100, loans_received_and_returned=200, erroneous_returned_in_period=50, charter_contributions=150) == 250
    assert p.no_statements_profit('cash_half', bank_receipts=100, internal_transfers=500) == 0
    with pytest.raises(ValueError):
        p.no_statements_profit('x')
    assert p.recalculation_required(True, False) and p.recalculation_required(False, True) and not p.recalculation_required(False, False)


def test_335_b2_8():
    import pytest
    from datetime import date
    from nk.kpn2 import cfc_profit as c
    with pytest.raises(ValueError):
        c.total_cfc_profit([1.0, 2.0], [1.0, 1.0], formulas=['passive_share', 'reductions_and_losses'])
    assert c.total_cfc_profit([1.0, 2.0], [1.0, 0.5], formulas=['passive_share'] * 2) == 2.0
    assert c.financial_profit_basis_allowed('national', False) and not c.financial_profit_basis_allowed('ifrs', False) and c.financial_profit_basis_allowed('ifrs', True)
    assert c.no_statements_deadline(2026) == date(2028, 3, 31)
    with pytest.raises(ValueError):
        c.no_statements_profit('code_taxable_income', 5.0, statements_available_until=date(2028, 3, 1), deadline=c.no_statements_deadline(2026))
    assert c.no_statements_profit('code_taxable_income', 5.0, statements_available_until=None, deadline=c.no_statements_deadline(2026)) == 5.0
    assert c.single_cfc_profit(10_000_000, 'reductions_and_losses', reductions_u=3_000_000) == 7_000_000
    # Е4-24: пример Н2.3-35 верен для КИК не из государства с льготным налогообложением; НК ст. 335 п. 5 последняя часть (sources/nk/st_0335.txt строка 72): «Положения части
    # первой настоящего пункта не применяются к контролируемой иностранной компании и (или) постоянному учреждению контролируемой иностранной компании, которые зарегистрированы в
    # государствах с льготным налогообложением»: для такой КИК уменьшений нет, оба чтения отсылки п. 2 дают 10 000 000 (КПН 2 000 000)
    assert c.single_cfc_profit(10_000_000, 'reductions_and_losses', reductions_u=3_000_000, haven_registered=False) == 7_000_000
    assert c.single_cfc_profit(10_000_000, 'reductions_and_losses', reductions_u=3_000_000, haven_registered=True) == 10_000_000 == c.single_cfc_profit(10_000_000, 'reductions_and_losses')


def test_a4_62_r3_9_335_3_obe_vetki():
    """Развилка Р3.9-335-3 (А4-62, К-1.16), пример находки Н3.9-335-3. НК ст. 335 п. 2 последняя часть (sources/nk/st_0335.txt строка 22): «необходимо применять ту же формулу
    ко всем его остальным контролируемым иностранным компаниям или постоянным учреждениям контролируемых иностранных компаний за отчетный налоговый период»; ст. 332 п. 3 пп. 17) ч. 2
    (sources/nk/st_0332.txt строка 71): «Доля пассивных доходов не определяется у контролируемых иностранных компаний или постоянных учреждений контролируемых иностранных компаний,
    зарегистрированных в государствах с льготным налогообложением;». КИК 1 не льготная (Пдн 10 000 000, доля пассивных доходов 0,4), КИК 2 льготная (Пдн 5 000 000), участие 100%."""
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    assert 'необходимо применять ту же формулу ко всем его остальным контролируемым иностранным компаниям' in (root / 'sources/nk/st_0335.txt').read_text(encoding='utf-8').splitlines()[21]
    assert (root / 'sources/nk/st_0332.txt').read_text(encoding='utf-8').splitlines()[70].startswith('Доля пассивных доходов не определяется у контролируемых иностранных компаний')
    kaz = (root / 'sources/nk2025_kaz.txt').read_text(encoding='utf-8').splitlines()
    assert 'пассив кірістерінің үлесі айқындалмайды' in kaz[5811] and 'дәл сол формуланы қолдану қажет' in kaz[5886]
    pdn, haven, shares = [10_000_000, 5_000_000], [False, True], [1.0, 1.0]
    second = [p.single_cfc_profit(pdn[0], 'passive_share', passive_share=0.4), p.single_cfc_profit(pdn[1], 'passive_share', haven_registered=True)]
    first = [p.single_cfc_profit(pdn[0], 'reductions_and_losses'), p.single_cfc_profit(pdn[1], 'reductions_and_losses', haven_registered=True)]
    # вариант А (умолчание, прежнее поведение): вторая формула для всех, у льготной КИК доля 1
    a = p.total_cfc_profit(second, shares, formulas=['passive_share'] * 2, haven_flags=haven)
    assert a == 9_000_000 == p.total_cfc_profit(second, shares, formulas=['passive_share'] * 2) == p.total_cfc_profit(second, shares, formulas=['passive_share'] * 2, haven_flags=haven, reading_335_3='A')
    # вариант Б: вторая формула при льготной КИК недоступна, все КИК по первой
    with pytest.raises(ValueError):
        p.total_cfc_profit(second, shares, formulas=['passive_share'] * 2, haven_flags=haven, reading_335_3='B')
    b = p.total_cfc_profit(first, shares, formulas=['reductions_and_losses'] * 2, haven_flags=haven, reading_335_3='B')
    assert b == 15_000_000
    assert round(0.20 * a) == 1_800_000 and round(0.20 * b) == 3_000_000 and round(0.20 * (b - a)) == 1_200_000      # КПН 20% (ст. 357 п. 1 пп. 5))
    # вариант Б не трогает резидента без льготных КИК и освобождённую по ст. 334 льготную КИК
    assert p.total_cfc_profit(second, shares, formulas=['passive_share'] * 2, haven_flags=[False, False], reading_335_3='B') == 9_000_000
    assert p.total_cfc_profit(second, shares, [False, True], formulas=['passive_share'] * 2, haven_flags=haven, reading_335_3='B') == 4_000_000
    with pytest.raises(ValueError):
        p.total_cfc_profit(second, shares, reading_335_3='C')
