"""Тематическая проверка и прочие виды проверки (НК ст. 156 и далее, глава 15). Основания и виды: nk/admin/audit_basis.py; сроки: nk/admin/audit_terms.py."""
from datetime import date
from typing import Optional

THEMATIC_TOPICS_COUNT = 35      # ст. 156 п. 2 пп. 1)-35)
VAT_EXCESS_TOPIC = 21           # пп. 21) достоверность сумм превышения НДС


def thematic_topic_valid(number: int) -> bool:
    """НК ст. 156 п. 2: вопросы тематической проверки: пп. 1)-35) (исполнение обязательства по отдельным налогам, социальные платежи, счета-фактуры без фактического оборота, взаиморасчёты, накладные,
    международные договоры, возврат подоходного налога нерезиденту, иностранные деньги, маркировка, подакцизные, лицензия, регистрация, НДС и акциз по импорту из ЕАЭС, достоверность превышения НДС,
    фактическое совершение оборота, ЭСФ, расхождения камерального контроля, ККМ, платёжные устройства, мониторинг, жалоба, банки, разрешения и уведомления, трансфертное ценообразование, приостановление
    расходных операций по кассе). Проверка может проводиться одновременно по нескольким вопросам."""
    return 1 <= number <= THEMATIC_TOPICS_COUNT


def thematic_invoice_check_allowed(court_recognised_fictitious: bool, discrepancy_notice_sent: bool, notice_term_expired: bool) -> bool:
    """НК ст. 156 п. 3: налоговые органы не вправе проводить тематическую проверку действий по выписке счёта-фактуры, признанных судом осуществлёнными без фактического выполнения работ, оказания услуг,
    отгрузки товаров, до направления налогоплательщику уведомления о расхождениях по результатам камерального контроля и истечения срока его исполнения."""
    if not court_recognised_fictitious:
        return True
    return bool(discrepancy_notice_sent and notice_term_expired)


def vat_excess_verified_together(vat_refund_application_20_periods: bool = False, vat_refund_demand_in_return: bool = False) -> bool:
    """НК ст. 156 п. 5: тематическая проверка проводится одновременно по вопросам исполнения налогового обязательства по отдельным налогам и подтверждения достоверности сумм превышения НДС при назначении
    по: налоговому заявлению о возврате превышения НДС с рассрочкой на двадцать налоговых периодов равными долями (подтверждение достоверности сумм превышения); требованию о возврате превышения НДС,
    указанного в декларации (подтверждение достоверности предъявленных к возврату сумм)."""
    return bool(vat_refund_application_20_periods or vat_refund_demand_in_return)


def associations_may_join(targeted_at_specific_taxpayer: bool, associations_agree: bool) -> bool:
    """НК ст. 156 п. 4: по согласованию представители объединений субъектов частного предпринимательства могут быть привлечены к проверке, назначенной не в отношении конкретного налогоплательщика, и
    контролируют соблюдение прав налогоплательщика."""
    return bool(associations_agree and not targeted_at_specific_taxpayer)


# --- ст. 159-162 ---
COST_TOPICS = (7, 8, 9, 13, 15)     # ст. 161 п. 2 последняя часть: пп. 7), 8), 9), 13), 15) п. 2 ст. 156


def checked_parties(thematic_not_targeted: bool) -> list:
    """НК ст. 159 п. 1: участники проверки: должностные лица налогового органа, специалисты по предписанию, проверяемые лица (при тематической проверке, назначенной не в отношении конкретного
    налогоплательщика, - налогоплательщики на участке территории, в том числе государств ЕАЭС и других; иначе указанный в предписании налогоплательщик или налоговый агент)."""
    return ['должностные лица', 'специалисты', 'налогоплательщики на участке' if thematic_not_targeted else 'налогоплательщик из предписания']


def consortium_representative_checked() -> bool:
    """НК ст. 159 п. 3: проверка осуществляется также в отношении уполномоченного представителя участников простого товарищества (консорциума), ответственного за сводный учёт, для получения сведений о проверяемом."""
    return True


def indirect_method_right() -> bool:
    """НК ст. 160 п. 1 пп. 8): должностные лица вправе определять объекты налогообложения косвенным методом (порядок: nk/admin/audit_terms.py indirect_method_applies_to_individual, ст. 172, 173)."""
    return True


def unloading_costs_borne_by_taxpayer(topic: int) -> bool:
    """НК ст. 161 п. 2 последняя часть: при тематических проверках по вопросам пп. 7), 8), 9), 13), 15) п. 2 ст. 156 (накладные, остатки товаров ВТО, документы при вывозе в ЕАЭС, маркировка) расходы на
    разгрузку, погрузку, хранение возмещаются проверяемыми лицами."""
    return topic in COST_TOPICS


def prescription_delivery_deadline(issued: date, targeted: bool = True, is_workday=None) -> Optional[date]:
    """НК ст. 162 п. 2: предписание представляется в течение трёх рабочих дней, следующих за днём выписки (кроме тематических проверок не в отношении конкретного налогоплательщика). Выходными считаются только
    суббота и воскресенье (Р2-4-9)."""
    if not targeted:
        return None
    from datetime import timedelta
    d, k = issued, 0
    wd = is_workday or (lambda x: x.weekday() < 5)
    while k < 3:
        d += timedelta(days=1)
        if wd(d):
            k += 1
    return d


def audit_start_date(delivered: Optional[date], refusal_act: Optional[date]) -> Optional[date]:
    """НК ст. 162 п. 1, 4-6: датой начала проверки считается дата вручения предписания лично под роспись; при отказе в получении (видеофиксация, запись, акт с понятыми) - дата составления акта об отказе. Отказ
    не основание для отмены проверки и означает недопуск (кроме случая права отказать в доступе в помещения)."""
    return delivered if delivered else refusal_act


def audit_can_terminate(by_taxpayer_application: bool = False, criminal_case_closed_in_pretrial: bool = False) -> bool:
    """НК ст. 162 п. 7: в период проведения проверки не допускается её прекращение по налоговому заявлению налогоплательщика (налогового агента) и по прекращению уголовного дела, если проверка проводится в
    рамках досудебного расследования."""
    return not (by_taxpayer_application or criminal_case_closed_in_pretrial)


def audit_can_be_suspended_on_appeal(prescription_appealed: bool) -> bool:
    """НК ст. 162 п. 8: при обжаловании предписания в период проверки приостановление проверки не допускается."""
    return not prescription_appealed


# --- ст. 165, 167, 168 ---
def time_study_mandatory_items() -> list:
    """НК ст. 165 п. 2: обязательному обследованию при хронометражном обследовании подлежат: объекты обложения (с правом инвентаризации ТМЦ); наличие денег, денежных документов, бухгалтерских книг, отчётов,
    смет, ценных бумаг, расчётов, деклараций и иных документов по объекту; фискальный отчёт ККМ."""
    return ['объекты обложения', 'деньги и документы', 'фискальный отчёт ККМ']


def time_study_card_fields() -> list:
    """НК ст. 165 п. 3: хронометражно-наблюдательная карта на каждый объект и источник дохода содержит: идентификационные данные и вид деятельности; дату, время начала и окончания; место; стоимость
    реализуемых товаров, работ, услуг; данные по объекту; результаты обследования. Сводная таблица составляется ежедневно (п. 4), подписывается должностным лицом и налогоплательщиком (п. 5)."""
    return ['идентификационные данные и вид деятельности', 'дата и время', 'место объекта', 'стоимость реализуемого', 'данные по объекту', 'результаты']


def nonresident_refund_audit_deadline(application: date, is_workday=None) -> date:
    """НК ст. 167 п. 2: налоговый орган назначает тематическую проверку по заявлению нерезидента о возврате подоходного налога в течение десяти рабочих дней со дня получения заявления (суббота и
    воскресенье выходные: Р2-4-9). Проверяется налоговый агент за срок исковой давности (п. 1) по пп. 1)-4) п. 3: полнота исчисления и удержания, образование ПУ, учётная регистрация, достоверность данных."""
    from datetime import timedelta
    d, k = application, 0
    wd = is_workday or (lambda x: x.weekday() < 5)
    while k < 10:
        d += timedelta(days=1)
        if wd(d):
            k += 1
    return d


def may_refuse_access(prescription_shown: bool, credentials_shown: bool, officials_named_in_prescription: bool, special_pass_needed: bool, special_pass_held: bool) -> bool:
    """НК ст. 168 п. 2: проверяемый вправе отказать в доступе к территории и помещениям, если не предъявлены предписание и удостоверения; должностные лица или привлекаемые лица не указаны в предписании;
    нет специального допуска, когда он необходим. Доступ к жилым помещениям не предоставляется вообще (п. 1)."""
    return bool(not (prescription_shown and credentials_shown) or not officials_named_in_prescription or (special_pass_needed and not special_pass_held))


def non_admission_act_required(unjustified_refusal_or_obstruction: bool) -> bool:
    """НК ст. 168 п. 3, 4: при необоснованном отказе или воспрепятствовании доступу составляется акт о недопуске; подписывают должностные лица, специалисты, проверяемый и понятые (ст. 182); отказ проверяемого
    от подписи фиксируется записью должностного лица."""
    return bool(unjustified_refusal_or_obstruction)


# --- ст. 170, 171 ---
def audit_end_date(act_delivered_personally: Optional[date] = None, inspection_act_date: Optional[date] = None, refusal_act_date: Optional[date] = None,
                   electronic_read: Optional[date] = None, electronic_sent: Optional[date] = None, mail_mark: Optional[date] = None, is_workday=None) -> Optional[date]:
    """НК ст. 170 п. 3-5: завершением срока проверки считается день вручения акта проверки в порядке п. 7 ст. 163: лично под роспись; электронно - с момента ознакомления в личном кабинете
    (electronic_read); при отсутствии ознакомления акт, направленный электронно (electronic_sent), НЕ считается врученным (ст. 170 п. 3 ч. 2, ст. 163 п. 7 пп. 2)): его вручают
    лично под роспись или заказным письмом, днём завершения будет дата личного вручения или дата отметки получателя в уведомлении (mail_mark); без них None. Параметры
    electronic_sent, is_workday оставлены для совместимости и не влияют; заказным письмом - дата отметки получателя в уведомлении (mail_mark); при отсутствии налогоплательщика по месту нахождения - дата акта налогового обследования с понятыми; при отказе от получения - дата акта об отказе."""
    # ст. 163 п. 7 пп. 1), 2) (sources/nk/st_0163.txt строки 39-41): ознакомление в личном кабинете уже вручение; лично под роспись или
    # заказным письмом вручают только «в случае отсутствия ознакомления»: при обеих датах берётся ознакомление.
    if electronic_read:
        return electronic_read
    if act_delivered_personally:
        return act_delivered_personally
    return mail_mark or inspection_act_date or refusal_act_date


def act_copies_min() -> int:
    """НК ст. 170 п. 2: акт проверки составляется не менее чем в двух экземплярах; подписывается должностными лицами (вручение лично) или удостоверяется ЭЦП (вручение электронно)."""
    return 2


def liquidation_obligations_in_act_appendix(accrued_after_liquidation_return: float) -> dict:
    """НК ст. 170 п. 6, ст. 171 п. 7: обязательства, возникшие между получением ликвидационной налоговой отчётности и завершением ликвидационной проверки, указываются в приложении к акту (и в уведомлении о суммах,
    начисленных в период ликвидации) без начисления пеней и штрафных санкций."""
    return {'amount': accrued_after_liquidation_return, 'penalty': 0.0, 'fines': 0.0}


def notification_required(accrued_taxes: float = 0.0, reduced_losses: float = 0.0, vat_excess_not_confirmed: float = 0.0, withholding_refund_not_confirmed: float = 0.0) -> bool:
    """НК ст. 171 п. 1: уведомление о результатах проверки выносится при нарушениях, приводящих к начислению налогов и платежей, уменьшению убытков, неподтверждению превышения НДС или КПН (ИПН) у источника."""
    return any(x > 0 for x in (accrued_taxes, reduced_losses, vat_excess_not_confirmed, withholding_refund_not_confirmed))


def notification_served_date(electronic_read: Optional[date] = None, mail_mark: Optional[date] = None, personal: Optional[date] = None, returned_mail_inspection: Optional[date] = None,
                             returned_mail_date: Optional[date] = None, registered_on_portal: bool = True, reading_a44: str = 'B',
                             electronic_sent: Optional[date] = None, act_served_by_inspection: bool = False, is_workday=None) -> Optional[date]:
    """НК ст. 171 п. 4, 5: уведомление считается врученным: электронно - с момента ознакомления в личном кабинете; лично - в дату получения под роспись; заказным письмом - с даты отметки получателя; при возврате
    письма - дата налогового обследования либо (если акт вручён на основании акта обследования) дата возврата письма.
    Развилка Р3.9-A44 (А4-53 п. 9, ст. 171 п. 4 пп. 2): вручение лично или заказным письмом названо «в случае отсутствия ознакомления ... по истечении трех рабочих
    дней, следующих за днем направления электронным способом»). reading_a44='B' (по умолчанию, прежнее поведение): пп. 2) прямой способ и для не зарегистрированного
    на веб-портале, дата по отметке о получении. reading_a44='A': для не зарегистрированного на портале (registered_on_portal=False) условие пп. 2) наступить не может,
    дата вручения нормой не определена (None). Пример: ИП без кабинета, отметка о получении письма 20.03.2026: Б 20.03.2026, А None."""
    if reading_a44 not in ('A', 'B'):
        raise ValueError(reading_a44)
    if reading_a44 == 'A' and not registered_on_portal:
        return None
    # ст. 171 п. 4 пп. 1) (sources/nk/st_0171.txt строки 15-16): электронный способ только для зарегистрированного на веб-портале
    read = electronic_read if registered_on_portal else None
    # пп. 2) (строки 17-19): лично или заказным письмом «в случае отсутствия ознакомления ... по истечении трех рабочих дней, следующих за днем
    # направления электронным способом»: при известной дате направления (electronic_sent) вручение по пп. 2) до истечения трёх рабочих дней не
    # наступает; рабочие дни по is_workday (по умолчанию nk.core.calendar.is_workday).
    direct = [d for d in (personal, mail_mark) if d is not None]
    if electronic_sent is not None and registered_on_portal:
        if is_workday is None:
            from nk.core.calendar import is_workday
        from nk.admin.closure import add_workdays
        window_end = add_workdays(electronic_sent, 3, is_workday)
        direct = [d for d in direct if d > window_end]
    # что наступило раньше, то и вручение: письмо, вручённое 20.03, не перестаёт быть вручением от ознакомления 25.03
    served = [d for d in [read] + direct if d is not None]
    if served:
        return min(served)
    # п. 5 (строки 20-22): при возврате письма дата налогового обследования (пп. 1)); дата возврата письма (пп. 2)), если акт проверки вручён на
    # основании акта налогового обследования (act_served_by_inspection)
    if act_served_by_inspection and returned_mail_date is not None:
        return returned_mail_date
    return returned_mail_inspection or returned_mail_date


def deferral_installments(amount: float, agreed: bool, excise_or_withholding: bool = False) -> dict:
    """НК ст. 171 п. 6: при согласии налогоплательщика с начисленными суммами сроки уплаты налогов и пеней могут быть продлены на шестьдесят рабочих дней по заявлению с графиком; сумма уплачивается
    равными долями через каждые пятнадцать рабочих дней (4 доли) с начислением пеней за каждый день продления. Не продлеваются акциз и налоги, удерживаемые у источника выплаты.
    Пример: 4 000 000: четыре платежа по 1 000 000 на 15, 30, 45 и 60-й рабочий день."""
    if not agreed or excise_or_withholding:
        return {'allowed': False, 'installments': []}
    return {'allowed': True, 'workdays': [15, 30, 45, 60], 'installments': [amount / 4.0] * 4}


def deferral_penalty(amount: float, daily_rate: float, workday_calendar_days: list) -> float:
    """НК ст. 171 п. 6 часть вторая: пени за каждый день продления на остаток долга: сумма по четырём долям: остаток до платежа x дневная ставка пени x календарные дни до платежа.
    workday_calendar_days: календарные дни от начала продления до платежей по долям (4 значения). Пример: 4 000 000, ставка 0,001: остаток 4, 3, 2, 1 млн в промежутках."""
    inst = amount / 4.0
    total, prev = 0.0, 0
    for k, d in enumerate(workday_calendar_days):
        remaining = amount - inst * k
        total += remaining * daily_rate * (d - prev)
        prev = d
    return total


def administrative_proceedings_barred(same_period_same_question: bool, violation_detected_earlier: bool, exceptions: tuple = ()) -> bool:
    """НК ст. 171 п. 8: если при проверке за один налоговый период по одному вопросу выявлено ранее не выявленное нарушение, дело об административном правонарушении за него начать нельзя, начатое прекращается;
    не распространяется на: тематические проверки по обращению нерезидента о повторном рассмотрении заявления на возврат; уменьшение налога доптчётностью за ранее проверенный период; ответ на запрос
    после завершения проверки; документы, не представленные на запрос; выписку счёта-фактуры без фактического оборота после вступления в силу судебного акта (если сведения получены после предыдущих проверок).
    exceptions: ('nonresident_repeat', 'additional_return', 'late_reply', 'documents_not_provided', 'fake_invoice_after_court')."""
    return bool(same_period_same_question and not violation_detected_earlier and not exceptions)


# --- ст. 166: тематическая проверка по возврату НДС ---
def vat_audit_required(construction_or_exploration_application: bool = False, refund_demand: bool = False, recheck_of_returned: bool = False) -> bool:
    """НК ст. 166 п. 1, 12: тематическая проверка по подтверждению достоверности превышения НДС проводится при: пп. 1) налоговом заявлении по зачёту по строительству производственных объектов впервые вводимых в
    эксплуатацию и в период геологоразведки и обустройства месторождения; пп. 2) требовании о возврате превышения; пп. 3) проверке ранее возвращённых сумм (в том числе в упрощённом порядке); вопрос может быть
    включён и в комплексную проверку (п. 12)."""
    return bool(construction_or_exploration_application or refund_demand or recheck_of_returned)


VAT_AUDIT_KINDS = ('application', 'demand', 'returned_recheck', 'complex')


def _quarter_head(p: int) -> int:
    """Первый месяц календарного квартала (ст. 504: налоговый период по НДС календарный квартал) для периода ГГГГММ."""
    return p // 100 * 100 + (p % 100 - 1) // 3 * 3 + 1


def vat_audit_periods(kind: str, application_period: Optional[int] = None, demand_period: Optional[int] = None, unchecked_periods: Optional[list] = None, returned_periods: Optional[list] = None,
                      limitation_start: Optional[int] = None, start_period: Optional[int] = None, checked_periods: Optional[list] = None,
                      art129_eligible: bool = True) -> list:
    """НК ст. 166 п. 3: проверяемый период: пп. 1) период заявления (ст. 129); пп. 2) период требования о возврате по декларации; пп. 3) периоды без проверок по НДС, не превышающие срока исковой давности
    (при подаче требования): unchecked_periods отбираются не раньше limitation_start (первый период в пределах давности ст. 65); пп. 4) периоды ранее возвращённых сумм (при проверке ранее возвращённого
    или комплексной проверке). п. 4: при проверке суммы по ст. 129 период включается с налогового периода, в котором начато строительство или заключён контракт на недропользование
    (start_period): периоды от start_period до application_period включительно (период задан числом ГГГГММ).
    Правки по норме (sources/nk/st_0166.txt строки 9-16, st_0504.txt строка 2, st_0129.txt строки 2-4):
    - kind из VAT_AUDIT_KINDS, иное ValueError; 'complex' (комплексная проверка) включает периоды ранее возвращённых сумм наравне с 'returned_recheck' (п. 3 пп. 4)).
    - п. 3 пп. 3) «за которые не проводились проверки по данному виду налога»: checked_periods (периоды, по которым проверка по НДС уже была) исключаются
      из unchecked_periods (сравнение по кварталу).
    - п. 4: налоговый период по НДС календарный квартал (ст. 504): от квартала start_period до квартала заявления (требования) шаг по кварталам, квартал
      представлен первым месяцем (ГГГГ01, 04, 07, 10); с I11b так же представлены период заявления (требования) и периоды списков (было: как переданы).
      п. 4 говорит о сумме, «предъявленной к возврату» по ст. 129, поэтому start_period учитывается и при kind='demand', но только при art129_eligible
      (I11b; было: при любом).
    - ст. 129 п. 1: заявление по ст. 129 подаёт только недропользователь (кроме общераспространённых полезных ископаемых, подземных вод, лечебных грязей)
      или строитель по долгосрочному контракту зданий, впервые вводимых в эксплуатацию; art129_eligible=False (факт): проверки по заявлению нет, [].
    """
    if kind not in VAT_AUDIT_KINDS:
        raise ValueError(f'kind: {kind!r}, допустимо {VAT_AUDIT_KINDS} (НК ст. 166 п. 3)')
    out = []

    def from_start(base: int) -> None:
        if start_period is None:
            return
        q, end = _quarter_head(start_period), _quarter_head(base)
        while q < end:
            out.append(q)
            q = q + 91 if q % 100 == 10 else q + 3      # октябрь -> январь следующего года

    if kind == 'application' and application_period is not None and art129_eligible:
        out.append(application_period)
        from_start(application_period)
    if kind == 'demand':
        if demand_period is not None:
            out.append(demand_period)
            if art129_eligible:          # I11b: п. 4 только для суммы, предъявленной к возврату по ст. 129 (было: и без права по ст. 129)
                from_start(demand_period)
        checked = {_quarter_head(x) for x in (checked_periods or [])}
        out += [x for x in (unchecked_periods or []) if (limitation_start is None or x >= limitation_start) and _quarter_head(x) not in checked]
    if kind in ('returned_recheck', 'complex'):
        out += list(returned_periods or [])
    # I11b (замечание аудиторов): налоговый период по НДС календарный квартал (ст. 504, sources/nk/st_0504.txt:2): каждый период представлен первым
    # месяцем квартала (было: период заявления, требования и списки как переданы, 202603 и 202601 для одного I квартала)
    return sorted({_quarter_head(x) for x in out})


def currency_proceeds_required(kind: str, psa_before_2009_unstable_condensate: bool = False, offshore_psa_in_kind: bool = False) -> bool:
    """НК ст. 166 п. 7: поступление валютной выручки на счета в банках второго уровня в РК учитывается при определении суммы НДС к возврату при: экспорте товаров; вывозе в ЕАЭС по лизингу с переходом права
    собственности (в части первоначальной стоимости); переработке давальческого сырья с вывозом продуктов. Не требуется: СРП до 1.1.2009 с реализацией нестабильного конденсата в ЕАЭС; морские СРП с передачей
    полезных ископаемых в натуре. kind: 'export', 'leasing_eaeu', 'tolling'."""
    if psa_before_2009_unstable_condensate or offshore_psa_in_kind:
        return False
    return kind in ('export', 'leasing_eaeu', 'tolling')


def barter_documents_ok(to_eaeu: bool, contract: bool, import_declaration: bool = False, loan_in_kind_contract: bool = False, import_notice: bool = False,
                        operation: str = 'barter') -> bool:
    """НК ст. 166 п. 8, 9: при бартере: договор бартера и импортная декларация на товары, полученные взамен (за пределы ЕАЭС); при вывозе в ЕАЭС по бартеру или займу вещами (операции альтернативны,
    operation 'barter' или 'loan_in_kind'): договор по своей операции (бартера - contract, займа вещами - loan_in_kind_contract) и заявление о ввозе товаров и уплате косвенных налогов (import_notice).
    operation вне ('barter', 'loan_in_kind'): ValueError. Заём вещами вне ЕАЭС (to_eaeu=False): ValueError, документов для него ни п. 8 (только бартер,
    sources/nk/st_0166.txt строки 31-33), ни п. 9 (вывоз на территорию государства - члена ЕАЭС, строки 34-37) не называет."""
    if operation not in ('barter', 'loan_in_kind'):
        raise ValueError(f"operation: {operation!r}, допустимо ('barter', 'loan_in_kind') (НК ст. 166 п. 8, 9)")
    if not to_eaeu and operation == 'loan_in_kind':
        raise ValueError('заём вещами вне ЕАЭС: документов НК ст. 166 п. 8, 9 не называют')
    if to_eaeu:
        own = contract if operation == 'barter' else loan_in_kind_contract
        return bool(own and import_notice)
    return bool(contract and import_declaration)


REFUND_DENIAL_REASONS = ('no_counter_check_reply', 'understated_vat_vs_esf', 'criminal_case_216_245', 'esf_suspended', 'supplier_arrears', 'currency_proceeds_missing', 'export_not_confirmed')   # п. 11 пп. 1)-7)


CURRENCY_KINDS = ('export', 'leasing_eaeu', 'tolling', 'none')   # ст. 166 п. 7 ч. 1 пп. 1)-3); 'none': операций п. 7 нет


def vat_refund_amount(excess_claimed: float, reasons: tuple = (), confirmed_part: Optional[float] = None, reading: str = 'A', affected_part: float = 0.0,
                      currency_kind: str = 'export', psa_before_2009_unstable_condensate: bool = False, offshore_psa_in_kind: bool = False,
                      leasing_shortfall_in_initial_cost: bool = True) -> dict:
    """НК ст. 166 п. 11: по результатам проверки определяется сумма превышения, подлежащая возврату. Возврат не производится, если: не получены ответы на встречные запросы или проверка не проведена (поставщик
    отсутствует, учёт утрачен); занижен НДС поставщика по сравнению с ЭСФ; возбуждено дело по ст. 216 и 245 УК; приостановлена выписка ЭСФ у налогоплательщика или поставщика; недоимка по НДС у поставщика; не
    поступает (не в полном размере) валютная выручка; не подтверждён вывоз при экспорте. Пример: заявлено 100 млн, поставщик с недоимкой: возврат 0 (причина отказа распространяется на всю сумму), частичное
    подтверждение confirmed_part применяется, только если причин отказа нет. Р2-4-16: reading='B' - отказ только на сумму affected_part (затронутые сделки), остальное возвращается.
    Основание вне REFUND_DENIAL_REASONS и reading вне ('A', 'B'): ValueError.
    Основание п. 11 пп. 6) 'currency_proceeds_missing' действует только там, где выручка учитывается по ст. 166 п. 7 (sources/nk/st_0166.txt строки 24-30,
    currency_proceeds_required): currency_kind из CURRENCY_KINDS (по умолчанию 'export', прежнее); 'none' (нет экспорта, лизинга в ЕАЭС, давальческого
    сырья): основание не применяется; ч. 2 пп. 1), 2) (psa_before_2009_unstable_condensate, offshore_psa_in_kind): не применяется; лизинг в ЕАЭС
    ('leasing_eaeu') учитывается только «в части возмещения первоначальной стоимости»: при leasing_shortfall_in_initial_cost=False (не поступило только
    вознаграждение) основание не применяется."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: {reading!r}, допустимо ('A', 'B') (Р2-4-16)")
    if currency_kind not in CURRENCY_KINDS:
        raise ValueError(f'currency_kind: {currency_kind!r}, допустимо {CURRENCY_KINDS} (НК ст. 166 п. 7)')
    unknown = [r for r in reasons if r not in REFUND_DENIAL_REASONS]
    if unknown:
        raise ValueError(f'основания вне перечня НК ст. 166 п. 11: {unknown}, допустимо {REFUND_DENIAL_REASONS}')
    currency_counts = currency_proceeds_required(currency_kind, psa_before_2009_unstable_condensate, offshore_psa_in_kind) and \
        (currency_kind != 'leasing_eaeu' or leasing_shortfall_in_initial_cost)
    bad = [r for r in reasons if r != 'currency_proceeds_missing' or currency_counts]
    if bad and reading == 'B':
        # Р2-4-16 вариант Б: отказ только в части, затронутой основанием (сделки с затронутым поставщиком, affected_part)
        base = min(excess_claimed, confirmed_part if confirmed_part is not None else excess_claimed)
        return {'refund': max(base - max(affected_part, 0.0), 0.0), 'denied_by': bad}
    if bad:
        return {'refund': 0.0, 'denied_by': bad}
    return {'refund': min(excess_claimed, confirmed_part if confirmed_part is not None else excess_claimed), 'denied_by': []}


def export_evidence_ok(export_goods_fact: bool, tolling_documents: bool = False, customs_confirms_removal: bool = False, tolling_to_non_eaeu: bool = False) -> bool:
    """НК ст. 166 п. 6: при определении суммы к возврату учитываются сведения: о вывозе товаров из таможенной территории ЕАЭС в процедуре экспорта и документы экспорта; о выполнении работ по переработке
    давальческого сырья из ЕАЭС; таможенного органа о вывозе продуктов переработки (при реализации в государство, не входящее в ЕАЭС)."""
    return bool(export_goods_fact or (tolling_documents and (customs_confirms_removal or not tolling_to_non_eaeu)))
