"""В3-15 (остаток): свойства согласованности вариантов развилок Р3.7-5, Р3.5-7, Р3.5-4, Р3.6-4 (были без теста обоих вариантов)."""
import math
from fractions import Fraction

import pytest
from hypothesis import example, given, settings, strategies as st

from nk.regimes.simplified_multirate import simplified_multi_rate
from nk.kpn.fx_gain import fx_gain_tenge
from nk.analysis.formy import fx_income_ipn
from nk.analysis.gorizont import immigrant_person_side

money = st.floats(min_value=1e5, max_value=1e10, allow_nan=False)
rate = st.floats(min_value=1, max_value=2000, allow_nan=False)


def test_r375_example_from_docstring():
    parts = [(60e6, 0.06), (60e6, 0.02)]
    a = simplified_multi_rate(parts, 1e6, 'A')['tax']
    assert round(a) == 4_760_000
    assert round(simplified_multi_rate(parts, 1e6, 'B', [1, 0])['tax']) == 4_740_000
    assert round(simplified_multi_rate(parts, 1e6, 'B', [0, 1])['tax']) == 4_780_000
    assert round(simplified_multi_rate(parts, 0.0, 'A')['tax']) == 4_800_000


@settings(max_examples=60, deadline=None)
@given(i1=money, i2=money, r1=st.floats(0.01, 0.06), r2=st.floats(0.01, 0.06), red=st.floats(0, 5e8), w=st.floats(0, 1))
def test_r375_variants_consistent(i1, i2, r1, r2, red, w):
    parts = [(i1, r1), (i2, r2)]
    a = simplified_multi_rate(parts, red, 'A')
    b = simplified_multi_rate(parts, red, 'B', [w, 1 - w])
    # оба варианта не дают налога выше исчисленного без уменьшения и ниже нуля
    assert -1e-6 <= a['tax'] <= a['untouched'] + 1e-6
    assert -1e-6 <= b['tax'] <= b['untouched'] + 1e-6
    # при долях расходов, равных долям дохода, варианты совпадают
    same = simplified_multi_rate(parts, red, 'B', [i1 / (i1 + i2), i2 / (i1 + i2)])
    assert same['tax'] == pytest.approx(a['tax'], rel=1e-9, abs=1e-6)


def test_r375_bad_variant():
    with pytest.raises(ValueError):
        simplified_multi_rate([(1e6, 0.03)], 0.0, 'C')
    with pytest.raises(ValueError):
        simplified_multi_rate([(1e6, 0.03), (1e6, 0.03)], 0.0, 'B', [0.3, 0.3])


@settings(max_examples=60, deadline=None)
@given(g=money, r1=rate, r2=rate)
@example(g=8589935.0, r1=2000.0, r2=1999.9999999999998)   # К-2: курсы отличаются на один шаг float, суммы около 1,7e10
@example(g=272696337.0, r1=63.0, r2=63.00000000000001)        # К-2, усиленный поиск: ещё три пары соседних курсов
@example(g=1145324613.0, r1=15.0, r2=15.000000000000002)
@example(g=8589934592.809996, r1=3.0, r2=3.0000000000000004)
@example(g=1e10, r1=2000.0, r2=1.0)
@example(g=1e5, r1=450.0, r2=500.0)                       # пример реестра Р3.5-7 в малом масштабе
def test_r357_fx_gain_variants(g, r1, r2):
    """Р3.5-7 (НК ст. 250 п. 8, п. 4): вариант А берёт курс дня реализации, вариант Б курс последнего дня периода.
    К-2 (исполнитель 17): сравнение в точной арифметике (Fraction). Прежний абсолютный допуск 1e-6 на разности двух
    произведений порядка 1e10 был меньше шага float (3,8e-6 при 1,7e10) и падал на близких курсах."""
    a = fx_gain_tenge(g, r1, r2, 'sale_day')
    b = fx_gain_tenge(g, r1, r2, 'period_end')
    G, R1, R2, A, B = (Fraction(x) for x in (g, r1, r2, a, b))
    ua, ub = Fraction(math.ulp(a)), Fraction(math.ulp(b))
    # каждый вариант равен приросту в валюте, умноженному на свой курс, с точностью одного округления float
    assert abs(A - G * R1) <= ua / 2 and abs(B - G * R2) <= ub / 2
    # разница вариантов равна приросту, умноженному на разницу курсов, с точностью двух округлений
    assert abs((A - B) - G * (R1 - R2)) <= (ua + ub) / 2
    # порядок вариантов совпадает с порядком курсов (нестрого: соседние курсы могут дать одну и ту же сумму в float)
    if r1 > r2:
        assert a >= b
    if r1 < r2:
        assert a <= b
    assert fx_gain_tenge(g, r1, r1, 'sale_day') == fx_gain_tenge(g, r1, r1, 'period_end')
    with pytest.raises(ValueError):
        fx_gain_tenge(g, r1, r2, 'x')


@settings(max_examples=60, deadline=None)
@given(amount=st.floats(1, 5e6), rd=rate, rp=rate, ry=rate)
def test_r354_fx_income_variants(amount, rd, rp, ry):
    out = {v: fx_income_ipn(amount, rd, rp, ry, v) for v in ('ip_A', 'ip_B', 'form_220_04', 'law_270_09', 'form_270_09')}
    # ставка ИПН не убывает с доходом: при равных курсах все варианты дают одно и то же
    same = {v: fx_income_ipn(amount, rd, rd, rd, v)['ipn'] for v in out}
    assert max(same.values()) == pytest.approx(min(same.values()))
    # порядок вариантов по налогу совпадает с порядком выбранных курсов
    pairs = [('ip_A', rd), ('ip_B', ry), ('form_220_04', rp), ('law_270_09', ry), ('form_270_09', rp)]
    for (v1, c1) in pairs:
        for (v2, c2) in pairs:
            if c1 < c2:
                assert out[v1]['ipn'] <= out[v2]['ipn'] + 1e-6
    # скачка у порога нет: налог растёт вместе с доходом
    assert fx_income_ipn(amount * 2, rd, rp, ry, 'ip_A')['ipn'] >= out['ip_A']['ipn']


def test_r354_example_from_docstring():
    assert fx_income_ipn(10_000, 500, 500, 470, 'law_270_09')['income'] == 4_700_000
    assert fx_income_ipn(10_000, 500, 500, 470, 'form_270_09')['income'] == 5_000_000
    assert fx_income_ipn(10_000, 500, 498, 470, 'ip_A')['income'] == 5_000_000
    assert fx_income_ipn(10_000, 500, 498, 470, 'form_220_04')['income'] == 4_980_000


@pytest.mark.parametrize('m', [200_000, 500_000, 1_500_000])
@pytest.mark.parametrize('pr', [False, True])
def test_r364_opv_reading(m, pr):
    a = immigrant_person_side(m, 'A', pr)
    b = immigrant_person_side(m, 'B', pr)
    assert a['ipn'] == b['ipn'] and a['vosms'] == b['vosms']      # ИПН и ВОСМС от варианта ОПВ не зависят
    assert b['opv'] == 0.0 and a['opv'] > 0                       # вариант Б: ОПВ не платится
    assert a['total'] - b['total'] == pytest.approx(a['opv'])
