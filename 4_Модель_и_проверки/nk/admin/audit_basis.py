"""Налоговая проверка: формы, периоды, основания, предписание (НК ст. 152-154, глава 15). Сроки проверок: nk/admin/audit_terms.py (ст. 163)."""
from datetime import date
from typing import Optional

FORMS = ('complex', 'thematic', 'counter', 'time_study')   # ст. 152 п. 1
HORIZONTAL_ALLOWED_TOPICS = ('counter_check', 'taxpayer_request', 'criminal_procedure', 'disagreement_with_reasoned_decision', 'accompanying_waybills', 'identification_marks',
                             'license', 'transport_waybills', 'kkm', 'permits_excise_production', 'marking', 'excise_state_regulation', 'debtor_settlements', 'transfer_pricing')   # ст. 153 п. 4 пп. 1)-14)
BURDEN_SHARE = 0.90


def audit_form_valid(form: str) -> bool:
    """НК ст. 152 п. 1: налоговая проверка: комплексная, тематическая, встречная, хронометражное обследование."""
    return form in FORMS


def checked_period_ok(period_end: date, audit_start: date, limitation_years: int) -> bool:
    """НК ст. 152 п. 1 часть вторая и ст. 137 п. 2 (камеральный контроль за налоговый период проводится в течение срока исковой давности по такому периоду): проверяемый период не должен превышать срок исковой давности (3 или 5 лет, nk/admin/obligation.py limitation_years): период, закончившийся ранее, чем за срок давности до
    начала проверки, не проверяется."""
    try:
        edge = audit_start.replace(year=audit_start.year - limitation_years)
    except ValueError:
        edge = audit_start.replace(year=audit_start.year - limitation_years, day=28)
    return period_end >= edge


def period_excluded_by_tax_audit(form: str, period_covered_by_tax_audit: bool, reorganization_or_liquidation: bool = False, own_request_or_complaint: bool = False,
                                 monitoring: bool = False, subsoil_user: bool = False, excise_or_biofuel: bool = False) -> bool:
    """НК ст. 152 п. 3: из проверяемого периода исключается налоговый период, охваченный аудитом по налогам, при назначении: пп. 1) комплексной проверки, кроме назначаемой при реорганизации или ликвидации
    юрлица-резидента и структурного подразделения нерезидента; пп. 2) тематической проверки по заявлению или жалобе самого налогоплательщика (включая заявление о снятии с учёта по НДС и жалобу на
    уведомление о результатах проверки). Не распространяется на налогоплательщиков, подлежащих налоговому мониторингу, недропользователей, производителей и участников оборота отдельных видов подакцизной
    продукции и биотоплива."""
    if monitoring or subsoil_user or excise_or_biofuel or not period_covered_by_tax_audit:
        return False
    if form == 'complex':
        return not reorganization_or_liquidation
    if form == 'thematic':
        return own_request_or_complaint
    return False


def complex_audit_allowed(burden_ratio_to_upper: float, own_request: bool = False, criminal_procedure: bool = False, prosecutor_demand: bool = False,
                          reading_61: str = 'A', within_limitation: bool = True, period_covered_by_tax_audit: bool = False,
                          reorganization_or_liquidation: bool = False, monitoring: bool = False, subsoil_user: bool = False,
                          excise_or_biofuel: bool = False) -> bool:
    """НК ст. 152 п. 4: комплексная проверка не назначается за период, в котором коэффициент налоговой нагрузки не менее 90% верхнего показателя по виду деятельности и региону; не распространяется на проверки по
    заявлению налогоплательщика, по основаниям уголовно-процессуального законодательства и по требованию прокуратуры. burden_ratio_to_upper: коэффициент нагрузки / верхний показатель.
    Пример: 0,90: нельзя; 0,899: можно. Коэффициенты: приказ вне sources (NEED_SOURCES.md).
    Развилка Р3.9-61 (ч. 3 п. 4, reading_61): 'A' (по умолчанию, русский текст): три самостоятельных основания, достаточно любого; 'B' (так допускает
    государственный текст): одна цепочка условий, исключение действует только при всех трёх сразу. Пример: нагрузка 0,95, собственное заявление: А можно, Б нельзя.
    Ст. 152 п. 1 ч. 2 (sources/nk/st_0152.txt строка 3): «Период, подлежащий налоговой проверке, не должен превышать срок исковой давности»:
    within_limitation=False (период за пределами давности, см. checked_period_ok): False.
    Ст. 152 п. 3 (строки 7-15): период, охваченный аудитом по налогам (period_covered_by_tax_audit), в проверяемый период комплексной проверки не
    включается, кроме реорганизации или ликвидации (пп. 1)) и плательщиков на мониторинге, недропользователей, подакцизной продукции и биотоплива (ч. 2):
    через period_excluded_by_tax_audit('complex', ...). По умолчанию (в пределах давности, аудита нет) прежнее поведение."""
    if reading_61 not in ('A', 'B'):
        raise ValueError(reading_61)
    if not within_limitation:
        return False
    if period_excluded_by_tax_audit('complex', period_covered_by_tax_audit, reorganization_or_liquidation, monitoring=monitoring,
                                    subsoil_user=subsoil_user, excise_or_biofuel=excise_or_biofuel):
        return False
    grounds = (own_request, criminal_procedure, prosecutor_demand)
    if any(grounds) if reading_61 == 'A' else all(grounds):
        return True
    return burden_ratio_to_upper < BURDEN_SHARE


def audit_grounds(taxpayer_application: bool = False, criminal_procedure: bool = False, authority_decision: bool = False, subsoil_contract_expired: bool = False,
                  subsoil_reissued_to_licence: bool = False) -> bool:
    """НК ст. 153 п. 1: проверка назначается: пп. 1) по заявлению или требованию налогоплательщика; пп. 2) по основаниям УПК; пп. 3) по решению налогового органа (порядок определяет уполномоченный орган);
    пп. 4) при истечении срока контракта на недропользование, кроме переоформления права на лицензионный режим."""
    return bool(taxpayer_application or criminal_procedure or authority_decision or (subsoil_contract_expired and not subsoil_reissued_to_licence))


def repeat_audit_allowed(taxpayer_request_or_complaint: bool = False, criminal_procedure: bool = False, authorized_body_decision: bool = False, court_appeal_pending: bool = False) -> bool:
    """НК ст. 153 п. 3: проверка за ранее проверенный период проводится: пп. 1) по заявлению, требованию, жалобе налогоплательщика; пп. 2) по основаниям УПК; пп. 3) по решению уполномоченного органа. Если
    налогоплательщик подал жалобу в суд на уведомление о результатах проверки, проверка по обжалуемому вопросу за ранее проверенный период не проводится до вступления судебного акта в законную силу."""
    if court_appeal_pending:
        return False
    return bool(taxpayer_request_or_complaint or criminal_procedure or authorized_body_decision)


def audit_in_horizontal_monitoring_allowed(topic: Optional[str]) -> bool:
    """НК ст. 153 п. 4: за периоды горизонтального мониторинга проверка не проводится, кроме пп. 1)-14): встречные; по заявлению, требованию, жалобе; по основаниям УПК; при несогласии с мотивированным
    решением по горизонтальному мониторингу или его неисполнении; сопроводительные накладные; средства идентификации и учётно-контрольные марки; лицензия; товарно-транспортные накладные; ККМ;
    разрешения и условия производства подакцизных товаров; маркировка; регулирование подакцизных товаров, авиатоплива, биотоплива, мазута; взаиморасчёты с дебиторами; трансфертное ценообразование."""
    return topic in HORIZONTAL_ALLOWED_TOPICS


def prescription_required(prescription_on_file: bool) -> bool:
    """НК ст. 153 п. 2: налоговая проверка проводится на основании предписания (без предписания проверка не проводится)."""
    return bool(prescription_on_file)


def prescription_contents(targeted_at_taxpayer: bool, form: str, type_per_business_code: bool = True) -> list:
    """НК ст. 154 п. 1, 2: содержание предписания: дата и номер регистрации; идентификационные данные налогоплательщика (если проверка в отношении конкретного); наименование органа; вид и форма проверки;
    срок и проверяемые периоды (кроме хронометражного обследования) - если проверка в отношении конкретного налогоплательщика; участок территории и вопросы - если не в отношении конкретного; ФИО должностных лиц и
    специалистов. Виды налогов в предписании на комплексную проверку не указываются.
    П. 2 ч. 1: при любых проверках, кроме хронометражного обследования, указываются вопросы, подлежащие проверке (в зависимости от формы проверки).
    П. 1 пп. 4) (sources/nk/st_0154.txt строка 6): «вид в случаях, предусмотренных Предпринимательским кодексом, и форму налоговой проверки»:
    type_per_business_code (факт; Предпринимательского кодекса нет в sources) True (по умолчанию, прежнее): 'вид и форма проверки'; False: только 'форма проверки'.
    form вне перечня ст. 152 п. 1 (FORMS): ValueError."""
    if form not in FORMS:
        raise ValueError(f'form: {form!r}, допустимо {FORMS} (НК ст. 152 п. 1)')
    items = ['дата и номер регистрации', 'наименование органа', 'вид и форма проверки' if type_per_business_code else 'форма проверки', 'должностные лица и специалисты']
    if targeted_at_taxpayer:
        items += ['идентификационные данные', 'срок и проверяемые периоды' if form != 'time_study' else 'срок']
        if form != 'time_study':
            items.append('вопросы, подлежащие проверке')     # ст. 154 п. 2 ч. 1: кроме хронометражного обследования
    else:
        items += ['проверяемый участок территории', 'вопросы']
    if form == 'complex':
        items.append('виды налогов не указываются')
    return items


def prescription_signer(form: str) -> str:
    """НК ст. 154 п. 3: предписание подписывает первый руководитель налогового органа или замещающее лицо; на встречную проверку и хронометражное обследование - также заместитель руководителя."""
    return 'руководитель или заместитель' if form in ('counter', 'time_study') else 'руководитель'


def additional_prescription_needed(term_extended: bool = False, inspectors_changed: bool = False, period_changed: bool = False) -> bool:
    """НК ст. 154 п. 4: дополнительное предписание выписывается при продлении срока проверки, изменении количества или замене должностных лиц, изменении проверяемого периода."""
    return bool(term_extended or inspectors_changed or period_changed)


def additional_prescription_contents() -> list:
    """НК ст. 154 п. 4 ч. 2: дополнительное предписание содержит номер и дату регистрации предыдущего предписания; фамилии, имена и отчества должностных лиц налогового органа и специалистов."""
    return ['номер и дата предыдущего предписания', 'должностные лица и специалисты']
