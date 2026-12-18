from nk.regimes.transitions import State, step, eligible_to_return_simpl
LIM = 600000 * 4325       # 2 595 000 000


def run(start, incomes, year0=2026, **kw):
    st = State(start)
    for i, x in enumerate(incomes):
        st = step(st, year0 + i, x, **kw)
    return st


def test_se_to_simpl_when_over_month_limit():
    assert run('SE', [30e6]).regime == 'SIMPL'          # 2,5 млн в месяц > 1 297 500


def test_se_stays():
    assert run('SE', [10e6]).regime == 'SE'


def test_simpl_over_limit_goes_general():
    st = run('SIMPL', [LIM + 1])
    assert st.regime == 'GEN' and st.left_simpl_year == 2026


def test_return_blocked_one_year():
    st = State('GEN', left_simpl_year=2026)
    assert not eligible_to_return_simpl(st, 2027, 1e9)
    assert eligible_to_return_simpl(st, 2028, 1e9)
    assert not eligible_to_return_simpl(st, 2028, LIM + 1)
    assert eligible_to_return_simpl(st, 2027, 1e9, min_gap=1)       # вариант Б развилки Р-5


def test_one_off_deal_trap():
    # разовая сделка выбросила с упрощёнки в 2026; 2027 общий порядок; возврат только с 2028
    st = run('SIMPL', [LIM + 1, 5e6, 5e6, 5e6])
    assert st.history == ['GEN', 'GEN', 'SIMPL', 'SIMPL']


def test_one_off_deal_variant_b():
    # доход года ухода выше предела, поэтому возврат в 2027 закрыт условием по доходу, а не сроком: оба варианта Р-5 дают возврат с 2028
    st = run('SIMPL', [LIM + 1, 5e6, 5e6], min_gap=1)
    assert st.history == ['GEN', 'GEN', 'SIMPL']


def test_still_big_stays_general():
    st = run('SIMPL', [LIM + 1, LIM + 5, 5e6, 5e6])
    assert st.history[:3] == ['GEN', 'GEN', 'GEN'] and st.history[3] == 'SIMPL'
