"""Международные договоры об избежании двойного налогообложения и возврат налога нерезиденту (НК ст. 698-701)."""
from datetime import date, timedelta
from typing import Optional
from nk.admin.obligation import limitation_years   # НК ст. 65 п. 2: три года, пять для крупных, недропользователей и др.
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

LONG_CONTRACT_MONTHS = 12          # ст. 699 п. 7 часть третья
REVIEW_WORKING_DAYS = 20           # ст. 700 п. 1
REFUND_WORKING_DAYS = 30           # ст. 700 п. 8
REFUSAL_NOTICE_WORKING_DAYS = 10   # ст. 699 п. 9 часть последняя, ст. 701 п. 4
APPEAL_CALENDAR_DAYS = 90          # ст. 701 п. 1, 4
APPEAL_REVIEW_WORKING_DAYS = 30    # ст. 701 п. 5
QUERY_ANSWER_MAX_YEARS = 2         # ст. 700 п. 5 часть третья


def add_working_days(d: date, n: int) -> date:
    """Рабочие дни по календарю закона о праздниках (nk/core/calendar.py); переносы по постановлениям Правительства вне sources."""
    from nk.core.calendar import add_workdays
    return add_workdays(d, n)


# --- ст. 698 ---
def treaty_applicable(resident_of_party_state: bool, uses_treaty_for_other_nonresident: bool = False, agent_paid_tax_from_own_funds: bool = False) -> bool:
    """НК ст. 698 п. 1, 3: договор применяется к резидентам одного или обоих государств-сторон; не применяется к резиденту, использующему договор в интересах другого лица, не являющегося
    резидентом государства-стороны; не применяется, если агент уплатил налог за счёт собственных средств без удержания (п. 3). Многосторонний договор (MLI) применяется с изменениями (п. 2): параметра в модели нет (процедура)."""
    return resident_of_party_state and not uses_treaty_for_other_nonresident and not agent_paid_tax_from_own_funds


# --- ст. 699 ---
GROUNDS = ('agent_withheld', 'branch_no_pe_paid', 'nonresident_paid')


def refund_right(ground: str) -> bool:
    """НК ст. 699 п. 1: право на возврат при: 1) удержании и перечислении агентом; 2) исчислении и уплате нерезидентом налога с деятельности через структурное подразделение без ПУ по договору;
    3) уплате нерезидентом налога с доходов из источников в РК."""
    return ground in GROUNDS


def long_term_contract(months_not_completed_since_signing: float) -> bool:
    """НК ст. 699 п. 7 часть третья: долгосрочный контракт: не завершён в течение 12 месяцев со дня заключения."""
    return months_not_completed_since_signing > LONG_CONTRACT_MONTHS


FILING_INCOME_KINDS = ('works_services', 'dividends', 'interest', 'royalty', 'other')


def filing_window(income_kind: str, works_completed: Optional[date], stage_completed: Optional[date] = None, long_term: bool = False,
                  tax_paid_date: Optional[date] = None, treaty_limit_years: Optional[int] = None, large_entrepreneur: bool = False, subsoil_contract: bool = False,
                  contract_signed: Optional[date] = None, shift_to_workday: bool = True) -> tuple:
    """НК ст. 699 п. 7, 8: заявление на возврат налога с доходов от работ, услуг подаётся по завершении работ (по долгосрочным контрактам вправе по завершении каждого этапа) и до истечения исковой
    давности (ст. 65 п. 2: 3 года, 5 лет для крупных и недропользователей), если иное не установлено международным договором. Возвращает (самая ранняя дата подачи, последняя дата подачи): исковая давность идёт после окончания налогового периода (ст. 65 п. 3), поэтому последний день 31 декабря года уплаты + срок (Е2-18). income_kind: 'works_services' или иной (для иных нет
    привязки к завершению: от даты уплаты налога). Значение вне FILING_INCOME_KINDS: ValueError.
    contract_signed: дата заключения контракта; если задана вместе с works_completed, признак долгосрочного контракта определяется по ст. 699 п. 7 ч. 3 (sources/nk/st_0699.txt
    строка 37: «не завершенный в течение двенадцатимесячного периода со дня его заключения») вместо long_term; без неё long_term принимается как передан.
    shift_to_workday=True: последний день, пришедшийся на нерабочий день, переносится на ближайший рабочий (НК ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt строка 7;
    nk.core.calendar.next_workday): налог уплачен в 2025 году, 31.12.2028 воскресенье, 01-02.01.2029 праздники: последний день 03.01.2029. False: без переноса.
    Срок права (заявление на возврат), не исполнения обязательства: перенос по закону «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205),
    развилка Р3.9-К22, решение владельца 10.12.2026: умолчание перенос, одно с nk/admin/obligation.py::limitation_expiry."""
    if income_kind not in FILING_INCOME_KINDS:
        raise ValueError(f"income_kind={income_kind!r}: допустимы {FILING_INCOME_KINDS}")
    years = treaty_limit_years if treaty_limit_years is not None else limitation_years(large_entrepreneur, subsoil_contract)
    if contract_signed is not None and works_completed is not None:
        try:
            twelve_months_end = contract_signed.replace(year=contract_signed.year + 1)
        except ValueError:      # 29 февраля
            twelve_months_end = date(contract_signed.year + 1, 3, 1)
        long_term = works_completed > twelve_months_end
    start = None
    if income_kind == 'works_services':
        start = stage_completed if (long_term and stage_completed) else works_completed
    base = tax_paid_date if tax_paid_date is not None else start
    end = None
    if base is not None:
        # ст. 65 п. 3: течение давности начинается после окончания налогового периода (календарный год, ст. 358 п. 1): налог уплачен 01.03.2026, срок 3 года: 31.12.2029
        end = date(base.year + years, 12, 31)
        if shift_to_workday:
            from nk.core.calendar import next_workday
            end = next_workday(end)
    return start, end


def filed_late_p9_pp1(submitted: date, income_kind: str, works_completed: Optional[date], stage_completed: Optional[date] = None, long_term: bool = False,
                      tax_paid_date: Optional[date] = None, treaty_limit_years: Optional[int] = None, large_entrepreneur: bool = False, subsoil_contract: bool = False,
                      reading: str = 'A') -> bool:
    """НК ст. 699 п. 9 пп. 1): «подачи нерезидентом заявления по истечении срока, установленного пунктом 7»; п. 7 срока не устанавливает («по завершении выполнения работ, оказания услуг»).
    Развилка Р2-3-12, Н2.3-12. А (по умолчанию): пп. 1) о подаче до завершения работ (этапа долгосрочного контракта): подача раньше окна filing_window даёт отказ без права повторной подачи.
    Б ('B'): пп. 1) о подаче после срока исковой давности п. 8; преждевременная подача основанием отказа по пп. 1) не является. Результат передаётся в refusal_to_review(late=...).
    Пример: контракт 10 месяцев, налог 2 000 000 удержан, заявление на 5-м месяце: А True (потеря 2 000 000), Б False."""
    start, end = filing_window(income_kind, works_completed, stage_completed, long_term, tax_paid_date, treaty_limit_years, large_entrepreneur, subsoil_contract)
    if reading == 'A':
        return start is not None and submitted < start
    return end is not None and submitted > end


def required_documents(applicant: str = 'legal', gain: bool = False, depositary_receipts_dividends: bool = False, no_charter_documents: bool = False) -> list:
    """НК ст. 699 п. 3-5: перечень документов. Общий (п. 3): контракты; документ о резидентстве; бухгалтерские документы о доходах и налогах; документы об оказании услуг; для работников нерезидента в РК:
    удостоверения личности и сроки пребывания; для юрлица дополнительно: нотариальные копии учредительных документов или выписки из торгового реестра (при отсутствии: документ-основание или
    организационная структура группы); для физлица: удостоверение личности. Базовые активы депозитарных расписок (п. 4): выписка центрального депозитария, решение собрания о дивидендах, выписки
    с валютного счёта, документ о резидентстве фактического получателя. Прирост стоимости (п. 5): пп. 1)-3), 5), 6) п. 3 и документы о купле-продаже с ценами. Переводы нотариальные (п. 6)."""
    if depositary_receipts_dividends:
        return ['выписка центрального депозитария', 'решение собрания акционеров о дивидендах', 'выписки с валютного счёта', 'резидентство фактического получателя']
    docs = ['контракты', 'резидентство', 'бухгалтерские документы о доходах и налогах', 'документы об оказании услуг', 'персонал в РК (если работники)']
    if applicant == 'legal':
        docs.append('организационная структура группы или акт создания' if no_charter_documents else 'учредительные документы или торговый реестр')
    else:
        docs.append('удостоверение личности')
    if gain:
        docs = [d for d in docs if d != 'документы об оказании услуг'] + ['документы о купле-продаже с ценами приобретения и реализации']
    return docs


def refusal_to_review(late: bool = False, residency_doc_invalid: bool = False, documents_missing: bool = False, form_or_place_violated: bool = False,
                      repeat_after_refusal_pe_or_own_funds: bool = False, no_grounds_case: bool = False) -> dict:
    """НК ст. 699 п. 9: отказ в рассмотрении заявления: 1) подано позже срока п. 7 (повторно подать нельзя); 2) документ о резидентстве не соответствует ст. 702; 3) нет документов п. 3-5; 4) нарушены
    требования п. 2 (форма, два экземпляра, вышестоящий налоговый орган); 5) повторное заявление за ранее проверенный период после отказа по причинам: признание ПУ (ст. 226) или уплата агентом
    налога за свой счёт; 6) не наступили случаи п. 1. Возвращает {'refused': bool, 'reasons': [номера], 'can_resubmit': bool}: повторно подать можно при отказе по пп. 2)-4), пока не истёк срок п. 8,
    если нарушения устранены; по пп. 1), 5), 6) нельзя (пп. 1) прямо: «не вправе повторно подать»)."""
    reasons = []
    if late:
        reasons.append(1)
    if residency_doc_invalid:
        reasons.append(2)
    if documents_missing:
        reasons.append(3)
    if form_or_place_violated:
        reasons.append(4)
    if repeat_after_refusal_pe_or_own_funds:
        reasons.append(5)
    if no_grounds_case:
        reasons.append(6)
    can = bool(reasons) and all(r in (2, 3, 4) for r in reasons)
    return {'refused': bool(reasons), 'reasons': reasons, 'can_resubmit': can}


def resubmission_allowed(refusal: dict, new_date: date, filing_end: Optional[date]) -> bool:
    """НК ст. 699 п. 9 часть последняя: повторно заявление можно подать при отказе по пп. 2)-4) только «в пределах срока, установленного пунктом 8» (filing_end из filing_window)."""
    return bool(refusal.get('can_resubmit')) and (filing_end is None or new_date <= filing_end)


def appeal_resubmission_deadline(refusal_received: date, reading_64: str = 'B') -> date:
    """НК ст. 701 п. 4 часть последняя: жалобу можно подать повторно (при отказе по пп. 2)-4)) в течение 90 календарных дней со дня получения решения об отказе.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(refusal_received + timedelta(days=APPEAL_CALENDAR_DAYS), reading_64)


def appeal_resubmission_allowed(refusal: dict, refusal_received: date, new_date: date) -> bool:
    return bool(refusal.get('can_resubmit')) and new_date <= appeal_resubmission_deadline(refusal_received)


def refusal_notice_deadline(received: date) -> date:
    """НК ст. 699 п. 9 часть последняя: решение об отказе в рассмотрении вручается или направляется в течение 10 рабочих дней со дня получения заявления."""
    return add_working_days(received, REFUSAL_NOTICE_WORKING_DAYS)


# --- ст. 700 ---
def review_deadline(submitted: date, suspended_working_days: int = 0) -> date:
    """НК ст. 700 п. 1: рассмотрение в течение 20 рабочих дней со дня представления; срок приостанавливается на время тематической проверки (п. 3) и с даты запроса (п. 2, 5) до ответа."""
    return add_working_days(submitted, REVIEW_WORKING_DAYS + max(suspended_working_days, 0))


def foreign_query_forces_refusal(years_since_query: float, written_refusal: bool) -> bool:
    """НК ст. 700 п. 5 часть третья: письменный отказ компетентного органа иностранного государства или непредставление ответа более двух лет с даты запроса (при ликвидации, банкротстве агента):
    налоговый орган обязан отказать в рассмотрении; налогоплательщик вправе начать процедуру взаимного согласования (ст. 232)."""
    return written_refusal or years_since_query > QUERY_ANSWER_MAX_YEARS


def decision_amount(tax_paid: float, treaty_tax: float, decision_refund: bool = True) -> float:
    """НК ст. 700 п. 7: решение о возврате полностью или в части: сумма, подлежащая возврату по международному договору = уплаченный налог минус налог по договору (расчёт ставок договора: ст. 705-707,
    712-713); отказ: 0."""
    return max(tax_paid - treaty_tax, 0.0) if decision_refund else 0.0


def refund_payment_deadline(decision_date: date) -> date:
    """НК ст. 700 п. 8: возврат в порядке «параграфа 1 главы 11» (отсылка в никуда: у главы 11 параграфов нет, по смыслу параграф 1 главы 10, ст. 120-124; Н2-4-Б53) в течение 30 рабочих дней со дня принятия решения (налоговым органом по месту регистрации агента)."""
    return add_working_days(decision_date, REFUND_WORKING_DAYS)


# --- ст. 701 ---
def appeal_deadline(decision_received: date, reading_64: str = 'B') -> date:
    """НК ст. 701 п. 1: жалоба в уполномоченный орган в течение 90 календарных дней со дня, следующего за днём получения решения.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(decision_received + timedelta(days=APPEAL_CALENDAR_DAYS), reading_64)


def appeal_refusal(late: bool = False, content_invalid: bool = False, residency_doc_invalid: bool = False, documents_missing: bool = False, went_to_court: bool = False) -> dict:
    """НК ст. 701 п. 4: отказ в рассмотрении жалобы: 1) срок пропущен; 2) содержание не по п. 2; 3) документ о резидентстве не по ст. 702; 4) нет документов ст. 699 п. 3 или 4; 5) подана жалоба
    (заявление) в суд. Повторно подать в течение 90 дней со дня получения отказа можно при отказе по пп. 2)-4) (п. 4 часть последняя)."""
    r = [n for n, f in ((1, late), (2, content_invalid), (3, residency_doc_invalid), (4, documents_missing), (5, went_to_court)) if f]
    return {'refused': bool(r), 'reasons': r, 'can_resubmit': bool(r) and all(x in (2, 3, 4) for x in r)}


def appeal_review_deadline(submitted: date, suspended_working_days: int = 0) -> date:
    """НК ст. 701 п. 5: уполномоченный орган рассматривает жалобу в течение 30 рабочих дней со дня подачи; срок приостанавливается на период запросов; отказ в рассмотрении направляется в течение
    10 рабочих дней (п. 4)."""
    return add_working_days(submitted, APPEAL_REVIEW_WORKING_DAYS + max(suspended_working_days, 0))


def appeal_refusal_notice_deadline(submitted: date) -> date:
    return add_working_days(submitted, REFUSAL_NOTICE_WORKING_DAYS)


# --- ст. 702 ---
def residency_document_valid(form: str, legalized_or_exempt: bool, short_version_confirms: bool = True) -> bool:
    """НК ст. 702 п. 1-2: документ о резидентстве: 1) оригинал, заверенный компетентным органом иностранного государства (подпись и печать легализованы либо документ о легализации размещён на сайте
    органа легализации или организации-хранителя электронных апостилей); 2) нотариальная копия такого оригинала (подпись и печать нотариуса легализованы или документ размещён); 3) бумажная копия
    электронного документа с сайта компетентного органа (сокращённая версия допустима, если подтверждает резидентство). Легализация не нужна: документ на сайте компетентного органа; иной порядок
    договором РК, процедурой взаимного согласования (ст. 232), решением органа ЕАЭС (legalized_or_exempt). form: 'original', 'notarized_copy', 'paper_copy_of_electronic', 'short_version'."""
    if form == 'short_version':
        return short_version_confirms
    if form in ('original', 'notarized_copy'):
        return legalized_or_exempt
    return form == 'paper_copy_of_electronic'


def residency_period(period_in_document: Optional[tuple] = None, confirmed_on: Optional[date] = None, document_issued: Optional[date] = None) -> Optional[tuple]:
    """НК ст. 702 п. 3: нерезидент резидент государства: в указанном в документе периоде; при подтверждении на определённую дату: с начала календарного года до этой даты; без периода: в течение
    календарного года, в котором документ выдан (размещён). Возвращает (начало, конец)."""
    if period_in_document is not None:
        return period_in_document
    if confirmed_on is not None:
        return date(confirmed_on.year, 1, 1), confirmed_on
    if document_issued is not None:
        return date(document_issued.year, 1, 1), date(document_issued.year, 12, 31)
    return None


# --- ст. 703 ---
def certificate_place(kind: str) -> str:
    """НК ст. 703 п. 2: справка о доходах и удержанных налогах: заявление в налоговый орган: 1) юрлицо-нерезидент без ПУ: по месту нахождения агента ('agent'); 2) ПУ нерезидента: по месту ПУ ('pe');
    3) иностранец, платящий налоги самостоятельно: по месту пребывания (жительства) ('residence'); 4) прочие доходы иностранца: по месту агента ('agent')."""
    return {'legal_no_pe': 'agent', 'pe': 'pe', 'individual_self': 'residence', 'individual_other': 'agent'}[kind]


def certificate_refused(data_mismatch: bool = False, tax_not_paid: bool = False, tax_debt_on_date: bool = False) -> bool:
    """НК ст. 703 п. 3: отказ в выдаче справки при: несоответствии данных заявления отчётности; отсутствии уплаты налога; налоговой задолженности по перечислению налога с доходов нерезидента."""
    return data_mismatch or tax_not_paid or tax_debt_on_date


def certificate_deadline(application: date, report_submitted: Optional[date] = None, reading_64: str = 'B') -> date:
    """НК ст. 703 п. 4: справка выдаётся не позднее десяти календарных дней с наиболее поздней из дат: подачи заявления; представления соответствующей отчётности.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(max(application, report_submitted or application) + timedelta(days=10), reading_64)


# --- ст. 704 ---
def assistance_request_allowed(all_enforcement_measures_exhausted: bool, within_limitation: bool, treaty_provides: bool = True, nonresident_income_or_pe_abroad_income: bool = True,
                               resident_kz_source_income: bool = False, reading: str = 'A', obligation_unfulfilled: bool = True,
                               treaty_allows_after_limitation: bool = False) -> bool:
    """НК ст. 704 п. 1, 5: налоговое требование о содействии в сборе налогов компетентному органу иностранного государства направляется при неисполнении обязательства нерезидента по доходам из
    источников в РК и доходам ПУ из-за рубежа исключительно после применения всех мер принудительного взыскания; до истечения исковой давности, если договором не определено иное.
    Развилка Р3.9-141 (А4-53 п. 6): круг лиц п. 1 ч. 2. reading='A' (по умолчанию, прежнее поведение, русский текст): только обязательство нерезидента
    (nonresident_income_or_pe_abroad_income). reading='B' (государственный текст, субъект первой ветви не назван): требование возможно и по обязательству резидента с
    доходами из источников в РК (resident_kz_source_income).
    obligation_unfulfilled: п. 1 ч. 2 (sources/nk/st_0704.txt строка 3) «в случае неисполнения или ненадлежащего исполнения налогового обязательства»: обязательство исполнено -> требования нет.
    treaty_allows_after_limitation: п. 5 (строка 9) «если иное не определено международным договором»: договор допускает содействие и после истечения давности (факт по договору)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    subject = nonresident_income_or_pe_abroad_income or (reading == 'B' and resident_kz_source_income)
    in_time = within_limitation or treaty_allows_after_limitation
    return bool(treaty_provides and subject and obligation_unfulfilled and all_enforcement_measures_exhausted and in_time)


def foreign_assistance_payment(positive_conclusion: bool, tax_due_in_foreign_state: float, within_limitation: bool = True, resident_obligation_abroad: bool = True,
                               treaty_provides: bool = True, demand_issued: bool = True, reciprocity: bool = True, treaty_allows_after_limitation: bool = False) -> float:
    """НК ст. 704 п. 2-4: по запросу иностранного органа уполномоченный орган оценивает правомерность уплаты налогов с доходов резидента из источников в иностранном государстве и выносит
    заключение; при положительном заключении резидент перечисляет налог по требованию на счёт иностранного органа (на основе взаимности). Возвращает сумму к перечислению.
    п. 5 ст. 704 относится ко всей статье: положения применяются до истечения исковой давности (если иное не определено договором): within_limitation=False даёт 0,
    кроме treaty_allows_after_limitation=True (договор определил иное, строка 9).
    Условия (sources/nk/st_0704.txt строки 4-8, факты передаёт вызывающий): resident_obligation_abroad: п. 2 «налогового обязательства резидента, возникшего в иностранном
    государстве»; treaty_provides: п. 3 «в соответствии с положениями международного договора» (договор с этим государством предусматривает помощь в сборе);
    demand_issued: п. 3 ч. 2 «перечисляется ... по требованию уполномоченного органа»; reciprocity: п. 4 «на принципах взаимности»."""
    in_time = within_limitation or treaty_allows_after_limitation
    ok = positive_conclusion and in_time and resident_obligation_abroad and treaty_provides and demand_issued and reciprocity
    return max(tax_due_in_foreign_state, 0.0) if ok else 0.0
