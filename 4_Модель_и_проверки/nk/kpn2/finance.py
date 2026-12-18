"""КПН: страховая и финансовая деятельность (НК ст. 319, 321, 322, 324). Провизии (ст. 320, 323) в отдельном пункте 8.6е2."""
from typing import Optional

INSURER_KINDS = ('insurer', 'reinsurer', 'export_credit_agency')
INCOME_KINDS = ('insurance_revenue', 'insurance_finance_income', 'loss_component_adjustment', 'reinsurance_recovery_component', 'reinsurance_asset_nonfin_risk_income',
                'reinsurance_asset_incurred_losses_income', 'nonfin_risk_release_incurred', 'subrogation_income', 'policyholder_loan_interest', 'other_insurance_income')
REVENUE_KINDS = ('paa_revenue', 'gmm_revenue', 'csm_amortization', 'nonfin_risk_release_remaining_coverage')
DEDUCTION_KINDS = ('insurance_payments', 'incurred_loss_costs', 'loss_component', 'insurance_finance_expense', 'reinsurance_asset_cashflow_amortization',
                   'reinsurance_asset_risk_release', 'nonfin_risk_formation_incurred', 'acquisition_costs', 'csm_amortization_held_reinsurance', 'subrogation_to_reinsurer',
                   'other_related_costs', 'claims_settlement', 'non_acquisition_costs')


# --- ст. 319 ---
def insurer_status(kind: str) -> bool:
    """НК ст. 319 п. 1: доходы по договорам страхования, перестрахования признают страховая, перестраховочная организация и Экспортно-кредитное агентство Казахстана (по законодательству РК)."""
    return kind in INSURER_KINDS


def insurance_income_recognised(income_kind: str, status: str, other_income_is_art245: bool = False, fully_recognised_before_2012: bool = False) -> bool:
    """НК ст. 319 п. 1-2: вид дохода из перечня пп. 1)-10) (суммы определяются по МСФО и законодательству о бухучёте; страховая выручка: подход распределения премий, общая модель, амортизация маржи,
    уменьшение рисковой поправки по оставшемуся покрытию: REVENUE_KINDS); пп. 10) прочие доходы кроме указанных в ст. 245. Не распространяется на договоры, по которым доход в виде премий признан
    полностью до 1 января 2012 года (п. 2)."""
    if not insurer_status(status) or fully_recognised_before_2012:
        return False
    if income_kind == 'other_insurance_income' and other_income_is_art245:
        return False
    return income_kind in INCOME_KINDS or income_kind in REVENUE_KINDS


def regress_income(recovery: float, contract_before_2012_pre_ifrs_regime: bool = False, premiums_after_2011: float = 0.0, premiums_total_to_date: float = 0.0) -> float:
    """НК ст. 319 п. 3: доход в виде возмещения расходов по страховым выплатам (регресс к причинившему вред лицу и (или) перестраховщику по договору перестрахования). По договорам накопительного и
    ненакопительного страхования (перестрахования) жизни, вступившим в силу до 1 января 2012 года, по которым взносы признаются по МСФО, в том числе после 31 декабря 2011 года: Д × (А / Б): А взносы,
    полученные после 31 декабря 2011 года по день признания возмещения; Б взносы со дня вступления договора в силу по день признания. Пример: Д = 100, А = 300, Б = 1000: 30."""
    d = max(recovery, 0.0)
    if contract_before_2012_pre_ifrs_regime:
        return d * (premiums_after_2011 / premiums_total_to_date) if premiums_total_to_date > 0 else 0.0
    return d


# --- ст. 321 ---
def claim_assignment_income(paid_by_debtor: float, acquisition_cost: float, recognized_before: float = 0.0, art243_option: bool = False, art243_amount: Optional[float] = None) -> float:
    """НК ст. 321 п. 1-3: налогоплательщик, приобретающий право требования по кредитам (займам, микрокредитам) (в т. ч. у организации по улучшению качества кредитных портфелей банков с единственным
    акционером Правительством): доход = положительная разница между суммой, фактически уплаченной должником, и стоимостью приобретения; признаётся в периоде, когда возникает (увеличивается) положительная
    разница, без разницы, признанной ранее. Вправе определять доход по ст. 243 (art243_option: art243_amount)."""
    if art243_option and art243_amount is not None:
        return max(art243_amount, 0.0)
    return max(max(paid_by_debtor - acquisition_cost, 0.0) - recognized_before, 0.0)


# --- ст. 322 ---
def insurance_deduction_allowed(kind: str, status: str) -> bool:
    """НК ст. 322 п. 1-2: страховая, перестраховочная организация, Экспортно-кредитное агентство вправе вычесть: страховые выплаты; расходы по возникшим убыткам; компонент убытка; финансовые расходы;
    амортизацию наилучшей оценки по активу перестрахования; уменьшение рисковой поправки по активу перестрахования; формирование рисковой поправки по обязательству по возникшим убыткам; аквизиционные
    расходы; амортизацию маржи по удерживаемым договорам перестрахования; расходы по возмещению перестраховщику регрессных требований; прочие расходы, связанные с получением дохода; расходы на урегулирование
    убытков; неаквизиционные расходы (суммы по МСФО)."""
    return insurer_status(status) and kind in DEDUCTION_KINDS


# --- ст. 324 ---
def premium_deduction(premium_paid: float, accumulation_insurance: bool = False) -> float:
    """НК ст. 324 п. 1: страховые премии по договорам страхования вычитаются, кроме премий по договорам накопительного страхования."""
    return 0.0 if accumulation_insurance else max(premium_paid, 0.0)


def guarantee_system_contribution_deduction(participant: str, contributions: float) -> float:
    """НК ст. 324 п. 2-5: вычитаются взносы: банка-участника системы обязательного гарантирования депозитов физических лиц (обязательные календарные, дополнительные и чрезвычайные) ('bank_deposits');
    страховой, перестраховочной организации в системе гарантирования страховых выплат (обязательные, чрезвычайные, дополнительные) ('insurer'); хлебоприёмного предприятия по зерновым распискам (ежегодные
    обязательные) ('grain_receipts'); банков, МФО и иных юрлиц в системе гарантирования обязательств субъектов частного предпринимательства (обязательные и дополнительные) ('private_entrepreneurs')."""
    return max(contributions, 0.0) if participant in ('bank_deposits', 'insurer', 'grain_receipts', 'private_entrepreneurs') else 0.0
