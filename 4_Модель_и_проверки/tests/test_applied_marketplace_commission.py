"""12.6б: комиссия площадки поверх налогов (nk/applied/marketplace/commission.py)."""
from nk.applied.marketplace import commission as c
from nk.applied.marketplace.model import SELLERS, burden


def test_grid_size_and_unavailable_forms():
    rows = c.grid()
    assert len(rows) == 3 * len(SELLERS) * len(c.RATES)
    # самозанятый недоступен выше 300 МРП в месяц: при 100 млн строка пустая, а не ноль
    na = [r for r in rows if r['продавец'] == 'self_employed' and r['цена_за_год'] == 100_000_000]
    assert na and all(r['остаётся_продавцу_на_100_тг'] == '' for r in na)


def test_zero_fee_equals_tax_only():
    for s in SELLERS:
        b = burden(s, 3e6)
        assert abs(c.net_after_tax_and_fee(s, 3e6, 0.0) - (1 - b['share'])) < 1e-12


def test_fee_lowers_net_monotonically():
    fees = sorted(c.RATES.values())
    vals = [c.net_after_tax_and_fee('too_simpl', 3e6, f) for f in fees]
    assert vals == sorted(vals, reverse=True)
    # при основной ставке 10,9% (вторичный источник) продавец упрощёнки ТОО на 3 млн оставляет 79,2 тг из 100 (Г4-43: НДС на комиссию затрата, 12,64%)
    assert round(100 * c.net_after_tax_and_fee('too_simpl', 3e6, 0.109), 1) == 79.2



def test_g4_43_deduction_and_vat_on_fee():
    """Г4-43: на общем режиме комиссия вычитается из базы, НДС на комиссию: зачёт у плательщика, затрата у неплательщика."""
    n = lambda s, P, f=0.109: 100 * c.net_after_tax_and_fee(s, P, f)
    # ТОО на общем режиме, 100 млн (плательщик НДС): больше прежних 54,6 (вычет КПН 20% от 10,9 даёт 2,18)
    assert n('too_gen', 100e6) > 54.6
    # ТОО на упрощёнке: НДС на комиссию неплательщику затрата (10,9% -> 12,64%): меньше прежних 80,3
    assert n('too_simpl', 3e6) < 80.3
    # самозанятый: ровно минус 16% от комиссии против прежних 85,1
    assert abs(n('self_employed', 3e6) - (85.1 - 100 * 0.109 * 0.16)) < 0.1
    # Г4-59: иностранная компания, зачёта НДС на комиссию нет (ст. 827): 100 - 13,79 - 12,64 = 73,6 (вариант Б), 71,4 (вариант А)
    assert abs(n('foreign_B', 3e6) - 73.6) < 0.1
    assert abs(n('foreign_A', 3e6) - 71.4) < 0.1
