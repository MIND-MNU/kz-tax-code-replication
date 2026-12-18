"""Доходы нерезидента из источников в РК (НК ст. 679). Каждая функция отвечает на вопрос «признаётся ли доходом из источников в РК»
или считает размер дохода. Номера пп. соответствуют пункту 1 статьи."""
from datetime import date
from typing import Optional

# --- пп. 3): услуги за пределами РК ---
SERVICES_ABROAD = {'обработка информации', 'управленческие', 'финансовые', 'консультационные', 'инжиниринговые',
                   'маркетинговые', 'аудиторские', 'дизайнерские', 'рекламные', 'юридические'}
LEGAL_EXCLUDED = {'представительство и защита прав в судах, арбитраже, третейском суде', 'нотариальные'}
# финансовые услуги (абзацы после пп. 3)): виды деятельности
FINANCIAL = {'страховой рынок', 'рынок ценных бумаг', 'ЕНПФ', 'ДНПФ', 'банковская деятельность', 'отдельные банковские операции',
             'центральный депозитарий', 'общества взаимного страхования', 'ФСМС', 'ФСС'}
BANK_SUBDIV_EXCLUDED = {'открытие и ведение счетов', 'переводные операции', 'кассовые операции', 'обмен иностранной валюты',
                        'приём на инкассо платёжных документов'}


def is_financial_service(activity: str, operation: str = '', to_foreign_subdivision_of_resident: bool = False) -> bool:
    """НК ст. 679 п. 1 пп. 3) абз. 2-8: финансовые услуги: страховой рынок (кроме услуг по страхованию и перестрахованию), рынок ценных бумаг, ЕНПФ и ДНПФ,
    банки и организации отдельных банковских операций (кроме услуг структурному подразделению резидента за пределами РК по счетам, переводам, кассовым,
    обменным операциям и инкассо), центральный депозитарий, общества взаимного страхования, ФСМС, ФСС."""
    if activity not in FINANCIAL:
        return False
    if activity == 'страховой рынок' and operation in ('страхование', 'перестрахование'):
        return False
    if activity in ('банковская деятельность', 'отдельные банковские операции') and to_foreign_subdivision_of_resident \
            and operation in BANK_SUBDIV_EXCLUDED:
        return False
    return True


def services_abroad_income(service: str, legal_kind: str = '') -> bool:
    """НК ст. 679 п. 1 пп. 3): услуги вне РК: обработка информации, управленческие, финансовые, консультационные, инжиниринговые, маркетинговые, аудиторские,
    дизайнерские, рекламные, юридические (кроме представительства и защиты прав в судах, арбитраже, третейском суде и нотариальных)."""
    if service not in SERVICES_ABROAD:
        return False
    return not (service == 'юридические' and legal_kind in LEGAL_EXCLUDED)


def staff_provision_services_income(service: str, staff_provision_no_pe: bool, legal_kind: str = '') -> bool:
    """НК ст. 226 п. 2 пп. 2) последняя часть: услуги по предоставлению иностранного персонала без образования ПУ (`pe.staff_provision_no_pe`) для целей КПН
    признаются оказанными за пределами РК, поэтому услуга из перечня пп. 3) ст. 679 п. 1 (управленческие, консультационные и т. д.) даёт доход из источников в РК
    (как услуга за пределами РК). Если ПУ образовалось (staff_provision_no_pe=False), услуга оказана в РК через ПУ и пп. 3) не применяется (доход ПУ по ст. 226 и далее).
    Пример: консультационные услуги персоналом нерезидента при марже 8% затрат: True."""
    return staff_provision_no_pe and services_abroad_income(service, legal_kind)


def tax_haven_income(is_work_or_service: bool, tourist_service_to_individual_in_haven: bool = False, airport_activity: bool = False,
                     other_income_by_article: bool = False) -> bool:
    """НК ст. 679 п. 1 пп. 4): лицо, зарегистрированное в государстве с льготным налогообложением: работы и услуги независимо от места, и иные доходы,
    установленные статьёй. Не применяется к доходу от туристских услуг физлицу на территории такого государства и от аэропортовской деятельности."""
    if tourist_service_to_individual_in_haven or airport_activity:
        return False
    return is_work_or_service or other_income_by_article


# --- пп. 5), 6): необязательства ---
def advance_income(unsatisfied: float, months_since_payment: int, liquidating: bool = False, liquidation_report_date_reached: bool = False) -> float:
    """НК ст. 679 п. 1 пп. 5): доход лица, зарегистрированного в иностранном государстве, в виде обязательств по авансу, не удовлетворённых нерезидентом в течение
    12 месяцев со дня выплаты аванса либо на дату представления ликвидационной отчётности лица, выплатившего аванс."""
    if months_since_payment > 12 or (liquidating and liquidation_report_date_reached):
        return max(unsatisfied, 0.0)
    return 0.0


def advance_liquidation_amount(obligations_in_interim_balance_without_vat: float, to_be_satisfied_until_check_end: float,
                               actually_satisfied_until_check_end: Optional[float] = None) -> float:
    """НК ст. 679 п. 1 пп. 5) части вторая-пятая: при ликвидации с налоговой проверкой или камеральным контролем обязательство = обязательства по промежуточному
    ликвидационному балансу (без НДС) минус обязательства, которые будут удовлетворены до конца проверки; по результатам проверки орган берёт фактически
    удовлетворённую сумму (actually_satisfied_until_check_end)."""
    satisfied = to_be_satisfied_until_check_end if actually_satisfied_until_check_end is None else actually_satisfied_until_check_end
    return max(obligations_in_interim_balance_without_vat - satisfied, 0.0)


def unpaid_to_resident_income(unsatisfied: float, months_since_supply: int) -> float:
    """НК ст. 679 п. 1 пп. 6): доход в виде обязательств по оплате резиденту за товары, услуги, работы, не удовлетворённых нерезидентом в течение 12 месяцев со дня поставки."""
    return max(unsatisfied, 0.0) if months_since_supply > 12 else 0.0


# --- пп. 7): прирост стоимости ---
def gain_source_kind(asset: str, kz_share_of_value: float = 0.0, registered_right_or_deal: bool = False) -> bool:
    """НК ст. 679 п. 1 пп. 7): доход от прироста стоимости при реализации: 1) имущества в РК, права или сделки по которому подлежат госрегистрации; 2) имущества в РК,
    подлежащего госрегистрации; 3) ценных бумаг резидента, долей в капитале резидента, консорциума в РК; 4) акций и долей нерезидента, если 50% и более их стоимости
    или активов составляет имущество в РК. asset: 'property_registered', 'property_reg_right', 'resident_securities', 'nonresident_shares'."""
    if asset in ('property_registered', 'resident_securities'):
        return True
    if asset == 'property_reg_right':
        return registered_right_or_deal
    if asset == 'nonresident_shares':
        return kz_share_of_value >= 0.5
    return False


# --- пп. 8), 9), 10): уступка права требования ---
def claim_assignment_income_assignor(assignment_price: float, claim_value_at_date: float, recognized_before: float = 0.0,
                                     assignee_is_resident_or_pe: bool = True, assignor_is_nonresident: bool = True,
                                     assignee_nonresident_individual: bool = False) -> float:
    """НК ст. 679 п. 1 пп. 8): для нерезидента-цедента: положительная разница между ценой уступки и стоимостью требования к получению от должника на дату уступки;
    признаётся в периоде, когда возникает (увеличивается) положительная разница, без разницы, признанной в прошлых периодах.
    Доход из источников в РК только если требование уступлено резиденту или юридическому лицу-нерезиденту, действующему в РК через ПУ (assignee_is_resident_or_pe);
    иначе 0 (уступка иностранной компании без ПУ: дохода из источников в РК нет).
    assignor_is_nonresident (sources/nk/st_0679.txt строка 32, «для нерезидента, уступившего право требования»): False (цедент-резидент): дохода нерезидента по ст. 679 нет, 0;
    по умолчанию True. assignee_nonresident_individual: True, если цессионарий физическое лицо-нерезидент (в том числе с постоянным учреждением): пп. 8) называет только
    резидента и «юридическое лицо – нерезидента, осуществляющее деятельность в Республике Казахстан через постоянное учреждение», 0; по умолчанию False."""
    if not assignee_is_resident_or_pe or not assignor_is_nonresident or assignee_nonresident_individual:
        return 0.0
    return max(max(assignment_price - claim_value_at_date, 0.0) - recognized_before, 0.0)


def claim_assignment_income_buyer(receivable_from_debtor: float, acquisition_cost: float, recognized_before: float = 0.0,
                                  seller_is_resident_or_pe: bool = True, buyer_is_nonresident: bool = True, recognized_reading: str = 'A',
                                  assignment_date: Optional[date] = None):
    """НК ст. 679 п. 1 пп. 9): для нерезидента-приобретателя: положительная разница между суммой к получению от должника (основной долг и сверх него) на дату
    уступки и стоимостью приобретения. Только если право требования приобретено у резидента или нерезидента с ПУ в РК (seller_is_resident_or_pe), иначе 0.
    buyer_is_nonresident (строка 34, «для нерезидента, приобретающего право требования»): False (приобретатель-резидент): 0; по умолчанию True.
    recognized_reading: абзац «Доход от уступки права требования признается в том налоговом периоде, в котором возникает (увеличивается) положительная разница. При этом
    не учитывается положительная разница, ранее признанная в предыдущих налоговых периодах» (строка 38) стоит внутри пп. 10) (до точки с запятой).
    'A' (по умолчанию, по месту абзаца): к пп. 9) не относится, доход вся разница на дату уступки, recognized_before не вычитается; 'B' (абзац общий для пп. 8)-10)):
    recognized_before вычитается (прежнее поведение). Иное значение: ValueError.
    assignment_date: при заданной дате возвращается (доход, год признания): по пп. 9) размер определяется «на дату уступки права требования» (строка 35), год признания
    год даты уступки (при 'B' тоже, разница на дату уступки); без даты возвращается только доход (прежний вид)."""
    if recognized_reading not in ('A', 'B'):
        raise ValueError(f"recognized_reading: 'A' или 'B', получено {recognized_reading!r}")
    if not seller_is_resident_or_pe or not buyer_is_nonresident:
        income = 0.0
    else:
        diff = max(receivable_from_debtor - acquisition_cost, 0.0)
        income = max(diff - recognized_before, 0.0) if recognized_reading == 'B' else diff
    if assignment_date is not None:
        return income, assignment_date.year
    return income


def claim_assignment_income_buyer_bank(paid_by_debtor: float, acquisition_cost: float, recognized_before: float = 0.0,
                                       seller_is_resident_or_pe: bool = True, buyer_is_nonresident: bool = True) -> float:
    """НК ст. 679 п. 1 пп. 10): требования, уступленные по законам «О банках...» и «О микрофинансовой деятельности»: положительная разница между суммой, фактически
    уплаченной должником, и стоимостью приобретения; без ранее признанной. Только если право требования приобретено у резидента или нерезидента с ПУ в РК
    (seller_is_resident_or_pe), иначе 0. buyer_is_nonresident (строка 36, «для нерезидента, приобретающего право требования»): False (покупатель-резидент): 0;
    по умолчанию True."""
    if not seller_is_resident_or_pe or not buyer_is_nonresident:
        return 0.0
    return max(max(paid_by_debtor - acquisition_cost, 0.0) - recognized_before, 0.0)


def claim_income_buyer(receivable: float, paid_by_debtor: float, acquisition_cost: float, bank_or_mfo_assigned: bool, recognized_before: float = 0.0,
                       seller_is_resident_or_pe: bool = True, buyer_is_nonresident: bool = True, recognized_reading: str = 'A') -> float:
    """НК ст. 679 п. 1 пп. 9) и 10): выбор по виду уступки (пп. 10) исключён из пп. 9)). buyer_is_nonresident: False (приобретатель-резидент): доход нерезидента по ст. 679
    не возникает, 0 (передаётся в обе функции); по умолчанию True. recognized_reading передаётся в claim_assignment_income_buyer (пп. 9))."""
    if bank_or_mfo_assigned:
        return claim_assignment_income_buyer_bank(paid_by_debtor, acquisition_cost, recognized_before, seller_is_resident_or_pe, buyer_is_nonresident)
    return claim_assignment_income_buyer(receivable, acquisition_cost, recognized_before, seller_is_resident_or_pe, buyer_is_nonresident, recognized_reading)


# --- пп. 11)-22): простые признаки ---
def penalty_income(is_penalty: bool, is_refund_of_unjustified_withheld_fine: bool = False) -> bool:
    """НК ст. 679 п. 1 пп. 11): неустойка (штрафы, пени) и иные санкции, кроме возвращённых из бюджета необоснованно удержанных ранее штрафов."""
    return is_penalty and not is_refund_of_unjustified_withheld_fine


def dividend_income(payer: str) -> bool:
    """НК ст. 679 п. 1 пп. 12): дивиденды от юридического лица-резидента и паевых инвестиционных фондов, созданных по законам РК. payer: 'resident', 'pif_kz'."""
    return payer in ('resident', 'pif_kz')


def interest_income(is_interest: bool, is_debt_security: bool, received_from_issuer: bool = True) -> bool:
    """НК ст. 679 п. 1 пп. 13), 14): вознаграждения, кроме по долговым ценным бумагам (пп. 13)); по долговым ценным бумагам, получаемые от эмитента (пп. 14))."""
    if not is_interest:
        return False
    return received_from_issuer if is_debt_security else True


def rent_income(property_in_kz_now_or_future: bool, financial_lease: bool = False) -> bool:
    """НК ст. 679 п. 1 пп. 16): доход от имущественного найма имущества, которое находится или будет находиться в РК, кроме финансового лизинга."""
    return property_in_kz_now_or_future and not financial_lease


def international_carriage(points_in_different_states: bool, one_point_in_kz: bool, only_outside_kz: bool = False, only_inside_kz: bool = False,
                           main_pipeline: bool = False) -> bool:
    """НК ст. 679 п. 1 пп. 20) части вторая и третья: международная перевозка: между пунктами в разных государствах, один из которых РК; не признаются перевозки
    исключительно вне РК, исключительно внутри РК и транспортировка по магистральным трубопроводам."""
    if only_outside_kz or only_inside_kz or main_pipeline:
        return False
    return points_in_different_states and one_point_in_kz


# --- пп. 23)-28), 31)-34): физические лица ---
def individual_employment_income(in_kz_activity: bool, immigrant_with_permit: bool = False) -> bool:
    """НК ст. 679 п. 1 пп. 23), 24): доход физлица-нерезидента от деятельности в РК по трудовому договору с резидентом или нерезидентом; доход трудового иммигранта по трудовому
    договору на основании разрешения (по законодательству РК)."""
    return in_kz_activity or immigrant_with_permit


def director_fee_income(related_to_resident: bool) -> bool:
    """НК ст. 679 п. 1 пп. 25): гонорар руководителя и выплаты членам органа управления в связи с управленческими обязанностями в отношении резидента, независимо от
    места их выполнения."""
    return related_to_resident


def material_benefit_kinds() -> tuple:
    """НК ст. 679 п. 1 пп. 27), 28): материальная выгода, в том числе: оплата или возмещение стоимости товаров, работ, услуг от третьих лиц; отрицательная разница между
    стоимостью реализованного физлицу-нерезиденту и ценой приобретения или себестоимостью; списание долга."""
    return ('оплата_или_возмещение_от_третьих_лиц', 'отрицательная_разница_цены', 'списание_долга')


def material_benefit_income(benefit_kind: str, amount: float, from_employer: bool, in_kz_activity: bool = True, recipient_individual: bool = True,
                            pp28_reading: str = 'A') -> float:
    """НК ст. 679 п. 1 пп. 27) (от работодателя: только по деятельности в РК) и пп. 28) (от лица, не являющегося работодателем).
    Перечень «в том числе» открытый: три вида из material_benefit_kinds() лишь примеры, любой вид материальной выгоды (benefit_kind непустой) облагается.
    recipient_individual (sources/nk/st_0679.txt строки 59, 64, «доход физического лица – нерезидента»): False (выгода юридического лица-нерезидента): пп. 27), 28)
    не применяются, 0; по умолчанию True.
    pp28_reading: буква пп. 28) (строка 64) признака деятельности в РК не содержит, а ст. 693 называет этот доход «от деятельности в Республике Казахстан в виде материальной
    выгоды, полученной от лица, не являющегося работодателем» (sources/nk/st_0693.txt строка 5). 'A' (по умолчанию, по букве пп. 28)): деятельность в РК не требуется;
    'B': требуется (in_kz_activity=False даёт 0). Иное значение: ValueError."""
    if pp28_reading not in ('A', 'B'):
        raise ValueError(f"pp28_reading: 'A' или 'B', получено {pp28_reading!r}")
    if not benefit_kind or not recipient_individual:
        return 0.0
    if not in_kz_activity and (from_employer or pp28_reading == 'B'):
        return 0.0
    return max(amount, 0.0)


def culture_sport_income(activity_in_kz: bool) -> bool:
    """НК ст. 679 п. 1 пп. 31): доход артиста, музыканта, художника, спортсмена и иного физлица-нерезидента от деятельности в РК в области культуры, искусства и спорта,
    независимо от того, как и кому осуществляются выплаты."""
    return activity_in_kz


def gratuitous_income(value_by_books: Optional[float], state_corp_value: Optional[float] = None, quote_value: Optional[float] = None,
                      appraisal_value: Optional[float] = None, is_work_or_service: bool = False, expenses_for_work: float = 0.0,
                      from_resident_individual_to_nonresident_individual: bool = False, inherited: bool = False) -> float:
    """НК ст. 679 п. 1 пп. 34): безвозмездно полученное или унаследованное имущество, работы, услуги, кроме безвозмездного имущества физлицу-нерезиденту от
    физлица-резидента. Работы, услуги: по расходам исполнителя. Имущество: балансовая стоимость у передавшего на дату передачи; при невозможности и для наследства:
    стоимость Госкорпорации на 1 января года получения, либо котировка бумаги на бирже на день получения; иначе отчёт об оценке."""
    if from_resident_individual_to_nonresident_individual and not inherited:
        return 0.0
    if is_work_or_service:
        return max(expenses_for_work, 0.0)
    if value_by_books is not None and not inherited:
        return max(value_by_books, 0.0)
    for v in (state_corp_value, quote_value, appraisal_value):
        if v is not None:
            return max(v, 0.0)
    return 0.0


# --- пп. 36)-37), 39) ---
def trust_management_income(paid_to_resident_trustee: bool, trustee_bound_to_pay_tax_for_nonresident: bool) -> bool:
    """НК ст. 679 п. 1 пп. 36): доход от передачи имущества в доверительное управление резиденту, на которого не возложено исполнение налогового обязательства за
    нерезидента-учредителя."""
    return paid_to_resident_trustee and not trustee_bound_to_pay_tax_for_nonresident


def financial_loan_income(term_months: float, principal: float, unpaid_principal_on_due: float = 0.0, bank_loan: bool = False,
                          repayment_payments_to_foreign_account: float = 0.0, provide_payments_to_foreign_account: float = 0.0,
                          market_rate: float = 0.0, interest_free_from_resident_to_unaffiliated: bool = False, payment_for_issue: float = 0.0,
                          schedule_unpaid: Optional[list] = None) -> float:
    """НК ст. 679 п. 1 пп. 39): доходы по финансовому займу (кроме банковского): срок до 24 месяцев: непогашенный основной долг в сроки по условиям (при графике: каждое не
    исполненное обязательство по графику); свыше 24 до 60 месяцев: непогашенный основной долг в сроки по условиям; свыше 60 месяцев: основной долг; платежи резидента по
    погашению займа, зачисленного на счёт в иностранном банке за пределами РК; платежи по предоставлению нерезиденту займа, погашаемого на счёт в иностранном банке за
    пределами РК; среднерыночная ставка на сумму платежа по беспроцентному займу резидента неаффилированному нерезиденту. Сумма слагаемых."""
    if bank_loan:
        return 0.0
    total = 0.0
    if term_months <= 24:
        total += sum(schedule_unpaid) if schedule_unpaid is not None else unpaid_principal_on_due
    elif term_months <= 60:
        total += unpaid_principal_on_due
    else:
        total += principal
    total += repayment_payments_to_foreign_account + provide_payments_to_foreign_account
    if interest_free_from_resident_to_unaffiliated:
        total += market_rate * payment_for_issue
    return max(total, 0.0)


# --- п. 2: выплата дохода ---
def payment_date(actual_payment: Optional[date], registration_date: Optional[date] = None, tp_dividend_period_end: Optional[int] = None) -> Optional[date]:
    """НК ст. 679 п. 2: выплата дохода: передача денег, ценных бумаг, доли, товаров, имущества, работ, услуг, списание или зачёт долга; без фактической выплаты:
    государственная регистрация приобретаемого имущества; дивиденды из корректировки (ТЦО, ст. 13): датой выплаты 31 марта года, следующего за отчётным периодом
    (tp_dividend_period_end: год отчётного налогового периода)."""
    if tp_dividend_period_end is not None:
        return date(tp_dividend_period_end + 1, 3, 31)
    return actual_payment if actual_payment is not None else registration_date


def simple_kind_income(pp: int, **f) -> bool:
    """НК ст. 679 п. 1: подпункты без собственной формулы расчёта: признак отнесения к доходу из источников в РК по условию подпункта.
    1) реализация товаров на территории РК (sold_in_kz) либо находящихся в РК за её пределы во внешней торговле (located_in_kz_foreign_trade); 2) работы, услуги на территории РК
    (performed_in_kz); 17) доход от недвижимости в РК (real_estate_in_kz); 18) премии по страхованию рисков, возникающих в РК (risk_in_kz); 19) то же по перестрахованию;
    21) платёж за простой судна сверх сталийного времени по договору морской перевозки (demurrage_over_laytime); 22) эксплуатация трубопроводов, ЛЭП, ВОЛС в РК (in_kz);
    26) надбавки физлицу-нерезиденту за проживание в РК от резидента или нерезидента-работодателя (allowance_for_living_in_kz); 29) пенсионные выплаты НПФ-резидента
    (paid_by_resident_pension_fund); 30) страховые выплаты по договору пенсионного аннуитета физлицам-нерезидентам (pension_annuity); 32) выигрыш (is_winnings);
    33) независимые личные (профессиональные) услуги в РК (independent_services_in_kz); 35) доход по ПФИ (is_derivative_income); 37) инвестиционный депозит в исламском банке
    (islamic_investment_deposit); 38) другие доходы от деятельности на территории РК (other_activity_in_kz)."""
    keys = {1: ('sold_in_kz', 'located_in_kz_foreign_trade'), 2: ('performed_in_kz',), 17: ('real_estate_in_kz',), 18: ('risk_in_kz',), 19: ('risk_in_kz',),
            21: ('demurrage_over_laytime',), 22: ('in_kz',), 26: ('allowance_for_living_in_kz',), 29: ('paid_by_resident_pension_fund',), 30: ('pension_annuity',),
            32: ('is_winnings',), 33: ('independent_services_in_kz',), 35: ('is_derivative_income',), 37: ('islamic_investment_deposit',), 38: ('other_activity_in_kz',)}
    return any(bool(f.get(k)) for k in keys[pp])
