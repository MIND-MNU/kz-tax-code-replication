"""НК ст. 122, 125-131: зачёт и возврат излишне уплаченных сумм и суммы превышения НДС."""
from datetime import date, timedelta
from typing import Callable
from nk.admin.closure import add_workdays
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

CONSTANT_SALES_SHARE = 0.70     # ст. 126 п. 2 пп. 2)
SIMPLIFIED_SHARE = 0.50         # ст. 127 п. 2 пп. 2)
SIMPLIFIED_DAYS = 15            # ст. 127 п. 4
THEMATIC_DAYS = 55              # ст. 128 п. 5
CONCLUSION_DAYS = 10            # ст. 128 п. 5 часть вторая
NO_APPLICATION_DAYS = 10        # ст. 125 п. 6 часть вторая
INVESTMENT_PERIODS = 20         # ст. 129 п. 9 пп. 1) (возврат равными долями)
BIG_PROJECT_MRP = 150_000_000    # ст. 129 п. 7 пп. 2): стоимость проекта выше 150 000 000 МРП на 1 января финансового года
BIG_PROJECT_REFUND_WORKDAYS = 55  # ст. 129 п. 9 пп. 2)


def constant_zero_rate_sales(shares_last_three_periods: list) -> bool:
    """НК ст. 126 п. 2: постоянная реализация по нулевой ставке: в трёх последовательных налоговых периодах (в каждом) доля оборота по нулевой ставке в общем облагаемом обороте
    не менее 70%."""
    return len(shares_last_three_periods) >= 3 and all(s >= CONSTANT_SALES_SHARE for s in shares_last_three_periods[-3:])


TRANSPORT_VOLUME_MEASURES = {'A': 'tonnes', 'B': 'tonne_km', 'C': 'revenue'}   # развилка Р3.9-К126 (docs/razvilki.md): единица «физического объема»


def refundable_excess(excess: float, credit_for_zero_rate_turnover: float, constant: bool, intl_transport_volume_share: float | None = None, credit_period: float = 0.0,
                      zero_rate_shares: list | None = None, intl_cap_by_excess: bool = True, transport_volumes: dict | None = None,
                      reading_k126: str = 'A') -> float:
    """НК ст. 126 п. 1, 2: при постоянной реализации возврату подлежит вся сумма превышения; при непостоянной часть налога, отнесённого в зачёт по товарам, работам, услугам для
    оборота по нулевой ставке (в пределах превышения). При международных перевозках: сумма превышения = удельный вес физического объёма международных перевозок x зачёт за период.
    zero_rate_shares: доли оборота по нулевой ставке в общем облагаемом обороте за последние налоговые периоды (п. 2 пп. 1), 2) и ч. 2: три последовательных периода, в каждом не
    менее 70 %; 0,0 в периоде: реализации не было); если заданы, постоянная реализация определяется по ним через constant_zero_rate_sales, флаг constant не читается.
    intl_cap_by_excess: в тексте п. 2 ч. 3 предела суммой превышения нет (удельный вес x зачёт за период); True (по умолчанию, прежнее) сумма не больше превышения (п. 1 вводная часть:
    возврату подлежит сумма превышения, ст. 125 п. 1); False ровно по формуле ч. 3.
    transport_volumes: объёмы перевозок для удельного веса, если он не задан числом: {'tonnes': (международные, все), 'tonne_km': (...), 'revenue': (...)}; мера по развилке Р3.9-К126
    reading_k126: 'A' (по умолчанию) тонны (натуральная мера, русский текст «физического объема»), 'B' тонно-километры, 'C' фактический объём по выручке (каз. «іс жүзіндегі көлемі»).
    Иное значение: ValueError."""
    if reading_k126 not in TRANSPORT_VOLUME_MEASURES:
        raise ValueError(f'reading_k126 {reading_k126!r}: допустимо {tuple(TRANSPORT_VOLUME_MEASURES)}')
    if intl_transport_volume_share is None and transport_volumes is not None:     # ст. 126 п. 2 ч. 3, развилка Р3.9-К126
        intl, total = transport_volumes[TRANSPORT_VOLUME_MEASURES[reading_k126]]
        intl_transport_volume_share = intl / total if total > 0 else 0.0
    if intl_transport_volume_share is not None:
        amount = intl_transport_volume_share * credit_period
        return min(max(excess, 0.0), amount) if intl_cap_by_excess else max(amount, 0.0)
    if zero_rate_shares is not None:      # ст. 126 п. 2 пп. 1), 2), ч. 2
        constant = constant_zero_rate_sales(zero_rate_shares)
    return max(excess, 0.0) if constant else min(max(excess, 0.0), max(credit_for_zero_rate_turnover, 0.0))


def simplified_refund_allowed(monitoring_with_zero_rate_in_year: bool, zero_rate_share: float, has_unexecuted_notice: bool, confirmed_refund_in_last_12_months: bool,
                              on_monitoring: bool = True, zero_rate_in_year: bool = True, confirmed_by_audit: bool = True,
                              confirmation_date: date | None = None, claim_date: date | None = None, variant: str = 'B') -> bool:
    """НК ст. 127 п. 2, 3: право на упрощённый порядок у состоящих на налоговом мониторинге и совершавших в году обороты по нулевой ставке либо с долей таких оборотов не менее
    50%; возврат при условиях: нет неисполненного уведомления на дату требования и в предыдущие 12 месяцев была подтверждённая проверкой сумма к возврату. (В п. 3 «указанным в пункте 1»:
    вероятно, п. 2, находка Н2.1-3.)
    Признаки пп. 1) п. 2 раздельно (по умолчанию True, прежний результат по флагу monitoring_with_zero_rate_in_year): on_monitoring (состоит на налоговом мониторинге), zero_rate_in_year
    (в календарном году были обороты по нулевой ставке). Условие п. 3 пп. 2) раздельно: confirmed_by_audit (сумма подтверждена «по результатам налоговой проверки», а не, например,
    в упрощённом порядке без проверки, п. 1); confirmation_date и claim_date (если обе заданы: подтверждение в течение двенадцати месяцев, предшествующих дате требования).
    Развилка Р4.2-1 (docs/v4/razvilki.md): variant 'B' (по умолчанию) пп. 1) и 2) альтернативны; 'A' нужны оба (как nk/applied/impvat/uproshchen.py::eligible). Иное: ValueError."""
    if variant not in ('A', 'B'):
        raise ValueError(f"variant {variant!r}: допустимо 'A' или 'B'")
    prong1 = monitoring_with_zero_rate_in_year and on_monitoring and zero_rate_in_year      # п. 2 пп. 1)
    prong2 = zero_rate_share >= SIMPLIFIED_SHARE                                            # п. 2 пп. 2)
    right = (prong1 and prong2) if variant == 'A' else (prong1 or prong2)
    confirmed = confirmed_refund_in_last_12_months and confirmed_by_audit                  # п. 3 пп. 2)
    if confirmed and confirmation_date is not None and claim_date is not None:
        try:
            year_before = claim_date.replace(year=claim_date.year - 1)
        except ValueError:      # 29 февраля
            year_before = date(claim_date.year - 1, 2, 28)
        confirmed = year_before <= confirmation_date < claim_date
    return right and not has_unexecuted_notice and confirmed


def refund_deadline(kind: str, base: date, is_workday: Callable[[date], bool], reading_64: str = 'B', declaration_deadline: date | None = None) -> date:
    """Срок возврата суммы превышения: 'simplified' 15 рабочих дней со дня представления требования (ст. 127 п. 4); 'thematic' 55 рабочих дней со дня истечения срока представления
    декларации с требованием (ст. 128 п. 5, base: этот срок); 'conclusion' 10 рабочих дней со дня вручения заключения к акту (ст. 128 п. 5); 'no_application' 10 рабочих дней со дня
    представления заявления, если оно не представлено в срок (ст. 125 п. 6); 'art129_big_project' 55 рабочих дней после истечения последней даты представления
    декларации с требованием по ст. 129 п. 7 пп. 2) (ст. 129 п. 9 пп. 2), sources/nk/st_0129.txt; I11b, замечание аудитора: вид не был закодирован; base: эта
    дата; перенос по Р2-4-21, как у 'thematic', та же формулировка «после истечения последней даты, установленной ... для представления ... декларации»).
    Развилка Р2-4-21 (НК ст. 64 п. 2 ч. 2) для 'thematic': срок представления декларации, последний день которого нерабочий, истекает в ближайший рабочий день:
    reading_64 'B' (по умолчанию) отсчёт 55 рабочих дней от этого рабочего дня (15.08.2026 сб -> 17.08.2026 пн); 'A' от base без переноса. Иное: ValueError.
    Переходное положение (ст. 833): требование, представленное до 01.01.2026 ('simplified', base: дата требования), рассматривается по Кодексу 2017 года: статья 434 пункт 3 Кодекса
    2017 года (sources/nk2017/nk2017_na_2025-12-26_rus.txt строка 9017): пятнадцать рабочих дней после истечения последней даты представления декларации (статья 424 Кодекса 2017 года:
    не позднее 15 числа второго месяца после квартала; статья 38 пункт 2: перенос с нерабочего дня). declaration_deadline: эта дата; None: ближайшее 15 февраля, мая, августа или ноября,
    не раньше base (декларация представлена в срок). Другие виды до 2026 года по Кодексу 2017 года не закодированы (считаются по сроку нового Кодекса)."""
    days = {'simplified': SIMPLIFIED_DAYS, 'thematic': THEMATIC_DAYS, 'conclusion': CONCLUSION_DAYS, 'no_application': NO_APPLICATION_DAYS,
            'art129_big_project': BIG_PROJECT_REFUND_WORKDAYS}
    if kind not in days:
        raise ValueError(f'kind {kind!r}: допустимо {tuple(days)}')
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимо 'A' или 'B'")

    def shift(d):      # ст. 64 п. 2 ч. 2 (статья 38 пункт 2 Кодекса 2017 года): ближайший следующий рабочий день
        while not is_workday(d):
            d += timedelta(days=1)
        return d

    if kind == 'simplified' and base < date(2026, 1, 1):     # ст. 833: требование до 01.01.2026
        dl = declaration_deadline
        if dl is None:
            dl = min(date(y, m, 15) for y in (base.year, base.year + 1) for m in (2, 5, 8, 11) if date(y, m, 15) >= base)
        return add_workdays(shift(dl), SIMPLIFIED_DAYS, is_workday)
    if kind in ('thematic', 'art129_big_project') and reading_64 == 'B':
        base = shift(base)
    return add_workdays(base, days[kind], is_workday)


def investment_refund_schedule(total: float, periods: int = INVESTMENT_PERIODS) -> list:
    """НК ст. 129 п. 9 пп. 1): возврат равными долями в течение двадцати налоговых периодов, начиная со следующего за периодом представления требования (по требованию по пп. 1) и 3) п. 7)."""
    return [total / periods] * periods


REFUND_SCHEDULE_PROJECT_KINDS = ('subsoil_export', 'construction')     # ст. 129 п. 7 пп. 1) и пп. 2), 3)


def refund_schedule_kind(project_kind: str, project_cost: float = 0.0, mrp: float = 4325.0, investment_project: bool = True, purchases_after_2024: bool = True,
                         act_after_notice: bool = True, subsoil_contract_kind: str = 'general', within_limitation: bool = True,
                         production_purpose: bool = True, first_commissioning_in_rk: bool = True, long_term_contract: bool = True,
                         reading_129_p7: str = 'A', claim_quarter: tuple | None = None, last_declaration_date: date | None = None, is_workday=None):
    """НК ст. 129 п. 7, 9: выбор графика возврата превышения НДС по виду проекта. 'subsoil_export' (пп. 1) п. 7: начало экспорта полезных ископаемых контракта на недропользование) и
    'construction' по проектам, не предусмотренным пп. 2) (пп. 3) п. 7): двадцать налоговых периодов равными долями ('installments_20', п. 9 пп. 1)). 'construction' по инвестиционному проекту
    со стоимостью зданий и сооружений выше 150 000 000 МРП на 1 января (пп. 2) п. 7): единовременно в течение 55 рабочих дней после последней даты представления декларации ('lump_55_workdays',
    п. 9 пп. 2)). Порог в 2026 году: 150 000 000 x 4 325 = 648 750 000 000 тг (648,75 млрд тг). project_kind вне REFUND_SCHEDULE_PROJECT_KINDS: ValueError.
    None (возврата по ст. 129 нет): subsoil_contract_kind не 'general' (п. 1 пп. 1), п. 7 пп. 1): общераспространённые полезные ископаемые, подземные воды, лечебные грязи; перечень
    SUBSOIL_CONTRACT_KINDS); within_limitation=False (п. 7 пп. 1), 3) «с учетом срока исковой давности», ст. 125 п. 4); для 'construction' production_purpose=False (п. 1 пп. 2),
    п. 5: не промышленное здание, склад, здание транспорта, связи, нежилое сельскохозяйственное здание; сооружение спорта, отдыха, административное, стоянки, парковки, гостиничное и т. п.;
    классификатор основных фондов в sources отсутствует), first_commissioning_in_rk=False (не впервые вводимые, реконструкция), long_term_contract=False (не по долгосрочному контракту).
    Развилка ст. 129 п. 7 пп. 3) (в реестрах нет, предложена в docs/v5/yadro/p04.md): покупки до 01.01.2024 по инвестиционному проекту выше порога (purchases_after_2024=False):
    reading_129_p7 'A' (по умолчанию) идут по пп. 3), двадцать долей; 'B' (пп. 3) «по проектам, не предусмотренным подпунктом 2)»: проект пп. 2) предусмотрен) возврата по п. 7 нет, None.
    Сроки п. 9 (если заданы): claim_quarter (год, квартал представления требования) для 'installments_20': словарь с 'conclusion_by' (не позднее 5 числа второго месяца квартала
    требования) и 'payments_by' (двадцать дат: не позднее 25 числа второго месяца каждого из двадцати кварталов, начиная со следующего); last_declaration_date (последняя дата
    представления декларации с требованием) и is_workday для 'lump_55_workdays': словарь с 'refund_by' (big_project_refund_deadline). Без них возвращается строка вида графика."""
    if project_kind not in REFUND_SCHEDULE_PROJECT_KINDS:
        raise ValueError(f'project_kind {project_kind!r}: допустимо {REFUND_SCHEDULE_PROJECT_KINDS}')
    if subsoil_contract_kind not in SUBSOIL_CONTRACT_KINDS:
        raise ValueError(f'subsoil_contract_kind {subsoil_contract_kind!r}: допустимо {SUBSOIL_CONTRACT_KINDS}')
    if reading_129_p7 not in ('A', 'B'):
        raise ValueError(f"reading_129_p7 {reading_129_p7!r}: допустимо 'A' или 'B'")
    if not within_limitation:       # ст. 129 п. 7 пп. 1), 3); ст. 125 п. 4
        return None
    if project_kind == 'subsoil_export' and subsoil_contract_kind != 'general':    # ст. 129 п. 1 пп. 1), п. 7 пп. 1)
        return None
    if project_kind == 'construction' and not (production_purpose and first_commissioning_in_rk and long_term_contract):   # ст. 129 п. 1 пп. 2), п. 5
        return None
    big = project_kind == 'construction' and project_cost > BIG_PROJECT_MRP * mrp and investment_project and act_after_notice
    # пп. 2) п. 7: инвестиционный проект, акт СМР после принятия уведомления о начале работ, покупки после 1 января 2024 года; иначе пп. 3) и двадцать долей
    if big and purchases_after_2024:
        kind = 'lump_55_workdays'
    elif big and reading_129_p7 == 'B':     # пп. 3) «по проектам, не предусмотренным подпунктом 2)»
        return None
    else:
        kind = 'installments_20'
    if kind == 'installments_20' and claim_quarter is not None:     # ст. 129 п. 9 пп. 1)
        y, q = claim_quarter
        second_month = lambda yy, qq: date(yy, 3 * (qq - 1) + 2, 1)
        pays = []
        for i in range(1, INVESTMENT_PERIODS + 1):
            k = (q - 1) + i
            pays.append(second_month(y + k // 4, k % 4 + 1).replace(day=25))
        return {'kind': kind, 'conclusion_by': second_month(y, q).replace(day=5), 'payments_by': pays}
    if kind == 'lump_55_workdays' and last_declaration_date is not None:     # ст. 129 п. 9 пп. 2)
        return {'kind': kind, 'refund_by': big_project_refund_deadline(last_declaration_date, is_workday)}
    return kind


def big_project_refund_deadline(last_declaration_date: date, is_workday) -> date:
    """НК ст. 129 п. 9 пп. 2): возврат в течение пятидесяти пяти рабочих дней после истечения последней даты представления декларации с требованием о возврате."""
    return add_workdays(last_declaration_date, BIG_PROJECT_REFUND_WORKDAYS, is_workday)


def overpayment_claim_last_year(payment_year: int, limitation_years: int) -> int:
    """НК ст. 122 п. 5: излишне (ошибочно) уплаченная сумма (кроме госпошлины) подлежит зачёту и возврату, если уплачена в пределах срока исковой давности, начиная с календарного года,
    следующего за годом уплаты: последний год для требования = год уплаты + срок давности (3 или 5 лет)."""
    return payment_year + limitation_years


def state_fee_refund_deadline(payment_date: date, reading_64: str = 'B') -> date:
    """НК ст. 122 п. 5 часть вторая: излишне уплаченная госпошлина возвращается при представлении документов на возврат в течение трёх лет со дня уплаты: день уплаты + 3 года
    (10.03.2026 -> 10.03.2029; 29 февраля -> 28 февраля).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    try:
        return shift_64(payment_date.replace(year=payment_date.year + 3), reading_64)
    except ValueError:
        return shift_64(date(payment_date.year + 3, 2, 28), reading_64)


AUTO_OFFSET_ORDER = ('current_same_type_due', 'arrears_same_type', 'arrears_other_types', 'penalties', 'fines')   # ст. 122 п. 2 пп. 1)-4)


def auto_offset(overpaid: float, claims: dict) -> dict:
    """НК ст. 122 п. 2: зачёт излишне уплаченной суммы без заявления в последовательности: пп. 1) исчисленные, начисленные суммы того же вида налога со наступившим сроком
    ('current_same_type_due'); пп. 2) недоимка по тому же виду ('arrears_same_type'), затем по иным видам ('arrears_other_types'); пп. 3) пени в той же последовательности ('penalties');
    пп. 4) штрафы ('fines'). claims: вид требования -> сумма; возвращает зачтено по каждому виду и остаток излишне уплаченного."""
    left = max(overpaid, 0.0)
    out = {}
    for k in AUTO_OFFSET_ORDER:
        part = min(left, max(claims.get(k, 0.0), 0.0))
        out[k] = part
        left -= part
    out['remainder'] = left
    return out


def refund_after_offset(overpaid: float, tax_debt: float) -> dict:
    """НК ст. 122 п. 4 ч. 3-5: возврат производится при отсутствии налоговой задолженности; при её наличии сначала зачёт по пп. 2) п. 3, возврату подлежит остаток суммы после зачёта."""
    off = min(max(overpaid, 0.0), max(tax_debt, 0.0))
    return {'offset': off, 'refund': max(overpaid, 0.0) - off}


NOT_REFUNDABLE = ('road_transit_fee', 'consular_fee', 'signing_bonus', 'subsoil_license_land_fee', 'wildlife_fee', 'aifc_residency_fee', 'excise_marked_goods', 'forest_fee',
                  'registration_fee', 'license_fee', 'state_duty')     # ст. 121 п. 3 пп. 1)-11)


def overpaid_amount(paid: float, computed_or_accrued: float, offset_to_other: float = 0.0, refunded: float = 0.0) -> float:
    """НК ст. 120 п. 1, 2: излишне уплаченная сумма = положительная разница между уплаченной и исчисленной (начисленной) суммами с учётом сумм, зачтённых в счёт другого налога и
    возвращённых (виды п. 3 ст. 120 считать через `overpaid_amount_p3`; для НДС: за налоговый период, с учётом расчётов предыдущих периодов, передавайте нарастающие суммы)."""
    return max(paid - computed_or_accrued - max(offset_to_other, 0.0) - max(refunded, 0.0), 0.0)


# НК ст. 120 п. 3: виды, у которых излишне уплаченной признаётся вся уплаченная сумма при указанном условии (ключ: вид -> условие)
# Коды видов те же, что в NOT_REFUNDABLE (ст. 121 п. 3); условия пп. 1)-5) хранятся отдельно от кода вида (Д2-14 п. 1)
OVERPAID_P3_KINDS = {
    'registration_fee': ('action_not_done',), 'license_fee': ('action_not_done',), 'radio_spectrum_fee': ('action_not_done',),
    'aifc_residency_fee': ('action_not_done', 'mfca_refused'),                               # пп. 1) и пп. 2)
    'state_duty': ('action_not_done',), 'forest_fee': ('action_not_done',),                  # пп. 1)
    'excise_marked_goods': ('production_ceased_marks_returned',),                            # пп. 3)
    'signing_bonus': ('auction_invalid',),                                                   # пп. 4)
    'nonresident_income_tax_treaty': ('treaty_refund',),                                     # пп. 5)
}


def overpaid_amount_p3(kind: str, paid: float, treaty_refundable: float | None = None, reading: str = 'B', **conditions: bool) -> float:
    """НК ст. 120 п. 1 ч. 2 и п. 3: для видов п. 3 часть первая п. 1 не применяется: излишне уплаченной признаётся вся уплаченная сумма, если выполнено любое из условий вида
    (OVERPAID_P3_KINDS: action_not_done, mfca_refused, production_ceased_marks_returned, auction_invalid, treaty_refund, передаётся как именованный аргумент True).
    Пример: госпошлина 10 000 уплачена, действие не совершено (action_not_done=True): 10 000, а не 0 (overpaid_amount(10000, 10000) даёт 0). Условия нет: 0.
    Развилка Р2-1-2 (пп. 5), подоходный налог нерезидента по договору): Б (по умолчанию, ст. 700 п. 7: решение о возврате полностью или в части, сумма на заявлении по договору) только часть,
    подлежащая возврату по договору (treaty_refundable); А (reading='A') вся уплаченная или перечисленная сумма: удержано 150 000, по ставке договора 100 000: Б 50 000, А 150 000.
    Если treaty_refundable не задана, возвращается вся уплаченная сумма.
    Для вида вне п. 3 вызывать `overpaid_amount`."""
    if not any(conditions.get(c) for c in OVERPAID_P3_KINDS[kind]):
        return 0.0
    if kind == 'nonresident_income_tax_treaty' and reading == 'B' and treaty_refundable is not None:
        return max(min(paid, treaty_refundable), 0.0)
    return max(paid, 0.0)


P4_KIND_SUFFIX_EXPLICIT = ('tax', 'land_fee', 'water_fee', 'ecology_fee')          # ст. 121 п. 4: налог, плата за землю, воду, негативное воздействие
STATE_DUTY_NO_REFUND_REASONS = ('claim_withdrawn', 'claims_reduced', 'writ_cancelled')   # п. 2 пп. 2): отказ от иска, уменьшение требований, отмена судебного приказа


P4_TAX_CODES = ('tax', 'vat', 'excise', 'excise_marked_goods', 'cit', 'pit', 'signing_bonus')   # ст. 121 п. 4 «налога»: виды ст. 201 п. 1 пп. 1) (акциз, НДС, специальные платежи
# недропользователей) под кодами модуля без окончания '_tax'
ART_120_CASES = ('p3', 'p4')     # ст. 120 п. 3 (зачёт и возврат) и п. 4 («для целей возврата»)
OFFSET_OPERATIONS = ('offset', 'refund')


def offset_or_refund_allowed(kind: str, years_since_payment: float | None = None, limitation_years: int = 3, suspended_reporting_or_audit: bool = False,
                             within_art_120_p3_p4_exception: bool = False, other_taxpayer_debt: bool = False, structural_unit_pair: bool = False,
                             operation: str = 'offset', state_duty_reason: str | None = None, vat_excess_against_deferred_vat: bool = False,
                             foreign_internet_company_vat: bool = False, art_120_case: str | None = None, payment_date: date | None = None,
                             claim_date: date | None = None, signing_bonus_p4_reading: str = 'A') -> bool:
    """НК ст. 121: зачёт и возврат не допускаются: другому налогоплательщику (кроме юрлица и его структурного подразделения, п. 1); госпошлина никогда не засчитывается (п. 2 пп. 1),
    operation='offset') и не возвращается при отказе от иска, уменьшении требований, отмене судебного приказа (п. 2 пп. 2), state_duty_reason); виды из NOT_REFUNDABLE, кроме случаев п. 3 и 4
    ст. 120 (п. 3); любого налога, платы за землю, воду, негативное воздействие в период приостановления отчётности и налоговой проверки (п. 4: любой налог, kind 'tax', оканчивающийся
    на '_tax' или из P4_TAX_CODES, и три платы); превышение НДС по декларации не засчитывается в НДС по решению об отсрочке (рассрочке) (п. 5, operation='offset'); после истечения срока
    исковой давности (п. 6; сумма списывается); НДС иностранной интернет-компании возврату не подлежит (п. 7, operation='refund').
    operation: 'offset' или 'refund'; иное ValueError.
    art_120_case: какой случай ст. 120 снимает запрет ст. 121 п. 3 (читается при within_art_120_p3_p4_exception): 'p3' (п. 3: зачёт и возврат), 'p4' (п. 4: излишне уплаченной сумма
    признаётся только «для целей возврата», зачёт запрещён); None: 'p3' для видов с условием п. 3 (OVERPAID_P3_KINDS), иначе 'p4' (у сбора за проезд, консульского сбора, платы за землю
    по лицензии недр, платы за животный мир случаев п. 3 нет). Штраф ('fine'): зачёт по ст. 122 п. 1 только для налога, платежа в бюджет и пеней, штраф только возвращается (ст. 120 п. 4 пп. 1), 2)).
    Срок (ст. 122 п. 5): payment_date и claim_date, если заданы: суммы, уплаченные в текущем году и в предыдущие годы в пределах срока исковой давности, считая с года, следующего за
    годом уплаты (год требования не позже года уплаты + limitation_years); госпошлина: три года со дня уплаты (ч. 2, limitation_years не читается). Только years_since_payment:
    не больше limitation_years: в срок; не меньше limitation_years + 1: вне срока; между ними исход зависит от дня уплаты в году: ValueError (передайте даты). Госпошлина по годам:
    больше 3 лет: вне срока.
    Развилка Р3.9-К121 (I11b, возврат аудитора): подписной бонус в запрете п. 4 «излишне уплаченная сумма налога» (sources/nk/st_0121.txt:21).
    signing_bonus_p4_reading 'A' (по умолчанию, прежнее поведение): бонус входит в группу «налоги» ст. 201 п. 1 пп. 1) («специальные платежи и налоги
    недропользователей», st_0201.txt:9), запрет действует; 'B': ст. 753 п. 3 (st_0753.txt:4-5) называет бонус специальным платежом, отдельно от налогов,
    а п. 4 (в отличие от п. 1 «налога, платежа в бюджет») платежей не называет: запрета нет. Иное значение ValueError."""
    if operation not in OFFSET_OPERATIONS:
        raise ValueError(f'operation {operation!r}: допустимо {OFFSET_OPERATIONS}')
    if art_120_case is not None and art_120_case not in ART_120_CASES:
        raise ValueError(f'art_120_case {art_120_case!r}: допустимо {ART_120_CASES}')
    if other_taxpayer_debt and not structural_unit_pair:
        return False
    if kind == 'fine' and operation == 'offset':      # ст. 122 п. 1; ст. 120 п. 4 «для целей возврата»
        return False
    if kind == 'state_duty':
        if operation == 'offset':
            return False
        if state_duty_reason in STATE_DUTY_NO_REFUND_REASONS:
            return False
    if kind in NOT_REFUNDABLE:
        if not within_art_120_p3_p4_exception:
            return False
        case = art_120_case or ('p3' if kind in OVERPAID_P3_KINDS else 'p4')
        if case == 'p4' and operation == 'offset':    # ст. 120 п. 4 вводная часть: «для целей возврата»
            return False
    if signing_bonus_p4_reading not in ('A', 'B'):
        raise ValueError(f"signing_bonus_p4_reading {signing_bonus_p4_reading!r}: допустимо 'A' или 'B' (развилка Р3.9-К121)")
    p4_kind = kind in P4_KIND_SUFFIX_EXPLICIT or kind in P4_TAX_CODES or kind.endswith('_tax')
    if kind == 'signing_bonus' and signing_bonus_p4_reading == 'B':      # Р3.9-К121 вариант Б: бонус платёж, а не «налог» п. 4
        p4_kind = False
    if p4_kind and suspended_reporting_or_audit:
        return False
    if vat_excess_against_deferred_vat and operation == 'offset':
        return False
    if foreign_internet_company_vat and operation == 'refund':
        return False
    if payment_date is not None and claim_date is not None:      # ст. 122 п. 5
        if kind == 'state_duty':
            return claim_date <= state_fee_refund_deadline(payment_date)
        return claim_date.year <= overpayment_claim_last_year(payment_date.year, limitation_years)
    if years_since_payment is not None:
        if kind == 'state_duty':          # ст. 122 п. 5 ч. 2: три года со дня уплаты
            return years_since_payment <= 3
        if years_since_payment <= limitation_years:
            return True
        if years_since_payment >= limitation_years + 1:
            return False
        raise ValueError('years_since_payment между сроком давности и сроком + 1 год: исход зависит от года уплаты (НК ст. 122 п. 5), передайте payment_date и claim_date')
    return True


def state_duty_refund_share(case: str) -> float:
    """НК ст. 120 п. 4 пп. 4): госпошлина возвращается при мировом соглашении, медиации в судах первой и апелляционной инстанции в полном объёме ('first_appeal'), в кассации в размере
    50% суммы, уплаченной при подаче кассационной жалобы ('cassation'); п. 4 пп. 5): в полном объёме в иных перечисленных случаях ('full')."""
    return {'first_appeal': 1.0, 'cassation': 0.5, 'full': 1.0}[case]


SUBSOIL_CONTRACT_KINDS = ('general', 'common_minerals', 'groundwater', 'therapeutic_mud')   # ст. 125 п. 2 пп. 2): три последних исключены


def excess_refund_categories(zero_rate_sales: bool = False, subsoil_contract: bool = False, construction_long_term_contract: bool = False,
                             subsoil_contract_kind: str = 'general', vat_payer: bool = True, subsoil_contract_lawful: bool = True,
                             long_term_contract: bool = True, production_purpose: bool = True, first_commissioning_in_rk: bool = True) -> bool:
    """НК ст. 125 п. 2: возврат суммы превышения НДС вправе получать плательщики: пп. 1) с реализацией по нулевой ставке; пп. 2) по контракту на недропользование (кроме общераспространённых
    полезных ископаемых, подземных вод, лечебных грязей); пп. 3) приобретающие товары, работы, услуги в связи со строительством по долгосрочному контракту зданий и сооружений
    производственного назначения, впервые вводимых в эксплуатацию в РК. subsoil_contract_kind: из SUBSOIL_CONTRACT_KINDS: 'general' или исключённые пп. 2) 'common_minerals'
    (общераспространённые полезные ископаемые), 'groundwater' (подземные воды), 'therapeutic_mud' (лечебные грязи); иное значение: ValueError.
    Факты (по умолчанию выполнены, прежний результат): vat_payer (вводная часть п. 2: «плательщикам налога»); subsoil_contract_lawful (пп. 2): контракт «заключенного в порядке,
    определенном законодательством Республики Казахстан»; законодательства о недропользовании в sources нет); для пп. 3) long_term_contract (долгосрочный контракт),
    production_purpose (здания и сооружения производственного назначения), first_commissioning_in_rk (впервые вводимые в эксплуатацию в РК; реконструкция действующего объекта: False)."""
    if subsoil_contract_kind not in SUBSOIL_CONTRACT_KINDS:
        raise ValueError(f'subsoil_contract_kind {subsoil_contract_kind!r}: допустимо {SUBSOIL_CONTRACT_KINDS}')
    if not vat_payer:     # ст. 125 п. 2 вводная часть: возврат плательщикам налога
        return False
    subsoil_ok = subsoil_contract and subsoil_contract_kind == 'general' and subsoil_contract_lawful
    construction_ok = construction_long_term_contract and long_term_contract and production_purpose and first_commissioning_in_rk   # пп. 3)
    return zero_rate_sales or subsoil_ok or construction_ok


def excess_after_exclusions(excess: float, credit_agri_procurement_invoices: float = 0.0, credit_minerals_in_kind: float = 0.0, credit_additional_periods: float = 0.0) -> float:
    """НК ст. 125 п. 3: возврату не подлежит сумма превышения, отнесённая в зачёт по счетам-фактурам заготовительной организации АПК (пп. 1)), по товарам, работам, услугам по
    полезным ископаемым, передаваемым в натуре (пп. 2)), и сложившаяся по периодам с дополнительным зачётом (пп. 3)). Исключаемая часть не больше самого превышения."""
    cut = max(credit_agri_procurement_invoices, 0.0) + max(credit_minerals_in_kind, 0.0) + max(credit_additional_periods, 0.0)
    return max(max(excess, 0.0) - cut, 0.0)


def refund_cap(refund: float, ledger_excess_on_payment_doc_date: float) -> float:
    """НК ст. 125 п. 9: возвращаемая сумма не больше суммы превышения в лицевом счёте на дату платёжного документа на возврат."""
    return min(max(refund, 0.0), max(ledger_excess_on_payment_doc_date, 0.0))


def late_refund_penalty(amount: float, daily_base_rates: list, insufficient_treasury_funds: bool = False, horizontal_monitoring: bool = False) -> float:
    """НК ст. 125 п. 10, ст. 5 пп. 2) абз. 3: пени в пользу налогоплательщика на сумму, по которой нарушен срок возврата, со дня, следующего за днём окончания срока, включая день возврата
    (те же кратность 1,25 или 0,65 и делитель дней года, Р2.1-1); при недостаточности средств на контрольном счёте наличности пени не начисляются."""
    from nk.admin.obligation import penalty_amount
    return 0.0 if insufficient_treasury_funds else penalty_amount(amount, daily_base_rates, horizontal_monitoring)


def unconfirmed_refund_repayment(refunded: float, daily_base_rates: list, late_penalties_paid: float = 0.0, horizontal_monitoring: bool = False) -> float:
    """НК ст. 125 п. 11: возвращённая из бюджета сумма, не подтверждённая по результатам контроля, уплачивается с пенями за каждый день с даты возврата до даты зачисления в бюджет;
    так же возвращаются выплаченные пени за несвоевременный возврат (с пенями). Возвращает сумму к уплате: основная сумма и выплаченные пени плюс пени на них."""
    from nk.admin.obligation import penalty_amount
    base = max(refunded, 0.0) + max(late_penalties_paid, 0.0)
    return base + penalty_amount(base, daily_base_rates, horizontal_monitoring)


def excess_in_kind_volume(transferred: float, due: float, overdue_obligation: float | None = None, in_kind_account: bool = True,
                          due_on_offset_date: float | None = None) -> float | dict:
    """НК ст. 124 п. 1: излишне переданный в натуральной форме объём полезных ископаемых по доле РК по разделу продукции = положительная разница между переданным и подлежащим передаче.
    П. 3: при наличии не исполненного в срок налогового обязательства по доле РК в натуральной форме налоговый орган без заявления зачитывает излишек в счёт погашения этого обязательства:
    при заданном overdue_obligation возвращает словарь: зачтено = min(излишек, неисполненное), остаток излишка и остаток обязательства.
    in_kind_account: п. 1 ч. 1 «При ведении лицевого счета в натуральной форме» (False: зачёта по статье нет, излишек к зачёту 0).
    due_on_offset_date: п. 1 ч. 2 объём, подлежащий передаче, «на дату проведения зачета» (если задан, заменяет due).
    overdue_obligation отрицательный: ValueError (обязательство п. 3 либо есть, либо нет)."""
    if overdue_obligation is not None and overdue_obligation < 0:
        raise ValueError('overdue_obligation не может быть отрицательным (НК ст. 124 п. 3)')
    if due_on_offset_date is not None:     # ст. 124 п. 1 ч. 2: на дату проведения зачёта
        due = due_on_offset_date
    excess = max(transferred - due, 0.0) if in_kind_account else 0.0   # ст. 124 п. 1 ч. 1
    if overdue_obligation is None:
        return excess
    offset = min(excess, max(overdue_obligation, 0.0))
    return {'excess': excess, 'offset': offset, 'excess_left': excess - offset, 'obligation_left': max(overdue_obligation, 0.0) - offset}


DIPLOMATIC_MIN_MRP = 8     # ст. 131 п. 3
GRANT_REFUND_DAYS = 30     # ст. 130 п. 2
DIPLOMATIC_REFUND_DAYS = 30  # ст. 131 п. 6


def refundable_credit_part_129(credit_exploration_and_development: float = 0.0, credit_construction: float = 0.0, excess: float | None = None) -> float:
    """НК ст. 129 п. 2 (ч. 2 пп. 2) «под ключ»: положения пп. 2) применяются и при строительстве «под ключ», credit_construction включает такие затраты):
    отдельным категориям (недропользователи, строительство производственных зданий и сооружений) возвращается часть суммы налога, отнесённого в зачёт по товарам,
    работам, услугам, приобретённым в период геологоразведки и обустройства месторождения (пп. 1)) и в связи со строительством, впервые вводимых в эксплуатацию (пп. 2));
    в пределах суммы превышения (excess), если она задана."""
    part = max(credit_exploration_and_development, 0.0) + max(credit_construction, 0.0)
    return part if excess is None else min(part, max(excess, 0.0))


def grant_vat_refund_conditions(grant_from_states_or_international: bool, bought_only_for_grant_purposes: bool, contract_with_grantee_or_appointed_executor: bool) -> bool:
    """НК ст. 130 п. 2 пп. 1)-3): возврат НДС, уплаченного поставщикам за счёт гранта, в течение 30 рабочих дней с даты налогового заявления при одновременных условиях: грант по линии государств,
    правительств, международных организаций; приобретено исключительно для целей гранта; реализация по договору с грантополучателем или назначенным им исполнителем."""
    return grant_from_states_or_international and bought_only_for_grant_purposes and contract_with_grantee_or_appointed_executor


def diplomatic_vat_refund_allowed(invoice_amount_with_vat: float, mrp: float = 4325.0, utilities: bool = False, mission_restricted: bool = False,
                                  treaty_or_reciprocity: bool = True, diplomatic_recipient: bool = True, mission_in_mfa_list: bool = True,
                                  purchased_in_rk: bool = True, documents_submitted: bool = True, family_member: bool = False,
                                  accreditation_copy: bool = True, payment_doc_amounts=None, vat_shown_separately: bool = True,
                                  violation_remedied: bool = False, restriction_conditions_met: bool = True,
                                  restriction_replaces_threshold: bool = False) -> bool:
    """НК ст. 131 п. 3: возврат НДС представительствам, если сумма по каждому счёту-фактуре и документу об оплате, включая налог, не меньше 8-кратного МРП на дату выписки счёта-фактуры
    (коммунальные услуги, связь, электроэнергия, вода, газ без порога). П. 2: для некоторых представительств по взаимности могут устанавливаться ограничения по размерам и условиям возврата
    (перечень утверждает МИД, в sources его нет): ограниченный размер в diplomatic_vat_refund_amount; условия перечня передаются фактами: restriction_conditions_met (условие перечня
    выполнено) и restriction_replaces_threshold (перечень устанавливает «иное», чем порог п. 3: порог не применяется); оба читаются только при mission_restricted.
    Факты (по умолчанию выполнены, прежний результат): treaty_or_reciprocity (п. 1: возврат предусмотрен международным договором или документом о взаимности);
    diplomatic_recipient (п. 1 пп. 1), 2): дипломатическое представительство или его персонал); mission_in_mfa_list (п. 1 ч. 2: представительство в перечне МИД);
    purchased_in_rk (п. 1: приобретено на территории РК); documents_submitted (п. 4 ч. 1: сводная ведомость и копии счетов-фактур и документов об уплате);
    family_member с accreditation_copy (п. 4 ч. 2: копии аккредитационных документов МИД на члена семьи персонала);
    payment_doc_amounts (п. 3: суммы документов, подтверждающих оплату; каждый не меньше 8 МРП; None: не заданы, проверяется только счёт-фактура);
    vat_shown_separately с violation_remedied (п. 7, 9: налог не выделен отдельной строкой: нарушение, при неустранении возврата нет)."""
    if not (treaty_or_reciprocity and diplomatic_recipient and mission_in_mfa_list and purchased_in_rk):   # ст. 131 п. 1
        return False
    if not documents_submitted or (family_member and not accreditation_copy):   # п. 4 ч. 1, 2
        return False
    if not vat_shown_separately and not violation_remedied:   # п. 7, 9
        return False
    if mission_restricted:     # п. 2: условия перечня МИД
        if not restriction_conditions_met:
            return False
        if restriction_replaces_threshold:   # п. 3: «Если иное не установлено пунктом 2»
            return True
    if utilities:
        return True
    threshold = DIPLOMATIC_MIN_MRP * mrp
    if payment_doc_amounts is not None and any(a < threshold for a in payment_doc_amounts):   # п. 3: «и документах, подтверждающих факт оплаты»
        return False
    return invoice_amount_with_vat >= threshold


def diplomatic_vat_refund_amount(vat: float, invoice_amount_with_vat: float, mrp: float = 4325.0, utilities: bool = False, restriction_cap: float | None = None) -> float:
    """НК ст. 131 п. 2, 3: сумма возврата НДС представительству: 0, если не выполнено условие п. 3 (8 МРП по счёту-фактуре, кроме коммунальных услуг); иначе весь налог или не больше
    предела restriction_cap, установленного для представительства по взаимности (п. 2)."""
    if not diplomatic_vat_refund_allowed(invoice_amount_with_vat, mrp, utilities):
        return 0.0
    return vat if restriction_cap is None else min(vat, max(restriction_cap, 0.0))


# --- М-1 часть 54 (исполнитель 16): вариант «неизвестно» для суммы превышения НДС к возврату (ст. 126) ---
def refundable_excess_3vl(excess: float, credit_for_zero_rate_turnover: float, constant=None, intl_transport_volume_share=None, credit_period=None, intl_transport=None):
    """НК ст. 126 п. 1, 2 (М-1, часть 54): сумма превышения НДС к возврату: число или UNKNOWN. В refundable_excess плательщик по умолчанию не ведёт международных
    перевозок (intl_transport_volume_share=None), а при заданном удельном весе зачёт за период по умолчанию 0; здесь ни один из трёх фактов не подставляется.
    constant: постоянная реализация (п. 2 пп. 1), 2)): True, False; None или UNKNOWN: не задано.
    intl_transport: ведёт ли плательщик международные перевозки (п. 2 ч. 3): True, False; None или UNKNOWN: не задано. False соответствует значению исходной функции
    intl_transport_volume_share=None. Заданный числом удельный вес означает перевозчика (intl_transport=False вместе с числом: ValueError).
    intl_transport_volume_share: удельный вес физического объёма международных перевозок, число; None или UNKNOWN: не задан (любой от 0 до 1).
    credit_period: зачёт за период требования, число; None или UNKNOWN: не задан (любая неотрицательная сумма); читается только у перевозчика.
    Исход известен, когда все доопределения незаданных фактов дают в refundable_excess одну сумму. Не перевозчик: при неизвестном признаке постоянной реализации сумма
    известна, если превышение не больше зачёта по обороту с нулевой ставкой (оба порядка п. 1 дают превышение). Перевозчик: нужны удельный вес и зачёт за период; без них
    сумма известна только как 0 (превышения нет, удельный вес 0 или зачёт за период 0). Не задано, перевозчик ли: сумма известна, только если оба расчёта дают одно число."""
    from nk.core.tri import UNKNOWN
    unk = lambda x: x is None or x is UNKNOWN
    e = max(excess, 0.0)
    if not unk(intl_transport_volume_share):
        if intl_transport is False:
            raise ValueError('удельный вес международных перевозок задан, а intl_transport=False')
        intl_transport = True

    def general():      # п. 1: не международные перевозки
        if not unk(constant):
            return {refundable_excess(excess, credit_for_zero_rate_turnover, constant)}
        return {refundable_excess(excess, credit_for_zero_rate_turnover, True), refundable_excess(excess, credit_for_zero_rate_turnover, False)}

    def carrier():      # п. 2 ч. 3: множество исходов; None в множестве значит «исходов больше одного»
        if not unk(intl_transport_volume_share) and not unk(credit_period):
            return {refundable_excess(excess, credit_for_zero_rate_turnover, False, intl_transport_volume_share, credit_period)}
        if e == 0.0 and (unk(credit_period) or credit_period >= 0) and (unk(intl_transport_volume_share) or intl_transport_volume_share >= 0):
            return {0.0}
        if not unk(intl_transport_volume_share) and intl_transport_volume_share == 0:
            return {0.0}
        if not unk(credit_period) and credit_period == 0:
            return {0.0}
        return {0.0, None}

    if intl_transport is False:
        outs = general()
    elif intl_transport is True:
        outs = carrier()
    else:
        outs = general() | carrier()
    return outs.pop() if len(outs) == 1 and None not in outs else UNKNOWN
