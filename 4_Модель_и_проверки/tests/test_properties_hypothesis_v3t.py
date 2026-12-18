"""П-5 часть 6 (исполнитель 7, 09.12.2026): свойства Hypothesis для функций реестра развилок без property-тестов:
table_key, coefficient (nk/fees/plata_eco), closing_balance (nk/kpn2/subsoil_balances), in_kind_tax_payment (nk/kpn2/subsoil),
effective_rate (nk/kpn2/cfc_status), recognised_as_holder (nk/kpn2/cfc_statement).
Какой вариант чтения верен, тест не решает: проверяются инварианты каждой ветки. Значения reading записаны литералами."""
import math
import pytest
from hypothesis import assume, example, given, settings, strategies as st
from nk.fees.plata_eco import table_key, coefficient, T as PE_TABLES
from nk.kpn2.subsoil_balances import closing_balance
from nk.kpn2.subsoil import in_kind_tax_payment
from nk.kpn2.cfc_status import effective_rate, effective_rate_one_period
from nk.kpn2.cfc_statement import recognised_as_holder

money = st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)
S = settings(max_examples=200, deadline=None)
families = st.sampled_from(['air', 'water', 'waste'])
BASE = {'air': (2, 3, 4), 'water': (7, 8, 9), 'waste': (10, 11, 12)}


@S
@given(fam=families, year=st.integers(2026, 2040), life=st.booleans())
def test_table_key_cat23_variant_a_ignores_year_and_life_support(fam, year, life):
    # НК ст. 639 п. 2, 7, 10 (Р2-2-5, вариант А): объекты II и III категорий всегда по первой таблице семейства, год и жизнеобеспечение не влияют
    for cat in (2, 3):
        assert table_key(fam, year, cat, life, 'A') == f'p{BASE[fam][0]}'


@S
@given(fam=families, year=st.integers(2026, 2040), cat=st.sampled_from([2, 3]), life=st.booleans())
def test_table_key_cat23_variant_b_raises(fam, year, cat, life):
    # Р2-2-5, вариант Б: таблицы для II и III категорий нет, ValueError
    with pytest.raises(ValueError):
        table_key(fam, year, cat, life, 'B')


@S
@given(fam=families, year=st.integers(2026, 2040), life=st.booleans())
def test_table_key_cat1_steps_and_life_support(fam, year, life):
    # НК ст. 639 п. 2-4: I категория: жизнеобеспечение даёт таблицу п. 4/9/12 без ступеней; иначе до 2028 первая таблица, 2028-2030 вторая (ступень 1), с 2031 вторая (ступень 2)
    k = table_key(fam, year, 1, life, 'A')
    if life:
        assert k == f'p{BASE[fam][2]}'
    elif year < 2028:
        assert k == f'p{BASE[fam][0]}'
    elif year < 2031:
        assert k == f'p{BASE[fam][1]}_1'
    else:
        assert k == f'p{BASE[fam][1]}_2'


@S
@given(year=st.integers(2026, 2036), cat=st.sampled_from([1, 2, 3]), top50=st.booleans(), kind=st.sampled_from(['other', 'monopoly']),
       reading=st.sampled_from(['A', 'B']), table=st.sampled_from(sorted(t for t in PE_TABLES if t not in ('p1', 'p6'))))
def test_coefficient_cep_zero_and_nonnegative(year, cat, top50, kind, reading, table):
    # было: все таблицы, в том числе 'p1' (пустая, ставок в п. 1 ст. 639 нет) и 'p6' (передвижные источники) с коэффициентом 0 при разрешении;
    # по норме ст. 640 п. 2 называет только пункты 2-5, 7-13 ст. 639: к п. 6 коэффициент 0 не применяется, таблица 'p1' вне перечня: ValueError
    # НК ст. 640 п. 2: с комплексным экологическим разрешением коэффициент 0 в пределах нормативов; иначе коэффициент положителен и не больше 8:
    # наибольший коэффициент ст. 640 п. 3-6 равен 8 (п. 5 пп. 1) «8 - к ставкам, установленным подпунктом 2) пункта 3, пунктом 5...»; п. 4 пп. 1) даёт 4)
    assert coefficient(year, cat, top50, kind, table, None, True, reading) == 0.0
    c = coefficient(year, cat, top50, kind, table, None, False, reading)
    assert 0 < c <= 8


def test_coefficient_reaches_four_and_eight():
    # НК ст. 640 п. 4 пп. 1) (4) и п. 5 пп. 1) (8): значения выше 3 действительно встречаются (В4-55)
    assert coefficient(2029, 1, True, 'other', 'p3_1') == 4.0
    assert coefficient(2032, 1, True, 'other', 'p3_2') == 8.0


@S
@given(year=st.integers(2037, 2060), cat=st.sampled_from([1, 2, 3]), top50=st.booleans())
def test_coefficient_after_2037_is_one(year, cat, top50):
    # НК ст. 640 п. 6: после 1 января 2037 коэффициентов в НК нет (Н2-2-10): 1, без разрешения
    assert coefficient(year, cat, top50, 'other', 'p2', None, False, 'A') == 1.0


money_pos = st.floats(min_value=0, max_value=1e7, allow_nan=False, allow_infinity=False)


@S
@given(op=money_pos, ex=money_pos, later=money_pos, frm=money_pos, tin=money_pos, b309=money_pos, corr=money_pos, to=money_pos, out312=money_pos,
       out308=money_pos, fin=money_pos)
def test_closing_balance_reading_a_not_below_b_and_fin_floor(op, ex, later, frm, tin, b309, corr, to, out312, out308, fin):
    # НК ст. 307 п. 2, ст. 310 п. 1 вводная часть (Р2-3-24): A ограничивает корректировки балансом минус вознаграждение, B не ограничивает: A не меньше B
    a = closing_balance(op, ex, later, frm, tin, b309, corr, to, out312, out308, fin, 'A')
    b = closing_balance(op, ex, later, frm, tin, b309, corr, to, out312, out308, fin, 'B')
    assert a >= b - 1e-6
    before = op + ex + later + frm + tin + b309 - to - out312 - out308
    # при A остаётся не меньше min(баланс до корректировок, невыплаченное вознаграждение), если баланс до корректировок неотрицателен
    if before >= 0:
        assert a >= min(before, fin) - 1e-6


@S
@given(op=money_pos, corr=money_pos, fin=money_pos)
def test_closing_balance_without_other_items_matches_formula(op, corr, fin):
    # без прочих статей: B = баланс минус корректировки; A = баланс минус min(корректировки, баланс минус вознаграждение, не ниже 0)
    b = closing_balance(op, art310_corrections=corr, financing_interest_unpaid=fin, reading='B')
    assert b == pytest.approx(op - corr)
    a = closing_balance(op, art310_corrections=corr, financing_interest_unpaid=fin, reading='A')
    assert a == pytest.approx(op - min(corr, max(op - fin, 0.0)))


@S
@given(tax=money, cost=money)
def test_in_kind_income_and_variants(tax, cost):
    # НК ст. 299 пп. 1)-3), ст. 318 пп. 4) (Р2-3-18): доход равен налогу; А вычитает себестоимость и налог, Б без себестоимости, В без налога; А не меньше Б и В
    a = in_kind_tax_payment(tax, cost, 'A')
    b = in_kind_tax_payment(tax, cost, 'B')
    c = in_kind_tax_payment(tax, cost, 'C')
    assert a['income'] == b['income'] == c['income'] == tax
    sa, sb, sc = (sum(v for k, v in r.items() if k != 'income') for r in (a, b, c))
    assert sa == pytest.approx(tax + cost)
    assert sb == pytest.approx(tax) and b['deduction_cost'] == 0.0
    assert sc == pytest.approx(cost) and c['deduction_art272'] == 0.0
    assert sa >= sb - 1e-6 and sa >= sc - 1e-6


@S
@given(tax=money, cost=money)
def test_in_kind_rejects_unknown_reading(tax, cost):
    with pytest.raises(ValueError):
        in_kind_tax_payment(tax, cost, 'D')


period = st.tuples(money, money, st.floats(min_value=-1e9, max_value=1e9, allow_nan=False, allow_infinity=False))


@S
@given(ps=st.lists(period, min_size=0, max_size=3))
@example(ps=[(1.0, 0.25, 2.225073858507203e-309), (1.0, 0.25, 2.225073858507203e-309)])  # К-2: каждая ставка конечна (1,1e308), сумма двух уже inf
@example(ps=[(30e6, 24e6, 100e6), (0.0, 0.0, -5e6), (0.0, 0.0, 50e6)])                    # 24%, убыток, 0%: A = 12%
def test_effective_rate_a_averages_positive_profit_periods(ps):
    # НК ст. 332 п. 3 пп. 3) часть вторая (Р2-3-26): A: среднее ставок периодов с положительной прибылью; нет таких периодов: None
    one = [effective_rate_one_period(*p) for p in ps]
    pos = [r for r in one if r is not None]
    # прибыль порядка 1e-302 даёт бесконечную ставку или бесконечную сумму ставок (К-2): не про норму
    assume(all(math.isfinite(x) for x in pos) and math.isfinite(sum(pos)))
    r = effective_rate(ps, 'A')
    if not pos:
        assert r is None
    else:
        assert r == pytest.approx(sum(pos) / len(pos))
        tol = 1e-9 * max(1.0, abs(max(pos)))  # допуск относительный: ставки бывают порядка 4e7
        assert min(pos) - tol <= r <= max(pos) + tol


@S
@given(ps=st.lists(period, min_size=1, max_size=3))
def test_effective_rate_b_not_above_a(ps):
    # B считает период без прибыли ставкой 0%: ставка B не больше ставки A, когда A определена; B определена всегда при непустом списке
    a = effective_rate(ps, 'A')
    b = effective_rate(ps, 'B')
    assert b is not None
    if a is not None:
        assert b <= a + 1e-9


@S
@given(cur=money, paid=money, profit=st.floats(min_value=1, max_value=1e9, allow_nan=False, allow_infinity=False))
def test_effective_rate_one_is_min_of_two_ratios(cur, paid, profit):
    # НК ст. 332 п. 3 пп. 18): наименьшая из двух долей
    assert effective_rate_one_period(cur, paid, profit) == pytest.approx(min(cur / profit, paid / profit))


@S
@given(notice=st.booleans(), complied=st.booleans(), complaint=st.booleans(), rebutted=st.booleans(), rejected=st.booleans(), explained=st.booleans())
def test_recognised_without_notice_is_false_and_compliance_is_true(notice, complied, complaint, rebutted, rejected, explained):
    # НК ст. 336 п. 4-5: без уведомления признания нет; исполнение уведомления даёт признание в обеих ветках
    for rd in ('A', 'B'):
        if not notice:
            assert recognised_as_holder(notice, complied, complaint, rebutted, rejected, explained, rd) is False
        elif complied:
            assert recognised_as_holder(notice, complied, complaint, rebutted, rejected, explained, rd) is True


@S
@given(rebutted=st.booleans(), rejected=st.booleans(), explained=st.booleans(), complaint=st.booleans())
def test_recognised_branches_differ_only_on_explanations_without_complaint(rebutted, rejected, explained, complaint):
    # Р2-3-23: A и B расходятся только когда жалобы нет, пояснения поданы и опровергают информацию: A признан, B не признан
    a = recognised_as_holder(True, False, complaint, rebutted, rejected, explained, 'A')
    b = recognised_as_holder(True, False, complaint, rebutted, rejected, explained, 'B')
    if a != b:
        assert not complaint and explained and rebutted
        assert a is True and b is False
    # без жалобы и без поданных пояснений ветки совпадают и дают True
    assert recognised_as_holder(True, False, False, rebutted, rejected, False, 'A') is True
    assert recognised_as_holder(True, False, False, rebutted, rejected, False, 'B') is True


@S
@given(rebutted=st.booleans(), rejected=st.booleans(), explained=st.booleans())
def test_recognised_with_complaint_depends_on_rebuttal_and_rejection(rebutted, rejected, explained):
    # НК ст. 336 п. 8 пп. 2), п. 10: жалоба подана: информация не опровергнута: признан; опровергнута: признан только если жалоба отклонена
    for rd in ('A', 'B'):
        r = recognised_as_holder(True, False, True, rebutted, rejected, explained, rd)
        assert r == (True if not rebutted else rejected)
