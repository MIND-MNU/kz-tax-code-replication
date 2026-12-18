from nk.analysis.sankcii_sochetaniya import fine_278_1, penalty, total_ratio, MRP


def test_penalty_year():
    assert round(penalty(1_000_000, 365, 0.16)) == 200_000   # 1,25 x 16%


def test_individual_fixed_fine():
    assert fine_278_1(1000, 'физлицо') == 43250 == fine_278_1(10**9, 'физлицо')
    assert fine_278_1(1000, 'физлицо') / 1000 == 43.25


def test_small_amount_variant_b_over_100_percent():
    assert fine_278_1(10_000, 'малое', 'Б') == 86_500
    assert fine_278_1(10_000, 'малое', 'A') == 2_000
    assert total_ratio(10_000, 'малое', 30, 'Б') > 8


def test_large_pct():
    assert fine_278_1(5_000_000, 'крупное') == 4_000_000
    assert round(total_ratio(5_000_000, 'крупное', 365), 2) == 1.0
