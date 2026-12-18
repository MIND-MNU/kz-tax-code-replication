from nk.analysis.forma_150 import (carry_out_law, carry_out_form, two_years, pe_net_income_tax_law, pe_net_income_tax_form_literal,
                                   kik_tax_law, kik_tax_form_literal, kik_taxable_law, kik_taxable_form_literal)


def test_n37_51_unused_prior_losses_dropped_by_form():
    """В3-69: год 1: 058 = 100 000 000, 059 = 300 000 000; по закону к переносу 200 000 000, по форме 0; КПН года 2 при 058 = 200 000 000: 0 против 40 000 000."""
    assert carry_out_law(0, 0, 300_000_000, 100_000_000) == 200_000_000
    assert carry_out_form(0, 0, 300_000_000, 100_000_000) == 0
    law = two_years(100_000_000, 300_000_000, 200_000_000, form=False)
    frm = two_years(100_000_000, 300_000_000, 200_000_000, form=True)
    assert law['tax1'] == frm['tax1'] == 0
    assert law['tax2'] == 0 and frm['tax2'] == 0.20 * 200_000_000 == 40_000_000
    assert 40_000_000 / 4325 > 9248          # 9 248,6 МРП
    # в году с убытком обе функции совпадают
    assert carry_out_law(50, 0, 300, 0) == carry_out_form(50, 0, 300, 0) == 350


def test_n37_52_form_150_wrong_row_codes():
    """В3-73 п. 1: 150.01.070 I: чистый доход 800 000 000, КПН 200 000 000: закон 120 000 000, форма 30 000 000."""
    assert pe_net_income_tax_law(800_000_000) == 120_000_000
    assert pe_net_income_tax_form_literal(200_000_000) == 30_000_000
    # п. 2: прибыль КИК по контракту 50 000 000: закон 10 000 000, форма 0
    assert kik_tax_law(50_000_000, 0) == 10_000_000
    assert kik_tax_form_literal(0, 0, 0.20) == 0
    assert kik_taxable_law(50_000_000, 5_000_000) == 45_000_000
    assert kik_taxable_form_literal(0, 5_000_000) == -5_000_000
    F = open('sources/forms/formy_nalogovoy_otchetnosti_rus.txt', encoding='utf-8').read()
    assert 'сумма строк 150.01.053+150.01.056 +150.01.059' in F and 'сумма строк 150.02.047+150.02.050 +150.02.053' in F
    assert '(150.00.069 х 15 %)' in F and '(150.00.063 х 15 %)' in F
    assert 'Определяется как разница строк 150.02.054 и 150.01.054 I' in F
    assert 'Определяется как произведение строк 150.02.055 и 150.02.062' in F
    assert '1. Чистый доход' in open('sources/nk/st_0689.txt', encoding='utf-8').read() and 'по ставке 15 процентов' in open('sources/nk/st_0689.txt', encoding='utf-8').read()


def test_n35_27_three_years_both_readings_differ_from_law():
    """В3-77: 059 = 300 000 000, 058 по годам 100, 200, 300 млн, ставка 20%. Закон: КПН 0, 0, 60 млн. Чтение А: 0, 40 млн, 60 млн... (перенос 0 после года 1).
    Чтение Б: 0, 0, 0 (перенос 300 млн каждый год)."""
    from nk.analysis.forma_150 import three_years
    inc = [100_000_000, 200_000_000, 300_000_000]
    law = three_years(inc, 300_000_000, 'law')
    a = three_years(inc, 300_000_000, 'A')
    b = three_years(inc, 300_000_000, 'B')
    assert law['tax'] == [0, 0, 60_000_000] and law['carry'] == [200_000_000, 0, 0]
    assert a['tax'] == [0, 40_000_000, 60_000_000] and a['carry'] == [0, 0, 0]
    assert b['tax'] == [0, 0, 0] and b['carry'] == [300_000_000] * 3
    assert a['tax'][1] - law['tax'][1] == 40_000_000 and law['tax'][2] - b['tax'][2] == 60_000_000
