"""Нерезидент без постоянного учреждения: исчисление, удержание, перечисление КПН у источника выплаты и налог с прироста стоимости (НК ст. 683-687)."""
from datetime import date, timedelta
from typing import Optional
from nk.nonres.rates import tax_at_source
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

DECLARATION_DEADLINE_MD = (3, 31)    # НК ст. 359 п. 1: 31 марта года, следующего за отчётным
PAY_DAYS = 25                        # ст. 684: не позднее 25 календарных дней после окончания месяца
AGENTS = ('ip', 'nonresident_branch', 'nonresident_pe_without_branch', 'resident_legal_entity', 'gain_payer', 'service_company_pp10',
          'debtor_pp10_no_trust')
# I11b: известные виды плательщика, которые ст. 683 п. 7 агентом не называет: нерезидент без постоянного учреждения и подразделения
# ('nonresident_without_presence', 'nonresident_no_pe'), физическое лицо не ИП (кроме плательщика дохода от прироста стоимости 'gain_payer'),
# должник по уступленным активам при договоре доверительного управления с сервисной компанией (пп. 7) «при отсутствии договора»);
# подразделение резидента 'resident_branch' разбирается отдельно
NON_AGENTS_683 = ('nonresident_without_presence', 'nonresident_no_pe', 'individual', 'debtor_pp10_with_trust')


# --- ст. 683 ---
def withholding_amount(income_by_category: list, **rate_kwargs) -> float:
    """НК ст. 683 п. 1: налог у источника = ставки ст. 682 к доходам ст. 679 за исключением доходов ст. 681, без вычетов.
    income_by_category: список (категория ст. 682, сумма дохода, освобождён_ли_по_681)."""
    return sum(tax_at_source(cat, amt, **rate_kwargs) for cat, amt, exempt in income_by_category if not exempt)


def fx_rate_date(basis: str, payment_day: Optional[date] = None, accrual_day: Optional[date] = None, deduction_year: Optional[int] = None) -> date:
    """НК ст. 684: дата официального курса валюты для пересчёта дохода нерезидента в тенге.
    basis: 'paid' (п. 1 пп. 1) начисленные и выплаченные; п. 2 ч. 2 доходы пп. 39) п. 1 ст. 679, займы): дата выплаты;
    'accrued_deducted' (п. 1 пп. 2) начислено, не выплачено, отнесено на вычеты): последний день налогового периода (п. 1 ст. 358: календарный год), за который доход
    отнесён на вычеты (31 декабря deduction_year);
    'prepayment' (п. 1 пп. 3)) и 'delivery' (п. 1 пп. 4) поставка, услуга, работа резидентом): дата начисления дохода."""
    if basis in ('paid', 'loan_p2'):
        if payment_day is None:
            raise ValueError('нужна дата выплаты')
        return payment_day
    if basis == 'accrued_deducted':
        if deduction_year is None:
            raise ValueError('нужен год вычета')
        return date(deduction_year, 12, 31)
    if basis in ('prepayment', 'delivery'):
        if accrual_day is None:
            raise ValueError('нужна дата начисления')
        return accrual_day
    raise ValueError('basis: paid, loan_p2, accrued_deducted, prepayment, delivery')


def withholding_amount_fx(income_by_category_fx: list, rates: dict, basis: str, payment_day: Optional[date] = None, accrual_day: Optional[date] = None,
                          deduction_year: Optional[int] = None, **rate_kwargs) -> float:
    """НК ст. 684 п. 1, 2: налог у источника с дохода в валюте: сумма пересчитывается по курсу на дату по fx_rate_date.
    income_by_category_fx: (категория ст. 682, сумма в валюте, валюта, освобождён_ли_по_681); rates: {(валюта, дата): тенге за единицу}."""
    d = fx_rate_date(basis, payment_day, accrual_day, deduction_year)
    return withholding_amount([(c, a * (1.0 if cur == 'KZT' else rates[(cur, d)]), ex) for c, a, cur, ex in income_by_category_fx], **rate_kwargs)


def withholding_moment(paid: bool, accrued_deducted: bool, payment_day: Optional[date] = None, year_end: Optional[int] = None) -> Optional[date]:
    """НК ст. 683 п. 1 части вторая-третья: удержание не позднее дня выплаты (начисленные и выплаченные); по начисленным и невыплаченным, отнесённым на вычеты: не позднее
    срока декларации по КПН (31 марта следующего года, ст. 359 п. 1). year_end: год налогового периода."""
    if paid and payment_day is not None:
        return payment_day
    if accrued_deducted and year_end is not None:
        return date(year_end + 1, *DECLARATION_DEADLINE_MD)
    return None


def royalty_base(royalty_amount: float, support_services: float = 0.0, separated_in_contract: bool = True) -> float:
    """НК ст. 683 п. 5: суммы за услуги по сопровождению и технической поддержке не облагаются как роялти, если указаны отдельно от роялти; без разделения облагается как роялти
    вся сумма дохода нерезидента (royalty_amount + support_services)."""
    return royalty_amount if separated_in_contract else royalty_amount + support_services


def agent_paid_from_own_funds(tax_amount: float) -> dict:
    """НК ст. 683 п. 6 и ст. 680 п. 1 пп. 1): агент уплатил налог за свой счёт без удержания: обязанность по удержанию и перечислению считается исполненной; сумма налога
    доходом нерезидента не признаётся (повторного налога на налог нет)."""
    return {'obligation_fulfilled': True, 'taxed_again': 0.0, 'tax_paid': tax_amount}


def is_tax_agent(payer: str, security_deal_on_exchange: bool = False, payer_is_individual: bool = False,
                 branch_designated_by_resident: bool = False, text: str = 'rus', tax: str = 'КПН') -> bool:
    """НК ст. 683 п. 7: налоговые агенты: ИП; нерезидент через структурное подразделение; нерезидент через постоянное учреждение без подразделения; юрлицо-резидент (в т. ч. эмитент
    базового актива депозитарных расписок); лицо, выплачивающее доход от прироста стоимости ст. 687 п. 1 (физлицо признаётся агентом, кроме сделок с бумагами на бирже);
    сервисная компания при доходе пп. 10) п. 1 ст. 679; должник (ИП, юрлицо-резидент) по активам, уступленным по законам о банках и МФО, при отсутствии договора доверительного
    управления с сервисной компанией.
    НК ст. 692 п. 9 пп. 4) часть вторая (ИПН): юрлицо-резидент своим решением вправе признать налоговым агентом свое структурное подразделение по доходам, выплаченным
    этим подразделением (порядок ст. 439 по тексту отсылки, по существу ст. 440 п. 6 ч. 2: решение действует с начала квартала, следующего за кварталом решения; Н3.2-16). payer='resident_branch': агент только при решении резидента (branch_designated_by_resident=True); без решения агентом остаётся
    само юрлицо ('resident_legal_entity'). Сумма налога не меняется, меняется лицо, которое удерживает и перечисляет.
    А2-67: параметр tax: 'КПН' (ст. 683 п. 7 пп. 4)) или 'ИПН' (ст. 692 п. 9 пп. 4)). Переключатель text='kaz' (Р3.2-4) действует только для КПН: казахский текст ст. 692 п. 9 пп. 4)
    верен («резидент-заңды тұлғаға», Н3.2-20), при tax='ИПН' резидент-юрлицо остаётся агентом при любом text.
    Р3.2-4: text='rus' (по умолчанию) пп. 4) п. 7 ст. 683 «юридическое лицо – резидента, в том числе эмитента базового актива»; text='kaz' «бейрезидент, оның ішінде ... эмитенті-заңды тұлғаға»: резидент-юрлицо агентом не названо.
    I11b: payer вне AGENTS, NON_AGENTS_683 и 'resident_branch', text вне ('rus', 'kaz'), tax вне ('КПН', 'ИПН'): ValueError (было False или вариант А молча)."""
    # I11b (возврат аудитора): значение вне перечня (опечатка) не даёт молча False или вариант А Р3.2-4: ValueError (как nk/ipn/income_kinds.py::is_tax_agent)
    if payer not in AGENTS + NON_AGENTS_683 + ('resident_branch',):
        raise ValueError(f'payer: {AGENTS + NON_AGENTS_683 + ("resident_branch",)}')
    if text not in ('rus', 'kaz'):
        raise ValueError("text: 'rus' или 'kaz'")
    if tax not in ('КПН', 'ИПН'):
        raise ValueError("tax: 'КПН' (ст. 683 п. 7) или 'ИПН' (ст. 692 п. 9)")
    if payer == 'resident_legal_entity' and text == 'kaz' and tax == 'КПН':
        return False   # Р3.2-4 (Б3-33, Н3.2-20): каз текст ст. 683 п. 7 пп. 4) называет агентом «бейрезидент ... эмитент-заңды тұлға» (нерезидента), резидент-юрлицо не названо
    if payer == 'resident_branch':
        # Б2-52: право признать подразделение агентом своим решением есть только в НК ст. 692 п. 9 пп. 4) ч. 2 (ИПН); в ст. 683 п. 7 (КПН) его нет
        return branch_designated_by_resident and tax == 'ИПН'
    if payer == 'gain_payer' and payer_is_individual:
        return not security_deal_on_exchange
    return payer in AGENTS


def split_contract_income(parts: list, total_income: float, distribution_reasonable: bool = True, documented: bool = True) -> float:
    """НК ст. 683 п. 8: контракт с работами и услугами в РК и за её пределами: налог считается по каждому виду отдельно; общая сумма обоснованно распределяется. Нет
    распределения или оно необоснованно и занижает базу: облагается вся совокупная сумма. parts: список (сумма, в_РК_ли). Возвращает облагаемую базу."""
    if not documented or not distribution_reasonable:
        return total_income
    return sum(a for a, in_kz in parts if in_kz)


# --- ст. 684 ---
def month_end_plus_25(d: date) -> date:
    nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return nxt - timedelta(days=1) + timedelta(days=PAY_DAYS)


def transfer_deadline(kind: str, event: date, year_of_deduction: Optional[int] = None, maturity: Optional[date] = None, reading_64: str = 'B') -> date:
    """НК ст. 684 п. 1, 4: срок перечисления налога у источника. kind: 'paid' (пп. 1: 25 дней после месяца выплаты, курс на дату выплаты); 'accrued_unpaid' (пп. 2: через 10
    дней после срока декларации по КПН (31 марта + 10 = 10 апреля года, следующего за годом отнесения на вычеты), курс на последний день периода); 'advance' (пп. 3: 25 дней после
    месяца начисления в пределах предоплаты); 'resident_supply' (пп. 4: то же, в пределах обязательств). Исключение пп. 2 абз. 2: вознаграждения по долговым бумагам и депозитам,
    срок погашения которых наступает позже чем через 10 дней после срока декларации: общий порядок пп. 1) (maturity). п. 4: выплата после периода вычета: сроки пп. 2).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if kind == 'accrued_unpaid':
        y = year_of_deduction if year_of_deduction is not None else event.year
        decl = date(y + 1, *DECLARATION_DEADLINE_MD)
        if maturity is not None and maturity > decl + timedelta(days=10):
            return shift_64(month_end_plus_25(maturity), reading_64)
        return shift_64(decl + timedelta(days=10), reading_64)
    if kind in ('paid', 'advance', 'resident_supply'):
        return shift_64(month_end_plus_25(event), reading_64)
    raise ValueError(kind)


def loan_transfer_deadline(kind: str, event: date) -> date:
    """НК ст. 684 п. 2: по доходам пп. 39) п. 1 ст. 679: 25 дней после окончания месяца: 'maturity' (абз. 1: истёк срок погашения займа); 'after_24_months' (абз. 4: истёк 24-месячный
    срок с даты выдачи); 'issue' (абз. 5: выдача займа); 'repayment_to_foreign_account' (абз. 6: платёж по погашению); 'issue_payment' (абз. 7-8: платёж по выдаче). Курс на дату выплаты."""
    if kind in ('maturity', 'after_24_months', 'issue', 'repayment_to_foreign_account', 'issue_payment'):
        return month_end_plus_25(event)
    raise ValueError(kind)


def amend_and_refund_allowed(obligation_fully_met_by_nonresident: bool, overpaid: float) -> float:
    """НК ст. 684 п. 1 часть последняя, п. 3: нерезидент полностью исполнил обязательства (пп. 5) абз. 2, пп. 6) п. 1 ст. 679; займы пп. 39) части вторая и третья): агент вправе
    уточнить отчётность (ст. 116), излишне уплаченное зачесть или вернуть (глава 10 параграф 1). Возвращает сумму, на которую возможен зачёт или возврат."""
    return max(overpaid, 0.0) if obligation_fully_met_by_nonresident else 0.0


# --- ст. 685, 686 ---
def report_deadline(quarter: int, year: int, reading_64: str = 'B') -> date:
    """НК ст. 685: расчёт по КПН у источника: за I-III кварталы не позднее 15 числа второго месяца после квартала (I: 15 мая, II: 15 авг, III: 15 нояб); за IV квартал: 31 марта
    следующего года.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if quarter == 4:
        return shift_64(date(year + 1, 3, 31), reading_64)
    return shift_64(date(year, quarter * 3 + 2, 15), reading_64)


def report_deadlines_for_payment(quarter: int, year: int, reading_137: str = 'A') -> list:
    """НК ст. 685 пп. 1), 2), развилка Р3.9-137 (А4-53 п. 5): сроки расчётов, которые порождает выплата дохода нерезиденту в квартале quarter года year.
    reading_137='A' (по умолчанию, как `report_deadline`): расчёт за квартал выплаты; выплаты I-III кварталов закрыты пп. 1). reading_137='B': «отчетный
    налоговый период» по ст. 358 п. 1 это календарный год, поэтому выплата в любом квартале дополнительно порождает расчёт за IV квартал со сроком
    31 марта следующего года. Пример: выплата в марте 2026: А [15.05.2026]; Б [15.05.2026, 31.03.2027]. Выплата в IV квартале: ветви совпадают."""
    if reading_137 not in ('A', 'B'):
        raise ValueError(reading_137)
    out = [report_deadline(quarter, year)]
    if reading_137 == 'B' and quarter != 4:
        out.append(report_deadline(4, year))
    return out


def nonresident_branch_declaration_deadline(year: int, reading_64: str = 'B') -> date:
    """НК ст. 686: нерезидент через структурное подразделение, не образующее постоянного учреждения (международный договор или ст. 226 п. 2): декларация по КПН по месту нахождения
    в срок ст. 359 п. 1 (31 марта следующего года).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 1, *DECLARATION_DEADLINE_MD), reading_64)


# --- ст. 687 ---
def gain_base(asset: str, sale_price: float, acquisition_cost: float, documented_cost: bool = True, kz_asset_share: float = 0.0) -> float:
    """НК ст. 687 п. 1, 8: прирост стоимости при реализации: имущества (пп. 1), 2) п. 1): положительная разница между стоимостью реализации и приобретения; акции и доли (пп. 3)-5)):
    по ст. 250-252 (результат со знаком, как для КПН); пп. 4)-5): акции и доли, если 50 и более процентов стоимости активов составляет имущество резидента. Нет документа о стоимости
    приобретения (вклада): облагается стоимость реализации. asset: 'property', 'resident_securities', 'resident_asset_shares', 'nonresident_asset_shares'."""
    if asset in ('resident_asset_shares', 'nonresident_asset_shares') and kz_asset_share < 0.5:
        return 0.0
    if not documented_cost:
        return max(sale_price, 0.0)
    diff = sale_price - acquisition_cost
    return max(diff, 0.0) if asset == 'property' else diff


def gain_tax(base: float, exempt_681_pp4_or_pp9: bool = False, **rate_kwargs) -> float:
    """НК ст. 687 п. 3: доходы пп. 1)-5) п. 1, кроме пп. 4) и 9) ст. 681, облагаются у источника по ставке ст. 682 (15% по пп. 5), 20% лицам льготного государства, «Астана Хаб» 5%).
    Отрицательный результат налога не создаёт."""
    if exempt_681_pp4_or_pp9:
        return 0.0
    return tax_at_source('gain_dividend_interest_royalty', max(base, 0.0), **rate_kwargs)


def resident_pays_for_nonresident_deadline(received_tax_month_end: date) -> date:
    """НК ст. 687 п. 13: налог за счёт агента, уплачиваемый резидентом: не позднее 25 календарных дней после окончания месяца получения суммы налога от агента; сумма не доход резидента."""
    return month_end_plus_25(received_tax_month_end)


def resident_report_deadline(quarter: int, year: int, reading_64: str = 'B') -> date:
    """НК ст. 687 п. 13 часть третья, п. 14 часть третья: отчётность резидента: не позднее 15 числа второго месяца, следующего за кварталом получения суммы налога (или сведений ст. 687 п. 6).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if quarter == 4:
        return shift_64(date(year + 1, 2, 15), reading_64)
    return shift_64(date(year, quarter * 3 + 2, 15), reading_64)


def _voluntary_event(authority_received: date, reading: str, resident_received: Optional[date]) -> date:
    if reading == 'A':
        return authority_received
    if reading == 'B':
        if resident_received is None:
            raise ValueError("вариант Б Р2-3-9: нужна дата получения сведений резидентом (п. 7)")
        return resident_received
    raise ValueError(reading)


def resident_voluntary_payment(authority_received: date, tax: float, reading: str = 'A', resident_received: Optional[date] = None) -> dict:
    """НК ст. 687 п. 14 часть вторая и третья: резидент, акции (доля) которого реализуются, при неисполнении агентом вправе уплатить за нерезидента за свой счёт: срок не позднее 25 календарных
    дней после окончания месяца, в котором «получены сведения, указанные в пункте 6» (их направляет уполномоченный орган налоговому органу; резидент получает сведения по п. 7).
    Р2-3-9: вариант А (reading='A', по умолчанию, буквально): месяц получения сведений налоговым органом по п. 6 (authority_received); вариант Б ('B'): месяц получения сведений
    резидентом по п. 7 (resident_received). Отчётность: resident_voluntary_report_deadline. Сумма не вычитается из налогооблагаемого дохода резидента (часть четвёртая)."""
    ev = _voluntary_event(authority_received, reading, resident_received)
    return {'deadline': month_end_plus_25(ev), 'deductible': 0.0, 'tax': tax}


def resident_voluntary_report_deadline(authority_received: date, reading: str = 'A', resident_received: Optional[date] = None) -> date:
    """НК ст. 687 п. 14 часть третья: отчётность по подоходному налогу не позднее 15 числа второго месяца, следующего за кварталом, в котором получены сведения п. 6.
    Вариант А: квартал получения налоговым органом; Б: квартал получения резидентом (Р2-3-9). Расходятся, если даты в разных кварталах (28.03 и 03.04: 15.05 против 15.08)."""
    ev = _voluntary_event(authority_received, reading, resident_received)
    return resident_report_deadline((ev.month - 1) // 3 + 1, ev.year)


def info_chain_deadlines(received_by_authority: date, working_days_authority: int = 30, working_days_tax_office: int = 5, property_kind: str = 'securities',
                         tax_office_received: Optional[date] = None, text: str = 'rus', calendar_reading: str = 'two') -> dict:
    """НК ст. 687 п. 6, 7: уполномоченный орган в течение 30 рабочих дней со дня получения сведений направляет их в налоговый орган; налоговый орган в течение 5 рабочих дней направляет
    резиденту сведения о приобретателе и цене. Рабочие дни по календарю закона о праздниках (nk/core/calendar.py).
    property_kind: 'securities' (ценные бумаги и доли участия, ст. 687 п. 1 пп. 3)-5)) или 'other_property' (иное имущество п. 1 пп. 1), 2)): по п. 7 ч. 2 (sources/nk/st_0687.txt
    строка 18) сведения по иному имуществу «направляются в налоговый орган по месту нахождения юридического лица - резидента», срока и передачи юридическому лицу нет: to_resident None.
    tax_office_received: день получения сведений налоговым органом; п. 7: пять рабочих дней «со дня получения сведений», если не задан, от последнего дня срока п. 6.
    text: 'rus' (по умолчанию) или 'kaz': в п. 7 государственного текста (sources/nk2025_kaz.txt строка 15177) срока пяти рабочих дней нет (Н3.5-15): to_resident None.
    calendar_reading: прочтение закона о праздниках ст. 5 ч. 3 (развилка Р3.5-15, nk.core.calendar.non_working_days): 'two' (по умолчанию) или 'one'."""
    from nk.core.calendar import add_workdays as add_wd
    if property_kind not in ('securities', 'other_property'):
        raise ValueError(f"property_kind={property_kind!r}: допустимы ('securities', 'other_property')")
    if text not in ('rus', 'kaz'):
        raise ValueError(f"text={text!r}: допустимы ('rus', 'kaz')")
    to_tax = add_wd(received_by_authority, working_days_authority, calendar_reading)
    if property_kind == 'other_property' or text == 'kaz':
        return {'to_tax_office': to_tax, 'to_resident': None}
    start = tax_office_received if tax_office_received is not None else to_tax
    return {'to_tax_office': to_tax, 'to_resident': add_wd(start, working_days_tax_office, calendar_reading)}
