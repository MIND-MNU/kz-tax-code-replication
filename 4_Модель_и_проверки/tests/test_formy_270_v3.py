"""В3-38: форма 270.02 и 220.01 против НК ст. 411, 412, 393: оба числа каждого примера (закон и форма буквально)."""
from nk.analysis import formy
from nk.ipn.personal import Person, ipn_due


def test_ipn_270_02_property_income_form_double_counts_threshold():
    assert formy.ipn_270_02_law(10_000_000) == 1_000_000
    assert formy.ipn_270_02_form_literal(10_000_000) == 2_500_000
    assert formy.ipn_270_02_law(50_000_000) == 5_661_875      # 3 676 250 + 15% x 13 237 500
    assert formy.ipn_270_02_form_literal(50_000_000) == 12_500_000


def test_ipn_270_02_law_agrees_with_module():
    for x in (0, 10_000_000, 36_762_500, 50_000_000):
        assert abs(formy.ipn_270_02_law(x) - ipn_due(Person(property_gain=x), abz='B')) < 1e-6


def test_ipn_270_02_014_credit_art414_only_for_nonresident_in_form():
    assert formy.ipn_270_02_014_law(1_000_000, s013=300_000) == 700_000
    assert formy.ipn_270_02_014_form_resident_only(1_000_000) == 1_000_000
    assert formy.ipn_270_02_014_form_literal(1_000_000) == 2_000_000
    assert formy.ipn_270_02_014_form_literal(1_000_000, resident=False) == 1_000_000


def test_form_220_taxable_ignores_adjustment_art288():
    r = formy.ip_ucp_taxable_form_220(50_000_000, 30_000_000, 5_000_000)
    assert (r['law'], r['form'], r['ipn_law'], r['ipn_form']) == (25_000_000, 20_000_000, 2_500_000, 2_000_000)


def test_farm_form_920_misses_art729_p3_income():
    from nk.regimes.core import farm_income, farm_regime_tax
    assert farm_regime_tax(farm_income(debt_written_off=10_000_000)) == 50_000
    assert farm_regime_tax(formy.farm_income_form_920_literal(debt_written_off=10_000_000)) == 0
    assert farm_income(agri_sales=5_000_000) == formy.farm_income_form_920_literal(agri_sales=5_000_000)


def test_sgd_form_220_020_v3_47():
    """В3-47: строка 220.01.020 вычитает запасы 021 II, III вместо 020 III, IV."""
    lit = formy.ip_ucp_taxable_220_sgd(50_000_000, stock_in=20_000_000, stock_end=8_000_000)
    law = formy.ip_ucp_taxable_220_sgd(50_000_000, stock_in=20_000_000, stock_end=8_000_000, literal=False)
    assert lit['sgd'] == 22_000_000 and lit['deduction_021'] == 12_000_000 and lit['taxable'] == 10_000_000 and lit['ipn'] == 1_000_000
    assert law['sgd'] == 50_000_000 and law['taxable'] == 38_000_000 and law['ipn'] == 3_800_000
    assert formy.sgd_form_220_020(50_000_000, adj_i=1, adj_ii=2, red_iii=3, exempt_iv=4, literal=False) == 50_000_000 + 1 + 2 - 3 - 4


def test_sgd_form_100_double_foreign_v3_46():
    """В3-46: иностранный доход в 100.01.021 и 220.01.020 считается дважды."""
    r = formy.sgd_form_100_literal(100_000_000, 10_000_000)
    assert (r['law'], r['form'], r['extra_tax']) == (110_000_000, 120_000_000, 2_000_000)
    assert formy.sgd_form_100_literal(100_000_000, 10_000_000, rate=0.10)['extra_tax'] == 1_000_000


def test_v3_48_form_300_share_ignores_non_taxable_art450_pp3_6():
    law = formy.vat_credit_300_00(60_000_000, 5_000_000, gambling=40_000_000, literal=False)
    form = formy.vat_credit_300_00(60_000_000, 5_000_000, gambling=40_000_000, literal=True)
    assert law['share'] == 0.6 and law['allowed'] == 3_000_000
    assert form['share'] == 1.0 and form['allowed'] == 5_000_000
    # оборот вне РК и освобождённый форма учитывает: расхождения нет
    assert formy.vat_credit_300_00(60_000_000, 5_000_000, outside_rk=40_000_000, literal=True)['allowed'] == 3_000_000


def test_v3_50_dividends_270_02_credit_source_and_deductions():
    law = formy.ipn_270_02_dividends(10_000_000, source_ipn=500_000, literal=False)
    form = formy.ipn_270_02_dividends(10_000_000, source_ipn=500_000, literal=True)
    assert law['calculated'] == 500_000 and law['due'] == 0
    assert form['due'] == 500_000
    law2 = formy.ipn_270_02_dividends(10_000_000, ded_not_applied=1_000_000, literal=False)
    form2 = formy.ipn_270_02_dividends(10_000_000, ded_not_applied=1_000_000, literal=True)
    assert law2['due'] == 500_000 and form2['due'] == 450_000


def test_v3_49_form_100_00_omits_tax_on_net_income():
    assert formy.kpn_100_00_obligation(0, 10_000_000, 1_500_000, literal=True)['calculated_001'] == 0
    assert formy.kpn_100_00_obligation(0, 10_000_000, 1_500_000, literal=False)['calculated_001'] == 1_500_000
