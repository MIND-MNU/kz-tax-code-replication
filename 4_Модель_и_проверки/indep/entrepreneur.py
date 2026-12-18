"""ИП на ОУР, упрощёнка, самозанятый, КФХ, единый платёж."""
from .constants import *
from .employee import employee_year, ipn_annual


def ipn_ip_annual(taxable: float) -> float:
    """НК ст. 363 пп. 4): 10% до 230 000 МРП, свыше 15% с превышения."""
    thr = IPN_IP_THRESHOLD_MRP * MRP
    if taxable <= 0:
        return 0.0
    if taxable <= thr:
        return IPN_RATE_LOW * taxable
    return IPN_RATE_LOW * thr + IPN_RATE_HIGH * (taxable - thr)


def ip_social_month(declared_income: float, active: bool = True):
    """Взносы ИП за себя за месяц (ИП на ОУР или на упрощёнке).

    ОПВ: Соцкодекс ст. 249 п. 1 пп. 2): 10% от заявленного дохода, от 1 МЗП до 50 МЗП.
    СО: ст. 244, ст. 245 п. 2: 5% от того же дохода, от МЗП до 7 МЗП.
    ОСМС: закон об ОСМС ст. 28 п. 3, п. 5 ч. 2: 5% от 1,4 МЗП.
    ОПВР за себя не платится (ст. 251 п. 1: за счёт агента за работника).
    """
    if not active:
        return dict(opv=0.0, so=0.0, osms=0.0)
    opv_base = min(max(declared_income, MZP), OPV_CAP_MZP * MZP)
    so_base = min(max(declared_income, MZP), SO_CAP_MZP * MZP)
    return dict(opv=OPV_RATE * opv_base, so=SO_RATE * so_base, osms=OSMS_IP_RATE * OSMS_IP_BASE_MZP * MZP)


def ip_oyr_year(taxable_income: float, workers_per_month, wages_monthly=None, agri_kfh: bool = False, had_income: bool = None, so_deductible: bool = False,
                social_deduction_mrp: float = 0.0, osms_exempt: bool = False, loss_prior: float = 0.0, declared_after_loss: bool = False):
    """ИП на ОУР за год. taxable_income: облагаемый доход по ст. 393 п. 1 (после вычетов расходов и убытков).

    ИПН: ст. 411 п. 2: минус вычеты ст. 401 п. 1 (ОПВ и ОСМС за себя по ст. 402 пп. 1), 2); СО за себя не вычитается: пп. 3) только СО по ГПХ; базовый 360 МРП за год ст. 403);
    ставка ст. 363 пп. 4); для КФХ на ОУР по с/х деятельности минус 70% налога (ст. 363 ч. 2 после таблицы).
    СН: ст. 557 п. 3: 2 МРП за себя и 1 МРП за работника в месяц (КФХ по с/х деятельности, п. 4: 0,6 и 0,3 МРП), если нет работников и дохода, объекта нет (ст. 556 п. 4).
    Развилка: заявленный доход для ОПВ и СО берётся равным среднемесячному облагаемому доходу (ст. 249 п. 1 пп. 2),
    «не более дохода, определяемого для целей налогообложения»).
    osms_exempt (В3-17 п. 9): ИП с инвалидностью освобождён от взносов ОСМС за себя (закон об ОСМС ст. 26 п. 1 пп. 12), ст. 28 п. 7 пп. 1)): ОСМС 0, вычет из базы ИПН 0.
    loss_prior (I2): убыток прошлых лет, НК ст. 393 п. 1: облагаемый доход = налогооблагаемый доход (п. 2) «минус убытки, определенные и
    переносимые в порядке, аналогичном ... статьями 339 - 342» (indep.corporate.taxable_after_loss); тогда taxable_income есть
    налогооблагаемый доход п. 2 до переноса убытка.
    declared_after_loss (I2, развилка): предел заявленного дохода для ОПВ и СО Соцкодекса ст. 249 п. 1 пп. 2), ст. 245 п. 2 «не более
    дохода, определяемого для целей налогообложения»: по умолчанию (False) доход текущего периода до переноса убытка (п. 2 ст. 393
    определяет доход, п. 1 из него вычитает убытки прошлых лет); True: облагаемый доход п. 1 после переноса.
    """
    from .corporate import taxable_after_loss
    taxable_income_p1 = taxable_after_loss(taxable_income, loss_prior) if loss_prior > 0 else taxable_income
    monthly_declared = max(taxable_income_p1 if declared_after_loss else taxable_income, 0.0) / 12
    soc = ip_social_month(monthly_declared)
    opv, so, osms = 12 * soc["opv"], 12 * soc["so"], 0.0 if osms_exempt else 12 * soc["osms"]
    # НК ст. 402: вычитаются ОПВ, ОСМС и СО, удержанные по договорам ГПХ; собственное СО ИП не вычитается (пп. 3)).
    # Р3.4-1 (В3-1), вариант Б (so_deductible=True): СО за себя вычитается как отчисления в ГФСС (ст. 393 п. 2 -> ст. 258 п. 6 пп. 1)); по умолчанию А: не вычитается.
    # НК ст. 411 п. 2: вычеты ст. 401 п. 1, в том числе пп. 3) социальные (ст. 404 п. 1: пп. 1) 5000 МРП, пп. 2) 882 МРП)
    base = taxable_income_p1 - (so if so_deductible else 0.0) - opv - osms - BASIC_DEDUCTION_YEAR_MRP * MRP - social_deduction_mrp * MRP
    ipn = ipn_ip_annual(base)
    if agri_kfh:
        ipn *= 1 - KFH_AGRI_REDUCTION
    # НК ст. 556 п. 4 ч. 2 пп. 2): объекта нет, только если ИП не получал дохода; убыток при полученном доходе объект не отменяет.
    if had_income is None:
        had_income = taxable_income > 0
    # НК ст. 557 п. 3 «за исключением случаев, установленных пунктом 4»: КФХ по с/х деятельности (п. 2) платят 0,6 МРП за себя и 0,3 МРП за работника (п. 4).
    self_mrp, worker_mrp = (SN_KFH_SELF_MRP, SN_KFH_WORKER_MRP) if agri_kfh else (SN_IP_SELF_MRP, SN_IP_WORKER_MRP)
    sn = 0.0
    if had_income:
        sn = self_mrp * MRP * 12
    sn += worker_mrp * MRP * sum(workers_per_month)
    res = dict(ipn=ipn, sn=sn, opv=opv, so=so, osms=osms, base=base)
    if wages_monthly:
        res["workers"] = [employee_year(w) for w in wages_monthly]
    return res


def simplified_halfyear(income_by_month, wage_expense_by_month, rate: float = SIMPL_RATE):
    """Упрощёнка за полугодие (ст. 722 п. 3, ст. 724 п. 1, ст. 726): 4% от дохода.

    Доход нарастающим итогом с 1 января; начиная с месяца, в котором он превысил 24 000 МРП, доход уменьшается на
    расходы работодателя по доходам работников (ст. 724 п. 1 ч. 2). Развилка: расходы = только доходы работников
    (ст. 426), без взносов работодателя. Вход: списки доходов и расходов на оплату труда по месяцам полугодия
    (кумулятивная часть до начала полугодия передаётся первым элементом income_before).
    """
    return simplified_year(income_by_month, wage_expense_by_month, rate)


def simplified_year(income_by_month, wage_expense_by_month, rate: float = SIMPL_RATE, mrp: float = MRP):
    cum = 0.0
    base = 0.0
    reduce_on = False
    for inc, wage in zip(income_by_month, wage_expense_by_month):
        cum += inc
        if cum > SIMPL_WAGE_DEDUCT_FROM_MRP * mrp:
            reduce_on = True
        base += inc - (wage if reduce_on else 0.0)
    base = max(base, 0.0)
    return dict(base=base, tax=rate * base, over_limit=sum(income_by_month) > SIMPL_LIMIT_MRP * mrp)


def selfemployed_month(income: float, platform_withheld: float = 0.0):
    """Самозанятый за месяц (ст. 718-720 НК; Соцкодекс ст. 101-1; закон ОСМС ст. 28 п. 3 ч. 2, п. 5).

    ИПН 0% (ст. 720 п. 1). ОПВ, ОПВР, СО, ОСМС по 1% от дохода; СО не более 7 МЗП; доход для взноса ОСМС не более 20 МЗП
    (закон об ОСМС ст. 28 п. 5-2: исключение только для самостоятельных плательщиков). Доход выше 300 МРП в месяц
    (ст. 718 п. 2 пп. 3)) режим теряется: возвращается флаг eligible=False. Доход, по которому платформа
    удержала налоги, объект уменьшает (ст. 720 п. 2 ч. 3).
    """
    base = max(income - platform_withheld, 0.0)
    eligible = income <= SELFEMP_MONTH_LIMIT_MRP * MRP
    return dict(
        eligible=eligible, ipn=0.0,
        opv=SELFEMP_SOC_RATE * base, opvr=SELFEMP_SOC_RATE * base,
        so=SELFEMP_SOC_RATE * min(base, SO_CAP_MZP * MZP), osms=SELFEMP_SOC_RATE * min(base, OSMS_EMPLOYEE_CAP_MZP * MZP),
    )


def kfh_special_year(agri_income: float):
    """КФХ на спецрежиме: ИПН 0,5% от дохода (ст. 730); СН не платит (ст. 731 п. 1 пп. 4))."""
    return dict(ipn=KFH_SPECIAL_RATE * max(agri_income, 0.0), sn=0.0)


def single_payment(income: float, share_exempt: float = 0.0):
    """Единый платёж за месяц, чтение А: 24,8% от дохода работника без потолков (ст. 821, 822).

    share_exempt: доля социальных платежей, снижающая ставку за освобождённых работников (ст. 822 п. 1 ч. 2).
    """
    total = (EP_RATE - EP_RATE * share_exempt) * income
    parts = {k: EP_RATE * v * income for k, v in EP_SHARES.items()}
    return dict(total=total, parts=parts)


def single_payment_capped(income: float):
    """Единый платёж, чтение Б: каждая доля со своим потолком базы по Соцкодексу и закону об ОСМС.

    ОПВ и ОПВР до 50 МЗП (ст. 249, 251), ОПВР не ниже 1 МЗП (ст. 251 п. 2 ч. 2), СО до 7 МЗП (ст. 245 п. 5 ч. 3 Соцкодекса), ОСМС работника до 20 МЗП, работодателя
    до 40 МЗП; ИПН без потолка. Ставки долей по ст. 822: доля от 24,8%.
    """
    caps = dict(opv=50 * MZP, opvr=50 * MZP, so=7 * MZP, osms_employee=20 * MZP, osms_employer=40 * MZP)
    parts = {}
    for k, v in EP_SHARES.items():
        base = min(income, caps[k]) if k in caps else income
        if k == "opvr":
            # I2: Соцкодекс ст. 251 п. 2 ч. 2: доход для ОПВР «должен быть не менее минимального размера заработной платы и не должен
            # превышать 50-кратный минимальный размер заработной платы»: в чтении «все пределы Соцкодекса» вместе с потолком действует
            # и нижний предел той же фразы. У СО единого платежа (ст. 245 п. 5 ч. 3) и у ОПВ (ст. 249 п. 1 пп. 1)) нижнего предела нет.
            base = min(max(income, MZP), caps[k])
        parts[k] = EP_RATE * v * base
    return dict(total=sum(parts.values()), parts=parts)
