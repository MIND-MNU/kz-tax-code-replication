"""НДС: зачёт (НК ст. 480-484): условия и документы, дата, не относимый в зачёт, исключение, корректировка."""
from datetime import date

from nk.core.tri import UNKNOWN, and3, or3

MRP = 4325
CASH_LIMIT_MRP = 1000        # ст. 482 п. 2 пп. 3)
AGRI_ZERO_REDUCTION = 0.80   # ст. 484 п. 5 ч. 2


# --- ст. 480 ---
DOC_KINDS_6 = {'invoice', 'ticket', 'air_travel_document', 'media_invoice', 'state_reserve_invoice'}     # п. 6 пп. 1)-4)
DOC_KINDS_7 = {'customs_declaration', 'import_statement', 'nonresident_services_invoice', 'nonresident_services_declaration', 'tax_register'}   # п. 7 пп. 1)-3)
INVOICE_KINDS = {'invoice', 'media_invoice', 'state_reserve_invoice', 'nonresident_services_invoice'}   # счета-фактуры (п. 8: отметка только по электронному)


def credit_allowed_basic(vat_in_document: float, buyer_registered_payer: bool, used_for_taxable_turnover: bool,
                         document_kind: str, supplier_payer_at_issue: bool = True, supplier_tin_shown: bool = True,
                         marked_in_e_system: bool = True, media_vat_received_in_period: float | None = None,
                         register_confirmed: bool = True, owned_at_registration: bool = True,
                         reorganization_new_entity: bool = False, special_issuer: bool = False, special_reading: str = 'B',
                         electronic_invoice: bool = True, vat_paid_limit: float | None = None, no_telecom_location: bool = True,
                         register_goods_before_registration: bool = True, special_invoice_requirements_met: bool = True) -> float:
    """НК ст. 480 п. 1, 6, 8: зачёт суммы НДС из документа, если получатель зарегистрированный плательщик, товар, работа, услуга
    используются в облагаемом обороте, документ по п. 6 (с выделенным НДС и ИНН поставщика, поставщик плательщик на дату выписки)
    или п. 7, и сделана отметка в системе электронных счетов-фактур (п. 8) до декларации.
    п. 6 пп. 3) (СМИ): зачёт только в части, приходящейся на стоимость изданий, полученных в отчётном периоде (media_vat_received_in_period;
    подписка на будущие периоды не зачитывается). п. 7 пп. 3) (налоговый регистр при постановке на учёт): сумма подтверждена по п. 6 или
    п. 7 пп. 1) (register_confirmed), товары в собственности на дату постановки (owned_at_registration); не применяется к товарам, полученным
    вновь созданным юридическим лицом в результате реорганизации (reorganization_new_entity).
    Развилка Р-14: счёт-фактура экспедитора (ст. 494) или комиссионера (ст. 495), не являющегося плательщиком НДС (special_issuer): 'A' специальные
    ст. 494 п. 4, 495 п. 6 дают клиенту, комитенту, покупателю зачёт; 'B' (по умолчанию, прежнее поведение) общее ст. 480 п. 6 пп. 1): поставщик
    плательщик на дату выписки, иначе зачёта нет. Пример: перевозка 1 000 000 + НДС 160 000 через экспедитора-неплательщика: A 160 000, B 0.
    П. 8 (Е4-13 п. 3): отметка в системе электронных счетов-фактур нужна только «по счету-фактуре, полученному в электронной форме»
    (electronic_invoice; счёт-фактура нерезидента по п. 7 пп. 2) выписывается только в электронной форме); для деклараций на товары, заявлений о ввозе,
    налогового регистра, билетов и документов о проезде отметка не требуется.
    П. 6: условие «являющимся плательщиком налога на добавленную стоимость на дату выписки» есть только в пп. 1), 2) (sources/nk/st_0480.txt:8-9);
    для счёта-фактуры ведомства госрезерва (пп. 4)) supplier_payer_at_issue не требуется, ИНН поставщика (вводная часть п. 6) требуется.
    vat_paid_limit (по умолчанию None: предела нет, прежнее поведение): уплаченная сумма, сверх которой зачёта нет: п. 6 пп. 4) «не более суммы налога,
    уплаченного при поставке данных товаров в государственный материальный резерв»; п. 7 пп. 1) «не более суммы налога, уплаченного в бюджет Республики
    Казахстан и не подлежащего возврату» (import_credit); п. 7 пп. 2) счёт-фактура нерезидента: сумма должна быть отражена в платёжном документе, декларация:
    «не более суммы налога, отраженной в платежном документе» (nonresident_services_credit).
    П. 7 пп. 2) ч. 2 (st_0480.txt:21): декларация по НДС основание только у плательщиков без сетей телекоммуникаций общего пользования (no_telecom_location=True
    по умолчанию; False: 0.0). П. 7 пп. 3) (st_0480.txt:23): налоговый регистр только по товарам, приобретённым до даты постановки
    (register_goods_before_registration=False для работ, услуг и товаров после постановки: 0.0).
    Ст. 494 п. 4 (развилка Р-14, вариант 'A'): основание только счёт-фактура экспедитора, «выписанный в соответствии с указанными требованиями» п. 1-3
    (special_invoice_requirements_met=False: 0.0)."""
    if special_reading not in ('A', 'B'):
        raise ValueError(special_reading)
    if special_issuer and special_reading == 'A':
        if not special_invoice_requirements_met:
            return 0.0
        supplier_payer_at_issue = True
    mark_needed = document_kind in INVOICE_KINDS and (electronic_invoice or document_kind == 'nonresident_services_invoice')
    if not (buyer_registered_payer and used_for_taxable_turnover and (marked_in_e_system or not mark_needed)):
        return 0.0
    if document_kind in DOC_KINDS_6:
        if not supplier_tin_shown:
            return 0.0
        if not supplier_payer_at_issue and document_kind != 'state_reserve_invoice':
            return 0.0
        if document_kind == 'media_invoice' and media_vat_received_in_period is not None:
            return min(vat_in_document, max(media_vat_received_in_period, 0.0))
        if document_kind == 'state_reserve_invoice' and vat_paid_limit is not None:
            return min(vat_in_document, max(vat_paid_limit, 0.0))              # п. 6 пп. 4)
        return vat_in_document
    if document_kind == 'tax_register':
        return vat_in_document if (register_confirmed and owned_at_registration and not reorganization_new_entity
                                   and register_goods_before_registration) else 0.0
    if document_kind == 'nonresident_services_declaration' and not no_telecom_location:
        return 0.0
    if document_kind in DOC_KINDS_7:
        if vat_paid_limit is None:
            return vat_in_document
        if document_kind in ('customs_declaration', 'import_statement'):
            return import_credit(vat_in_document, max(vat_paid_limit, 0.0))
        return nonresident_services_credit(vat_in_document, max(vat_paid_limit, 0.0))
    return 0.0


def credit_allowed_basic_3vl(vat_in_document: float, buyer_registered_payer=UNKNOWN, used_for_taxable_turnover=UNKNOWN, document_kind: str = 'invoice',
                             supplier_payer_at_issue=UNKNOWN, supplier_tin_shown=UNKNOWN, marked_in_e_system=UNKNOWN, electronic_invoice=UNKNOWN,
                             media_vat_received_in_period=UNKNOWN, register_confirmed=UNKNOWN, owned_at_registration=UNKNOWN,
                             reorganization_new_entity=UNKNOWN):
    """НК ст. 480 п. 1, 6, 7, 8 (М-1): зачёт НДС при условиях, часть которых может быть не задана. Условия п. 1 (получатель плательщик, облагаемый оборот): И.
    П. 8: отметка в системе нужна только по счёту-фактуре, полученному в электронной форме (electronic_invoice; счёт-фактура нерезидента п. 7 пп. 2)
    всегда электронный); для деклараций, заявлений, регистра, билетов отметка не нужна. Документ п. 6 (поставщик плательщик на дату выписки И ИНН
    поставщика): И. П. 6 пп. 3) (media_invoice): зачёт «в части, приходящейся на стоимость полученных в отчетном налоговом периоде» изданий:
    min(vat_in_document, media_vat_received_in_period), не задано: UNKNOWN. П. 7 пп. 3) (tax_register): сумма подтверждена И товары в собственности на
    дату постановки на учёт И не вновь созданное при реорганизации лицо. Установленное «нет» по любому условию даёт 0.0 даже при неизвестных остальных;
    все «да»: сумма; иначе UNKNOWN (Е4-13)."""
    def neg(x):
        return UNKNOWN if (x is UNKNOWN or x is None) else (not x)

    if document_kind not in DOC_KINDS_6 and document_kind not in DOC_KINDS_7:
        return 0.0
    if document_kind == 'nonresident_services_invoice':
        electronic_invoice = True
    mark_ok = or3(neg(electronic_invoice), marked_in_e_system) if document_kind in INVOICE_KINDS else True
    base = and3(buyer_registered_payer, used_for_taxable_turnover, mark_ok)
    if document_kind in DOC_KINDS_6:
        base = and3(base, supplier_payer_at_issue, supplier_tin_shown)
    if document_kind == 'tax_register':
        base = and3(base, register_confirmed, owned_at_registration, neg(reorganization_new_entity))
    if base is False:
        return 0.0
    if base is UNKNOWN:
        return UNKNOWN
    if document_kind == 'media_invoice':
        if media_vat_received_in_period is UNKNOWN or media_vat_received_in_period is None:
            return UNKNOWN
        return min(vat_in_document, max(media_vat_received_in_period, 0.0))
    return vat_in_document


def import_credit(vat_per_declaration: float, vat_paid_not_refundable: float) -> float:
    """НК ст. 480 п. 7 пп. 1): по импорту не более суммы налога, уплаченного в бюджет РК и не подлежащего возврату."""
    return min(vat_per_declaration, vat_paid_not_refundable)


def nonresident_services_credit(vat_in_document: float, vat_paid: float) -> float:
    """НК ст. 480 п. 7 пп. 2): услуги нерезидента: сумма не более налога, отражённого в платёжном документе об уплате."""
    return min(vat_in_document, vat_paid)


def state_reserve_vat(goods_value: float, rate: float, vat_paid_on_supply_to_reserve: float) -> float:
    """НК ст. 480 п. 6 пп. 4): НДС = СВТ x СтНДС / (100% + СтНДС), не более налога, уплаченного при поставке в резерв."""
    return min(goods_value * rate / (1 + rate), vat_paid_on_supply_to_reserve)


def credit_single_basis(basis_dates: list[date]) -> date:
    """НК ст. 480 п. 9: несколько оснований: зачёт однократно по наиболее раннему основанию."""
    return min(basis_dates)


def liquidation_credit_reduction(excess_vat: float) -> float:
    """НК ст. 480 п. 4: при снятии с учёта зачёт уменьшается на превышение НДС (по пп. 3) ч. 1 п. 1 ст. 449)."""
    return max(excess_vat, 0.0)


# --- ст. 481: период отнесения в зачёт ---
def credit_period_date(kind: str, receipt: date | None = None, release: date | None = None, payment: date | None = None,
                       invoice_issue: date | None = None, registration: date | None = None, additional_invoice: date | None = None,
                       import_period_end: date | None = None, annulled_invoice_credit: date | None = None,
                       annulled_turnover: date | None = None, corrected_turnover: date | None = None, buyer_turnover: bool = True,
                       annulled_additional_invoice: date | None = None, passenger_car_fixed_asset: bool = False,
                       reading_178: str = 'B') -> date | None:
    """НК ст. 481: дата, по которой определяется налоговый период зачёта. kind: 'domestic' (дата получения, п. 1);
    'import_non_eaeu' (дата выпуска товара, п. 2 пп. 1)); 'import_eaeu' (дата платежа в бюджет, но не ранее 20 числа месяца,
    следующего за налоговым периодом, п. 2 пп. 2)); 'nonresident_services' (дата выписки электронного счёта-фактуры, п. 3);
    'no_telecom' (дата платежа в бюджет, п. 3 ч. 2); 'registration' (дата постановки на учёт, п. 4);
    'additional_invoice' (дата выписки дополнительного счёта-фактуры, п. 5).
    П. 1 ч. 2 (sources/nk/st_0481.txt:3): исправленный счёт-фактура (annulled_invoice_credit: дата, по которой учтён налог по аннулированному счёту):
    налог в периоде аннулированного счёта, кроме случая, когда даты оборота в аннулированном (annulled_turnover) и исправленном (corrected_turnover)
    счетах отличаются и приходятся на разные налоговые периоды (nk/nds/payment.py::tax_period): тогда общее правило.
    П. 3 (st_0481.txt:9): работы, услуги нерезидента не оборот покупателя (buyer_turnover=False, виды 'nonresident_services' и 'no_telecom'; развилка Р3.9-К454 о круге плательщиков решается
    вызывающим, как в nk/nds/turnover.py::nonresident_purchase_turnover): зачёта по п. 3 нет, None.
    П. 5 ч. 2 (st_0481.txt:12): дополнительный счёт по ст. 499 п. 1 ч. 3 (annulled_additional_invoice: дата выписки аннулированного дополнительного счёта):
    налог в периоде аннулированного.
    Ст. 832 (sources/nk/st_0832.txt:2): легковой автомобиль, учтённый основным средством (passenger_car_fixed_asset), полученный с 01.01.2026: зачёт «в 2026
    году» (nk/transition.py::vat_credit_car, развилка Р3.9-178, reading_178 'B' по умолчанию как там): автомобиль после 2026 года по 'B' даёт 31.12.2026
    (норма не называет день 2026 года; взят последний, допущение), по 'A' общие правила.
    I11b: учитывается и дата выписки счёта-фактуры (invoice_issue) по автомобилю: получение 01.01.2027, выписка 30.12.2026: 30.12.2026 при обоих
    прочтениях (было 01.01.2027 по 'A'); получение в 2025 году, выписка в 2026 году: дата выписки (было дата получения 2025 года)."""
    if kind == 'domestic':
        if reading_178 not in ('A', 'B'):
            raise ValueError(reading_178)
        if passenger_car_fixed_asset and receipt is not None and receipt.year != 2026:
            # I11b (возврат аудитора, Р3.9-178): ст. 832 (sources/nk/st_0832.txt:2) «если дата получения легкового автомобиля ... или дата выписки
            # счета-фактуры по его приобретению приходится на период с 1 января 2026 года»: проверяются обе даты (было: только дата получения)
            from nk.transition import vat_credit_car
            dates = [d for d in (receipt, invoice_issue) if d is not None and vat_credit_car(d, 2026, reading_178)]
            if dates:
                in_2026 = [d for d in dates if d.year == 2026]
                # дата из нормы в 2026 году: по ней; ни одной (только вариант Б, обе даты после 2026 года): 31.12.2026, IV квартал (норма день
                # 2026 года не называет, допущение модели, docs/v5/yadro/i4b.md)
                return min(in_2026) if in_2026 else date(2026, 12, 31)
        if annulled_invoice_credit is not None:
            from nk.nds.payment import tax_period
            if not (annulled_turnover is not None and corrected_turnover is not None and annulled_turnover != corrected_turnover
                    and tax_period(annulled_turnover) != tax_period(corrected_turnover)):
                return annulled_invoice_credit
        return receipt
    if kind == 'import_non_eaeu':
        return release
    if kind == 'import_eaeu':
        y, m = import_period_end.year, import_period_end.month + 1
        if m == 13:
            y, m = y + 1, 1
        return max(payment, date(y, m, 20))
    if kind == 'nonresident_services':
        return invoice_issue if buyer_turnover else None
    if kind == 'no_telecom':
        return payment if buyer_turnover else None
    if kind == 'registration':
        return registration
    if kind == 'additional_invoice':
        return annulled_additional_invoice if annulled_additional_invoice is not None else additional_invoice
    raise ValueError(kind)


# --- ст. 482: не относимый в зачёт ---
def not_credited_reasons(used_for_exempt_with_separate_accounting: bool = False, invoice_defects: bool = False,
                         no_digital_signature: bool = False, paper_invoice_violation: bool = False,
                         cash_payment: float = 0.0, liquidation_fund: bool = False, autonomous_education_target_contribution: bool = False,
                         commission_agent_for_principal: bool = False, forwarder_for_client: bool = False, mrp: int = MRP) -> list[str]:
    """НК ст. 482 п. 2 пп. 1)-5), п. 3 пп. 1)-2): причины, по которым НДС не относится в зачёт (пустой список: нет таких причин).
    Наличный расчёт: с НДС более 1000 МРП на дату платежа (пп. 3))."""
    r = []
    if used_for_exempt_with_separate_accounting: r.append('2.1')
    if invoice_defects or no_digital_signature or paper_invoice_violation: r.append('2.2')
    if cash_payment > CASH_LIMIT_MRP * mrp: r.append('2.3')
    if liquidation_fund: r.append('2.4')
    if autonomous_education_target_contribution: r.append('2.5')
    if commission_agent_for_principal: r.append('3.1')
    if forwarder_for_client: r.append('3.2')
    return r


def not_credited_reasons_3vl(used_for_exempt_with_separate_accounting=UNKNOWN, invoice_defects=UNKNOWN, no_digital_signature=UNKNOWN,
                             paper_invoice_violation=UNKNOWN, cash_payment=UNKNOWN, liquidation_fund=UNKNOWN,
                             autonomous_education_target_contribution=UNKNOWN, commission_agent_for_principal=UNKNOWN,
                             forwarder_for_client=UNKNOWN, mrp: int = MRP):
    """НК ст. 482 п. 2 пп. 1)-5), п. 3 пп. 1)-2) (М-1): причины, по которым НДС не относится в зачёт, с тремя значениями. Возвращает пару
    (установлены, неясны): списки номеров причин ('2.1' ... '3.2'), которые точно есть, и которые не определены из-за незаданного факта. Пустые оба списка:
    причин нет. Наличный расчёт (пп. 3)): сумма с НДС более 1000 МРП; сумма не задана: причина неясна."""
    facts = [('2.1', used_for_exempt_with_separate_accounting), ('2.2', or3(invoice_defects, no_digital_signature, paper_invoice_violation)),
             ('2.3', UNKNOWN if cash_payment is UNKNOWN or cash_payment is None else cash_payment > CASH_LIMIT_MRP * mrp),
             ('2.4', liquidation_fund), ('2.5', autonomous_education_target_contribution),
             ('3.1', commission_agent_for_principal), ('3.2', forwarder_for_client)]
    est = [k for k, v in facts if v is True]
    unk = [k for k, v in facts if v is UNKNOWN or v is None]
    return est, unk


# --- ст. 483: исключение ---
EXCLUSION_CASES = {1: 'fictitious_transaction_court', 2: 'void_transaction_court', 3: 'amount_error_in_document', 4: 'fictitious_company_court'}


def exclusion_period(original_period: tuple[int, int]) -> tuple[int, int]:
    """НК ст. 483 п. 2: исключение в том периоде, в декларации за который налог признан относимым в зачёт."""
    return original_period


def exclusion_applies(case: int, court_established_actual_receipt: bool = False, credit_previously_recognized: bool = True,
                      established_by_act: bool = True, issuer_private_business: bool = True, without_actual_performance: bool = True,
                      court_decision_in_force: bool = True, amount_erroneous: bool = True, head_not_involved: bool = True) -> bool:
    """НК ст. 483 п. 1 пп. 1)-4). Пп. 4) (сделки без фактического выполнения юридическим лицом, к регистрации которого руководитель или
    учредитель не причастен) не применяется к сделкам, по которым судом установлено фактическое получение товаров, работ, услуг.
    Условия нормы (sources/nk/st_0483.txt:2-6), по умолчанию выполнены (прежнее поведение); невыполненное даёт False:
    вводная часть п. 1: НДС «ранее признанный ... относимый в зачет» (credit_previously_recognized);
    пп. 1): признано судом или постановлением органа уголовного преследования о прекращении по нереабилитирующим основаниям (established_by_act),
    выписку совершил субъект частного предпринимательства (issuer_private_business) без фактического выполнения (without_actual_performance);
    пп. 2): решение суда о недействительности сделки вступило в законную силу (court_decision_in_force);
    пп. 3): в документе есть ошибочно отражённая сумма (amount_erroneous); исключается только она, размер считает вызывающий;
    пп. 4): без фактического выполнения (without_actual_performance), руководитель или учредитель не причастен (head_not_involved), установлено решением
    суда, вступившим в законную силу (court_decision_in_force).
    Период исключения (ст. 483 п. 2) даёт exclusion_period."""
    if case not in EXCLUSION_CASES:
        raise ValueError(case)
    if not credit_previously_recognized:
        return False
    if case == 1:
        return established_by_act and issuer_private_business and without_actual_performance
    if case == 2:
        return court_decision_in_force
    if case == 3:
        return amount_erroneous
    if court_established_actual_receipt:
        return False
    return without_actual_performance and head_not_involved and court_decision_in_force


def exclusion_applies_3vl(case: int, court_established_actual_receipt=UNKNOWN):
    """НК ст. 483 п. 1 пп. 1)-4) (М-1). Для пп. 1)-3) исключение есть всегда. Для пп. 4) оно зависит от того, установил ли суд
    фактическое получение товаров, работ, услуг: True: исключения нет (False); False: есть (True); UNKNOWN: UNKNOWN."""
    if case not in EXCLUSION_CASES:
        raise ValueError(case)
    if case != 4:
        return True
    if court_established_actual_receipt is UNKNOWN or court_established_actual_receipt is None:
        return UNKNOWN
    return not court_established_actual_receipt


# --- ст. 484: корректировка ---
REDUCTION_CASES = {1: 'not_taxable_use', 2: 'spoilage_loss', 3: 'monopoly_excess_loss', 4: 'charter_capital_contribution', 5: 'subsoil_in_kind',
                   6: 'turnover_adjustment_464', 7: 'agri_zero_rate'}


def credit_adjustment_goods(book_value: float, rate: float = 0.16) -> float:
    """НК ст. 484 п. 5 ч. 1: пп. 1)-5): ставка на дату корректировки x балансовая стоимость без переоценки и обесценения."""
    return book_value * rate


READINGS_484_PROCESSOR = ('A', 'B')     # развилка Р4.1.1-1 (docs/v4/razvilki.md)


def credit_adjustment_agri_zero(credit_taken: float, processed_into_other_product: bool = False, reading_484_processor: str = 'A',
                                sub_453: int | None = None) -> float:
    """НК ст. 484 п. 5 ч. 2: пп. 7): уменьшение на 80% зачёта по сельхозпродукции, рыбоводству, промыслу, используемым по нулевой ставке.
    Развилка Р4.1.1-1: продукция переработана в другой продукт, который реализуется по нулевой ставке (зерно в муку на экспорт,
    processed_into_other_product=True): reading_484_processor 'A' (по умолчанию, как nk/applied/zerno/vat_chain.py::Chain) уменьшение есть, 'B' только
    при реализации самой сельхозпродукции по нулевой ставке: 0.0; иное значение ValueError.
    Ст. 484 п. 7: в случаях ст. 453, кроме пп. 1) и 6) (sub_453, например 18) вывоз в ЕАЭС в пределах одного юрлица), корректировки нет: 0.0.
    Период корректировки (ст. 484 п. 4 ч. 1: период, когда продукция использована в обороте по нулевой ставке) даёт adjustment_period(7, ...)."""
    if reading_484_processor not in READINGS_484_PROCESSOR:
        raise ValueError(f'reading_484_processor={reading_484_processor!r}: допустимо {READINGS_484_PROCESSOR}')
    if processed_into_other_product and reading_484_processor == 'B':
        return 0.0
    if sub_453 is not None and not adjustment_applies_for_art_453(sub_453):
        return 0.0
    return AGRI_ZERO_REDUCTION * credit_taken


def credit_adjustment_land(credit_taken: float, area_exempt: float, area_total: float, text: str = 'rus', exempt_476: bool = True,
                           exception_476_p2: int | None = None, separate_accounting_489: bool = True, sub_453: int | None = None) -> float:
    """НК ст. 484 п. 6: НДСкорр = НДСовз x Sзем / Sобщ при передаче права на часть делимого участка, освобождаемого по ст. 476.
    Развилка Р3.4-9 (Б3-45, Н3.4-28): text='rus' (по умолчанию) формула по русскому тексту; text='kaz' формула дословно по казахскому («ҚҚСтүз = ҚҚСеж / Sжер х Sжал», sources/nk2025_kaz.txt строка 8471): делится на площадь освобождаемого участка и умножается на общую (явная ошибка набора, результат больше зачтённого НДС при Sзем меньше Sобщ).
    П. 6 говорит о «части делимого земельного участка» (sources/nk/st_0484.txt:23): Sзем должна быть больше 0 и меньше Sобщ, иначе ValueError (весь участок:
    корректировка по общему правилу п. 2 пп. 1), п. 5, не по п. 6).
    Корректировки по п. 6 нет (0.0), если оборот не освобождён по ст. 476 (exempt_476=False) или подпадает под исключение ст. 476 п. 2 пп. 1)-3)
    (exception_476_p2: 1 платная автостоянка, 2 нежилая часть жилого здания, 3 облагаемое жилое здание; иное значение ValueError), если по обороту нет
    раздельного учёта по ст. 489 (separate_accounting_489=False: пропорциональный метод ст. 487, 488), и в случаях ст. 453, кроме пп. 1) и 6)
    (sub_453, ст. 484 п. 7, adjustment_applies_for_art_453)."""
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    if exception_476_p2 is not None and exception_476_p2 not in (1, 2, 3):
        raise ValueError(f'exception_476_p2={exception_476_p2!r}: допустимо 1, 2, 3 (ст. 476 п. 2 пп. 1)-3))')
    if not (area_total > 0 and 0 < area_exempt < area_total):
        raise ValueError(f'ст. 484 п. 6: часть участка: нужно 0 < Sзем ({area_exempt}) < Sобщ ({area_total})')
    if not exempt_476 or exception_476_p2 is not None or not separate_accounting_489:
        return 0.0
    if sub_453 is not None and not adjustment_applies_for_art_453(sub_453):
        return 0.0
    if text == 'kaz':
        return credit_taken / area_exempt * area_total
    return credit_taken * area_exempt / area_total


def spoilage_adjustment_applies(emergency_confirmed: bool = False, martial_emergency_victim_doc: bool = False,
                                documents_ok: bool = True, within_natural_loss_norm: bool = False,
                                compensation_received: bool = False) -> bool:
    """НК ст. 484 п. 2 пп. 2): при порче, утрате корректировка есть, кроме чрезвычайной ситуации с подтверждением органа гражданской защиты
    и чрезвычайного положения с копией постановления о признании потерпевшим, при наличии подтверждающих документов и налогового регистра.
    Потеря в пределах норм естественной убыли утратой не является (within_natural_loss_norm): корректировки нет. По товарам, по которым при
    чрезвычайном положении получены деньги на возмещение имущественного вреда по решению комиссии (compensation_received), исключение
    части третьей не действует и уменьшение производится (для чрезвычайной ситуации такой оговорки нет)."""
    if within_natural_loss_norm:
        return False
    if emergency_confirmed and documents_ok:
        return False
    if martial_emergency_victim_doc and documents_ok and not compensation_received:
        return False
    return True


def spoilage_adjustment_applies_3vl(emergency_confirmed=UNKNOWN, martial_emergency_victim_doc=UNKNOWN, documents_ok=UNKNOWN,
                                    within_natural_loss_norm=UNKNOWN, compensation_received=UNKNOWN):
    """НК ст. 484 п. 2 пп. 2) (М-1): то же, что spoilage_adjustment_applies, но каждый факт может быть UNKNOWN.
    Корректировки нет, если потеря в пределах убыли, ИЛИ (чрезвычайная ситуация подтверждена И документы в порядке), ИЛИ (чрезвычайное
    положение с документом потерпевшего И документы в порядке И возмещение не получено). Возвращает True, False или UNKNOWN."""
    def not3(x):
        return UNKNOWN if x is UNKNOWN or x is None else (not x)
    no_adjustment = or3(within_natural_loss_norm,
                        and3(emergency_confirmed, documents_ok),
                        and3(martial_emergency_victim_doc, documents_ok, not3(compensation_received)))
    return UNKNOWN if no_adjustment is UNKNOWN else (not no_adjustment)


def adjustment_applies_for_art_453(sub_453: int) -> bool:
    """НК ст. 484 п. 7: корректировка не производится в случаях ст. 453, кроме пп. 1) и 6) ст. 453."""
    return sub_453 in (1, 6)


def adjusted_credit(credit: float, increase: float = 0.0, decrease: float = 0.0, exclusion: float = 0.0) -> float:
    """НК ст. 480 п. 3, ст. 484 п. 8: зачёт с учётом исключения, увеличения и уменьшения, может быть отрицательным."""
    return credit - exclusion + increase - decrease


def business_trip_credit(vat_in_document: float, expense_recognized_art_260: bool, invoice_ok_480_6_1_2: bool, buyer_registered_payer: bool = True) -> float:
    """НК ст. 480 п. 2: услуги, полученные физлицом (работником в командировке), расходы по которым признаны расходами плательщика НДС и отнесены на вычеты
    как компенсации по ст. 260: право на зачёт при соблюдении п. 6 пп. 1), 2) (счёт-фактура или проездной документ с выделенным НДС)."""
    return vat_in_document if (buyer_registered_payer and expense_recognized_art_260 and invoice_ok_480_6_1_2) else 0.0


def rail_free_passenger_credit(vat_in_document: float, conditions_480_1_met: bool) -> float:
    """НК ст. 480 п. 5: НДС по товарам, работам, услугам Национального оператора инфраструктуры для железнодорожного перевозчика пассажиров на
    безвозмездной основе (в том числе с коэффициентом 0 к тарифу) относится в зачёт при соблюдении условий п. 1."""
    return vat_in_document if conditions_480_1_met else 0.0


def reduction_applies(case: int, exempt_use_under_proportional_method: bool = False) -> bool:
    """НК ст. 484 п. 2 пп. 1)-7): случаи уменьшения зачёта. Пп. 1) (использование не в облагаемом обороте) не применяется, если необлагаемый оборот учтён
    пропорциональным методом (ст. 487, 488)."""
    if case not in REDUCTION_CASES:
        raise ValueError(case)
    if case == 1 and exempt_use_under_proportional_method:
        return False
    return True


def adjustment_period(case: int, event_period: tuple[int, int], period_art_481_p5: tuple[int, int] | None = None) -> tuple[int, int]:
    """НК ст. 484 п. 4: корректировка в периоде наступления случаев (пп. 1)-5), 7) п. 2 и п. 3); по пп. 6) п. 2 (ст. 464 п. 2) в периоде по ст. 481 п. 5
    (дата выписки дополнительного счёта-фактуры)."""
    if case == 6 and period_art_481_p5 is not None:
        return period_art_481_p5
    return event_period


# --- М-1, часть 20: «неизвестно» для ст. 481, 484 п. 2 ---
def credit_period_date_3vl(kind, receipt=UNKNOWN, release=UNKNOWN, payment=UNKNOWN, invoice_issue=UNKNOWN, registration=UNKNOWN,
                           additional_invoice=UNKNOWN, import_period_end=UNKNOWN):
    """НК ст. 481 (М-1): то же, что credit_period_date, но дата, которая нужна для вида kind, может быть UNKNOWN или None: тогда UNKNOWN.
    Для 'import_eaeu' нужны обе даты: платежа и конца налогового периода импорта (ст. 481 п. 2 пп. 2))."""
    if kind == 'import_eaeu':
        if any(x is UNKNOWN or x is None for x in (payment, import_period_end)):
            return UNKNOWN
        return credit_period_date(kind, payment=payment, import_period_end=import_period_end)
    needed = {'domestic': receipt, 'import_non_eaeu': release, 'nonresident_services': invoice_issue, 'no_telecom': payment,
              'registration': registration, 'additional_invoice': additional_invoice}
    if kind not in needed:
        raise ValueError(kind)
    d = needed[kind]
    return UNKNOWN if (d is UNKNOWN or d is None) else d


def reduction_applies_3vl(case: int, exempt_use_under_proportional_method=UNKNOWN):
    """НК ст. 484 п. 2 пп. 1)-7) (М-1): то же, что reduction_applies. Только для пп. 1) важен факт пропорционального метода
    (ст. 487, 488): UNKNOWN даёт UNKNOWN; для остальных случаев True."""
    if case not in REDUCTION_CASES:
        raise ValueError(case)
    if case != 1:
        return True
    if exempt_use_under_proportional_method is UNKNOWN or exempt_use_under_proportional_method is None:
        return UNKNOWN
    return not exempt_use_under_proportional_method


def business_trip_credit_3vl(vat_in_document: float, expense_recognized_art_260=None, invoice_ok_480_6_1_2=None, buyer_registered_payer=None):
    """НК ст. 480 п. 2 (М-1 часть 33, исполнитель 5): сумма зачёта или UNKNOWN. Регистрация покупателя плательщиком НДС (business_trip_credit подставляет «да»),
    признание расходов по ст. 260 и документ по п. 6 пп. 1), 2) не подставляются: None или UNKNOWN значит не задан. Одно известное невыполненное условие даёт 0
    при любых остальных; нулевой НДС в документе даёт 0 (nk/core/tri.py::by_cases3)."""
    from nk.core.tri import by_cases3
    tb = (True, False)
    return by_cases3(business_trip_credit, {'expense_recognized_art_260': tb, 'invoice_ok_480_6_1_2': tb, 'buyer_registered_payer': tb},
                     vat_in_document=vat_in_document, expense_recognized_art_260=expense_recognized_art_260, invoice_ok_480_6_1_2=invoice_ok_480_6_1_2,
                     buyer_registered_payer=buyer_registered_payer)
