"""11.43: Z3-доказательства для всех входов (целые тенге) по формулам из nk/analysis/formy.py и ключевым правилам модулей.
Каждое свойство: отрицание утверждения невыполнимо (unsat). Параллельные формулировки для Lean: lean/Properties.lean."""
import pytest
z3 = pytest.importorskip('z3')
from z3 import Ints, Int, If, Solver, And, Or, Not, Implies, unsat, sat

M = 4325


def proved(prop, *assumptions):
    s = Solver()
    s.add(*assumptions)
    s.add(Not(prop))
    return s.check() == unsat


def zmax(a, b):
    return If(a > b, a, b)


def zmin(a, b):
    return If(a < b, a, b)


def scale(T, lo, hi, x):
    return If(x <= T, lo * x, lo * T + hi * (x - T))      # x100


def test_scale_law_below_form_literal_all_inputs():
    """Н3.7-2: закон строго меньше буквального чтения формы 220.00 (25% дохода) при x > 0."""
    T, x = Ints('T x')
    assert proved(scale(T, 10, 15, x) < 25 * x, T >= 0, x > 0)


def test_scale_law_continuous_and_marginal():
    T, x, y = Ints('T x y')
    # непрерывность на пороге и предельная ставка не выше 15% (x100): прирост налога не больше 15 x прирост дохода
    assert proved(scale(T, 10, 15, y) - scale(T, 10, 15, x) <= 15 * (y - x), T >= 0, x >= 0, y >= x)
    assert proved(scale(T, 10, 15, y) >= scale(T, 10, 15, x), T >= 0, x >= 0, y >= x)


def test_vat_additional_credit_form_equals_law():
    """Н3.7-4 снята для неотрицательной разницы: форма 300.00 (012 включает НДС импорта строки 011, 029 В равна ему) даёт ст. 490 п. 4 при любом НДС по импорту.
    В3-55: форма буквально без max(., 0) (оговорка ст. 490 п. 4 в форме не воспроизведена): при отрицательной разнице расходится (контрпример ниже)."""
    a, imp, r, p = Ints('a imp r p')
    law = zmax(a - r - p, 0) * 4 / 5
    form_literal = ((a + imp) - r - p - imp) * 4 / 5
    assert proved(form_literal == law, a >= 0, imp >= 0, r >= 0, p >= 0, a - r - p >= 0)
    # при отрицательной разнице форма и закон различаются (контрпример: Z3 находит модель)
    s = Solver()
    s.add(a >= 0, imp >= 0, r >= 0, p >= 0, a - r - p < 0, form_literal != law)
    assert s.check() == sat


def test_kpn_floor_and_monotone():
    """КПН: нулевой пол по строке 100.01.054 и монотонность по налогооблагаемому доходу."""
    r, b, l, b2 = Ints('r b l b2')
    t = lambda base: r * zmax(base - l, 0)
    assert proved(t(b) >= 0, r >= 0, b >= 0, l >= 0)
    assert proved(t(b) == 0, r >= 0, b <= l, l >= 0)
    assert proved(t(b) <= t(b2), r >= 0, l >= 0, b <= b2)
    assert proved(t(b) <= r * b, r >= 0, b >= 0, l >= 0)


def test_contribution_clamp_monotone_and_capped():
    """Взносы с зажатой базой (ОПВ 1-50 МЗП, СО 1-7 МЗП): монотонность, потолок, пол."""
    lo, hi, x, y = Ints('lo hi x y')
    c = lambda v: zmax(lo, zmin(v, hi))
    assert proved(c(x) <= c(y), lo <= hi, x <= y)
    assert proved(c(x) <= hi, lo <= hi)
    assert proved(c(x) >= lo, lo <= hi)


def test_simplified_cliff_down_exact():
    """Н3.2-12: при расходах на оплату труда w >= 2 доход T + 1 даёт налог меньше, чем T; нижняя граница размера обрыва 4 (w - 1) x100."""
    T, w = Ints('T w')
    tax = lambda inc: If(inc > T, 4 * (inc - w), 4 * inc)
    assert proved(tax(T + 1) < tax(T), w >= 2, w <= T)
    assert proved(tax(T) - tax(T + 1) == 4 * (w - 1), w >= 2, w <= T)


def test_kpn_form_floor_matches_carry_identity():
    """Н3.7-3: исчисленная сумма минус зачёты: due + перенос удержанного + потерянный зачёт = max(raw - credit - w, 0) + ... (тождество баланса)."""
    raw, fc, w = Ints('raw fc w')
    over = zmax(fc + w - raw, 0)
    carry = zmin(over, w)
    lost = over - carry
    due = zmax(raw - fc - w, 0)
    assert proved(due - over == raw - fc - w, raw >= 0, fc >= 0, w >= 0)
    assert proved(And(carry >= 0, lost >= 0, carry + lost == over), raw >= 0, fc >= 0, w >= 0)


def test_formy_module_agrees_with_z3_examples():
    from nk.analysis import formy as F
    assert F.vat_additional_credit_form(10e6, 1e6, 3e6, 0) == 5_600_000
    assert F.kpn_due_form(100, 0.2, withheld=30)['carry_withheld'] == 10
    assert F.ip_scale_law(1_000_000_000) < F.ip_scale_form_literal(1_000_000_000)


# --- Z3 по данным самого модуля (В3-12 п. 2): шкала НК ст. 602 п. 1 берётся из nk.property.individual.PROGRESSIVE, не переписывается ---
def test_z3_property_scale_from_module_table():
    from z3 import Real, RealVal
    from nk.property.individual import PROGRESSIVE
    x, y = Real('x'), Real('y')

    def tax2(v):
        e = None
        for hi, fixed, pct, lo in reversed(PROGRESSIVE):
            seg = RealVal(fixed) + RealVal(str(pct)) * (v - RealVal(lo))
            e = seg if hi == float('inf') else If(v <= RealVal(hi), seg, e)
        return e
    assert proved(tax2(y) >= tax2(x), x >= 0, y >= x)                       # монотонность для всех вещественных стоимостей
    assert proved(tax2(y) - tax2(x) <= RealVal('0.02') * (y - x), x >= 0, y >= x)   # предельная ставка не выше 2%
    assert proved(tax2(x) <= x, x >= 0)                                      # налог не больше стоимости
    assert proved(tax2(x) >= 0, x >= 0)


def test_z3_car_grades_from_module_table():
    """Лестница ставок ст. 565 п. 1 берётся из nk.transport.tax.CAR_GRADES: монотонна по объёму для всех целых; скачок на границе 4 000 равен 102 МРП (Н3.7-18)."""
    from nk.transport.tax import CAR_GRADES
    c, d = Ints('c d')

    def rate(v):
        e = None
        for hi, mrp, lo in reversed(CAR_GRADES):
            e = mrp if hi == float('inf') else If(v <= int(hi), mrp, e)
        return e
    assert proved(rate(d) >= rate(c), c >= 0, d >= c)
    assert proved(rate(c + 1) - rate(c) <= 102, c >= 0)               # ни одна граница не даёт скачка больше 102 МРП
    assert not proved(rate(c + 1) - rate(c) <= 101, c >= 0)           # и скачок 102 достигается (4 000 -> 4 001)
    assert proved(rate(4001) - rate(4000) == 102)


def _step(v, table):
    """Ступенчатая ставка по таблице модуля [(верхняя граница включительно | None, ставка, ...)]: Z3-выражение для вещественной цены v."""
    from z3 import RealVal
    e = RealVal(str(table[-1][1]))      # выше последней границы действует последняя ставка (ст. 749: цена выше 200)
    for row in reversed(table):
        ub, r = row[0], row[1]
        e = RealVal(str(r)) if ub is None else If(v <= RealVal(ub), RealVal(str(r)), e)
    return e


def test_z3_ant_and_rent_tables_from_modules():
    """В3-12: таблицы nk.subsoil.ant.TABLE и rent_export.RATE_TABLE: ставка не убывает по цене для всех вещественных цен; скачок на границе не больше 6 п. п. (АНН) и 7 п. п. (рентный налог)."""
    from z3 import Real
    from nk.subsoil import ant, rent_export
    p, q = Real('p'), Real('q')
    for tbl, jump in ((ant.TABLE, '0.06'), (rent_export.RATE_TABLE, '0.07')):
        from z3 import RealVal
        assert proved(_step(q, tbl) >= _step(p, tbl), p >= 0, q >= p)
        assert proved(_step(q, tbl) - _step(p, tbl) <= RealVal(jump), p >= 0, q >= p, q - p <= RealVal('0.0001'))   # на малом приращении цены не больше одного скачка
    assert proved(_step(p, ant.TABLE) <= RealVal('0.42'), p >= 0)
    assert proved(_step(p, rent_export.RATE_TABLE) <= RealVal('0.32'), p >= 0)


def test_z3_ndpi_oil_table_from_module():
    """В3-12, Н2-4-16: таблица nk.subsoil.ndpi_hc.ROWS: в каждой строке ставка не убывает по столбцам до 190 включительно и падает на 1 п. п. в столбце 200 (доказательство по ячейкам таблицы модуля)."""
    from nk.subsoil import ndpi_hc
    for lim, row in ndpi_hc.ROWS:
        cells = [Int(f'c{j}') for j in range(len(row))]
        fix = [cells[j] == row[j] for j in range(len(row))]
        up = And(*[cells[j + 1] >= cells[j] for j in range(len(row) - 2)])
        assert proved(up, *fix)
        assert proved(cells[-2] - cells[-1] == 1, *fix)


def test_z3_excess_profit_levels_from_module():
    """В3-12: налог на сверхприбыль ст. 807, 808 по LEVELS модуля: для всех вещественных чистого дохода и вычетов налог не убывает по доходу, не больше 60% дохода, прирост налога не больше 60% прироста дохода."""
    from z3 import Real, RealVal
    from nk.subsoil import excess_profit as ep
    d = Real('d')

    def t(n):
        # уровни 1-6 по предельным суммам (процент x вычеты), уровень 7: доход выше 70% вычетов
        limits = [RealVal(str(pc / 100.0)) * d for pc, _ in ep.LEVELS]
        rates = [RealVal('0')] + [RealVal(str(r)) for _, r in ep.LEVELS[1:]]
        acc, start = RealVal(0), RealVal(0)
        for lim, r in zip(limits, rates):
            take = zmax_r(zmin_r(n - start, lim), RealVal(0))
            acc = acc + take * r
            start = start + lim
        acc = acc + zmax_r(n - RealVal(str(ep.TOP_THRESHOLD)) * d, RealVal(0)) * RealVal(str(ep.TOP_RATE))
        return acc
    x, y = Real('x'), Real('y')
    assert proved(t(y) >= t(x), d >= 0, x >= 0, y >= x)
    assert proved(t(x) <= RealVal('0.6') * x, d >= 0, x >= 0)
    assert proved(t(y) - t(x) <= RealVal('0.6') * (y - x), d >= 0, x >= 0, y >= x)
    # пример модуля: вычеты 100, доход 200 даёт 92,5 (если на уровне 7 берётся разница с 70% вычетов)
    ex = ep.tax(200, 100)['tax']
    assert abs(ex - 92.5) < 1e-9


def zmax_r(a, b):
    return If(a > b, a, b)


def zmin_r(a, b):
    return If(a < b, a, b)


def test_z3_land_bonitet_tables_from_module():
    """11.43, земельный налог ст. 576, 578: ставки за 1 га по баллам бонитета из nk.land.tax.T. Степь и полупустыня: ставка не убывает по баллу 1-100 и 100 -> свыше 100.
    Промышленность: не убывает, кроме одного известного места 46 -> 47 (опечатка таблицы, docs/v2/nahodki.md); Z3 находит ровно эту пару."""
    from nk.land.tax import T
    for zone in ('steppe', 'desert', 'industry'):
        tab = T[zone]
        n = 100 if zone != 'industry' else 101
        lo = 0 if zone == 'industry' else 1
        top = lo + n - 1
        cells = {i: Int(f'{zone}{i}') for i in range(lo, top + 1)}
        fix = [cells[i] == int(round(tab[str(i)] * 100)) for i in range(lo, top + 1)]
        over = Int(f'{zone}_over')
        fix.append(over == int(round(tab['over100'] * 100)))
        drops = [i for i in range(lo, top) if not proved(cells[i + 1] >= cells[i], *fix)]
        assert proved(over >= cells[top], *fix)
        assert drops == ([46] if zone == 'industry' else [])


def test_z3_land_months_split_sums_to_year():
    """НК ст. 584 п. 2: передающий и получивший платят вместе не более 12 месяцев и ровно 12, если право передано в месяце приобретения нового владельцем.
    Для всех месяцев передачи m = 1..12 (передающий платит m - 1 мес., получивший с начала месяца m: 12 - (m - 1))."""
    from nk.land.tax import months_transfer
    m = Int('m')
    old = m - 1
    new = 12 - (m - 1)
    assert proved(old + new == 12, m >= 1, m <= 12)
    assert proved(And(old >= 0, new >= 1), m >= 1, m <= 12)
    for k in range(1, 13):                              # модуль совпадает с формулой Z3
        assert months_transfer(None, k) + months_transfer(k, None) == 12


def test_z3_eaeu_import_base_and_min_price_gap():
    """11.43, НК ст. 518 п. 1-3 (nk/eaeu/vat.py::import_base): при неотрицательных входах отдельное указание расходов не увеличивает базу;
    база не меньше цены минус расходы; доплата по минимальной цене неотрицательна и равна нулю при цене не ниже минимальной (Z3 по формулам, затем сверка модуля)."""
    from nk.eaeu.vat import import_base
    p, e, x, mn = Ints('p e x mn')
    sep = (p - e) + x
    not_sep = p + x
    pos = [p >= 0, e >= 0, x >= 0, e <= p]
    assert proved(sep <= not_sep, *pos)
    assert proved(sep >= 0, *pos)
    gap = If(p < mn, (mn - p) * 16, 0)                     # x100 к ставке 16%
    assert proved(gap >= 0, p >= 0, mn >= 0)
    assert proved(Implies(p >= mn, gap == 0), p >= 0, mn >= 0)
    for price, exc, exp_, mnp in [(1000, 0, 200, None), (1000, 50, 200, 1500), (1000, 0, 0, 900)]:
        a = import_base(price, exc, exp_, mnp, separately_stated=True)
        b = import_base(price, exc, exp_, mnp, separately_stated=False)
        assert a['base'] <= b['base'] and a['base'] >= 0
        assert a['extra_tax_on_min_price_gap'] >= 0
        if mnp is None or price >= mnp:
            assert a['extra_tax_on_min_price_gap'] == 0


def test_z3_eaeu_credit_import_bounded():
    """11.43, НК ст. 526 п. 2 (credit_eaeu_import): без лизинга зачёт не больше уплаченного и не больше исчисленного; с лизингом превышение предела только на сумму прошлых периодов."""
    from nk.eaeu.vat import credit_eaeu_import
    paid, calc, pr = Ints('paid calc pr')
    nonneg = [paid >= 0, calc >= 0, pr >= 0]
    cr = zmin(paid, calc)
    assert proved(And(cr <= paid, cr <= calc, cr >= 0), *nonneg)
    cap = Int('cap')
    cr_l = zmin(paid, cap) + pr
    assert proved(cr_l <= paid + pr, *nonneg, cap >= 0)
    assert proved(cr_l - pr <= cap, *nonneg, cap >= 0)
    for pd, cl, pp in [(100, 80, 0), (50, 80, 0), (100, 80, 30)]:
        assert credit_eaeu_import(pd, cl) == min(pd, cl)
        assert credit_eaeu_import(pd, cl, True, 60, pp) == min(pd, 60) + pp


def test_z3_eaeu_lease_conditions_monotone():
    """11.43, НК ст. 511 п. 2 (is_lease): срок до трёх лет включительно не лизинг; при сроке свыше трёх лет рост доли срока службы или приведённой стоимости не отменяет признание (монотонность)."""
    from nk.eaeu.vat import is_lease
    t, s1, s2, v1, v2 = Ints('t s1 s2 v1 v2')                  # доли x100
    def lease(t, s, v):
        return And(t > 3, Or(s > 75, v > 90))
    assert proved(Not(lease(t, s1, v1)), t <= 3)
    assert proved(Implies(lease(t, s1, v1), lease(t, s2, v2)), s2 >= s1, v2 >= v1)
    assert not is_lease(3, True, 1.0, 1.0)
    assert is_lease(3.5, False, 0.76, 0.0) and not is_lease(3.5, False, 0.75, 0.90)
    assert not is_lease(5, True, 1.0, 1.0, terminated_before_3y=True)


def test_z3_ecom_payment_deadline_all_quarters():
    """11.43, НК ст. 827 п. 1: срок уплаты НДС иностранной компании: 25 число второго месяца после квартала (5, 8, 11, 2 месяцы); для всех кварталов позже конца квартала, в пределах года или февраля следующего."""
    from nk.ecom.foreign_vat import payment_deadline
    q = Int('q')
    month_raw = q * 3 + 2
    month = If(month_raw > 12, month_raw - 12, month_raw)
    assert proved(Or(month == 5, month == 8, month == 11, month == 2), q >= 1, q <= 4)
    assert proved(month_raw - q * 3 == 2, q >= 1, q <= 4)      # ровно второй месяц после квартала
    for k, mm in [(1, 5), (2, 8), (3, 11), (4, 2)]:
        d = payment_deadline(k, 2026)
        assert d.month == mm and d.day == 25
        assert d.year == (2027 if k == 4 else 2026)


def test_z3_ecom_vat_excluded_within_sale_and_buyer_or():
    """11.43, НК ст. 826 п. 4, п. 2 (nk/ecom/foreign_vat.py): исключаемая база между нулём и стоимостью; признак покупателя РК срабатывает при любом из четырёх условий."""
    from nk.ecom.foreign_vat import vat_excluded, kz_buyer, vat_amount
    sv, ov = Ints('sv ov')
    base = zmax(sv - zmax(ov, 0), 0)
    assert proved(And(base >= 0, base <= zmax(sv, 0)), sv >= 0)
    for sv_, ov_ in [(100, 0), (100, 30), (100, 500), (0, 5)]:
        r = vat_excluded(sv_, ov_)
        assert 0 <= r <= sv_
    assert vat_excluded(100, 0, True) == 0
    assert not kz_buyer() and kz_buyer(ip_address_kz=True)
    assert abs(vat_amount(10_000_000) - 1_600_000) < 1e-6


def test_z3_nonres_tiered_scales_all_inputs():
    """11.43, НК ст. 682 п. 1 пп. 6), 8) (nk/nonres/rates.py::_tiered): ступенчатая шкала у источника непрерывна на пороге, не убывает, предельная ставка не выше верхней (15%) при любых доходах и пороге;
    без льготного государства и договора налог не больше 20% дохода. Затем сверка модуля по контрольным точкам."""
    from nk.nonres.rates import _tiered, tax_at_source, CATEGORIES
    cap, x, y = Ints('cap x y')
    pre = [cap >= 0, x >= 0, y >= x]
    for lo, hi in ((5, 15), (10, 15)):
        sc = lambda v: If(v <= cap, lo * v, lo * cap + hi * (v - cap))
        assert proved(sc(y) >= sc(x), *pre)
        assert proved(sc(y) - sc(x) <= hi * (y - x), *pre)
        assert proved(sc(x) <= 15 * x, *pre)
    for lo, hi, lim in ((0.05, 0.15, 230_000), (0.10, 0.15, 8_500)):
        c = lim * 4325
        assert abs(_tiered(c, lim, lo, hi, 4325) - c * lo) < 1e-6
        assert abs(_tiered(c + 1000, lim, lo, hi, 4325) - (c * lo + 1000 * hi)) < 1e-6
    for cat in CATEGORIES:
        for inc in (0, 1_000, 10_000_000, 5_000_000_000):
            t = tax_at_source(cat, inc)
            assert 0 <= t <= 0.20 * inc + 1e-6, (cat, inc, t)


def test_z3_kpn2_cfc_reductions_and_completion_share():
    """11.43, НК ст. 335 п. 5 (nk/kpn2/cfc_reductions.py), ст. 296 п. 2 (longterm.py): уменьшение прибыли КИК по доле дохода У = ФП x Д / ССД не больше ФП, только если Д не больше ССД;
    при Д больше ССД функция сама ФП превышает (итог ограничивает total_reduction, см. сверку); доля исполнения лежит в [0, 1]; коэффициент косвенного участия не больше любой доли цепочки."""
    from nk.kpn2.cfc_reductions import reduction_by_income_share, total_reduction, indirect_coefficient
    from nk.kpn2.longterm import completion_share
    fp, d, ss = z3.Reals('fp d ss')
    red = fp * d / ss
    assert proved(red <= fp, fp >= 0, d >= 0, ss > 0, d <= ss)
    s = Solver()
    s.add(fp > 0, d >= 0, ss > 0, d > ss, Not(red <= fp))       # без условия Д <= ССД свойство нарушается
    assert s.check() == sat
    assert reduction_by_income_share(1000, 2000, 1000) == 2000     # функция не ограничивает сама
    assert total_reduction(1000, [(2000, 1000)], []) == 1000       # итог ограничен прибылью
    a, b = z3.Reals('a b')
    assert proved(a * b <= a, a >= 0, a <= 1, b >= 0, b <= 1)
    assert proved(a * b <= b, a >= 0, a <= 1, b >= 0, b <= 1)
    assert indirect_coefficient([60, 50]) <= min(0.6, 0.5)
    c1, c2 = z3.Reals('c1 c2')
    sh = c1 / (c1 + c2)
    assert proved(And(sh >= 0, sh <= 1), c1 >= 0, c2 >= 0, c1 + c2 > 0)
    for x, y in [(0, 0), (40, 60), (100, 0), (0, 5)]:
        assert 0.0 <= completion_share(x, y) <= 1.0
