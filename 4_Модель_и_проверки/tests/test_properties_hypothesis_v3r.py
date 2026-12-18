"""П-5 (исполнитель 7, 09.12.2026): свойства Hypothesis для функций реестра развилок, у которых до этого не было ни одного
property-теста (docs/v3/razvilki_obe_vetvi.csv). Какой вариант чтения верен, тест не решает: проверяются инварианты каждой ветки
(неотрицательность, пределы нормы, монотонность) и порядок веток."""
from hypothesis import given, settings, strategies as st
from nk.ipn.non_income import per_diem_taxable, PER_DIEM_MAX_DAYS
from nk.kpn.deduct_general import membership_fees_deduction
from nk.fees.plata_misc import ad_fee_for_days
from nk.ipn.asset_declaration import cash_to_report, CASH_CAP_MRP
from nk.ipn.reductions import social_deduction_full
from nk.admin.obligation import penalty_accrues, PENALTY_EXCLUDING
from nk.nonres.exemptions import director_compensation_limit
from nk.nds.credit import credit_allowed_basic

money = st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)
S = settings(max_examples=200, deadline=None)


@S
@given(paid=money, days=st.integers(1, 200), abroad=st.booleans(), rd=st.sampled_from('AB'))
def test_per_diem_taxable_bounds(paid, days, abroad, rd):
    # НК ст. 366 пп. 2): облагаемая часть суточных от 0 до выплаченной суммы
    t = per_diem_taxable(paid, days, abroad=abroad, reading=rd)
    assert 0 <= t <= paid + 1e-6


@S
@given(paid=money, extra=money, days=st.integers(1, 200), abroad=st.booleans(), rd=st.sampled_from('AB'))
def test_per_diem_taxable_monotone_in_paid(paid, extra, days, abroad, rd):
    # больше выплачено: облагаемая часть не меньше
    assert per_diem_taxable(paid + extra, days, abroad=abroad, reading=rd) >= per_diem_taxable(paid, days, abroad=abroad, reading=rd) - 1e-6


@S
@given(paid=money, days=st.integers(1, 200), abroad=st.booleans())
def test_per_diem_reading_b_not_below_a(paid, days, abroad):
    # Р2-3-20: B (свыше 40 дней освобождения нет) облагает не меньше, чем A
    assert per_diem_taxable(paid, days, abroad=abroad, reading='B') >= per_diem_taxable(paid, days, abroad=abroad, reading='A') - 1e-6


@S
@given(paid=money, days=st.integers(1, PER_DIEM_MAX_DAYS), abroad=st.booleans())
def test_per_diem_up_to_40_days_readings_equal(paid, days, abroad):
    # до 40 дней развилки нет
    assert per_diem_taxable(paid, days, abroad=abroad, reading='A') == per_diem_taxable(paid, days, abroad=abroad, reading='B')


@S
@given(paid=money, w=st.floats(0, 1e5, allow_nan=False), rd=st.sampled_from('AB'),
       earlier=st.lists(st.tuples(money, st.floats(0, 1e5, allow_nan=False), st.just(4325)), max_size=4))
def test_membership_fees_nonneg_and_below_paid(paid, w, rd, earlier):
    # НК ст. 258 п. 5: вычет не отрицателен и не больше уплаченного (с учётом прошлых периодов)
    v = membership_fees_deduction(paid, w, earlier=tuple(earlier), reading=rd)
    assert 0 <= v <= paid + sum(a for a, _, _ in earlier) + 1e-6


@S
@given(paid=money, extra=money, w=st.floats(0, 1e5, allow_nan=False), rd=st.sampled_from('AB'))
def test_membership_fees_monotone_in_paid(paid, extra, w, rd):
    assert membership_fees_deduction(paid + extra, w, reading=rd) >= membership_fees_deduction(paid, w, reading=rd) - 1e-6


@S
@given(fee=money, full=st.integers(0, 24), extra=st.integers(0, 31))
def test_ad_fee_a_not_above_b_and_nonneg(fee, full, extra):
    # НК ст. 656 п. 1: пропорция по дням не больше округления неполного месяца вверх
    a = ad_fee_for_days(fee, full, extra, reading='A')
    b = ad_fee_for_days(fee, full, extra, reading='B')
    assert 0 <= a <= b + 1e-6


@S
@given(fee=money, full=st.integers(1, 24), e1=st.integers(0, 31), e2=st.integers(0, 31))
def test_ad_fee_monotone_in_days(fee, full, e1, e2):
    lo, hi = sorted((e1, e2))
    assert ad_fee_for_days(fee, full, lo) <= ad_fee_for_days(fee, full, hi) + 1e-6


@S
@given(cash=money, mrp=st.integers(1, 10000))
def test_cash_to_report_caps(cash, mrp):
    # НК ст. 423 п. 1 пп. 2): A не больше предела и не больше суммы; B вся сумма
    cap = CASH_CAP_MRP * mrp
    a = cash_to_report(cash, mrp, 'min')
    assert 0 <= a <= min(cash, cap) + 1e-6
    assert cash_to_report(cash, mrp, 'all') == cash and a <= cash_to_report(cash, mrp, 'all')


@S
@given(inv=st.booleans(), c882=st.booleans(), a=st.integers(0, 5), b=st.integers(0, 5), c=st.integers(0, 5), d=st.integers(0, 5),
       da=st.integers(0, 5), fa=st.integers(0, 5), guard=st.booleans())
def test_social_deduction_full_order_and_nonneg(inv, c882, a, b, c, d, da, fa, guard):
    # НК ст. 404 п. 1: вычет неотрицателен; B (только с инвалидностью) не больше A при da <= c, fa <= d
    da, fa = min(da, c), min(fa, d)
    kw = dict(inv12=inv, category_882=c882, disabled_children_under_18=a, disabled_from_childhood_wards=b, adopted_under_18=c, foster_children=d,
              guardian_excluded=guard, adopted_disabled=da, foster_disabled=fa)
    va = social_deduction_full(adoption_reading='A', **kw)
    vb = social_deduction_full(adoption_reading='B', **kw)
    assert 0 <= vb <= va
    assert social_deduction_full(adoption_reading='A', **{**kw, 'disabled_children_under_18': a + 1}) >= va


@S
# было: посторонняя причина 'x_other' молча игнорировалась; по защите переключателя (ст. 85 п. 3, перечень оснований закрытый) она даёт ValueError,
# вместо неё берётся законная причина, которая по варианту А не освобождает ('emergency_unaffected')
@given(rs=st.sets(st.sampled_from(PENALTY_EXCLUDING + ('emergency_unaffected',))), extra=st.sampled_from(PENALTY_EXCLUDING + ('emergency_unaffected',)), rd=st.sampled_from('AB'),
       unk=st.booleans())
def test_penalty_accrues_antimonotone_in_reasons(rs, extra, rd, unk):
    # НК ст. 85 п. 3: больше оснований освобождения: начисление не появляется; B освобождает не меньше A
    assert penalty_accrues(rs | {extra}, rd, unk) <= penalty_accrues(rs, rd, unk)
    assert penalty_accrues(rs, 'B', unk) <= penalty_accrues(rs, 'A', unk)


@S
@given(rs=st.sets(st.sampled_from(PENALTY_EXCLUDING)))
def test_penalty_unknown_circumstances_only_affects_horizontal(rs):
    # п. 3 пп. 9) ч. 2: ранее неизвестные обстоятельства снимают только освобождение горизонтального мониторинга
    if 'horizontal_explanation' not in rs:
        assert penalty_accrues(rs, 'A', True) == penalty_accrues(rs, 'A', False)
    if rs == {'horizontal_explanation'}:
        assert penalty_accrues(rs, 'A', True) is True and penalty_accrues(rs, 'A', False) is False


@S
@given(tr=money, ha=money, hl=money, hk=money, dk=st.integers(0, 40), dab=st.integers(0, 40), same=st.booleans(), rd=st.sampled_from('AB'),
       rr=st.sampled_from('AB'))
def test_director_compensation_limit_parts_nonneg_and_sum(tr, ha, hl, hk, dk, dab, same, rd, rr):
    # НК ст. 680 п. 1 пп. 2): все части неотрицательны, итог их сумма
    r = director_compensation_limit(tr, ha, hl, hk, dk, dab, same_as_residence=same, reading=rd, residence_reading=rr)
    parts = [v for k, v in r.items() if k != 'total']
    assert all(p >= 0 for p in parts)
    assert abs(sum(parts) - r['total']) <= 1e-3 * max(1, r['total'])
    assert r['travel'] <= tr + 1e-6 and r['housing_kz'] <= hk + 1e-6


@S
@given(vat=money, reg=st.booleans(), used=st.booleans(), kind=st.sampled_from(['invoice']), sp=st.booleans(), sr=st.sampled_from('AB'))
def test_credit_allowed_basic_bounds(vat, reg, used, kind, sp, sr):
    # НК ст. 480: зачёт от 0 до суммы НДС в документе; без регистрации или облагаемого оборота зачёта нет
    c = credit_allowed_basic(vat, reg, used, kind, special_issuer=sp, special_reading=sr)
    assert 0 <= c <= vat + 1e-6
    if not reg or not used:
        assert c == 0


# ---- часть 2 ----
from datetime import date
from nk.land.tax import local_decision_effective
from nk.fees.plata_misc import mining_rate
from nk.nonres.individuals import art693_per_person
from nk.ipn.reductions import cfc_ipn
from nk.ipn.agent_source import dr_dividend_withheld
from nk.fees.gosposhlina_667 import notary_real_estate_fee
from nk.admin.measures import property_restriction_amount


@S
@given(y=st.integers(2026, 2035), m=st.integers(1, 12), d=st.integers(1, 28))
def test_local_decision_effective_dates(y, m, d):
    # НК ст. 582 п. 1 ч. 3: до 1 декабря включительно решение действует с 1 января следующего года; позже: A через год, B не действует
    ea, oka = local_decision_effective(y, m, d, 'A')
    eb, okb = local_decision_effective(y, m, d, 'B')
    assert oka == okb == ((m, d) <= (12, 1))
    if oka:
        assert ea == eb == date(y + 1, 1, 1)
    else:
        assert ea == date(y + 2, 1, 1) and eb is None


@S
@given(lic=st.booleans(), meter=st.booleans(), ren=st.booleans())
def test_mining_rate_values_and_order(lic, meter, ren):
    # НК ст. 659 п. 1, 2: ставка из {1, 2, 25}; A (приоритет штрафной) не ниже B; триггер A не ниже триггера B
    vals = {mining_rate(lic, meter, ren, reading=r, trigger=t) for r in 'AB' for t in 'AB'}
    assert vals <= {1, 2, 25}
    for t in 'AB':
        assert mining_rate(lic, meter, ren, 'A', t) >= mining_rate(lic, meter, ren, 'B', t)
    for r in 'AB':
        assert mining_rate(lic, meter, ren, r, 'A') >= mining_rate(lic, meter, ren, r, 'B')
    if lic and meter:
        assert mining_rate(lic, meter, ren) == (1 if ren else 2)


@S
@given(total=money, n=st.integers(1, 50), doc=st.integers(0, 50))
def test_art693_per_person_b_not_below_a(total, n, doc):
    # НК ст. 693 п. 3 ч. 2: деление только на иностранцев без документов не уменьшает долю на человека
    doc = min(doc, n - 1) if n > 1 else 0
    a = art693_per_person(total, n, doc, 'A')
    b = art693_per_person(total, n, doc, 'B')
    assert 0 <= a <= b + 1e-6
    assert abs(a * n - total) <= 1e-6 * max(1, total)


@S
@given(x=money, y=money, other=money)
def test_cfc_ipn_bounds_and_monotone(x, y, other):
    # НК ст. 399 п. 1: налог с прибыли КИК от 0 до 15% прибыли; не убывает по прибыли
    for rd in 'AB':
        t = cfc_ipn(x, rd, other)
        assert -1e-6 <= t <= 0.15 * x + 1e-6
        assert cfc_ipn(x + y, rd, other) >= t - 1e-6
    # при A налог в совокупности с прочим доходом не ниже налога отдельно
    assert cfc_ipn(x, 'A', other) >= cfc_ipn(x, 'A', 0) - 1e-6


@S
@given(div=money, ap=st.booleans(), duty=st.booleans(), ex=st.booleans(), rv=st.sampled_from(['p1', 'p3']))
def test_dr_dividend_withheld_bounds(div, ap, duty, ex, rv):
    # НК ст. 354: удержание от 0 до 15% дивиденда; применение п. 1 не повышает удержание
    w = dr_dividend_withheld(div, ap, duty, ex, rv)
    assert 0 <= w <= 0.15 * div + 1e-6
    assert dr_dividend_withheld(div, True, duty, ex, rv) <= dr_dividend_withheld(div, False, False, ex, rv) + 1e-6


@S
@given(v=st.floats(0, 1e6, allow_nan=False), ent=st.booleans(), rel=st.booleans(), urb=st.booleans(), mort=st.booleans(), rd=st.sampled_from('AB'))
def test_notary_real_estate_fee_bounds(v, ent, rel, urb, mort, rd):
    # НК ст. 667 п. 1: пошлина от 0,5 до 10 МРП; ипотека A не выше 2 МРП
    f = notary_real_estate_fee(v, ent, rel, urb, mort, rd)
    assert 0.5 * 4325 - 1e-6 <= f <= 10 * 4325 + 1e-6
    if mort and urb:
        assert notary_real_estate_fee(v, ent, rel, urb, True, 'A') == 2 * 4325


@S
@given(debt=money, limit=st.floats(min_value=86_500, max_value=1e9, allow_nan=False, allow_infinity=False), app=money, hm=st.booleans(), ap=st.booleans())
def test_property_restriction_amount_order(debt, limit, app, hm, ap):
    # НК ст. 87 п. 1: B (сумма) не меньше A (большая из двух); обе не меньше каждого основания
    # было: предел от 0; по норме предельный размер не менее 20 МРП = 86 500 (ст. 5 пп. 4)), ниже ValueError
    a = property_restriction_amount(debt, limit, app, hm, ap, 'A')
    b = property_restriction_amount(debt, limit, app, hm, ap, 'B')
    assert 0 <= a <= b + 1e-6
    if debt > limit:
        assert a >= debt - 1e-6
    if ap and not hm:
        assert a >= app - 1e-6


# ---- часть 3 ----
from nk.admin.audit_proc import vat_refund_amount
from nk.admin.info import notary_reports_contract
from nk.eaeu.vat_docs import leasing_invoice_amounts
from nk.fees.plata_misc import mining_fee_with_faulty_meter
from nk.ipn.self_declared import cfc_foreign_credit
from nk.kpn2.subsoil_balances import balance_after_corrections
from nk.nonres.individuals import foreign_staff_base
from nk.transition import pension_recalc_window
from nk.admin.audit_proc import REFUND_DENIAL_REASONS


@S
@given(ex=money, conf=st.one_of(st.none(), money), aff=money, bad=st.booleans(), rd=st.sampled_from('AB'))
def test_vat_refund_amount_bounds_and_order(ex, conf, aff, bad, rd):
    # НК ст. 166 п. 11: возврат от 0 до заявленного превышения; B (отказ только в затронутой части) не меньше A
    rs = (sorted(REFUND_DENIAL_REASONS)[0],) if bad else ()
    r = vat_refund_amount(ex, rs, conf, rd, aff)['refund']
    assert 0 <= r <= ex + 1e-6
    ra = vat_refund_amount(ex, rs, conf, 'A', aff)['refund']
    rb = vat_refund_amount(ex, rs, conf, 'B', aff)['refund']
    assert ra <= rb + 1e-6
    if bad:
        assert ra == 0.0
    else:
        assert ra == rb


@S
@given(price=money, reg=st.booleans(), mrp=st.floats(1, 10000, allow_nan=False))
def test_notary_reports_contract_readings(price, reg, mrp):
    # НК ст. 56 п. 1 пп. 4): B сообщает не реже A; A: порог 1000 МРП строгий
    a = notary_reports_contract(price, reg, mrp, 'A')
    b = notary_reports_contract(price, reg, mrp, 'B')
    assert (not a) or b
    assert a == (reg or price > 1000 * mrp)


@S
@given(pay=money, princ=money, rew=money, rd=st.sampled_from('AB'))
def test_leasing_invoice_amounts_bounds(pay, princ, rew, rd):
    # НК ст. 527 п. 5: сумма счёта-фактуры не больше части стоимости по договору и не больше полученного платежа; B не меньше A
    r = leasing_invoice_amounts(pay, princ, rew, rd)
    assert 0 <= r['invoice_amount'] <= min(princ, pay) + 1e-6
    assert leasing_invoice_amounts(pay, princ, rew, 'A')['invoice_amount'] <= leasing_invoice_amounts(pay, princ, rew, 'B')['invoice_amount'] + 1e-6


@S
@given(kw=st.floats(0, 1e5, allow_nan=False), h=st.floats(0, 1e4, allow_nan=False), hf=st.floats(0, 1e4, allow_nan=False), m=money)
def test_mining_fee_faulty_meter_b_not_above_a(kw, h, hf, m):
    # НК ст. 659 п. 2 ч. 2, п. 3: при неисправности меньше периода и показаниях не выше мощности B не выше A
    hf = min(hf, h)
    m = min(m, kw * (h - hf))
    a = mining_fee_with_faulty_meter(kw, h, hf, m, 'A')
    b = mining_fee_with_faulty_meter(kw, h, hf, m, 'B')
    assert 0 <= b <= a + 1e-6


@S
@given(p=money, share=st.floats(0, 1), rate=st.floats(0, 40, allow_nan=False), r3=st.one_of(st.none(), st.lists(st.floats(0, 40, allow_nan=False), min_size=3, max_size=3)),
       rd=st.sampled_from('AB'))
def test_cfc_foreign_credit_bounds(p, share, rate, r3, rd):
    # НК ст. 413 п. 2: зачёт от 0 до прибыли x доля (ставка ниже 100%), при Сэ 0 зачёта нет
    c = cfc_foreign_credit(p, share, rate, r3, rd)
    assert 0 <= c <= p * share + 1e-6
    assert cfc_foreign_credit(p, share, 0.0) == 0.0


@S
@given(bal=money, cor=money, fin=money, rd=st.sampled_from('AB'))
def test_balance_after_corrections_bounds(bal, cor, fin, rd):
    # НК ст. 310 п. 1: баланс после корректировок от 0 до исходного; A (оговорка о вознаграждении) не ниже B
    r = balance_after_corrections(bal, cor, fin, rd)
    assert 0 <= r <= bal + 1e-6
    assert balance_after_corrections(bal, cor, fin, 'A') >= balance_after_corrections(bal, cor, fin, 'B') - 1e-6


@S
@given(docs=st.one_of(st.none(), money), pay=money, rd=st.sampled_from('AB'))
def test_foreign_staff_base_rules(docs, pay, rd):
    # НК ст. 692 п. 8: с документами база по ним (обе ветки равны); без документов A 80% выплаты, B не определена
    r = foreign_staff_base(docs, pay, rd)
    if docs is not None:
        assert r == docs
    elif rd == 'B':
        assert r is None
    else:
        assert 0 <= r <= pay + 1e-6


@S
@given(pd=st.dates(date(2022, 1, 1), date(2030, 12, 31)), on1=st.dates(date(2026, 1, 1), date(2034, 12, 31)), on2=st.dates(date(2026, 1, 1), date(2034, 12, 31)))
def test_pension_recalc_window_monotone_in_date(pd, on1, on2):
    # НК ст. 828 п. 2: окно закрывается один раз: если можно подать позже, можно и раньше; A не короче B
    lo, hi = sorted((on1, on2))
    for rd in 'AB':
        if pension_recalc_window(pd, hi, rd):
            assert pension_recalc_window(pd, lo, rd)
    if pd.year != 2021:
        assert (not pension_recalc_window(pd, hi, 'B')) or pension_recalc_window(pd, hi, 'A')


# --- часть 4 (исполнитель 7, 09.12.2026) ---
from nk.social.rules import so_subject
from nk.nds.exempt_list import import_exempt_16
from nk.nonres.pe import dependent_agent
from nk.kpn.rates import social_org_kpn

CATS = ('worker', 'ip', 'private_practice', 'gph', 'helper', 'self_employed', 'platform')


@S
@given(cat=st.sampled_from(CATS), age=st.floats(0, 100, allow_nan=False), sex=st.sampled_from('mf'), year=st.integers(2023, 2031),
       rz=st.booleans(), c5=st.booleans())
def test_so_subject_reading_b_not_wider_than_a(cat, age, sex, year, rz, c5):
    # Соцкодекс ст. 243 ч. 2, Р-28: B добавляет пункты 2 и 3 ст. 207, т. е. снижает возрастной предел: B подлежит только если подлежит A
    a = so_subject(cat, age, sex, year, radiation_zone=rz, children5=c5)
    b = so_subject(cat, age, sex, year, reading='B', radiation_zone=rz, children5=c5)
    assert (not b) or a


@S
@given(cat=st.sampled_from(CATS), age=st.floats(0, 100, allow_nan=False), sex=st.sampled_from('mf'), year=st.integers(2023, 2031),
       rz=st.booleans(), c5=st.booleans())
def test_so_subject_reading_a_ignores_art207_p2_p3(cat, age, sex, year, rz, c5):
    # вариант A: радиационная зона и пятеро детей на результат не влияют
    assert so_subject(cat, age, sex, year, radiation_zone=rz, children5=c5) == so_subject(cat, age, sex, year)


@S
@given(cat=st.sampled_from(CATS), age=st.floats(0, 100, allow_nan=False), sex=st.sampled_from('mf'), rd=st.sampled_from('AB'))
def test_so_subject_monotone_in_age(cat, age, sex, rd):
    # старше: если не подлежит в возрасте age, то не подлежит и позже (без КФХ-нижней границы)
    if not so_subject(cat, age, sex, reading='B'):
        assert not so_subject(cat, age + 1, sex, reading='B')


@S
@given(cat=st.sampled_from(CATS), age=st.floats(0, 100, allow_nan=False), sex=st.sampled_from('mf'), rd=st.sampled_from('AB'))
def test_so_subject_foreigner_without_residence_never(cat, age, sex, rd):
    # ст. 243 ч. 3: иностранец без постоянного проживания и не кандас не подлежит
    assert not so_subject(cat, age, sex, foreigner=True, permanent_resident=False, kandas=False, reading='B')


@S
@given(listed=st.booleans(), docs=st.booleans(), only=st.booleans(), yrs=st.floats(0, 30, allow_nan=False), term=st.floats(0, 30, allow_nan=False),
       purpose=st.booleans(), kind=st.sampled_from(['equipment', 'components', 'spare_parts']))
def test_import_exempt_16_reading_b_not_wider(listed, docs, only, yrs, term, purpose, kind):
    # НК ст. 479 п. 1 пп. 16), Р2-1-1: B лишь снимает пятилетний предел с запасных частей: B освобождает не уже A (при равных условиях)
    a = import_exempt_16(listed, docs, only, yrs, term, purpose, kind, reading='A')
    b = import_exempt_16(listed, docs, only, yrs, term, purpose, kind, reading='B')
    assert (not a) or b


@S
@given(listed=st.booleans(), docs=st.booleans(), only=st.booleans(), yrs=st.floats(0, 30, allow_nan=False), term=st.floats(0, 30, allow_nan=False),
       kind=st.sampled_from(['equipment', 'components']))
def test_import_exempt_16_never_beyond_five_years_equipment(listed, docs, only, yrs, term, kind):
    # оборудование и комплектующие: больше пяти лет с регистрации соглашения освобождения нет в обеих ветках
    if yrs > 5:
        assert not import_exempt_16(listed, docs, only, yrs, term, True, kind, reading='A')
        assert not import_exempt_16(listed, docs, only, yrs, term, True, kind, reading='B')


@S
@given(a=st.booleans(), prep=st.booleans(), cb=st.booleans(), ib=st.booleans(), st_=st.booleans())
def test_dependent_agent_reading_b_not_narrower(a, prep, cb, ib, st_):
    # НК ст. 229 п. 2-3, Р-27: B не исключает признание из-за подготовительного характера: B признаёт не уже A
    ra = dependent_agent(a, prep, cb, ib, st_, reading='A')
    rb = dependent_agent(a, prep, cb, ib, st_, reading='B')
    assert (not ra) or rb


@S
@given(a=st.booleans(), cb=st.booleans(), ib=st.booleans(), prep=st.booleans())
def test_dependent_agent_storing_goods_always(a, cb, ib, prep):
    # ст. 229: хранение или регулярная доставка товаров делает лицо зависимым агентом в обеих ветках
    assert dependent_agent(a, prep, cb, ib, True, reading='A')
    assert dependent_agent(a, prep, cb, ib, True, reading='B')


@S
@given(taxable=money, part=money, year=st.sampled_from([2026, 2027]))
def test_social_org_kpn_bounds(taxable, part, year):
    # НК ст. 357 п. 2 пп. 3), пп. 5): налог не отрицателен и не больше 20% налогооблагаемого дохода
    p = min(part, taxable)
    for t in (social_org_kpn(taxable, p, year), social_org_kpn(taxable, p, year, reading='B')):
        assert -1e-6 <= t <= 0.2 * taxable + 1e-6


@S
@given(taxable=money, part=money, year=st.sampled_from([2026, 2027]))
def test_social_org_kpn_b_not_above_a(taxable, part, year):
    # B применяет льготную ставку ко всему доходу, A только к социальной доле: B не больше A
    p = min(part, taxable)
    assert social_org_kpn(taxable, p, year, reading='B') <= social_org_kpn(taxable, p, year) + 1e-6
