"""11.13: ТОО на упрощёнке: КПН 4% с вычетом расходов на оплату труда после 24 000 МРП (НК ст. 724 п. 1 ч. 2), как у ИП."""
from types import SimpleNamespace
from nk.run import subject_burden


def row(turnover, wage):
    return SimpleNamespace(type='too_simplified', turnover=turnover, wage_bill=wage, profit_before_tax=0.0, employees=5)


def test_wage_deduction_after_threshold():
    r = subject_burden(row(120_000_000, 12_000_000))
    # накопленный доход 10 млн в месяц превышает 103,8 млн (24 000 МРП) в 11-м месяце: вычет за 11-й и 12-й месяцы по 1 млн
    assert abs(r['tax:КПН упрощёнка 4%'] - 0.04 * (120_000_000 - 2_000_000)) < 1


def test_no_deduction_below_threshold():
    r = subject_burden(row(50_000_000, 10_000_000))
    assert abs(r['tax:КПН упрощёнка 4%'] - 0.04 * 50_000_000) < 1
