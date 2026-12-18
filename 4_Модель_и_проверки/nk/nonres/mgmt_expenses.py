"""Управленческие и общеадминистративные расходы нерезидента, относимые на вычеты ПУ (НК ст. 708-711) и договор для ПУ и физлиц (ст. 712-714)."""
from datetime import date
from typing import Optional

METHODS = ('proportional', 'direct')


# --- ст. 708 ---
def allocable_expense(total_mgmt_admin_related: float, incurred_directly_by_pe_deducted_under_ch26: float = 0.0, other_branches_unrelated: float = 0.0,
                      unrelated_to_pe: float = 0.0) -> float:
    """НК ст. 708 п. 1 части вторая и третья: распределяемые расходы: управленческие и общеадминистративные расходы нерезидента, связанные с деятельностью ПУ, понесённые в РК и за её пределами.
    Не включаются: понесённые непосредственно ПУ и относимые на вычеты по главе 26; понесённые подразделениями и ПУ в других странах, не связанные с ПУ в РК; не связанные с деятельностью ПУ."""
    return max(total_mgmt_admin_related - incurred_directly_by_pe_deducted_under_ch26 - other_branches_unrelated - unrelated_to_pe, 0.0)


def method_choice_valid(methods_used_in_period: list) -> bool:
    """НК ст. 708 п. 1, 3: нерезидент по выбору применяет в течение отчётного периода только один метод: пропорциональный или прямой; метод указывается в приложении к декларации по КПН."""
    return len(set(methods_used_in_period)) <= 1 and all(m in METHODS for m in methods_used_in_period)


def deduction_allowed(treaty_allows: bool, documents_present: bool, residency_doc_present: bool, translated_notarized_if_foreign: bool = True) -> bool:
    """НК ст. 708 п. 1, 4, 5: распределяемые расходы вычитаются при: условиях международного договора (допускает вычет); документах п. 3 ст. 709 или п. 3 ст. 711; документе о резидентстве;
    иностранные документы с нотариально заверенным переводом на казахский или русский язык. Документ о резидентстве представляется в сроки подачи декларации по КПН (п. 6)."""
    return treaty_allows and documents_present and residency_doc_present and translated_notarized_if_foreign


# --- ст. 709, 710 ---
def indicator_by_income(pe_gross_income: float, total_income_foreign_law: float) -> float:
    """НК ст. 709 п. 2 пп. 1): расчётный показатель = совокупный годовой доход ПУ (ст. 688 п. 2) / общий годовой доход нерезидента по законодательству иностранного государства."""
    return pe_gross_income / total_income_foreign_law if total_income_foreign_law > 0 else 0.0


def indicator_average(pe_gross_income: float, total_income: float, pe_fixed_assets: float, total_fixed_assets: float, pe_payroll: float, total_payroll: float) -> float:
    """НК ст. 709 п. 2 пп. 2): СВ = (Д + ОС + ОТ) / 3: доход, основные средства на конец периода, расходы на оплату труда персонала ПУ к общим."""
    d = indicator_by_income(pe_gross_income, total_income)
    os_ = pe_fixed_assets / total_fixed_assets if total_fixed_assets > 0 else 0.0
    ot = pe_payroll / total_payroll if total_payroll > 0 else 0.0
    return (d + os_ + ot) / 3.0


def proportional_deduction(allocable: float, indicator: float, treaty_allows: bool = True, documents_ok: bool = True, foreign_accounting_method_differs: bool = False) -> float:
    """НК ст. 709 п. 1, 3: вычет = распределяемые расходы × расчётный показатель, только при условиях договора и документах п. 3. Если в иностранном государстве иной метод учёта доходов и расходов,
    применяется только прямой метод (вычет по пропорциональному 0)."""
    if foreign_accounting_method_differs or not (treaty_allows and documents_ok):
        return 0.0
    return max(allocable, 0.0) * min(max(indicator, 0.0), 1.0)


def period_coefficients(foreign_period_months: int, months_in_kz_period_first: int, months_in_kz_period_second: int = 0) -> tuple:
    """НК ст. 710 п. 1-3: поправочные коэффициенты К1 = НП(СР)1 / НП(СР)3, К2 = НП(СР)2 / НП(СР)3: месяцы иностранного налогового периода, входящие в налоговый период РК, к числу месяцев
    иностранного налогового периода."""
    if foreign_period_months <= 0:
        return 0.0, 0.0
    return months_in_kz_period_first / foreign_period_months, months_in_kz_period_second / foreign_period_months


def adjusted_reporting(fo1: float, fo2: float, foreign_period_months: int, months1: int, months2: int = 0) -> float:
    """НК ст. 710 п. 3: скорректированные данные = К1 × ФО(СР)1 + К2 × ФО(СР)2. Пример: иностранный год с 1 июля, 12 месяцев: 6 месяцев (июль-декабрь) в календарном 2026 из прошлого периода ФО1 = 1200 и 6 месяцев из
    следующего ФО2 = 2400: 0,5 × 1200 + 0,5 × 2400 = 1800."""
    k1, k2 = period_coefficients(foreign_period_months, months1, months2)
    return k1 * fo1 + k2 * fo2


# --- ст. 711 ---
def direct_deduction(documented_expenses_incurred_for_pe_income: float, separate_accounting_kept: bool, documents_ok: bool = True, treaty_allows: bool = True) -> float:
    """НК ст. 711 п. 1-3: прямой метод применяется при раздельном учёте доходов и расходов головного офиса и ПУ в РК и других странах; относятся на вычеты расходы, определяемые по подтверждающим
    документам и непосредственно понесённые для получения доходов ПУ: первичные документы по РК, копии по заграничным, налоговые регистры, копия финансовой отчётности с отдельной строкой
    управленческих расходов, аудиторский отчёт (при аудите)."""
    if not (separate_accounting_kept and documents_ok and treaty_allows):
        return 0.0
    return max(documented_expenses_incurred_for_pe_income, 0.0)


# --- ст. 712 ---
def intl_transport_exemption_allowed(resident_of_treaty_state: bool, final_recipient: bool, residency_doc_on_declaration_date: bool) -> bool:
    """НК ст. 712 п. 1, 6: освобождение доходов ПУ от международной перевозки по договору: нерезидент резидент государства-стороны, окончательный получатель, и на дату декларации по КПН есть документ
    о резидентстве (иначе вправе позже, до истечения исковой давности, при дополнительной декларации и документе)."""
    return resident_of_treaty_state and final_recipient and residency_doc_on_declaration_date


def intl_transport_expenses(method: str, direct_expenses: float = 0.0, transport_income: float = 0.0, total_income: float = 0.0, total_expenses: float = 0.0) -> float:
    """НК ст. 712 п. 3-5: расходы по международной перевозке: прямой метод (раздельный учёт) или пропорциональный: доля = доходы от перевозки / все доходы в РК × общая сумма расходов в РК; один метод
    за период; изменение метода с согласия вышестоящего налогового органа до начала периода."""
    if method == 'direct':
        return max(direct_expenses, 0.0)
    if method == 'proportional':
        return (transport_income / total_income) * total_expenses if total_income > 0 else 0.0
    raise ValueError(method)


def expense_method_change_allowed(old_method: str, new_method: str, agreed_authority: str | bool | None, requested_before_period_start: bool) -> bool:
    """НК ст. 712 п. 3 ч. 2-3: выбранный метод (прямой или пропорциональный) определения расходов по международной перевозке меняется только по согласованию с налоговым органом, вышестоящим
    по отношению к органу по месту нахождения ПУ (за исключением уполномоченного органа), до начала налогового периода; в течение периода один метод; тот же метод: изменения нет.
    agreed_authority: 'superior' (вышестоящий орган; True означает то же), 'authorized' (уполномоченный орган: согласование НЕ даёт права), None или False (согласования нет)."""
    if old_method not in METHODS or new_method not in METHODS:
        raise ValueError((old_method, new_method))
    if agreed_authority is True:
        agreed_authority = 'superior'
    if agreed_authority not in (None, False, 'superior', 'authorized'):
        raise ValueError(agreed_authority)
    return old_method == new_method or (agreed_authority == 'superior' and requested_before_period_start)


def late_treaty_application(tax_paid: float, tax_under_treaty: float, additional_declaration_filed: bool, residency_doc_now: bool, within_limitation: bool) -> float:
    """НК ст. 712 п. 6 ч. 2, ст. 713 п. 2 ч. 2: нет документа о резидентстве на дату декларации по КПН: договор не применяется; но при исчисленном и уплаченном КПН нерезидент вправе применить договор
    до истечения исковой давности (если договором не установлено иное) при условии дополнительной декларации и документа о резидентстве. Возвращает сумму уменьшения (уплаченный минус налог по договору),
    как refund_right в individual_treaty_exemption. Пример: уплачено 15 000 000, по договору 5 000 000, все условия: 10 000 000."""
    if not (additional_declaration_filed and residency_doc_now and within_limitation):
        return 0.0
    return max(tax_paid - tax_under_treaty, 0.0)


# --- ст. 713 ---
def pe_net_income_treaty_rate(net_income: float, treaty_rate: Optional[float], treaty_regime_differs: bool, resident_of_treaty_state: bool, residency_doc_on_declaration_date: bool,
                              default_rate: float = 0.15) -> float:
    """НК ст. 713 п. 1-2: сниженная ставка налога на чистый доход ПУ по договору, если нерезидент резидент государства-стороны, договор устанавливает порядок обложения чистого дохода, отличный от ст. 689,
    и на дату декларации есть документ о резидентстве. Иначе ставка 15% (ст. 689). Позднее применение: дополнительная декларация в срок исковой давности."""
    ok = treaty_rate is not None and treaty_regime_differs and resident_of_treaty_state and residency_doc_on_declaration_date
    return max(net_income, 0.0) * (treaty_rate if ok else default_rate)


# --- ст. 714 ---
def individual_treaty_exemption(final_recipient: bool, resident_of_treaty_state: bool, residency_doc_on_declaration_date: bool, tax_if_not_exempt: float) -> dict:
    """НК ст. 714 п. 1-2: физлицо-нерезидент освобождает доходы от лиц, не являющихся налоговыми агентами, если окончательный получатель, резидент государства-стороны, и на дату декларации о доходах
    и имуществе есть документ о резидентстве; иначе налог уплачивается по ст. 695, с правом возврата по ст. 699-701. Возвращает {'tax_now': ..., 'refund_right': ...}."""
    if final_recipient and resident_of_treaty_state and residency_doc_on_declaration_date:
        return {'tax_now': 0.0, 'refund_right': 0.0}
    return {'tax_now': max(tax_if_not_exempt, 0.0), 'refund_right': max(tax_if_not_exempt, 0.0) if (final_recipient and resident_of_treaty_state) else 0.0}
