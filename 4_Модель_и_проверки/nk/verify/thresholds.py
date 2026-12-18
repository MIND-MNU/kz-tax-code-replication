"""Пункт 7.14: Z3 и точный перебор у порогов. 1) таблица скачков у каждого порога из nk/population/targeted.py (значение функции нагрузки при
thr-1, thr, thr+1); 2) Z3: доказательство монотонности и предельной ставки не выше 1 у платежей работника с потолками (ОПВ 50, ВОСМС 20, СО 7,
ООСМС 40 МЗП); 3) Z3: точное условие и максимум выгоды дробления у порога НДС; 4) Z3: ЕП, варианты Б и В не выше А."""
from z3 import Real, Solver, If, Optimize, sat, unsat, And, Or, Not, ForAll, Implies
import pandas as pd
from nk.ipn.params import Params
from nk.ipn.worker import ipn_scale
from nk.ipn.other import ipn_dividends, ipn_ip_general
from nk.social.contrib import social_tax
from nk.regimes.core import self_employed_month, unified_payment

P = Params()
MRP, MZP = P.mrp, P.mzp
VAT_THR = 10000 * MRP


# --- 1. скачки у порогов (тг) ---
def _se_vs_simpl(x):
    """Нагрузка в месяц: до 300 МРП самозанятый, выше ИП на упрощёнке (минимальная база взносов)."""
    from nk.total import self_employed, ip_simplified
    if x <= 300 * MRP:
        return self_employed(x, months=1)['total']
    return ip_simplified([x] * 12)['total'] / 12


def jump_table() -> pd.DataFrame:
    rows = []

    def add(code, f, thr, note):
        a, b, c = f(thr - 1), f(thr), f(thr + 1)
        rows.append({'threshold': code, 'value': thr, 'f_below': a, 'f_at': b, 'f_above': c, 'jump_up': c - b, 'jump_below_to_at': b - a, 'note': note})

    add('ipn_scale_worker', ipn_scale, 8500 * MRP, 'ИПН с годового дохода: предельная ставка с 10% на 15%, скачка нет')
    add('ipn_scale_ip_div_div', ipn_dividends, 230000 * MRP, 'дивиденды')
    add('ipn_scale_ip_div_ip', ipn_ip_general, 230000 * MRP, 'ИП на общем режиме')
    add('social_tax_floor', lambda x: social_tax(x), 14 * MRP, 'СН: объект от 1 тг до 14 МРП принимается за 14 МРП; здесь gross в месяц (до вычета ОПВ, ВОСМС)')
    add('self_employed_month', _se_vs_simpl, 300 * MRP, 'самозанятый на упрощёнку (Н-12, развилка Р-7)')
    return pd.DataFrame(rows)


# --- 2. Z3: платежи работника с потолками ---
def worker_payments_z3(g):
    """Взносы и отчисления за месяц как функция дохода g (Real): работник ОПВ 10% до 50 МЗП, ВОСМС 2% до 20 МЗП; работодатель ОПВР 3,5% до 50 МЗП,
    СО 5% от (доход минус ОПВ) в пределах 1-7 МЗП, ООСМС 3% до 40 МЗП (ставки из nk/ipn/params.py и nk/social/contrib.py)."""
    def cap(x, m):
        return If(x < m * MZP, x, m * MZP)
    so_base = g - 0.10 * cap(g, 50)                                    # Соцкодекс ст. 245 п. 1: объект СО = доход минус ОПВ, от 1 до 7 МЗП
    so_base = If(so_base < MZP, MZP, If(so_base > 7 * MZP, 7 * MZP, so_base))
    return 0.10 * cap(g, 50) + 0.02 * cap(g, 20) + 0.035 * cap(g, 50) + 0.05 * so_base + 0.03 * cap(g, 40)


def prove_worker_payments_monotone_marginal() -> dict:
    """Доказать для всех g >= MZP: 0 <= f(g + d) - f(g) <= 0.23 d (предельная ставка не выше суммы ставок) при d >= 0."""
    g, d = Real('g'), Real('d')
    f = worker_payments_z3
    s = Solver()
    s.add(g >= MZP, d >= 0, g <= 1e9, d <= 1e9)
    s.add(Or(f(g + d) < f(g), f(g + d) - f(g) > 0.23 * d + 1e-9))
    ok = s.check() == unsat
    # перекрёстная проверка модели Z3 с кодом на сетке доходов (до и после каждого потолка)
    from nk.ipn.worker import opv, vosms
    from nk.social.contrib import opvr, social_contrib, osms_employer
    from z3 import RealVal, simplify
    for x in [MZP, 3 * MZP, 7 * MZP, 7 * MZP + 1, 20 * MZP, 20 * MZP + 1, 40 * MZP, 40 * MZP + 1, 50 * MZP, 50 * MZP + 1, 80 * MZP]:
        code = opv(x) + vosms(x) + opvr(x) + social_contrib(x) + osms_employer(x)
        model = float(simplify(worker_payments_z3(RealVal(x))).as_fraction())
        assert abs(code - model) < 1e-6, (x, code, model)
    return {'monotone_and_bounded': ok, 'marginal_max': 0.23}


# --- 3. Z3: дробление у порога НДС ---
# НК ст. 503 (sources/nk/st_0503.txt:2-11): ставка оборота по виду: п. 1 16 %; п. 2 лекарства, медизделия, медуслуги 5 % с 2026, 10 % с 2027;
# п. 3 отечественная периодика 10 %; п. 4 экспорт (глава 47) 0 %.
TURNOVER_KINDS = ('standard', 'medical', 'periodicals', 'export')


def turnover_rate(kind: str = 'standard', year: int = 2026) -> float:
    """Ставка НДС оборота по НК ст. 503 п. 1-4; вид вне TURNOVER_KINDS: ValueError."""
    if kind not in TURNOVER_KINDS:
        raise ValueError(f'turnover_kind {kind!r}: допустимы {TURNOVER_KINDS}')
    return {'standard': 0.16, 'medical': 0.05 if year < 2027 else 0.10, 'periodicals': 0.10, 'export': 0.0}[kind]


def split_benefit_z3(turnover_kind: str = 'standard', year: int = 2026, nonpayer_purchase_share: float = 0.0, exempt_turnover: float = 0.0,
                     can_be_vat_payer: bool = True, single_deal_over_threshold: bool = False, vat_bearer: str | None = None) -> dict:
    """Выгода дробления ставки по НДС: оборот T в (порог, 2 x порог], закупки P (без НДС) от 0 до T: общий режим платит 16% x (T - P),
    дробление не платит НДС, но теряет зачёт в закупках 16% x P (модель nk/vat_pop.py). I11a п. 16 (вердикт аудита по Н-20): НДС 16% x P в цене закупок
    платится поставщику в обоих путях (у плательщика возвращается зачётом, ст. 502 п. 1), поэтому при vat_bearer 'seller' (None: nk.vat_pop.VAT_BEARER,
    продавец несёт НДС при той же цене) экономия = НДС к уплате общего режима max(r x T - 0,16 x Pн, 0) (превышение переносится, ст. 510 п. 1);
    при 'buyer' (НДС сверху цены) экономия = max(r x T - 0,16 x Pн, 0) - r x T (дробление теряет зачёт). Было: r x T - 2 x 0,16 x Pн (зачёт вычитался дважды)
    и признак beneficial_iff_purchases_below_half_of_turnover (P < T/2). Находит точный максимум и условие выгоды
    beneficial_iff_purchases_below_turnover: выгода есть тогда и только тогда, когда P < T (есть добавленная стоимость), проверка в обе стороны.
    Параметры (по умолчанию прежняя модель):
    turnover_kind, year: ставка оборота r по НК ст. 503 (turnover_rate); закупки по 16 %.
    nonpayer_purchase_share q: доля закупок у неплательщиков НДС (спецрежим, физлица): НДС в них нет, зачёта нет (НК ст. 502 п. 1, зачёт по
    ст. 488, 489), Pн = (1 - q) x P; при q = 1 выгода r x T при любой доле закупок.
    exempt_turnover: необлагаемый оборот (ст. 450) не входит в оборот для порога (НК ст. 99 п. 4 пп. 1), ст. 449 п. 1 пп. 1)): граница
    общего оборота двух частей max_at_T_le = 2 x порог + exempt_turnover; T в расчёте экономии облагаемый.
    can_be_vat_payer=False: госучреждение, подразделение резидента, частная практика, спецрежим, физлицо не подлежат постановке (ст. 99 п. 3):
    дробление у порога ничего не даёт, экономия 0.
    single_deal_over_threshold=True: оборот состоит из сделки, превышающей порог: заявление до совершения оборота по ней (ст. 101 п. 4),
    разделением между двумя лицами без раздела сделки ниже порога не уйти: экономия 0."""
    from nk import vat_pop
    vat_bearer = vat_bearer or vat_pop.VAT_BEARER
    if vat_bearer not in vat_pop.VAT_BEARERS:
        raise ValueError(f'vat_bearer: {vat_bearer!r}, допустимо {vat_pop.VAT_BEARERS}')
    r = turnover_rate(turnover_kind, year)
    if not 0.0 <= nonpayer_purchase_share <= 1.0:
        raise ValueError('nonpayer_purchase_share 0..1')
    max_t = 2 * VAT_THR + exempt_turnover
    if not can_be_vat_payer or single_deal_over_threshold:
        return {'max_saving': 0.0, 'max_at_T_le': max_t, 'beneficial_iff_purchases_below_turnover': False}
    T, Pp = Real('T'), Real('P')
    base = [T > VAT_THR, T <= 2 * VAT_THR, Pp >= 0, Pp <= T]
    p_vat = (1 - nonpayer_purchase_share) * Pp
    payable = r * T - 0.16 * p_vat                                  # НК ст. 502 п. 1: начислено минус зачёт
    burden = If(payable > 0, payable, 0)                            # ст. 510 п. 1: превышение переносится
    saving = burden if vat_bearer == 'seller' else burden - r * T  # I11a п. 16: было r x T - 0,16 x Pн - 0,16 x Pн
    opt = Optimize()
    opt.add(*base)
    h = opt.maximize(saving)
    opt.check()
    best = float(opt.model().eval(saving).as_fraction())
    s = Solver()
    s.add(*base, Pp >= T, saving > 0)
    only_below = s.check() == unsat
    s2 = Solver()
    s2.add(*base, Pp < T, Not(saving > 0))
    always_below = s2.check() == unsat
    return {'max_saving': best, 'max_at_T_le': max_t, 'beneficial_iff_purchases_below_turnover': only_below and always_below}


# --- 4. Z3: единый платёж: варианты А, Б, В ---
def unified_variants_z3() -> dict:
    """Для любого дохода g >= 0: ЕП(вариант В) <= ЕП(вариант Б) <= ЕП(вариант А) = 24,8% x g (потолки только уменьшают)."""
    g = Real('g')
    rate = 0.248
    sh = {'ipn': 0.073, 'opv': 0.403, 'vosms': 0.081, 'opvr': 0.141, 'so': 0.181, 'oosms': 0.121}

    def cap(x, m):
        return If(x < m * MZP, x, m * MZP)

    A = rate * g
    B = rate * (sh['ipn'] * g + sh['opv'] * g + sh['vosms'] * cap(g, 20) + sh['opvr'] * g + sh['so'] * cap(g, 7) + sh['oosms'] * cap(g, 40))
    C = rate * (sh['ipn'] * g + sh['opv'] * cap(g, 50) + sh['vosms'] * cap(g, 20) + sh['opvr'] * cap(g, 50) + sh['so'] * cap(g, 7) + sh['oosms'] * cap(g, 40))
    s = Solver()
    s.add(g >= 0, g <= 1e10, Or(C > B + 1e-9, B > A + 1e-9))
    ok = s.check() == unsat
    # перекрёстная проверка с кодом
    import random
    random.seed(1)
    for x in [random.uniform(0, 3e8) for _ in range(30)]:
        assert abs(unified_payment(x, variant='A')['total'] - 0.248 * x) < 1e-6
    return {'ordered': ok}


if __name__ == '__main__':
    pd.set_option('display.width', 200)
    t = jump_table()
    print(t.to_string(index=False))
    print(prove_worker_payments_monotone_marginal())
    print(split_benefit_z3())
    print(unified_variants_z3())
