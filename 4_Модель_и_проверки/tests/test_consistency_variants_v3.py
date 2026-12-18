"""В3-15: согласованность вариантов развилок: варианты А и Б расходятся только в точке развилки (на границе даты 01.01.2026 или выше предела)
и в остальном совпадают. Функции из v3_switch.csv без теста обоих вариантов: nk/transition.py (Р2-4-20), nk/ipn/asset_declaration.py (Р2-4-14)."""
from datetime import date, timedelta

from hypothesis import given, settings, strategies as st

from nk import transition as T
from nk.ipn.asset_declaration import cash_to_report, CASH_CAP_MRP

D0 = date(2026, 1, 1)
dates = st.dates(min_value=date(2010, 1, 1), max_value=date(2035, 12, 31))
# было: дата продажи (уступки) с 2010 года; по норме переходные ст. 841-843 и основные нормы применяются к продажам с 01.01.2026
# (НК ст. 848 п. 1), nk.transition.suspended на более раннюю дату даёт ValueError: дата продажи берётся с 01.01.2026
sale_dates = st.dates(min_value=D0, max_value=date(2035, 12, 31))


def _differs_only_on_boundary(fa, fb, d, *args):
    a, b = fa(*args), fb(*args)
    return a == b or d == D0


@given(dates)
def test_before_start_variants(d):
    assert (T._before_start(d, 'A') != T._before_start(d, 'B')) == (d == D0)


@given(dates, sale_dates)
@settings(max_examples=300)
def test_housing_exempt_variants(reg, sale):
    a, b = T.housing_exempt(reg, sale, 'A'), T.housing_exempt(reg, sale, 'B')
    assert a == b or reg == D0
    if reg == D0 and a != b:
        assert b and not a    # Б (01.01.2026 до начала действия): срок 1 год, мягче А (2 года)


@given(dates, sale_dates, st.sampled_from(['housing', 'land']))
@settings(max_examples=300)
def test_real_estate_gain_variants(reg, sale, kind):
    a = T.real_estate_gain_taxable(reg, sale, kind, 'A')
    b = T.real_estate_gain_taxable(reg, sale, kind, 'B')
    assert a == b or reg == D0
    if a != b:
        assert a and not b    # при Б налог не начисляется там, где при А начисляется


@given(dates, sale_dates)
@settings(max_examples=300)
def test_land_exempt_variants(owned, sale):
    a, b = T.land_exempt(owned, sale, True, 'A'), T.land_exempt(owned, sale, True, 'B')
    assert a == b or owned == D0


@given(dates, sale_dates, st.booleans())
@settings(max_examples=300)
def test_ddu_variants(contract, assignment, by_assign):
    a = T.ddu_assignment_exempt(contract, assignment, by_assign, 'A')
    b = T.ddu_assignment_exempt(contract, assignment, by_assign, 'B')
    assert a == b or contract == D0
    ta = T.ddu_gain_taxable(contract, assignment, by_assign, False, 'A')
    tb = T.ddu_gain_taxable(contract, assignment, by_assign, False, 'B')
    assert ta == tb or contract == D0


def test_boundary_date_example():
    # продажа через 1 год 6 месяцев после регистрации 01.01.2026: срок 2 года (А) не истёк, 1 год (Б) истёк
    reg, sale = D0, date(2027, 7, 1)
    assert T.housing_exempt(reg, sale, 'A') is False
    assert T.housing_exempt(reg, sale, 'B') is True


@given(st.floats(min_value=0, max_value=1e10, allow_nan=False), st.floats(min_value=1, max_value=1e4))
def test_cash_cap_variants(cash, mrp):
    a, b = cash_to_report(cash, mrp, 'min'), cash_to_report(cash, mrp, 'all')
    cap = CASH_CAP_MRP * mrp
    assert a <= b == cash
    assert (a == b) == (cash <= cap)
    assert a <= cap


# --- второй блок: КоАП ст. 278 ч. 1, НДПИ на газ (Р2-4-12), перерасчёт по пенсионным выплатам (Р2-4-15)

from nk.analysis.sankcii_sochetaniya import fine_278_1, MRP as MRP_K
from nk.subsoil.ndpi_hc import ndpi_gas, GAS_RATE, gas_rate_domestic

CLASSES = ['физлицо', 'малое', 'среднее', 'крупное']


@given(st.floats(min_value=1, max_value=1e12, allow_nan=False), st.sampled_from(CLASSES))
def test_fine_278_variants(s, cls):
    a, b = fine_278_1(s, cls, 'A'), fine_278_1(s, cls, 'Б')
    if cls in ('физлицо', 'крупное'):
        assert a == b                      # варианты различаются только у малого и среднего
    else:
        pct, mrp = {'малое': (0.20, 20), 'среднее': (0.50, 50)}[cls]
        assert a == pct * s and b == mrp * MRP_K
        assert (a >= b) == (s >= mrp * MRP_K / pct)   # переход через порог: суммы по А и Б пересекаются при s = mrp*МРП/доля


@given(st.floats(min_value=0, max_value=1e9, allow_nan=False), st.floats(min_value=0, max_value=2e9, allow_nan=False),
       st.floats(min_value=0, max_value=1e9, allow_nan=False))
def test_ndpi_gas_own_needs(dom, own, annual):
    vals = {'gas_domestic_or_own': dom, 'lpg_gas': 0.0, 'industrial_innovative': 0.0, 'flare': 0.0, 'commodity_gas': 0.0}
    a = ndpi_gas(vals, annual, 'A', own)
    b = ndpi_gas(vals, annual, 'B', own)
    assert abs(a - gas_rate_domestic(annual) * dom) < 1e-6
    assert b >= a - 1e-6 if GAS_RATE >= gas_rate_domestic(annual) else b <= a + 1e-6
    assert ndpi_gas(vals, annual, 'B', 0.0) == a      # собственных нужд нет: варианты совпадают


@given(st.dates(min_value=date(2021, 1, 1), max_value=date(2030, 12, 31)), st.dates(min_value=date(2021, 1, 1), max_value=date(2035, 12, 31)))
def test_pension_recalc_variants(pay, on):
    a, b = T.pension_recalc_window(pay, on, 'A'), T.pension_recalc_window(pay, on, 'B')
    if pay.year == 2021:
        assert a == b                          # срок задан прямо в ст. 828 п. 2 ч. 2
    else:
        assert not (b and not a)               # Б (три года со дня удержания) короче А (три года с конца года)


def test_ip_simplified_disability_osms_free():
    """В3-18 п. 2: ИП на упрощёнке с инвалидностью не платит ВОСМС за себя (ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12)); доход 200 000 в месяц: 71 400 в год без признака, 0 с признаком."""
    from nk import total
    base = total.ip_simplified([200000] * 12)
    for g in ('inv12', 'inv3'):
        r = total.ip_simplified([200000] * 12, disability=g)
        assert abs(base['taxes']['ВОСМС за себя'] - 71400) < 1e-6
        assert r['taxes']['ВОСМС за себя'] == 0.0
        assert abs((base['total'] - r['total']) - 71400) < 1e-6
    assert total.ip_simplified([200000] * 12, disability='inv12', osms_exempt_disabled=False)['taxes']['ВОСМС за себя'] > 71399


# --- третий блок: добровольная уплата резидента (Р2-3-9, ст. 687 п. 14), срок инвестпреференций (ст. 736 п. 5)

from nk.nonres.withholding import resident_voluntary_payment, resident_voluntary_report_deadline
from nk.prefs.invest import capped_end_year, MAX_TERM

near = st.dates(min_value=date(2026, 1, 1), max_value=date(2030, 12, 31))


@given(near, st.integers(min_value=0, max_value=120))
def test_voluntary_variants(auth, lag):
    res = auth + timedelta(days=lag)         # резидент получает сведения не раньше органа (п. 6, затем п. 7)
    a = resident_voluntary_payment(auth, 100.0, 'A', res)['deadline']
    b = resident_voluntary_payment(auth, 100.0, 'B', res)['deadline']
    assert b >= a                            # Б (месяц получения резидентом) не раньше А
    assert (a == b) == ((auth.year, auth.month) == (res.year, res.month))
    ra = resident_voluntary_report_deadline(auth, 'A', res)
    rb = resident_voluntary_report_deadline(auth, 'B', res)
    assert rb >= ra
    assert resident_voluntary_payment(auth, 100.0, 'A', None)['deadline'] == a      # вариант А даты резидента не требует
    try:
        resident_voluntary_payment(auth, 100.0, 'B', None)
        assert False
    except ValueError:
        pass


@given(st.integers(min_value=2026, max_value=2040), st.integers(min_value=1, max_value=12), st.integers(min_value=0, max_value=15))
def test_capped_end_year_variants(sy, sm, length):
    ey = sy + length
    a = capped_end_year(sy, sm, ey, 'A')
    b = capped_end_year(sy, sm, ey, 'B')
    assert a == (ey, 12)
    if length < MAX_TERM:
        assert a == b                         # общий предел 10 лет не сокращает короткий срок
    else:
        assert (b[0] * 12 + b[1]) <= (a[0] * 12 + a[1])
        assert (b[0] * 12 + b[1]) - (sy * 12 + sm) + 1 == MAX_TERM * 12      # ровно 10 лет включительно (ст. 736 п. 5)


def test_capped_end_year_january():
    # Н-запуск 10: начало 01.01.2026, 10 лет кончаются 31.12.2035 (прежний код давал декабрь 2036: 11 лет)
    assert capped_end_year(2026, 1, 2040, 'B') == (2035, 12)
    assert capped_end_year(2026, 5, 2040, 'B') == (2036, 4)


# --- четвёртый блок: перенос срока на рабочий день (Р2-4-21, ст. 64 п. 2 ч. 2), ЭСФ на бумаге

from nk.admin.np_invoice import paper_entry_deadline, PAPER_REASONS


@given(dates, st.sampled_from([k for k, v in PAPER_REASONS.items() if v is not None]))
def test_paper_entry_variants(ended, reason):
    wd = lambda d: d.weekday() < 5
    a = paper_entry_deadline(reason, ended, wd, 'A')
    b = paper_entry_deadline(reason, ended, wd, 'B')
    assert b >= a and (b - a).days <= 2                      # Б переносит только с субботы или воскресенья на понедельник
    assert (a == b) == wd(a)
    assert wd(b)
    # было: без календаря Б не переносил (== a); по ст. 64 п. 2 ч. 2 перенос нужен всегда: без is_workday берётся nk.core.calendar.is_workday
    from nk.core.calendar import is_workday as cal_wd
    assert paper_entry_deadline(reason, ended, None, 'B') == paper_entry_deadline(reason, ended, cal_wd, 'B')


# --- пятый блок: наличный расчёт, вычет по ст. 286 пп. 13) (Р-12); предел освобождения имущества физлица (Р2-14)

from nk.kpn.deductions import purchase_deduction
from nk.property.individual import tax_with_exemption, progressive_tax


@given(st.floats(min_value=0, max_value=5e8, allow_nan=False), st.sampled_from(['GEN', 'SE', 'OTHER']), st.booleans())
def test_purchase_deduction_variants(amount, regime, cash):
    a = purchase_deduction(amount, regime, cash, cash_variant='A')
    b = purchase_deduction(amount, regime, cash, cash_variant='B')
    cap = 1000 * 4325 / 1.16
    assert 0 <= a <= b <= amount
    over = cash and amount * 1.16 > 1000 * 4325
    assert (a == b) == (not over)
    if over:
        assert a == 0.0 and abs(b - cap) < 1e-6 and b < amount
    assert purchase_deduction(amount, 'SIMPL', cash, cash_variant='A') == purchase_deduction(amount, 'SIMPL', cash, cash_variant='B') == 0.0


@given(st.lists(st.floats(min_value=1e5, max_value=2e8, allow_nan=False), min_size=1, max_size=3))
def test_exemption_variants(values):
    # было: t0 = сумма налогов по каждому объекту отдельно; по норме при совокупной стоимости больше 450 000 000 база совокупная
    # (НК ст. 600 п. 12 пп. 2), ст. 602 п. 1 последняя часть): налог без льготы считает total_tax
    from nk.property.individual import total_tax
    t0 = total_tax(values)
    for cat in ('large_family_mother',):
        res = {r: tax_with_exemption(values, cat, reading=r) for r in 'ABC'}
        for r in 'ABC':
            assert 0 <= res[r] <= t0 + 1e-6                   # льгота не увеличивает налог


# --- шестой блок: ставка НДПИ на нефть с 2027 года между столбцами таблицы (Р2-4-11, ст. 778 п. 1 пп. 2))

from nk.subsoil.ndpi_hc import oil_rate_2027, PRICES


@given(st.floats(min_value=0, max_value=3e7, allow_nan=False), st.floats(min_value=0, max_value=300, allow_nan=False))
def test_oil_rate_2027_modes(tonnes, price):
    c = oil_rate_2027(tonnes, price, 'ceil')
    f = oil_rate_2027(tonnes, price, 'floor')
    i = oil_rate_2027(tonnes, price, 'interp')
    lo, hi = min(c, f), max(c, f)
    assert lo - 1e-12 <= i <= hi + 1e-12                 # интерполяция между значениями соседних столбцов
    if price in PRICES or price <= PRICES[0] or price >= PRICES[-1]:
        assert c == f == i                               # на столбце таблицы и за краями варианты совпадают
