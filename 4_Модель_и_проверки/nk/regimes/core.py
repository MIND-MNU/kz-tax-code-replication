"""Спецрежимы (НК глава 77-79) и единый платёж (глава 94). МРП 4325."""
from datetime import date
from typing import List
from nk.ipn.params import Params
from nk.social.contrib import clamp
from nk.regimes.rules import simplified_conditions
from nk.core.tri import UNKNOWN
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

P = Params()

# --- самозанятые (глава 77, Соцкодекс ст. 101-1) ---
SELF_MONTH_LIMIT_MRP = 300          # НК ст. 718 п. 2 пп. 3)


def self_employed_month(income: float, p: Params = P, platform_income: float = 0.0, is_ip: bool = False,
                        citizen_or_kandas: bool = True, activity_allowed: bool = True, uses_employees: bool = False,
                        period: tuple = None, reading_social_due: str = 'B') -> dict:
    """ИПН 0% (ст. 720 п. 1). Соцплатежи по Соцкодексу ст. 101-1 п. 3-5: ОПВ 1%, ОПВР 1%, СО 1% (доход не более 7 МЗП),
    взносы ОСМС 1% (закон об ОСМС ст. 28 п. 3 ч. 2). Режим недоступен при доходе месяца свыше 300 МРП (ст. 718).
    Самозанятый по ст. 718 п. 2 (sources/nk/st_0718.txt:3-6, ст. 715 п. 1 таблица): физлицо, «не являющиеся индивидуальными предпринимателями»
    (is_ip), «граждане Республики Казахстан, кандасы» (citizen_or_kandas), вид деятельности из перечня Правительства (activity_allowed; перечня в
    sources нет, факт передаёт вызывающий), «не использующие труд работников» (uses_employees); иначе eligible False, total None.
    platform_income: часть дохода, полученная через интернет-платформу, по которой ИПН и соцплатежи удерживает и платит оператор
    (НК ст. 720 п. 2 ч. 3, ст. 721 п. 3; Соцкодекс ст. 101-1 п. 2, ст. 102-1 п. 1): объект самозанятого уменьшается на неё, в 'total' её
    платежи не входят (предел 300 МРП считается по всему доходу). period=(год, месяц): сроки уплаты за месяц: 'ipn_due' не позднее 25 числа
    следующего месяца (ст. 720 п. 4) с переносом с нерабочего дня (ст. 64 п. 2, nk/core/calendar.py::next_workday); 'social_due' 25 число
    следующего месяца (Соцкодекс ст. 246 п. 10, ст. 248 п. 2 пп. 6-1); закон об ОСМС ст. 30 п. 3-3 отсылает к ст. 720 НК), перенос по reading_social_due.
    reading_social_due (I7): срок 'social_due' установлен не Налоговым кодексом: ст. 720 п. 4 ч. 2 (sources/nk/st_0720.txt:9) «Уплата социальных платежей ... производится
    в сроки, предусмотренные Социальным кодексом ... и Законом ... "Об обязательном социальном медицинском страховании"», поэтому НК ст. 64 п. 2 (срок исполнения
    налогового обязательства) к нему не применяется, а в Соцкодексе и законе об ОСМС своей нормы о нерабочем дне нет. 'B' (по умолчанию с I9, развилка Р3.9-К22,
    решение владельца 10.12.2026: закон о правовых актах к срокам применяется и к сроку-дате тоже): перенос по закону «О правовых актах» ст. 14 п. 3 ч. 2
    (sources/v4/o_pravovyh_aktah_rus.txt:205) «Если последний день срока приходится на нерабочий день, днем окончания срока считается ближайший следующий за ним
    рабочий день»; 'A' (умолчание I7): без переноса, переключатель. Иное значение: ValueError. Пример: март 2026 года: 'A' 25.04.2026 (суббота), 'B' 27.04.2026."""
    if reading_social_due not in ('A', 'B'):
        raise ValueError(f"reading_social_due {reading_social_due!r}: допустимы ('A', 'B')")
    limit = SELF_MONTH_LIMIT_MRP * p.mrp
    if income > limit or is_ip or not citizen_or_kandas or not activity_allowed or uses_employees:
        return {'eligible': False, 'ipn': 0.0, 'total': None}
    own = max(income - max(platform_income, 0.0), 0.0)     # ст. 720 п. 2 ч. 3: объект уменьшается на доход, по которому платит агент
    d = {
        'eligible': True,
        'ipn': 0.0,
        'opv': 0.01 * own,
        'opvr': 0.01 * own,
        'so': 0.01 * min(own, 7 * p.mzp, limit),
        'osms': 0.01 * own,
    }
    d['total'] = d['ipn'] + d['opv'] + d['opvr'] + d['so'] + d['osms']
    if period is not None:
        from nk.core.calendar import next_workday
        y, m = period
        due = date(y + 1, 1, 25) if m == 12 else date(y, m + 1, 25)
        d['ipn_due'] = next_workday(due)
        d['social_due'] = next_workday(due) if reading_social_due == 'B' else due
    return d


# --- упрощённая декларация (глава 78) ---
SIMPL_LIMIT_MRP = 600000            # ст. 723 п. 1 пп. 1): предельный доход за год
SIMPL_WAGE_TRIGGER_MRP = 24000      # ст. 724 п. 1 абз. 2
SIMPL_RATE = 0.04                   # ст. 726
# Р-5: ставку местные органы могут менять на 50% (ст. 726 абз. 2), в расчёте не учитывается


def simplified_eligible(year_income: float, p: Params = P, transition_notice_missing: bool = False, not_entrepreneur: bool = False,
                        **conditions) -> bool:
    """НК ст. 723: право на упрощёнку. Предел п. 1 пп. 1) 600 000 МРП и прочие условия ст. 723 (резидентство и вид лица п. 1 вводная часть,
    Р3.9-145 reading_145; запрещённый вид деятельности п. 1 пп. 2), перечень Правительства в sources нет: forbidden_activity; ограничения п. 2
    пп. 1)-6); доходы КФХ-режима farm_income и по договорам о совместной деятельности joint_activity_income в предел не входят, п. 1 ч. 2,
    ст. 724 п. 2) проверяются nk/regimes/rules.py::simplified_conditions, параметры conditions передаются в неё как есть; без них прежний ответ
    «доход не выше предела». ИП: is_ip=True (запреты п. 2 различаются по виду лица). ст. 840 п. 2, 3 (sources/nk/st_0840.txt:7, 9):
    transition_notice_missing=True: применявший спецрежим до 2026 года не подал уведомление до 1 марта 2026 года: общеустановленный порядок (False).
    not_entrepreneur=True: физическое лицо без регистрации ИП (ст. 715 п. 1 таблица, ст. 723 п. 1: «индивидуальные предприниматели и юридические
    лица»): False."""
    if transition_notice_missing or not_entrepreneur:
        return False
    return simplified_conditions(year_income, p=p, **conditions)


SIMPL_RATE_MIN, SIMPL_RATE_MAX = 0.02, 0.06   # ст. 726 ч. 2: 4% +/- 50% (sources/nk/st_0726.txt:3)


def _month_list(xs, n: int) -> List[float]:
    return [0.0] * n if xs is None else [float(xs[i]) if i < len(xs) else 0.0 for i in range(n)]


def simplified_year(monthly_income: List[float], monthly_wages: List[float], p: Params = P, rate: float = SIMPL_RATE,
                    excess_month: str = 'whole', monthly_farm_income: List[float] = None,
                    monthly_joint_income: List[float] = None, monthly_withheld_income: List[float] = None,
                    rate_individual: bool = False, rate_adopted_on: date = None, year: int = 2026, late_decision: str = 'void',
                    rate_shares=None, multi_rate_variant: str = 'A', wage_shares=None,
                    wage_reading: str = 'A', monthly_employer_contrib: List[float] = None, **conditions) -> dict:
    """Налог по полугодиям: 4% x (доход - расходы на оплату труда работников с месяца, когда доход с начала года превысил
    24 000 МРП) (ст. 724 п. 1, ст. 726). Возвращает налог по полугодиям и итог.
    Превышение предела 600 000 МРП (ст. 723 п. 1 пп. 1), ст. 716 п. 11 ч. 2, 3, sources/nk/st_0716.txt:36-37): с даты, в которой возникли
    условия, не позволяющие применять режим, применяется общеустановленный порядок; доход сделки, от которой доход превысит предел,
    получается уже в общеустановленном порядке. Налог 4% считается только с дохода месяцев до превышения; доход с месяца превышения
    возвращается в 'general_income' (налог по нему здесь не считается), 'exceed_month' номер месяца (1-12). Внутри месяца дат нет:
    excess_month 'whole' (по умолчанию): весь доход месяца превышения считается доходом сделки, превысившей предел (общеустановленный порядок);
    'until_limit': часть дохода месяца в пределах остатка предела получена до сделки и остаётся на упрощёнке.
    Доход для предела и порога 24 000 МРП это объект ст. 724 (ст. 723 п. 1 ч. 2): без доходов КФХ-режима (monthly_farm_income, ст. 723 п. 1 ч. 2
    абз. 3) и доходов по договорам о совместной деятельности (monthly_joint_income, ст. 724 п. 2 последняя часть, ст. 723 п. 2 пп. 7)); обе
    суммы входят в monthly_income и налогом 4% не облагаются. monthly_withheld_income: часть дохода, налог с которой удерживается у источника
    выплаты (ст. 722 п. 1, ст. 726 ч. 1 «за исключением налогов, удерживаемых у источника выплаты»): в предел входит, в базу 4% нет.
    Ставка (ст. 726 ч. 2-4): вне 2-6% ValueError; rate_individual=True (ставка установлена индивидуально для плательщика, ч. 3 запрещает): 4%;
    rate_adopted_on (дата решения маслихата) и year: решение проверяется nk/regimes/rules.py::local_rate_726_in_force (Р-33, late_decision),
    не действующее решение: 4%. rate_shares: несколько ставок у одного плательщика (ст. 726 ч. 2, 5): пары (доля дохода, ставка), сумма долей 1;
    уменьшение на оплату труда распределяется по nk/regimes/simplified_multirate.py::simplified_multi_rate (Р3.7-5: multi_rate_variant, wage_shares).
    Р3.3-3 (docs/v3/razvilki.md:7, «расходы по доходам работников»): wage_reading 'A' (по умолчанию) уменьшение только на доходы работников
    (monthly_wages); 'B' ещё на взносы и отчисления работодателя (monthly_employer_contrib, обязателен).
    conditions: прочие условия ст. 723 (forbidden_activity, resident, is_ip, reading_145, запреты п. 2) в nk/regimes/rules.py::simplified_conditions;
    при их несоблюдении режим не применяется весь год: налог 0, весь доход в 'general_income', eligible False.
    Пример: доход 216 250 000 в месяц, в декабре 216 250 001: превышение в декабре, налог 4% x 2 378 750 000 = 95 150 000 (не 103 800 000)."""
    if excess_month not in ('whole', 'until_limit'):
        raise ValueError(f"excess_month: {excess_month!r}, допустимо 'whole', 'until_limit'")
    if wage_reading not in ('A', 'B'):
        raise ValueError(f"wage_reading: {wage_reading!r}, допустимо 'A', 'B'")
    if wage_reading == 'B' and monthly_employer_contrib is None:
        raise ValueError("wage_reading 'B': нужен monthly_employer_contrib")
    rates = [rate] + ([r for _, r in rate_shares] if rate_shares else [])
    for r in rates:
        if not SIMPL_RATE_MIN - 1e-12 <= r <= SIMPL_RATE_MAX + 1e-12:   # ст. 726 ч. 2: «не более чем на 50 процентов»
            raise ValueError(f'ставка {r}: по НК ст. 726 ч. 2 допустимо от 2% до 6%')
    if rate_individual:            # ст. 726 ч. 3: «запрещается понижение или повышение ставки индивидуально»
        rate = SIMPL_RATE
    elif rate_adopted_on is not None:
        from nk.regimes.rules import local_rate_726_in_force
        if not local_rate_726_in_force(rate, rate_adopted_on, year, late_decision):
            rate = SIMPL_RATE
    n = len(monthly_income)
    farm = _month_list(monthly_farm_income, n)
    joint = _month_list(monthly_joint_income, n)
    withheld = _month_list(monthly_withheld_income, n)
    obj = [monthly_income[i] - farm[i] - joint[i] for i in range(n)]       # объект ст. 724 (ст. 723 п. 1 ч. 2)
    trig = SIMPL_WAGE_TRIGGER_MRP * p.mrp
    limit = SIMPL_LIMIT_MRP * p.mrp
    cum, trigger_month, exceed = 0.0, None, None
    simpl_part = list(obj)                                              # доход месяца на упрощёнке
    on_regime = [True] * n                                              # месяц (или его часть) на упрощёнке
    for i, v in enumerate(obj):
        before = cum
        cum += v
        if trigger_month is None and cum > trig:
            trigger_month = i
        if exceed is None and cum > limit:
            exceed = i
            simpl_part[i] = max(limit - before, 0.0) if excess_month == 'until_limit' else 0.0
            on_regime[i] = simpl_part[i] > 0
        elif exceed is not None:
            simpl_part[i], on_regime[i] = 0.0, False
    if not simplified_conditions(0.0, p=p, **conditions):
        simpl_part, on_regime = [0.0] * n, [False] * n
        cond_ok = False
    else:
        cond_ok = True
    wages = _month_list(monthly_wages, n)
    if wage_reading == 'B':
        contrib = _month_list(monthly_employer_contrib, n)
        wages = [wages[i] + contrib[i] for i in range(n)]
    halves = []
    for h in (range(0, 6), range(6, 12)):
        inc = sum(max(simpl_part[i] - (withheld[i] if on_regime[i] else 0.0), 0.0) for i in h if i < n)
        wag = sum(wages[i] for i in h if i < n and trigger_month is not None and i >= trigger_month and on_regime[i])
        if rate_shares:
            from nk.regimes.simplified_multirate import simplified_multi_rate
            if abs(sum(s for s, _ in rate_shares) - 1.0) > 1e-9:
                raise ValueError('rate_shares: сумма долей должна быть 1')
            halves.append(simplified_multi_rate([(inc * s, r) for s, r in rate_shares], wag, multi_rate_variant, wage_shares)['tax'])
        else:
            halves.append(max(inc - wag, 0.0) * rate)
    general = sum(obj[i] - simpl_part[i] for i in range(min(n, 12)))
    return {'halves': halves, 'tax': sum(halves), 'trigger_month': None if trigger_month is None else trigger_month + 1,
            'eligible': cond_ok and exceed is None, 'exceed_month': None if exceed is None else exceed + 1,
            'general_income': general, 'rate_applied': rate}


# --- КФХ (глава 79) ---
def farm_regime_tax(income: float, is_farm: bool = True, area_by_zone: dict = None, excise_income: float = 0.0,
                    year: int = None, income_to_oct: float = None):
    """ИПН КФХ в спецрежиме: 0,5% дохода (ст. 730).
    Режим вправе применять только крестьянские или фермерские хозяйства (ст. 715 п. 1 таблица, ст. 728 п. 1): is_farm=False: None (режима нет).
    area_by_zone (площади сельхозземель по территориальным зонам 1-4, га): задано и не проходит nk/regimes/rules.py::farm_land_ok
    (нет земли или сверх предельных площадей, ст. 728 п. 1, 2): None; не задано: земля считается соответствующей (прежнее поведение).
    excise_income: часть дохода от производства, переработки и реализации подакцизных товаров (ст. 728 п. 3, ст. 729 п. 1): в объект не входит.
    year и income_to_oct (доход с 1 января до 1 октября): ответ словарь со сроками ст. 732 п. 1: налог с дохода до 1 октября не позднее
    10 ноября года, остальной не позднее 10 апреля следующего года, с переносом с нерабочего дня (ст. 64 п. 2, nk/core/calendar.py::next_workday).
    Без year ответ число, как прежде."""
    if not is_farm:
        return None
    if area_by_zone is not None:
        from nk.regimes.rules import farm_land_ok
        if not farm_land_ok(area_by_zone):
            return None
    base = max(income - max(excise_income, 0.0), 0.0)
    tax = base * 0.005
    if year is None:
        return tax
    from nk.core.calendar import next_workday
    to_oct = min(max(income_to_oct or 0.0, 0.0), base) * 0.005
    return {'tax': tax, 'tax_to_oct': to_oct, 'due_to_oct': next_workday(date(year, 11, 10)),
            'tax_after_oct': tax - to_oct, 'due_after_oct': next_workday(date(year + 1, 4, 10))}


def farm_other_activity_tax(farm_activity_income: float, other_income: float, other_regime: str = 'simplified', p: Params = P,
                            rate: float = SIMPL_RATE, **conditions) -> dict:
    """НК ст. 715 п. 2: КФХ на спецрежиме при доходах от видов деятельности, на которые режим не распространяется, исчисляет соответствующие налоги
    «1) в специальном налоговом режиме на основе упрощенной декларации при соответствии условиям его применения; 2) в общеустановленном порядке».
    other_regime 'simplified': доход от прочей деятельности по ставке упрощёнки 4% (ст. 726), если соблюдён предел ст. 723 п. 1 пп. 1)
    (иначе eligible=False и налог по упрощёнке не считается). Условия применения проверяются целиком через `simplified_conditions`
    (ст. 723 п. 1 пп. 2) вид деятельности, п. 2 ограничения по участникам и др.: передаются в conditions; доходы КФХ-режима не учитываются, ч. 2 п. 1);
    ставка rate (ст. 726 ч. 2: маслихат вправе менять до 50%, по умолчанию 4%); 'general': налог общеустановленного порядка здесь не считается (other_tax None).
    Пример: сельхозпродукция 50 000 000, ремонт чужой техники 10 000 000: 250 000 + 400 000 = 650 000."""
    farm_tax = farm_regime_tax(farm_activity_income)
    if other_regime == 'general':
        return {'farm_tax': farm_tax, 'other_tax': None, 'eligible': True, 'total': farm_tax}
    if other_regime != 'simplified':
        raise ValueError(other_regime)
    elig = simplified_conditions(other_income + farm_activity_income, farm_income=farm_activity_income, p=p, **conditions)
    other = max(other_income, 0.0) * rate if elig else None
    return {'farm_tax': farm_tax, 'other_tax': other, 'eligible': elig, 'total': farm_tax + (other or 0.0)}


def farm_adjustment_carryback(income_before_adjustment: float, adjustment: float) -> tuple[float, float]:
    """НК ст. 729 п. 5, последняя часть: корректировка в сторону уменьшения при отсутствии дохода или его недостаточности в периоде наступления случая
    производится в периоде, в котором ранее признан корректируемый доход. Возвращает (доход текущего периода после корректировки, часть уменьшения,
    относимая на прежний период). Пример: 2027 доход 0, возврат на 2 000 000 по продаже 2026: (0, 2 000 000), налог 2026 меньше на 10 000."""
    after = income_before_adjustment + adjustment
    if after >= 0:
        return after, 0.0
    return 0.0, -after


SOCIAL_SUPPORT_LIMIT_MRP = 647      # НК ст. 9 пп. 4): имущество за год в пределах 647-кратного МРП на начало финансового года


def social_support_split(transferred: float, mrp: float = 4325.0) -> tuple[float, float]:
    """НК ст. 9 пп. 4), 5): социальная поддержка физлица (вид благотворительной помощи): за год в пределах 647 МРП. Возвращает (социальная поддержка, сверх предела;
    сверх предела это не социальная поддержка и без другого основания пп. 5) не благотворительная помощь). Пример (МРП 4325): 3 000 000 тг: 2 798 275 и 201 725."""
    limit = SOCIAL_SUPPORT_LIMIT_MRP * mrp
    support = min(max(transferred, 0.0), limit)
    return support, max(transferred, 0.0) - support


def farm_income(agri_sales: float = 0.0, processed_sales: float = 0.0, budget_funds: float = 0.0,
                debt_written_off: float = 0.0, gratuitous_property: float = 0.0, charity_part: float = 0.0,
                excise_part: float = 0.0, adjustments: float = 0.0, given_away: float = 0.0,
                social_support_received: float = 0.0, mrp: float = 4325.0, processed_own: bool = True,
                budget_funds_for_regime: bool = True, gratuitous_for_regime: bool = True,
                adjustment_recognized: float = None, adjustment_documents: bool = True, double_counted: float = 0.0) -> float:
    """Доход КФХ в спецрежиме (НК ст. 729): п. 1: реализация сельхозпродукции и продуктов переработки собственного
    производства и бюджетные средства на покрытие затрат этой деятельности, без подакцизной деятельности (excise_part);
    п. 3 пп. 1): списание обязательств; пп. 2): безвозмездно полученное имущество для этой деятельности без благотворительной
    помощи (charity_part); п. 5: корректировки (adjustments: плюс или минус, уменьшение не глубже ранее признанного дохода,
    поэтому итог не меньше нуля; остаток уменьшения относится на прежний период: farm_adjustment_carryback); п. 4: безвозмездно переданное (given_away) для передающего доходом не является и в доход
    не входит (параметр только для явности, не вычитается).
    Условия, которые различает норма (значения по умолчанию дают прежний результат):
    processed_own=False: переработано покупное сырьё, не «собственного производства» (п. 1): processed_sales в объект не входит;
    budget_funds_for_regime=False: бюджетные средства на затраты другой деятельности (п. 1): не входят;
    gratuitous_for_regime=False: имущество получено не для деятельности п. 1 (п. 3 пп. 2)): не входит;
    charity_part и социальная поддержка исключаются только из безвозмездно полученного имущества (п. 3 пп. 2) «кроме благотворительной
    помощи»): не больше gratuitous_property, из выручки не вычитаются;
    adjustment_recognized: ранее признанный доход по корректируемой сделке (п. 5 ч. 1 «в пределах суммы ранее признанного дохода»):
    уменьшение не глубже его; adjustment_documents=False: нет первичных документов (п. 5 ч. 4, 5): корректировки нет;
    double_counted: сумма, переданная в двух статьях дохода (п. 6 ч. 1 «включаются в доход один раз»), вычитается один раз."""
    # социальная поддержка, полученная за год, исключается только в пределах 647 МРП (ст. 9 пп. 4)); остаток остаётся в gratuitous_property
    charity_part = charity_part + social_support_split(social_support_received, mrp)[0]
    gratuitous = gratuitous_property if gratuitous_for_regime else 0.0
    # НК ст. 729 п. 3 пп. 2): благотворительная помощь исключается только из безвозмездно полученного имущества (sources/nk/st_0729.txt:6)
    gratuitous = max(gratuitous - max(charity_part, 0.0), 0.0)
    adj = adjustments if adjustment_documents else 0.0              # п. 5 ч. 4, 5 (st_0729.txt:20-21)
    if adjustment_recognized is not None and adj < 0:
        adj = max(adj, -max(adjustment_recognized, 0.0))             # п. 5 ч. 1 (st_0729.txt:9)
    base = (agri_sales + (processed_sales if processed_own else 0.0) + (budget_funds if budget_funds_for_regime else 0.0)
            + debt_written_off + gratuitous - excise_part + adj - max(double_counted, 0.0))
    return max(base, 0.0)


# --- единый платёж (глава 94) ---
UNIFIED_RATE = {2026: 0.248, 2027: 0.258, 2028: 0.263}      # ст. 822 п. 1
UNIFIED_IPN_SHARE = {2026: 0.073, 2027: 0.070, 2028: 0.069}  # ст. 822 п. 2


# Доли составляющих в ставке единого платежа (в долях ставки): ИПН НК ст. 822 п. 2; ОПВ Соцкодекс ст. 249 п. 2;
# ВОСМС ОСМС ст. 28 п. 1-1; ОПВР Соцкодекс ст. 251 п. 3; СО Соцкодекс ст. 244 п. 3; ООСМС ОСМС ст. 27 п. 1-1.
UNIFIED_SHARES = {
    2026: {'ipn': 0.073, 'opv': 0.403, 'vosms': 0.081, 'opvr': 0.141, 'so': 0.181, 'oosms': 0.121},
    2027: {'ipn': 0.070, 'opv': 0.388, 'vosms': 0.078, 'opvr': 0.174, 'so': 0.174, 'oosms': 0.116},
    2028: {'ipn': 0.069, 'opv': 0.380, 'vosms': 0.076, 'opvr': 0.190, 'so': 0.171, 'oosms': 0.114},
}


# Развилка Р-11: потолки дохода внутри ЕП (в МЗП в месяц). Соцкодекс ст. 245 п. 5 ч. 3 (СО 7), ОСМС ст. 27 п. 2-2 (ООСМС 40),
# ст. 28 п. 5-2 (ВОСМС 20), Соцкодекс ст. 249 п. 1 (ОПВ 50), ст. 251 п. 2 (ОПВР 50).
UNIFIED_CAPS_B = {'so': 7, 'vosms': 20, 'oosms': 40}
UNIFIED_CAPS_C = {**UNIFIED_CAPS_B, 'opv': 50, 'opvr': 50}


UNIFIED_822_STATE_PAID = frozenset({1, 7, 8, 9, 11, 12, 13})   # НК ст. 822 п. 1 абз. 2 часть вторая: подпункты п. 1 ст. 26 закона об ОСМС


def unified_osms_exempt(art26_subpoint: int, reading: str = 'A') -> tuple:
    """Какие доли ЕП снимаются за работника, за которого ОСМС платит государство (НК ст. 822 п. 1 абз. 2; закон об ОСМС ст. 26 п. 1, ст. 27 п. 3 пп. 1), ст. 28 п. 7).
    Ответ подставляется в unified_payment(exempt=...). Любое лицо ст. 26 п. 1 освобождено от взноса работника (ст. 28 п. 7): 'vosms' снимается всегда.
    'oosms': первая часть абзаца («освобожденных от уплаты социальных платежей ... в соответствии с ... Законом об ОСМС») снимает его за лиц, за которых отчисления
    не платит работодатель (ст. 27 п. 3 пп. 1): 1), 5), 7), 11), 12), 13); вторая часть («соответствующая доля») называет 1), 7), 8), 9), 11), 12), 13).
    Развилка Р4.Б28-1 (docs/v4/razvilki.md): А (по умолчанию): вторая часть снимает долю ООСМС и за пп. 8), 9) (осуждённые, лица в СИЗО): ставка снижается на обе доли ОСМС;
    Б: «соответствующая доля» для пп. 8), 9) только ВОСМС (ООСМС работодатель не освобождён по ст. 27 п. 3 пп. 1)), ООСМС остаётся.
    Пример, доход 300 000 тг в месяц, 2026: пп. 8) при А ставка 24,8% x (1 - 0,081 - 0,121) = 19,79%, ЕП 59 371; при Б 24,8% x (1 - 0,081) = 22,79%, ЕП 68 374 (разница ООСМС 12,1% x 24,8% x 300 000 = 9 002 тг)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    from nk.social.rules import EMPLOYER_EXEMPT_ART26
    if art26_subpoint not in set(EMPLOYER_EXEMPT_ART26) | UNIFIED_822_STATE_PAID | {2, 3, 4, 6, 10, 15}:
        raise ValueError(art26_subpoint)
    out = ['vosms']
    if art26_subpoint in EMPLOYER_EXEMPT_ART26 or (reading == 'A' and art26_subpoint in UNIFIED_822_STATE_PAID):
        out.append('oosms')
    return tuple(out)


# Р-11 вариант Г (docs/razvilki.md:74): доля ограничена «потолок дохода (МЗП) x собственная ставка платежа»: СО Соцкодекс ст. 244 п. 3 ч. 1 (4,5%),
# ст. 245 п. 5 ч. 3 (7 МЗП); ОПВ ст. 249 (10%, 50 МЗП); ОПВР ст. 251 п. 1, 2 (по годам, 50 МЗП); ВОСМС ОСМС ст. 28 п. 1 (2%), п. 5-2 (20 МЗП);
# ООСМС ст. 27 п. 1 (3%), п. 2-2 (40 МЗП).
# Р-11 (docs/razvilki.md): умолчание variant у unified_payment, worker_form_ep, vosms(ep_employer), osms_employer(unified). I11a: было 'A' (24,8 % от всего дохода
# без потолков); стало 'B': НК ст. 820 п. 3 (sources/nk/st_0820.txt) включает в ЕП отчисления и взносы, «уплачиваемые в соответствии» с Соцкодексом и законом об ОСМС,
# а Соцкодекс ст. 245 п. 5 ч. 3 (sources/social/st_0245.txt:28) прямо ограничивает доход для СО с единого платежа 7 МЗП, закон об ОСМС ст. 27 п. 2-2 (40 МЗП) и ст. 28
# п. 5-2 (20 МЗП) объект в ЕП; потолков ОПВ и ОПВР 50 МЗП для ЕП текст не называет (вариант 'C' переключателем). Вердикт аудита по Н-13 (pereprogon/8/Н-13.csv).
UNIFIED_VARIANT = 'B'
UNIFIED_CAPS_D = {'so': (7, 0.045), 'opv': (50, 0.10), 'vosms': (20, 0.02), 'oosms': (40, 0.03), 'opvr': (50, None)}
OPVR_OWN_RATE = {2026: 0.035, 2027: 0.045, 2028: 0.05}       # Соцкодекс ст. 251 п. 1


def unified_payment(gross: float, year: int = 2026, exempt: tuple = (), variant: str | None = None, mzp: int = 85000,
                    worker_resident: bool = True, agent_eligible: bool = True, agent_chose_unified: bool = True,
                    employer_size: str = None, medium_vosms: str = 'general', period: tuple = None) -> dict:
    """Единый платёж от дохода работника (НК ст. 821): ставка 24,8% в 2026 (ст. 822 п. 1). Доли составляющих берутся от
    ставки (не от дохода): ИПН 7,3% (ст. 822 п. 2), ОПВ 40,3%, ВОСМС 8,1% удерживаются из дохода работника (ст. 823 п. 3);
    ОПВР 14,1%, СО 18,1%, ООСМС 12,1% за счёт работодателя (ст. 823 п. 4).
    exempt: составляющие, от которых работник освобождён (ст. 822 п. 1 абз. 2): из ('opv', 'opvr', 'so', 'vosms', 'oosms');
    ставка снижается на их доли. ИПН не снижается. Потолки 7 МЗП для СО и 50 МЗП для ОПВ внутри ЕП не применяются
    (ЕП считается от всего дохода): вариант А. Развилка Р-11: variant 'B' применяет потолки СО 7, ВОСМС 20, ООСМС 40 МЗП
    к базе своей составляющей, 'C' также ОПВ и ОПВР 50 МЗП и нижний предел ОПВР 1 МЗП (Соцкодекс ст. 251 п. 2 ч. 2 «не менее минимального
    размера заработной платы и не должен превышать 50-кратный»); 'D' (вариант Г Р-11): каждая социальная доля не больше «потолок x собственная
    ставка» (UNIFIED_CAPS_D). ИПН без потолка. mzp на 1 января года. Иной variant: ValueError.
    Объект ЕП (ст. 821, ст. 820 п. 1, 2; sources/nk/st_0820.txt:2-6, st_0821.txt:2): worker_resident=False (работник-нерезидент),
    agent_eligible=False (агент не из ст. 820 п. 2: признак даёт unified_agent_eligible), agent_chose_unified=False (агент выбрал раздел 6,
    ст. 820 п. 1): ЕП нет, все суммы 0, 'applies' False.
    employer_size 'micro', 'small', 'medium' (None: не задан, прежний расчёт): объект ВОСМС в ЕП закон об ОСМС ст. 28 п. 5-1
    (sources/osms/st_0028.txt:20) и объект ООСМС в ЕП ст. 27 п. 2-1 (sources/osms/st_0027.txt:15) называют только субъекта микро- и малого
    предпринимательства; работник среднего не из ст. 14 п. 2 пп. 2-1). У среднего ВОСМС и ООСМС читаются одинаково (I11a), medium_vosms:
    'general' (по умолчанию): обе доли вне ставки ЕП, ВОСМС и ООСМС по общим нормам закона об ОСМС: ВОСМС 2 % (ст. 28 п. 1, объект п. 5, не
    больше 20 МЗП п. 5-2) удерживается из дохода, ООСМС 3 % (ст. 27 п. 1, объект п. 2, не больше 40 МЗП п. 2-2) за счёт работодателя, в
    parts под теми же ключами; 'share' (второе прочтение: НК ст. 820 п. 2 и ст. 822 размер долей по размеру агента не делит): доли по ставке
    ЕП, как у малого; 'none' (прежнее умолчание до I11a, не прочтение нормы: доля ВОСМС снята, ООСМС оставлена, ВОСМС не платится вовсе).
    Год до 2026: ValueError (ставок ст. 822 до 01.01.2026 нет). period=(год, месяц начисления): 'remit_due' не позднее 25 числа следующего
    месяца (ст. 823 п. 5) с переносом с нерабочего дня (ст. 64 п. 2)."""
    if year < 2026:
        raise ValueError(f'год {year}: ставки ЕП НК ст. 822 п. 1 действуют с 1 января 2026 года')
    variant = variant or UNIFIED_VARIANT                     # I11a: None = UNIFIED_VARIANT ('B'), было 'A'
    if variant not in ('A', 'B', 'C', 'D'):
        raise ValueError(f"variant: {variant!r}, допустимо 'A', 'B', 'C', 'D'")
    if employer_size not in (None, 'micro', 'small', 'medium') or medium_vosms not in ('general', 'share', 'none'):
        raise ValueError(f"employer_size {employer_size!r} (None, 'micro', 'small', 'medium'), medium_vosms {medium_vosms!r} ('general', 'share', 'none')")
    rem = None
    if period is not None:
        from nk.core.calendar import next_workday
        rem = next_workday(unified_remittance_date(*period))
    if not (worker_resident and agent_eligible and agent_chose_unified):
        z = {k: 0.0 for k in UNIFIED_SHARES[2026]}
        return {'total': 0.0, 'ipn_part': 0.0, 'parts': z, 'withheld_from_worker': 0.0, 'employer_own': 0.0,
                'net_to_worker': gross, 'rate': 0.0, 'applies': False, 'remit_due': rem}
    year = min(year, 2028)              # ст. 822 п. 1, 2: ставки «с 1 января 2028 года» действуют и после 2028
    sh = dict(UNIFIED_SHARES[year])
    medium_general = employer_size == 'medium' and medium_vosms == 'general'
    if employer_size == 'medium' and medium_vosms == 'none':
        sh['vosms'] = 0.0               # прежнее (до I11a): доля ВОСМС снята, ООСМС оставлена
    if medium_general:
        osms_free = {k: k in exempt for k in ('vosms', 'oosms')}
        sh['vosms'] = sh['oosms'] = 0.0  # ОСМС ст. 28 п. 5-1, ст. 27 п. 2-1: объект в ЕП только у микро- и малого предпринимательства
    for k in exempt:
        if k not in sh or k == 'ipn':
            raise ValueError(k)
        sh[k] = 0.0
    rate = UNIFIED_RATE[year] * sum(sh.values())
    caps = {'A': {}, 'B': UNIFIED_CAPS_B, 'C': UNIFIED_CAPS_C, 'D': {}}[variant]
    parts = {k: min(gross, caps[k] * mzp) * UNIFIED_RATE[year] * v if k in caps else gross * UNIFIED_RATE[year] * v
             for k, v in sh.items()}
    if variant == 'C' and sh['opvr'] > 0 and gross > 0:
        # Соцкодекс ст. 251 п. 2 ч. 2 (sources/social/st_0251.txt:9): доход для ОПВР не менее 1 МЗП и не более 50 МЗП
        parts['opvr'] = min(max(gross, mzp), 50 * mzp) * UNIFIED_RATE[year] * sh['opvr']
    if variant == 'D':
        for k, (cap, own) in UNIFIED_CAPS_D.items():
            own = OPVR_OWN_RATE[year] if own is None else own
            parts[k] = min(parts[k], cap * mzp * own) if sh[k] > 0 else 0.0
    if medium_general:                  # общие нормы закона об ОСМС, вне ставки ЕП
        parts['vosms'] = 0.0 if osms_free['vosms'] else 0.02 * min(max(gross, 0.0), 20 * mzp)    # ст. 28 п. 1, 5, 5-2
        parts['oosms'] = 0.0 if osms_free['oosms'] else 0.03 * min(max(gross, 0.0), 40 * mzp)    # ст. 27 п. 1, 2, 2-2
    total = sum(parts.values())
    withheld = parts['ipn'] + parts['opv'] + parts['vosms']
    return {'total': total, 'ipn_part': parts['ipn'], 'parts': parts, 'withheld_from_worker': withheld,
            'employer_own': total - withheld, 'net_to_worker': gross - withheld, 'rate': total / gross if gross else rate,
            'applies': True, 'remit_due': rem}


def unified_remittance_date(accrual_year: int, accrual_month: int, reading_64: str = 'B') -> date:
    """НК ст. 823 п. 5: единый платёж по начисленным доходам перечисляется ежемесячно не позднее 25 числа месяца, следующего за отчётным
    (отчётный месяц это месяц начисления объекта обложения, ст. 823 п. 2, ст. 824). Пример: начисление в декабре 2026: 25 января 2027.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(accrual_year + 1, 1, 25) if accrual_month == 12 else date(accrual_year, accrual_month + 1, 25), reading_64)


def unified_agent_eligible(micro_small_medium: bool, simplified_or_farm_regime: bool = False,
                           agri_producer: bool = False, agri_cooperative: bool = False, coop_has_land: bool = True, coop_beekeeping: bool = False) -> bool:
    """НК ст. 820 п. 2 (кооператив: условие земли ст. 16 п. 2): налоговый агент по ЕП это ИП и ЮЛ, субъекты микро-, малого, среднего предпринимательства, которые применяют режимы
    глав 78, 79, либо производят сельхозпродукцию и аквакультуру (и перерабатывают собственную), либо являются сельхозкооперативами."""
    from nk.kpn.status import agri_coop_provisions_apply
    coop = agri_cooperative and agri_coop_provisions_apply(coop_has_land, coop_beekeeping)
    return micro_small_medium and (simplified_or_farm_regime or agri_producer or coop)


def unified_agent_eligible_3vl(micro_small_medium=UNKNOWN, simplified_or_farm_regime=UNKNOWN, agri_producer=UNKNOWN,
                               agri_cooperative=UNKNOWN, coop_has_land=UNKNOWN, coop_beekeeping=UNKNOWN):
    """Вариант unified_agent_eligible с «неизвестно» (М-1, НК ст. 820 п. 2, ст. 16 п. 2): субъект МСП И (спецрежим глав 78, 79 ИЛИ производство
    сельхозпродукции или аквакультуры ИЛИ сельхозкооператив, к которому применяются положения ст. 16: есть земля или кооператив пчеловодства).
    В старой функции наличие земли у кооператива по умолчанию «да»; здесь не задано: UNKNOWN. Каждый факт: True, False, None или UNKNOWN.
    Установленное «да» по одному основанию п. 2 даёт True при неизвестных остальных (если МСП установлен); не МСП: False при любых основаниях.
    При заданных фактах совпадает с unified_agent_eligible."""
    from nk.core.tri import UNKNOWN as U, and3, or3

    def b(x):
        return U if x is None or x is U else bool(x)
    coop = and3(b(agri_cooperative), or3(b(coop_has_land), b(coop_beekeeping)))
    return and3(b(micro_small_medium), or3(b(simplified_or_farm_regime), b(agri_producer), coop))


def unified_choice_locked(declared_in_period: bool) -> bool:
    """НК ст. 820 п. 4: выбранный в декларации порядок (ЕП или раздел 6) не меняется в течение налогового периода (календарного месяца, ст. 824)."""
    return declared_in_period
