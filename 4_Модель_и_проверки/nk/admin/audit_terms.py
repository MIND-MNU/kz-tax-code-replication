"""НК ст. 163, 173: сроки налоговых проверок и применение косвенного метода определения дохода физического лица."""
from datetime import date, timedelta

BASE_WORKDAYS = 30                 # ст. 163 п. 1
CHRONOMETRY_MAX_WORKDAYS = 30      # ст. 163 п. 9
MAX_CALENDAR_DAYS_MULTI = 180      # ст. 163 п. 3 часть вторая
# предельные сроки в рабочих днях с продлением: категория -> (налоговым органом, вышестоящим налоговым органом, уполномоченным органом)
EXTENSION_CAPS = {
    'single_location': (40, 50, 50),          # п. 2: ЮЛ без структурных подразделений, ИП, постоянные учреждения при одном месте нахождения
    'multi_location': (65, 160, 160),         # п. 3: ЮЛ со структурными подразделениями, постоянные учреждения при нескольких местах
    'monitored': (75, 180, 180),              # п. 4: налогоплательщики на налоговом мониторинге
}


APPOINTED_BY = ('tax_authority', 'authorized')
EXTENDED_BY = ('tax_authority', 'higher', 'authorized', 'none')
AUDIT_FORMS = ('', 'time_study')


def audit_max_workdays(category: str, appointed_by: str = 'tax_authority', extended_by: str = 'tax_authority', form: str = '',
                       start: date | None = None, large_entrepreneur: bool = False, foreign_request: bool = False, is_workday=None,
                       vat_excess_topic: bool = False) -> int | None:
    """НК ст. 163 п. 1-5: срок налоговой проверки по предписанию не более 30 рабочих дней; продлевается до предельных значений категории: налоговым органом (appointed_by 'tax_authority',
    extended_by 'tax_authority') или вышестоящим ('higher'), проверка уполномоченного органа ('authorized') до предела уполномоченного органа. Без продления (extended_by 'none') 30 дней.
    НК ст. 163 п. 9: хронометражное обследование (form 'time_study') не более 30 рабочих дней (CHRONOMETRY_MAX_WORKDAYS), без продления.
    Правки по норме (sources/nk/st_0163.txt):
    - п. 3 пп. 2) (строка 12) и п. 4 пп. 2) (строка 18): проверку уполномоченного органа «может быть продлен уполномоченным органом»; продление иным органом
      (extended_by не 'authorized') нормой не предусмотрено, предел 30 (п. 1). Для п. 2 пп. 2) (строка 7) продлевающий орган не назван, прежнее поведение.
    - п. 3 ч. 2 (строка 13): проверка по п. 2 и 3 не более 180 календарных дней со дня начала, кроме субъектов крупного предпринимательства и иностранного
      запроса: при заданной дате начала start предел в рабочих днях не больше числа рабочих дней среди 180 календарных дней, начиная с дня start
      (is_workday по умолчанию nk.core.calendar.is_workday); large_entrepreneur, foreign_request: календарного предела нет.
    - п. 8 (строка 44): тематическая проверка по подтверждению превышения НДС (vat_excess_topic=True) идёт в сроки § 2 главы 10 (ст. 128 п. 5: возврат в
      течение 55 рабочих дней после срока декларации), а не в сроки п. 1-5: None (предела в рабочих днях от вручения предписания норма не даёт).
    - category, appointed_by, extended_by, form вне перечней: ValueError."""
    if category not in EXTENSION_CAPS:
        raise ValueError(f'category: {category!r}, допустимо {tuple(EXTENSION_CAPS)} (НК ст. 163 п. 2-4)')
    if appointed_by not in APPOINTED_BY:
        raise ValueError(f'appointed_by: {appointed_by!r}, допустимо {APPOINTED_BY} (НК ст. 163 п. 2-4)')
    if extended_by not in EXTENDED_BY:
        raise ValueError(f'extended_by: {extended_by!r}, допустимо {EXTENDED_BY} (НК ст. 163 п. 2-4)')
    if form not in AUDIT_FORMS:
        raise ValueError(f'form: {form!r}, допустимо {AUDIT_FORMS} (НК ст. 163 п. 9)')
    if form == 'time_study':
        return CHRONOMETRY_MAX_WORKDAYS
    if vat_excess_topic:
        return None
    caps = EXTENSION_CAPS[category]
    if extended_by == 'none':
        cap = BASE_WORKDAYS
    elif appointed_by == 'authorized':
        # п. 3 пп. 2), п. 4 пп. 2): продлевает только уполномоченный орган
        cap = caps[2] if (extended_by == 'authorized' or category == 'single_location') else BASE_WORKDAYS
    else:
        cap = caps[1] if extended_by == 'higher' else caps[0]
    if start is not None and category in ('single_location', 'multi_location') and not (large_entrepreneur or foreign_request):
        if is_workday is None:
            from nk.core.calendar import is_workday
        wd180 = sum(1 for k in range(MAX_CALENDAR_DAYS_MULTI) if is_workday(start + timedelta(days=k)))
        cap = min(cap, wd180)
    return cap


def audit_calendar_limit_ok(category: str, calendar_days: int, large_entrepreneur: bool = False, foreign_request: bool = False) -> bool:
    """НК ст. 163 п. 3 часть вторая: для проверок по пп. 2 и 3 (кроме субъектов крупного предпринимательства и проверок с запросом в иностранные государства) срок не более 180 календарных дней
    со дня начала. Для категории single_location и multi_location (monitored без календарного предела по этой части)."""
    if category == 'monitored' or large_entrepreneur or foreign_request:
        return True
    return calendar_days <= MAX_CALENDAR_DAYS_MULTI


def suspension_excluded_from_audit_term(monitored: bool = False, liquidation: bool = False, topic: str | None = None, criminal_procedure: bool = False,
                                        document_request: bool = False, preliminary_act: bool = False, form: str = '') -> bool:
    """НК ст. 163 п. 6: срок приостановления не включается в срок проверки: налогоплательщиков на налоговом мониторинге; при ликвидации или прекращении деятельности; по вопросам
    трансфертного ценообразования ('transfer_pricing'), подтверждения превышения НДС ('vat_excess'), возврата подоходного налога нерезидента ('nonresident_refund'), изложенным в жалобе
    ('appeal'); по основаниям УПК; при требовании о представлении документов; при предварительном акте и возражении. Иные приостановления включаются в срок. Хронометражное обследование (form 'time_study', п. 9 ст. 163, срок 30 рабочих дней без продления и приостановления): приостановление не применяется,
    False."""
    if form == 'time_study':
        return False
    return (monitored or liquidation or topic in ('transfer_pricing', 'vat_excess', 'nonresident_refund', 'appeal') or criminal_procedure or document_request or preliminary_act)


def indirect_method_applies_to_individual(declared_income: float, property_expenses_registered: float, confirmed_other_sources: float = 0.0,
                                          accounting_breach_or_lost_records: bool = False) -> bool:
    """НК ст. 173 п. 5: косвенный метод определения дохода физического лица применяется, если доходы, отражённые в декларациях, меньше расходов на приобретение имущества, подлежащего
    государственной или иной регистрации (в РК и за пределами РК). Метод определяет уполномоченный орган, сам расчёт в норме не задан.
    Расходы сравниваются не только с декларированным доходом, но и с подтверждёнными документально источниками (ст. 173 п. 3 ч. 2: документы о доходах, обязательства, например кредит,
    данные третьих лиц): confirmed_other_sources. Пример: доход 1 млн, кредит 4 млн, покупка 5 млн -> метод не применяется (источники покрывают расходы).
    Ст. 173 п. 1 (sources/nk/st_0173.txt строки 2-3): косвенный метод применяется также «в случае нарушения порядка ведения учета, при утрате или уничтожении
    учетной документации» (непредставление документов по требованию налогового органа): accounting_breach_or_lost_records=True (факт) даёт True без сравнения п. 5."""
    if accounting_breach_or_lost_records:
        return True
    return declared_income + max(confirmed_other_sources, 0.0) < property_expenses_registered


def documents_request_deadline(delivered: date, is_workday=None) -> date:
    """НК ст. 172 п. 3: срок исполнения требования о представлении или восстановлении документов 30 рабочих дней со дня, следующего за днём вручения."""
    from nk.admin.closure import add_workdays
    return add_workdays(delivered, 30, is_workday or (lambda d: d.weekday() < 5))


def documents_requirement_deadline(delivered: date, is_workday=None, extended: bool = False) -> date:
    """НК ст. 164 п. 2: срок исполнения требования о представлении документов при проверке 10 рабочих дней со дня, следующего за днём вручения; по ходатайству налогоплательщика о дополнительном
    сроке налоговый орган может продлить до тридцати рабочих дней исходя из объёма документов (extended=True: предел 30 рабочих дней, 02.03.2026 -> 13.04.2026)."""
    from nk.admin.closure import add_workdays
    return add_workdays(delivered, 30 if extended else 10, is_workday or (lambda d: d.weekday() < 5))
