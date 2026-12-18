"""Применение международного договора налоговым агентом самостоятельно (НК ст. 705-707)."""
from datetime import date, timedelta
from typing import Optional
from nk.nonres.treaty_refund import add_working_days
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

EXCLUDED_FROM_705 = ('dividends_interest_royalty', 'gain_art687', 'services_with_registered_branch_or_pe', 'project_leading_to_pe', 'art712_713_714')


def residency_document_deadline(tax_year: int, tax_audit_end: Optional[date] = None) -> date:
    """НК ст. 705 п. 3: документ о резидентстве представляется агенту не позднее наступившей первой даты: 31 марта года, следующего за налоговым периодом КПН, в котором произошла выплата или
    невыплаченный доход отнесён на вычеты; пять рабочих дней до завершения налоговой проверки по подоходному налогу у источника за период."""
    d = date(tax_year + 1, 3, 31)
    if tax_audit_end is not None:
        # пять рабочих дней до завершения: отсчёт назад
        x, n = tax_audit_end, 5
        while n:
            x -= timedelta(days=1)
            if x.weekday() < 5:
                n -= 1
        d = min(d, x)
    return d


def copy_of_residency_document_deadline(q4_report_deadline: date, reading_64: str = 'B') -> date:
    """НК ст. 705 п. 7, ст. 706 п. 3: агент представляет копию документа о резидентстве в налоговый орган не позднее пяти календарных дней с даты, установленной для отчётности за IV квартал.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(q4_report_deadline + timedelta(days=5), reading_64)


def full_exemption_allowed(income_group: str, treaty_ratified: bool, residency_doc_on_time: bool, residency_doc_valid: bool = True) -> bool:
    """НК ст. 705 п. 1-2: агент вправе самостоятельно применить полное освобождение, если: договор с государством резидентства заключён и ратифицирован; документ о резидентстве представлен в срок п. 3
    и соответствует ст. 702; доход не относится к исключениям п. 1: 1) дивиденды, вознаграждения, роялти (ст. 706, 707) и ст. 712-714; 2) прирост стоимости ст. 687 (ст. 699-701); 3) услуги и работы
    при зарегистрированном подразделении или ПУ без филиала (ст. 699-701); 4) услуги и работы в одном или связанных проектах, приводящих к образованию ПУ. income_group: 'other' или из EXCLUDED_FROM_705."""
    if income_group in EXCLUDED_FROM_705:
        return False
    return treaty_ratified and residency_doc_on_time and residency_doc_valid


def services_documents_ok(has_residency: bool, charter_or_register_or_alt: bool, joint_activity_doc: Optional[bool] = None) -> bool:
    """НК ст. 705 п. 4-6: нерезидент, оказывающий услуги в РК в сроке, не образующем ПУ, наряду с документом о резидентстве представляет: нотариальные копии учредительных документов или выписку из торгового
    реестра; при их отсутствии: документ-основание создания или структуру консолидированной группы; при совместной деятельности: нотариальную копию договора о совместной деятельности или иной документ
    о доле участия (joint_activity_doc, если применимо)."""
    ok = has_residency and charter_or_register_or_alt
    return ok and (joint_activity_doc is not False if joint_activity_doc is not None else True)


def joint_activity_share_exempt(income: float, share: float, forms_pe: bool) -> float:
    """НК ст. 705 п. 6 часть вторая: нерезидент не образует ПУ по договору о совместной деятельности: агент вправе применить договор к доходу пропорционально доле участия. Возвращает освобождаемую часть дохода."""
    return 0.0 if forms_pe else max(income, 0.0) * min(max(share, 0.0), 1.0)


def withholding_with_treaty(income: float, kz_tax: float, treaty_rate: Optional[float], applied: bool, own_funds: bool = False) -> float:
    """НК ст. 705 п. 8, 706 п. 4, 707 п. 3, 698 п. 3: если агент договор не применил, он обязан удержать и перечислить налог у источника (kz_tax: по ст. 682). Применил: income × ставка договора
    (0 для освобождения). Налог за счёт агента (698 п. 3): договор не применяется, налог kz_tax."""
    if own_funds or not applied or treaty_rate is None:
        return kz_tax
    return max(income, 0.0) * treaty_rate


# --- ст. 706 ---
ART706_INCOME_KINDS = (None, 'dividends', 'interest', 'royalty', 'other')
ART706_MOMENTS = ('payment', 'deduction')


def article706_conditions(treaty_ratified: bool, residency_doc_on_time: bool, residency_doc_valid: bool, income_linked_to_pe: bool, final_recipient: bool, text: str = 'rus',
                          treaty_extra_conditions_ok: bool = True, income_kind: Optional[str] = None, moment: str = 'payment', via_intermediary: bool = False,
                          intermediary_contract_data: bool = False, recipient_residency_doc_on_time: bool = False, recipient_doc_valid: bool = True) -> bool:
    """Развилка Р3.4-10 (Б3-45, Н3.4-29): text='rus' (по умолчанию) пп. 4) «нерезидент является окончательным получателем»; text='kaz' (sources/nk2025_kaz.txt строка 15542) «бейрезидент түпкілікті кіріс алушы болып табылмаса»: условие обратное (право возникает, если нерезидент НЕ окончательный получатель).
    НК ст. 706 п. 1: агент вправе применить договор к дивидендам, вознаграждениям, роялти при одновременном: договор ратифицирован; документ о резидентстве в срок и по ст. 702; доходы не связаны
    с деятельностью ПУ нерезидента в РК; нерезидент является окончательным получателем (фактический владелец, не посредник, агент, номинальный держатель).
    treaty_extra_conditions_ok: п. 1 «Если иное не установлено международным договором» (sources/nk/st_0706.txt строка 2): дополнительное условие самого договора соблюдено (факт передаёт вызывающий).
    income_kind: None (вид 706 не уточнён, прежнее поведение), 'dividends', 'interest', 'royalty'; 'other': доход не из ст. 706 (услуги и т. п.), порядок ст. 705 п. 2
    без условия об окончательном получателе (full_exemption_allowed; связь с ПУ = исключение ст. 705 п. 1 пп. 3)).
    moment: 'payment' (выплата) или 'deduction' (отнесение невыплаченного дохода на вычеты): по п. 1 на вычеты относятся только вознаграждения и роялти, у дивидендов права при этом нет.
    via_intermediary: ст. 706 п. 2 (строки 9-16): вознаграждение окончательному получателю через посредника: договор с государством получателя применяется при одновременном
    пп. 1) данные в договоре (intermediary_contract_data) и пп. 2) документ о резидентстве получателя в срок и по ст. 702 (recipient_residency_doc_on_time, recipient_doc_valid);
    treaty_ratified здесь о договоре с государством получателя."""
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    if income_kind not in ART706_INCOME_KINDS:
        raise ValueError(f"income_kind={income_kind!r}: допустимы {ART706_INCOME_KINDS}")
    if moment not in ART706_MOMENTS:
        raise ValueError(f"moment={moment!r}: допустимы {ART706_MOMENTS}")
    if not treaty_extra_conditions_ok:
        return False
    if income_kind == 'other':
        # НК ст. 705 п. 1-2: условия об окончательном получателе нет; доход от услуг при ПУ исключён ст. 705 п. 1 пп. 3)
        group = 'services_with_registered_branch_or_pe' if income_linked_to_pe else 'other'
        return full_exemption_allowed(group, treaty_ratified, residency_doc_on_time, residency_doc_valid)
    if income_kind == 'dividends' and moment == 'deduction':
        return False    # НК ст. 706 п. 1: «отнесении невыплаченных доходов ... в виде вознаграждений и (или) роялти на вычеты»
    if via_intermediary and income_kind in (None, 'interest') and moment == 'payment':
        # НК ст. 706 п. 2: «При выплате дохода в виде вознаграждения окончательному получателю дохода через посредника»
        return treaty_ratified and intermediary_interest_ok(intermediary_contract_data, recipient_residency_doc_on_time, recipient_doc_valid)
    recipient_ok = final_recipient if text == 'rus' else not final_recipient
    return treaty_ratified and residency_doc_on_time and residency_doc_valid and not income_linked_to_pe and recipient_ok


def intermediary_interest_ok(contract_has_intermediary_and_recipient_data: bool, recipient_residency_doc_on_time: bool, recipient_doc_valid: bool = True) -> bool:
    """НК ст. 706 п. 2: вознаграждение окончательному получателю через посредника: освобождение или сниженная ставка по договору с государством резидентства получателя при: 1) в договоре указаны посредник,
    суммы выплат посреднику и по каждому получателю, данные и регистрационные номера обоих; 2) документ о резидентстве получателя в срок и по ст. 702."""
    return contract_has_intermediary_and_recipient_data and recipient_residency_doc_on_time and recipient_doc_valid


def excess_refund_deadline(last_remittance: date, limitation_years: int = 3) -> date:
    """НК ст. 706 п. 5 ч. 3, ст. 707 п. 4 ч. 3: документы представляются до истечения исковой давности со дня последнего перечисления удержанного налога в бюджет."""
    try:
        return last_remittance.replace(year=last_remittance.year + limitation_years)
    except ValueError:
        return last_remittance.replace(year=last_remittance.year + limitation_years, day=28)


EXCESS_REFUND_INCOME_KINDS = ('interest', 'depositary_dividends', 'dividends', 'royalty')


def excess_withheld_refund(withheld: float, treaty_tax: float, limitation_ok: bool = True, agent_remitted_to_budget: bool = True, documents_presented: bool = True,
                           last_remittance: Optional[date] = None, today: Optional[date] = None, limitation_years: int = 3,
                           residency_doc_for_period: bool = True, income_linked_to_pe: bool = False, final_recipient: bool = True, text: str = 'rus',
                           income_kind: str = 'interest', shift_to_workday: bool = True) -> float:
    """НК ст. 706 п. 5, ст. 707 п. 4: окончательный получатель вправе на возврат излишне удержанного налога, который производит агент (по договору-копии с посредником или по праву собственности на депозитарные
    расписки и документу о резидентстве за период), до истечения исковой давности со дня последнего перечисления налога, если иное не установлено договором. Возвращает сумму возврата.
    Условия права: агент перечислил удержанный налог в бюджет (ст. 706 п. 5 ч. 1, ст. 707 п. 4 ч. 1); представлены документы части второй (ст. 706 п. 5 пп. 1), 2): договор с посредником и
    документ о резидентстве; ст. 707 п. 4 пп. 1), 2): копия документа о праве собственности на депозитарные расписки и документ о резидентстве); срок: если заданы last_remittance и today,
    считается от даты последнего перечисления (excess_refund_deadline), иначе limitation_ok.
    shift_to_workday=True: последний день срока, пришедшийся на нерабочий день, переносится на ближайший рабочий (НК ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt строка 7;
    nk.core.calendar.next_workday); False: без переноса (спор о переносе для сроков, не являющихся сроком исполнения налогового обязательства, Р3.9-К22, решён владельцем 10.12.2026:
    перенос по закону «О правовых актах» ст. 14 п. 3 ч. 2 по умолчанию).
    residency_doc_for_period: документ о резидентстве за период начисления дохода (ст. 706 п. 5 пп. 2), ст. 707 п. 4 пп. 2), ст. 702 п. 3).
    income_linked_to_pe: доход связан с ПУ нерезидента в РК: договор к нему не применяется (ст. 706 п. 1 пп. 3)), возврата нет.
    final_recipient, text: право у «окончательного получателя дохода» (ст. 706 п. 5, ст. 707 п. 4; определение ст. 706 п. 1 ч. 2); text как у article706_conditions
    (развилка Р3.4-10: 'rus' по умолчанию, 'kaz' обратное условие).
    income_kind: 'interest' (вознаграждение, ст. 706 п. 5) или 'depositary_dividends' (дивиденды по акциям - базовому активу депозитарных расписок, ст. 707 п. 4):
    возврат производит агент; 'dividends', 'royalty': возврата через агента по этим нормам нет (0; возврат из бюджета по заявлению нерезидента, ст. 65 п. 8 пп. 3))."""
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    if income_kind not in EXCESS_REFUND_INCOME_KINDS:
        raise ValueError(f"income_kind={income_kind!r}: допустимы {EXCESS_REFUND_INCOME_KINDS}")
    if last_remittance is not None and today is not None:
        deadline = excess_refund_deadline(last_remittance, limitation_years)
        if shift_to_workday:
            from nk.core.calendar import next_workday
            deadline = next_workday(deadline)
        limitation_ok = today <= deadline
    if not (limitation_ok and agent_remitted_to_budget and documents_presented):
        return 0.0
    recipient_ok = final_recipient if text == 'rus' else not final_recipient
    if income_kind not in ('interest', 'depositary_dividends') or income_linked_to_pe or not residency_doc_for_period or not recipient_ok:
        return 0.0
    return max(withheld - treaty_tax, 0.0)


def additional_calculation_credit(excess_refunded: float) -> float:
    """НК ст. 706 п. 6, ст. 707 п. 5: после возврата агент вправе представить дополнительный расчёт на сумму уменьшения за период удержания; излишне уплаченное зачитывается агенту (общий порядок зачёта)."""
    return max(excess_refunded, 0.0)


# --- ст. 707 ---
def depositary_receipts_reduced_rate_ok(holders_list_present: bool, list_compiled_by_allowed: bool, residency_doc_on_time: bool, residency_doc_valid: bool = True) -> bool:
    """НК ст. 707 п. 1: дивиденды по акциям, являющимся базовым активом депозитарных расписок, окончательному получателю через номинального держателя: сниженная ставка договора при одновременном
    наличии: списка держателей (составляют центральный депозитарий либо иная организация с правом депозитарной деятельности в иностранном государстве, по составу договора с эмитентом); документа
    о резидентстве получателя в срок ст. 705 п. 3 и по ст. 702."""
    return holders_list_present and list_compiled_by_allowed and residency_doc_on_time and residency_doc_valid
