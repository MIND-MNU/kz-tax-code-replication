"""В3-34 п. 3: закрыты выжившие мутанты nk/regimes/transitions.py (13 из 34): границы НК ст. 716 п. 7, 11, 12 ровно на пороге."""
from nk.regimes.transitions import State, step, eligible_to_return_simpl, SIMPL_LIMIT_MRP, SE_LIMIT_YEAR_MRP
from nk.ipn.params import Params

P = Params()
LIM = SIMPL_LIMIT_MRP * P.mrp   # 600 000 МРП, НК ст. 723 п. 1 пп. 1)
M300 = 300 * P.mrp              # 300 МРП в месяц, НК ст. 718 п. 2 пп. 3)


def test_state_defaults():
    st = State('GEN')
    assert st.last_income == 0.0 and st.left_simpl_year is None and st.history == []
    assert SE_LIMIT_YEAR_MRP == 3600     # ориентир 300 МРП x 12


def test_return_gap_and_income_boundary_p7():
    st = State('GEN', left_simpl_year=2024)
    assert eligible_to_return_simpl(st, 2026, LIM) is True        # два года (min_gap=2) и доход ровно на пределе
    assert eligible_to_return_simpl(st, 2025, 0.0) is False       # прошёл один год
    assert eligible_to_return_simpl(st, 2026, LIM + 1) is False   # доход выше предела на 1 тг
    assert eligible_to_return_simpl(st, 2025, 0.0, min_gap=1) is True


def test_gen_to_simpl_needs_positive_last_income():
    # было: доход прошлого года ровно 0: перехода нет ('GEN'); по норме право перехода с ОУР на упрощёнку от дохода прошлого года не зависит
    # (ст. 716 п. 4 пп. 1), 2), ст. 723 п. 1; п. 7 ограничивает доход сверху), поэтому 'SIMPL'
    assert step(State('GEN', None, [], 0.0), 2026, 1_000_000).regime == 'SIMPL'
    assert step(State('GEN', None, [], 0.5), 2026, 1_000_000).regime == 'SIMPL'        # положительный (0,5 тг) достаточно
    assert step(State('GEN', None, [], 1_000.0), 2026, 1_000_000, prefer_simpl=False).regime == 'GEN'


def test_se_limit_exact_p11():
    se = State('SE')
    assert step(se, 2026, 1.0, max_month_income=M300).regime == 'SE'            # ровно 300 МРП: остаётся
    assert step(se, 2026, 1.0, max_month_income=M300 + 1).regime == 'SIMPL'     # +1 тг: уведомление об ИП
    assert step(se, 2026, 12 * M300 + 12).regime == 'SIMPL'                     # максимум месяца из дохода/12: 300 МРП + 1 тг
    assert step(se, 2026, 12 * M300).regime == 'SE'


def test_se_to_simpl_or_gen_by_income_and_preference():
    se = State('SE')
    assert step(se, 2026, LIM, max_month_income=M300 + 1).regime == 'SIMPL'          # доход ровно на пределе упрощёнки
    assert step(se, 2026, LIM + 1, max_month_income=M300 + 1).regime == 'GEN'
    assert step(se, 2026, 1_000_000, max_month_income=M300 + 1, prefer_simpl=False).regime == 'GEN'


def test_simpl_exit_boundary_p11_12():
    sm = State('SIMPL')
    assert step(sm, 2026, LIM).regime == 'SIMPL' and step(sm, 2026, LIM).left_simpl_year is None
    r = step(sm, 2026, LIM + 1)
    assert r.regime == 'GEN' and r.left_simpl_year == 2026
