"""Суммы, не являющиеся доходом нерезидента (НК ст. 680), и доходы, не подлежащие налогообложению (НК ст. 681)."""
from typing import Optional
MRP_2026 = 4325     # sources/budget2026_rus.txt ст. 7 пп. 4)
DAYS_LIMIT = 40     # ст. 680 п. 1 пп. 2): период, не превышающий сорока календарных дней
KZ_DAY_MRP = 6      # ст. 680 п. 1 пп. 2) абз. 5
ABROAD_DAY_MRP = 8  # ст. 680 п. 1 пп. 2) абз. 6


# --- ст. 680 ---
def tax_paid_by_agent_not_income(paid_from_own_funds_without_withholding: bool, tax_amount: float) -> float:
    """НК ст. 680 п. 1 пп. 1): подоходный налог, исчисленный с дохода нерезидента и уплаченный налоговым агентом за счёт собственных средств без удержания, доходом
    нерезидента не признаётся (возвращает сумму, исключаемую из дохода; агент потому не «налог на налог»)."""
    return max(tax_amount, 0.0) if paid_from_own_funds_without_withholding else 0.0


def director_compensation_limit(travel_actual: float, housing_abroad_actual: float, housing_abroad_limit_total: float, housing_kz_actual: float,
                                days_in_kz: int, days_abroad: int, same_as_residence: bool = False, mrp: int = MRP_2026,
                                travel_documented: bool = True, housing_documented: bool = True, reading: str = 'A',
                                residence_reading: str = 'A', per_day_kz_paid: Optional[float] = None,
                                per_day_abroad_paid: Optional[float] = None) -> dict:
    """НК ст. 680 п. 1 пп. 2): компенсация расходов члену органа управления не доход в пределах: 1) фактических расходов на проезд (с документами); 2) фактических расходов
    на найм жилья за пределами РК (с документами), но не более предельных норм по найму одноместных стандартных номеров для госслужащих в командировках за границей
    (housing_abroad_limit_total: норма × ночи); 3) фактических расходов на найм жилья в РК (с документами); 4) не более 6 МРП за каждый календарный день в РК
    при выполнении обязанностей в периоде не более 40 дней; 5) не более 8 МРП за каждый день за пределами РК в периоде не более 40 дней, при условии, что место
    выполнения обязанностей не совпадает с местом постоянного проживания. Возвращает необлагаемую сумму по каждому основанию.
    Суточные: меньшее из выплаченного (per_day_*_paid; None: выплата не ограничена, берётся предел) и предела.
    Развилка Р2-3-20 (docs/v2/razvilki.md): reading 'A' (по умолчанию, как per_diem_taxable): освобождаются за первые 40 дней; 'B': при периоде свыше 40 дней суточные не освобождаются совсем.
    Развилка Р2-3-21: residence_reading 'A' (по умолчанию): оговорка о месте постоянного проживания только к суточным за пределами РК (абз. 6); 'B': ко всем суточным;
    'C' (А2-61, по образцу НК ст. 370 пп. 17): «Для целей настоящего подпункта место выполнения управленческих обязанностей не должно совпадать с местом постоянного проживания», то есть ко всей компенсации
    пп. 2) (проезд, жильё, суточные): при совпадении не освобождается ничего. Пример: проезд 200 000, 3 дня в РК, место совпадает: A 200 000 + 77 850, B 200 000, C 0."""
    if reading not in ('A', 'B') or residence_reading not in ('A', 'B', 'C'):
        raise ValueError('reading: A или B; residence_reading: A, B или C')
    r = {'travel': travel_actual if travel_documented else 0.0,
         'housing_abroad': min(housing_abroad_actual, housing_abroad_limit_total) if housing_documented else 0.0,
         'housing_kz': housing_kz_actual if housing_documented else 0.0}
    def _days(d: int) -> int:
        d = max(d, 0)
        if d <= DAYS_LIMIT:
            return d
        return DAYS_LIMIT if reading == 'A' else 0
    lim_kz = KZ_DAY_MRP * mrp * _days(days_in_kz)
    lim_ab = ABROAD_DAY_MRP * mrp * _days(days_abroad)
    r['per_day_kz'] = lim_kz if per_day_kz_paid is None else min(max(per_day_kz_paid, 0.0), lim_kz)
    r['per_day_abroad'] = lim_ab if per_day_abroad_paid is None else min(max(per_day_abroad_paid, 0.0), lim_ab)
    if same_as_residence:
        r['per_day_abroad'] = 0.0
        if residence_reading in ('B', 'C'):
            r['per_day_kz'] = 0.0
        if residence_reading == 'C':
            r['travel'] = r['housing_abroad'] = r['housing_kz'] = 0.0
    r['total'] = sum(r.values())
    return r


def charter_contribution_not_income(is_contribution_to_nonresident_charter: bool, is_issuer_nonresident_share_placement: bool = False) -> bool:
    """НК ст. 680 п. 1 пп. 3): стоимость имущества, полученного в виде вклада в уставный капитал юридического лица-нерезидента, и имущества, полученного эмитентом-нерезидентом
    от размещения выпущенных им акций, доходом не признаётся."""
    return is_contribution_to_nonresident_charter or is_issuer_nonresident_share_placement


def goods_supply_not_income(goods_price: float, services_in_kz_price: Optional[float] = None, price_split_in_contract: bool = False,
                            total_price: Optional[float] = None) -> tuple:
    """НК ст. 680 п. 1 пп. 4): выплаты за поставку товаров в РК в рамках внешнеторговой деятельности не доход, кроме услуг и работ в РК, связанных с поставкой.
    Если расходы на услуги в РК включены в цену без выделения: стоимость товаров = вся цена сделки с учётом таких расходов (услуги отдельно не облагаются); если
    сумма по товарам указана отдельно: товары без учёта стоимости услуг, услуги облагаются. Возвращает (не доход, доход от услуг в РК)."""
    if services_in_kz_price is None or services_in_kz_price == 0:
        return (total_price if total_price is not None else goods_price, 0.0)
    if price_split_in_contract:
        return (goods_price, services_in_kz_price)
    return (total_price if total_price is not None else goods_price + services_in_kz_price, 0.0)


def gov_event_costs_not_income(paid_by_state_institution: bool, in_budget_estimate: bool, documented: bool, kind_ok: bool = True) -> bool:
    """НК ст. 680 п. 1 пп. 5): оплата госучреждением расходов физлиц-нерезидентов (проживание, питание, проезд, залы ожидания аэропорта, культурные мероприятия, визы,
    сувениры), предусмотренных бюджетом (сметой) при проведении мероприятий, или их компенсация на основании документов, доходом не признаётся."""
    return paid_by_state_institution and in_budget_estimate and documented and kind_ok


# --- ст. 681 ---
def not_taxed_681(kind: str, **f) -> bool:
    """НК ст. 681: доходы нерезидента, не подлежащие налогообложению. kind: номер подпункта '1'..'15' (см. функции ниже); f: условия.
    Диспетчер для расчёта налога: True, если доход по этому основанию налогообложению не подлежит."""
    return _DISPATCH[kind](**f)


def _p1(accrued_interest_paid_by_resident_buyer: bool = False, buyer_resident: bool = True) -> bool:
    """пп. 1): накопленные (начисленные) вознаграждения по долговым ценным бумагам, оплаченные при покупке покупателями-резидентами.
    buyer_resident (sources/nk/st_0681.txt строка 3, «оплаченные при их покупке покупателями-резидентами»): False, если покупатель нерезидент:
    тогда освобождения нет; по умолчанию True (прежнее поведение)."""
    return accrued_interest_paid_by_resident_buyer and buyer_resident


def _p2(international_financial_lease: bool = False, transfer_of_fixed_assets: bool = True) -> bool:
    """пп. 2): доходы от передачи основных средств в финансовый лизинг по договорам международного финансового лизинга."""
    return international_financial_lease and transfer_of_fixed_assets


def _p3(crude_quality_adjustment_pipeline_export: bool = False, via_unified_pipeline_abroad: bool = True) -> bool:
    """пп. 3): выплаты по корректировке стоимости по качеству сырой нефти, транспортируемой по единой трубопроводной системе за пределы РК.
    via_unified_pipeline_abroad (sources/nk/st_0681.txt строка 5): False, если нефть транспортируется не по единой трубопроводной системе или не за
    пределы РК: освобождения нет; по умолчанию True (прежнее поведение)."""
    return crude_quality_adjustment_pipeline_export and via_unified_pipeline_abroad


def _p4(individual: bool = False, open_trades_on_kz_exchange: bool = False, in_official_list_on_sale_day: bool = False, text: str = 'rus') -> bool:
    """пп. 4): прирост стоимости физлица-нерезидента при реализации методом открытых торгов на бирже в РК бумаг, находящихся на день реализации в официальных списках.
    Развилка Р3.2-3 (Б3-33, Н3.2-19): text='rus' (по умолчанию) освобождение получает физлицо-нерезидент (individual=True); text='kaz' (sources/nk2025_kaz.txt строка 15041,
    «бейрезидент-заңды тұлғаның») получает юридическое лицо-нерезидент (individual=False)."""
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    who = individual if text == 'rus' else not individual
    return who and open_trades_on_kz_exchange and in_official_list_on_sale_day


def _p5(work_abroad: bool = False, is_679_p1_pp3: bool = False, is_679_p1_pp4: bool = False, is_679_p1_pp5: bool = False, linked_to_pe_in_kz: bool = False) -> bool:
    """пп. 5): доходы от работ и услуг за пределами РК, кроме доходов по пп. 3), 4), 5) п. 1 ст. 679 и связанных с деятельностью постоянного учреждения в РК."""
    return work_abroad and not (is_679_p1_pp3 or is_679_p1_pp4 or is_679_p1_pp5 or linked_to_pe_in_kz)


def _p6(oda_operator_paid: bool = False, kind_ok: bool = False, employee_of_operator: bool = False, serves_operator: bool = False) -> bool:
    """пп. 6): материальная выгода, произведённая оператором официальной помощи развитию (проживание, медстрахование, авиапроезд от места жительства за пределами РК и
    обратно), для физлица-нерезидента: работника оператора или исполняющего ему работы, услуги в РК."""
    return oda_operator_paid and kind_ok and (employee_of_operator or serves_operator)


def _p7(in_official_list_on_accrual_date: bool = False, traded_in_year_by_government_criteria: bool = False) -> bool:
    """пп. 7): вознаграждения и дивиденды по бумагам в официальном списке бирж РК на дату начисления; применяется, если по бумагам в календарном году проводились торги
    по критериям Правительства."""
    return in_official_list_on_accrual_date and traded_in_year_by_government_criteria


_P8_PAYERS = ('aoo', 'nko_of_aoo', 'aoo_services', 'aifc', '')


def _p8(payer: str = '', activity_by_art15_p2_pp9: bool = True, payee_legal_entity: bool = True, nko_applies_329: bool = True) -> bool:
    """пп. 8): доход юрлица-нерезидента от: автономных организаций образования (ст. 15 п. 2 пп. 9)); НКО по ст. 329, учреждённой таким лицом; автономных организаций
    образования за работы, услуги по видам деятельности пп. 9) п. 2 ст. 15; органов МФЦА или организаций органа МФЦА. payer: 'aoo', 'nko_of_aoo', 'aoo_services', 'aifc',
    '' (иной плательщик: не освобождается); иное значение: ValueError.
    Абзац второй (sources/nk/st_0681.txt строка 16) освобождает любой доход, полученный от АОО, без условия о виде работ: поэтому 'aoo_services' освобождается
    и при activity_by_art15_p2_pp9=False (параметр оставлен для совместимости вызовов).
    payee_legal_entity (строка 15, «доход юридического лица – нерезидента»): False для физлица-нерезидента, освобождения нет; по умолчанию True.
    nko_applies_329 (строка 17, «некоммерческой организации, применяющей положения статьи 329»): False, если НКО ст. 329 не применяет (ст. 329 п. 1, 3);
    по умолчанию True (прежнее поведение)."""
    if payer not in _P8_PAYERS:
        raise ValueError(f'payer: одно из {_P8_PAYERS}, получено {payer!r}')
    if not payee_legal_entity:
        return False
    if payer == 'nko_of_aoo':
        return nko_applies_329
    return payer in ('aoo', 'aoo_services', 'aifc')


def _p9(issuer_resident: bool = False, holder_haven_resident: bool = False, years_held: float = 0.0, issuer_is_subsoil_user: bool = False,
        subsoil_assets_share: float = 0.0, subsoil_user_only_by_water_or_common_minerals: bool = False) -> bool:
    """пп. 9): прирост стоимости при реализации долговых ценных бумаг резидента-эмитента не облагается, кроме лица-резидента льготного государства, при одновременном
    выполнении: владение более трёх лет; эмитент не недропользователь (не считается таковым тот, кто им стал исключительно из-за прав на подземные воды и общераспространённые
    полезные ископаемые для собственных нужд); доля имущества недропользователей в активах эмитента не более 50% (определяет уполномоченный орган)."""
    if not issuer_resident or holder_haven_resident:
        return False
    issuer_subsoil = issuer_is_subsoil_user and not subsoil_user_only_by_water_or_common_minerals
    return years_held > 3 and not issuer_subsoil and subsoil_assets_share <= 0.5


def _p10(property_transferred_by_oda_operator: bool = False) -> bool:
    """пп. 10): имущество, переданное нерезидентам оператором официальной помощи развитию."""
    return property_transferred_by_oda_operator


def _p11(year: int = 2026, payer_astana_hub: bool = False, payee_haven: bool = False, kind_ok: bool = False, acquired_for_priority_ict: bool = False) -> bool:
    """пп. 11): доход (кроме лица льготного государства) от консультационных, маркетинговых, инжиниринговых услуг, услуг информационной безопасности, работ по созданию
    центров обработки данных, выплачиваемый участником «Астана Хаб», при приобретении для приоритетных видов деятельности в сфере ИКТ. Действует до 01.01.2029
    (НК ст. 848 п. 2 пп. 3))."""
    return year < 2029 and payer_astana_hub and not payee_haven and kind_ok and acquired_for_priority_ict


def _p12(aoo_paid: bool = False, kind_ok: bool = False, employee_of_aoo: bool = False, serves_aoo: bool = False, employee_of_nonres_contractor_directly_doing: bool = False) -> bool:
    """пп. 12): материальная выгода от автономной организации образования (проживание, медстрахование, авиапроезд) для физлица-нерезидента: работника АОО; исполняющего ей
    работы, услуги; работника нерезидента-подрядчика, непосредственно выполняющего такие работы."""
    return aoo_paid and kind_ok and (employee_of_aoo or serves_aoo or employee_of_nonres_contractor_directly_doing)


def _p13(payer_astana_hub: bool = False, payee_legal_entity: bool = False, payee_haven: bool = False, for_priority_ict: bool = False, year: int = 2026, reading: str = 'A') -> bool:
    """пп. 13): роялти юрлицу-нерезиденту (кроме лица льготного государства) от участника «Астана Хаб», выплачиваемое для приоритетных видов деятельности в сфере ИКТ. Срока в подпункте нет, но ст. 848 п. 2 пп. 3)
    ограничивает до 01.01.2029 действие ст. 17 (определение участника): развилка Р2-3-7, Н2.3-1: reading 'A': пп. 13) действует бессрочно; reading 'B': не применяется с 2029 года вместе со ст. 17 (так в nk/kpn/status.py)."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: 'A' или 'B', получено {reading!r}")
    if reading == 'B' and year >= 2029:
        return False
    return payer_astana_hub and payee_legal_entity and not payee_haven and for_priority_ict


def _p14(state_emission_security_or_agent_bond_interest: bool = False, gain_on_sale_of_them: bool = False) -> bool:
    """пп. 14): вознаграждения по государственным эмиссионным ценным бумагам, агентским облигациям, и доходы от прироста стоимости при их реализации."""
    return state_emission_security_or_agent_bond_interest or gain_on_sale_of_them


def _p15(correspondent_accounts_of_resident_banks: bool = False, international_card_settlements: bool = False) -> bool:
    """пп. 15): доходы от услуг по открытию и ведению корреспондентских счетов банков-резидентов и расчётов по ним, а также расчётов посредством международных платёжных карточек."""
    return correspondent_accounts_of_resident_banks or international_card_settlements


_DISPATCH = {str(i): globals()['_p%d' % i] for i in range(1, 16)}
