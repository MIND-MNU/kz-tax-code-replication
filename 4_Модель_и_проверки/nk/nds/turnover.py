"""НДС: оборот по реализации товаров, работ, услуг (НК ст. 452), по приобретению работ и услуг от нерезидента (ст. 454), по договорам поручения (ст. 455)."""

from nk.core.tri import UNKNOWN, and3, or3

GOODS_SALE_KINDS = {   # ст. 452 п. 1: что означает оборот по реализации товаров
    'transfer_of_ownership': 1, 'sale': 1, 'shipment': 3, 'gratuitous_transfer': 1, 'sale_of_business': 1, 'to_employee_for_debt': 1, 'pledge_transfer': 1,
    'export': 2, 'finance_lease_transfer': 4, 'commission_shipment': 5, 'reimport': 6, 'loss_in_free_zone': 7,
}
SERVICE_KINDS = {      # п. 2: что означает оборот по реализации работ, услуг
    'work_or_service': 0, 'rent_not_lease': 1, 'finance_lease_remuneration': 2, 'ip_rights': 3, 'work_to_employee_for_debt': 4, 'claim_assignment': 5,
    'agreement_to_limit_business': 6, 'loan_remuneration': 7, 'islamic_bank_financing': 8, 'balancing_fee': 9,
}


def is_sale_turnover(kind: str, acquired_without_vat: bool = True, goods_474: bool = False) -> bool:
    """НК ст. 452 п. 1-2: оборот по реализации: передача права собственности, продажа, отгрузка, безвозмездная передача, экспорт, финансовый лизинг, комиссия, реимпорт; для работ и услуг любое выполнение,
    в том числе безвозмездное, аренда (кроме лизинга), права на ИС, вознаграждение по кредитам, уступка прав требования (кроме авансов и санкций).
    Пп. 7) п. 1: утрата товара в свободной таможенной зоне оборот только для товара, приобретённого без НДС (acquired_without_vat),
    кроме товара по ст. 474 (goods_474)."""
    if kind == 'loss_in_free_zone':
        return acquired_without_vat and not goods_474
    return kind in GOODS_SALE_KINDS or kind in SERVICE_KINDS


def claim_assignment_is_turnover(related_to_sale: bool, advance_or_penalty: bool) -> bool:
    """НК ст. 452 п. 2 пп. 5): уступка прав требования, связанных с реализацией товаров, работ, услуг, оборот, кроме авансов и штрафных санкций."""
    return related_to_sale and not advance_or_penalty


def nonresident_purchase_turnover(value: float, place_in_kz: bool = True, excluded_474: bool = False, in_customs_value: bool = False,
                                  exempt_legal_art17: bool = False, in_taxable_import: bool = False, nonresident_branch_turnover: bool = False,
                                  vat_included_by_foreign_company: bool = False, year: int = 2026, buyer_vat_payer: bool = True,
                                  for_consideration: bool = True, customs_vat_paid_not_refundable: bool = True, for_priority_ict_activity: bool = True,
                                  art17_facts: dict | None = None, import_vat_paid_not_refundable: bool = True,
                                  vat_shown_in_document: bool = True) -> float:
    """НК ст. 454 п. 1, 3: оборот по приобретению работ, услуг от нерезидента на возмездной основе с местом реализации в РК равен стоимости; не оборот, если работы и услуги по ст. 474, включены в таможенную стоимость
    импорта, оказаны лицам по ст. 17 для особых целей, включены в облагаемый импорт, являются оборотом структурного подразделения нерезидента (ст. 452 п. 3) или в стоимость электронных услуг включён НДС.
    К-1.8: условия самого п. 1: работы, услуги выполнены (оказаны) «на возмездной основе» (for_consideration) и приобретены «плательщиком налога на
    добавленную стоимость» (buyer_vat_payer). Подпункт ст. 447 п. 1 в п. 1 не назван: относится ли условие только к лицам на регистрационном учёте (пп. 1)) или и к
    импортёру без регистрации (пп. 2)), развилка Р3.9-К454 (А4-57 п. 2); функция чтение не выбирает, признак задаёт вызывающий. Оба по умолчанию True (прежнее поведение);
    при False оборота нет: 0. Пример: услуги нерезидента на 1 000 000, место реализации РК: покупатель плательщик НДС: оборот 1 000 000, НДС по ставке 16% 160 000; не плательщик: 0.
    Вторые признаки подпунктов п. 3 (sources/nk/st_0454.txt, строки 6, 9, 10, 12-13), по умолчанию True (прежнее поведение); при False исключения нет, оборот есть:
    пп. 2): НДС с таможенной стоимости «уплачен в бюджет Республики Казахстан и не подлежит возврату» (customs_vat_paid_not_refundable, к in_customs_value);
    пп. 3): работы, услуги приобретены «для осуществления видов деятельности, включенных в перечень приоритетных видов деятельности в области
    информационно-коммуникационных технологий» (for_priority_ict_activity; перечень утверждает уполномоченный орган в сфере информатизации, в sources его нет);
    лицо ст. 17: exempt_legal_art17 признак «покупатель участник «Астана Хаб»», задаёт вызывающий; если переданы art17_facts (именованные входы
    nk/kpn/status.py::astana_hub_participant: registered_in_fund, total_income, priority_ict_income, linked_other_income, own_production_goods), признак
    проверяется по ст. 17 п. 1 пп. 1)-3) (регистрация в фонде, доля дохода от приоритетных видов не менее 90%, товары собственного производства);
    пп. 4): НДС по импорту из ЕАЭС «уплачен в бюджет Республики Казахстан и не подлежит возврату» (import_vat_paid_not_refundable, к in_taxable_import);
    пп. 6) ч. 2: включение НДС иностранной компанией подтверждается «выделенная сумма налога в акте выполненных работ, оказанных услуг или ином документе»
    (vat_shown_in_document, к vat_included_by_foreign_company).
    Пример: услуги на 1 000 000 в таможенной стоимости, НДС с которой не уплачен: оборот 1 000 000 (прежде 0); покупатель с флагом ст. 17, не зарегистрированный в фонде: 1 000 000."""
    if not place_in_kz or not buyer_vat_payer or not for_consideration:
        return 0.0
    from nk.core.sunset import sunset_active
    if exempt_legal_art17 and art17_facts is not None:     # ст. 17 п. 1 пп. 1)-3): статус участника по нижестоящей функции
        from nk.kpn.status import astana_hub_participant
        exempt_legal_art17 = astana_hub_participant(**art17_facts, year=year)
    exempt_legal_art17 = exempt_legal_art17 and for_priority_ict_activity and sunset_active('454/3/3', year)   # пп. 3) п. 3 до 01.01.2029 (ст. 848 п. 2 пп. 3))
    in_customs_value = in_customs_value and customs_vat_paid_not_refundable        # пп. 2): НДС уплачен и не подлежит возврату
    in_taxable_import = in_taxable_import and import_vat_paid_not_refundable       # пп. 4): то же по импорту из ЕАЭС
    vat_included_by_foreign_company = vat_included_by_foreign_company and vat_shown_in_document   # пп. 6) ч. 2: подтверждение выделенной суммой
    if any([excluded_474, in_customs_value, exempt_legal_art17, in_taxable_import, nonresident_branch_turnover, vat_included_by_foreign_company]):
        return 0.0
    return value


def attorney_turnover(kind: str, nonresident_principal_not_payer: bool = False, operator_art_507: bool = False, is_goods: bool = True) -> bool:
    """НК ст. 455: у поверенного не оборот: реализация и приобретение от имени и за счёт доверителя, передача товаров доверителю, работы третьего лица для доверителя. Исключения (п. 2): реализация товаров
    доверителя-нерезидента, не плательщика НДС в РК; случаи оператора по ст. 507 п. 3: тогда оборот есть."""
    if kind not in ('sale_for_principal', 'transfer_to_principal', 'third_party_for_principal'):
        raise ValueError(kind)
    # п. 2 пп. 1): исключение только для реализации товаров, полученных от доверителя-нерезидента
    return (nonresident_principal_not_payer and kind == 'sale_for_principal' and is_goods) or operator_art_507


NOT_SALE_453 = {   # ст. 453: операции, не являющиеся оборотом по реализации (номер подпункта: ключ)
    1: 'contribution_to_charter', 2: 'distribution_to_participant', 3: 'ad_goods_gift', 4: 'tolling_shipment', 5: 'returnable_container', 6: 'return_to_vat_payer',
    7: 'sez_free_zone_goods', 8: 'temporary_export', 9: 'subsoil_property_to_state', 10: 'issue_of_securities', 11: 'reorganization_transfer', 12: 'concession_object',
    13: 'personal_property_of_ip', 14: 'to_trustee', 15: 'from_trustee', 16: 'trustee_net_income', 17: 'bank_deposit_interest', 18: 'intra_eaeu_same_entity',
    19: 'minerals_in_kind', 20: 'minerals_in_kind_sale', 21: 'minerals_in_kind_service', 22: 'budget_target_contribution', 23: 'grant_conditions', 24: 'budget_subsidy',
    25: 'bailiff_account', 26: 'mining_pool', 27: 'rail_infrastructure_free', 28: 'gift_to_state_body', 29: 'oda_operator', 30: 'advocate_contribution',
    31: 'advocate_office_legal_aid', 32: 'foreign_branch_sales', 33: 'loan_principal_and_fx',
}
AD_GOODS_MRP_LIMIT = 5          # ст. 453 пп. 3): стоимость единицы не более 5 МРП
CONTAINER_RETURN_MONTHS = 6     # ст. 453 пп. 5): возвратная тара не более 6 месяцев


def is_not_sale_453(kind: str, unit_value: float = 0.0, mrp: float = 4325.0, container_months: float = 0.0, charter_capital_limit: float | None = None,
                    amount: float = 0.0, exported_in_tolling_procedure: bool = True, processing_outside_eaeu: bool = True,
                    contract_months: float | None = None, distribution_basis: str | None = None, ad_unit_reading: str = 'A', items_in_set: int = 1,
                    container_price_excluded: bool = True, buyer_vat_payer: bool = True, sez_borders_match_customs_border: bool = True,
                    temporary_export_procedure: bool = True, reimport_by_contract: bool = True, per_subsoil_contract: bool = True,
                    not_used_in_business: bool = True, trust_basis_terminated: bool = True, fee_is_expense_reimbursement: bool = True,
                    free_target_contribution: bool = True, subsidy_for_losses_or_expenses: bool = True, bailiff_custody_account: bool = True,
                    rail_free_of_charge: bool = True, recipient_state_institution: bool = True, oda_project_free: bool = True,
                    for_advocates_account: bool = True, branch_sale_place_in_kz: bool = False, seller_resident: bool = True) -> bool:
    """НК ст. 453: операция не является оборотом по реализации. Условия: рекламный товар не дороже 5 МРП за единицу (пп. 3); возвратная тара не более 6 месяцев, иначе включается в оборот
    по ст. 462 п. 14 (пп. 5); распределение имущества участнику только в пределах оплаченного уставного капитала на долю (пп. 2, параметр charter_capital_limit).
    Пп. 2) (sources/nk/st_0453.txt:4-7): у каждого из трёх случаев предел «в пределах ...»: без предела (charter_capital_limit=None) ответа нет, ValueError.
    distribution_basis: основание распределения: None (по умолчанию: одно из оснований пп. 2), его проверил вызывающий), 'liquidation' (ликвидация),
    'capital_reduction' (уменьшение уставного капитала), 'stake_buyback' (выкуп у участника доли участия), 'advocate_exit' (выход адвоката, ликвидация
    адвокатской конторы; предел: стоимость имущества, переданного адвокатом), 'other' (иное, например дивиденды имуществом: пп. 2) не применяется, False).
    Пп. 3): «стоимость единицы» не определена (Н3.5-53): ad_unit_reading 'A' (по умолчанию) единица это предмет (unit_value), 'B' единица это набор
    (unit_value x items_in_set). Вид стоимости (балансовая по ст. 462 п. 5 или иная) задаёт вызывающий значением unit_value.
    Условия подпунктов (по умолчанию True, прежнее поведение; при False подпункт не применяется, операция оборот):
    пп. 5) container_price_excluded: стоимость тары «не включается в стоимость реализации отпускаемой в ней продукции»;
    пп. 6) buyer_vat_payer: получатель (покупатель) «является плательщиком налога на добавленную стоимость»;
    пп. 7) sez_borders_match_customs_border: пределы СЭЗ «полностью или частично совпадают с участками таможенной границы ЕАЭС»;
    пп. 8) temporary_export_procedure: вывоз «оформлен в таможенной процедуре временного вывоза»; reimport_by_contract: товар подлежит обратному ввозу по договору;
    пп. 9) per_subsoil_contract: передача «в соответствии с условиями заключенного контракта на недропользование»;
    пп. 13) not_used_in_business: имущество «не используется физическим лицом в целях предпринимательской деятельности»;
    пп. 15) trust_basis_terminated: возврат «при прекращении действия основания возникновения доверительного управления»;
    пп. 21) fee_is_expense_reimbursement: комиссионное вознаграждение «выраженное в возмещении расходов»;
    пп. 22) free_target_contribution: финансирование «на безвозмездной основе ... за счет целевого вклада»;
    пп. 24) subsidy_for_losses_or_expenses: субсидия «по убыткам ... и (или) расходам»;
    пп. 25) bailiff_custody_account: текущий счёт исполнителя, «предназначенный для хранения взысканных сумм в пользу взыскателей»;
    пп. 27) rail_free_of_charge: услуги магистральной сети «на безвозмездной основе»;
    пп. 28) recipient_state_institution: получатель «государственному учреждению»;
    пп. 29) oda_project_free: передача «на безвозмездной основе в рамках проекта официальной помощи развитию» (закон «Об официальной помощи развитию» в sources нет: факт задаёт вызывающий);
    пп. 31) for_advocates_account: договор заключён конторой «за счет и в интересах адвокатов»;
    пп. 32) seller_resident: юридическое лицо резидент; branch_sale_place_in_kz: местом реализации признаётся РК (по умолчанию False): тогда пп. 32) не применяется.
    Пример: распределение 500 000 при ликвидации в пределе 1 000 000: True; то же как дивиденды имуществом (distribution_basis='other'): False."""
    if kind not in NOT_SALE_453.values():
        raise ValueError(kind)
    if kind == 'tolling_shipment':     # пп. 4): только если вывоз в таможенной процедуре переработки вне таможенной территории
        return exported_in_tolling_procedure if processing_outside_eaeu else True   # внутри ЕАЭС условия процедуры нет
    if kind == 'ad_goods_gift':
        if ad_unit_reading not in ('A', 'B'):
            raise ValueError(f"ad_unit_reading: допустимо 'A' или 'B', передано {ad_unit_reading!r}")
        unit = unit_value if ad_unit_reading == 'A' else unit_value * items_in_set   # Н3.5-53: единица предмет (А) или набор (Б)
        return unit <= AD_GOODS_MRP_LIMIT * mrp
    if kind == 'returnable_container':
        if not container_price_excluded:     # пп. 5) ч. 2: тара в цене продукции возвратной не является
            return False
        limit = CONTAINER_RETURN_MONTHS if contract_months is None else min(contract_months, CONTAINER_RETURN_MONTHS)   # срок договора, но не более 6 месяцев
        return container_months <= limit
    if kind == 'distribution_to_participant':
        if distribution_basis not in DISTRIBUTION_BASES_453:
            raise ValueError(f'distribution_basis: допустимо {sorted(b for b in DISTRIBUTION_BASES_453 if b)} или None, передано {distribution_basis!r}')
        if distribution_basis == 'other':     # основание вне пп. 2): оборот
            return False
        if charter_capital_limit is None:     # пп. 2): «в пределах ...» у всех трёх случаев; без предела ответа нет
            raise ValueError('distribution_to_participant: нужен предел charter_capital_limit (НК ст. 453 пп. 2))')
        return amount <= charter_capital_limit
    if kind == 'temporary_export':
        return temporary_export_procedure and reimport_by_contract
    if kind == 'foreign_branch_sales':
        return seller_resident and not branch_sale_place_in_kz
    cond = {'return_to_vat_payer': buyer_vat_payer, 'sez_free_zone_goods': sez_borders_match_customs_border, 'subsoil_property_to_state': per_subsoil_contract,
            'personal_property_of_ip': not_used_in_business, 'from_trustee': trust_basis_terminated, 'minerals_in_kind_service': fee_is_expense_reimbursement,
            'budget_target_contribution': free_target_contribution, 'budget_subsidy': subsidy_for_losses_or_expenses, 'bailiff_account': bailiff_custody_account,
            'rail_infrastructure_free': rail_free_of_charge, 'gift_to_state_body': recipient_state_institution, 'oda_operator': oda_project_free,
            'advocate_office_legal_aid': for_advocates_account}
    return bool(cond.get(kind, True))


DISTRIBUTION_BASES_453 = (None, 'liquidation', 'capital_reduction', 'stake_buyback', 'advocate_exit', 'other')   # ст. 453 пп. 2): основания распределения


def excess_distribution_is_sale(amount: float, charter_capital_limit: float) -> float:
    """НК ст. 453 пп. 2): превышение стоимости передаваемого участнику имущества над оплаченным уставным капиталом на долю остаётся оборотом по реализации."""
    return max(0.0, amount - charter_capital_limit)


def commission_turnover(kind: str, principal_nonresident_not_payer: bool = False, nonresident_service_exception: bool = False, is_goods: bool = True) -> bool:
    """НК ст. 456: у комиссионера не оборот: реализация по поручению комитента на условиях договора комиссии, передача комитенту приобретённых для него товаров, работы третьего лица для комитента.
    Пункт 2: товар комитента-нерезидента, не плательщика НДС в РК и без структурного подразделения, оборот комиссионера. Пп. 3) п. 1: если работы, услуги оборот по приобретению от нерезидента, то оборот есть."""
    if kind not in ('sale_for_principal', 'transfer_to_principal', 'third_party_for_principal'):
        raise ValueError(kind)
    if kind == 'sale_for_principal' and principal_nonresident_not_payer and is_goods:   # п. 2: только товар
        return True
    if kind == 'third_party_for_principal' and nonresident_service_exception:
        return True
    return False


def forwarder_turnover(for_client_under_forwarding_contract: bool) -> bool:
    """НК ст. 457: работы, услуги, определённые договором транспортной экспедиции, выполняемые перевозчиком и другими поставщиками для клиента, не оборот экспедитора."""
    return not for_client_under_forwarding_contract


def trustee_turnover() -> bool:
    """НК ст. 458: реализация и приобретение доверительного управляющего по договору доверительного управления являются его оборотом (в отличие от поверенного и комиссионера)."""
    return True


REAL_ESTATE_SERVICES = 'real_estate'
ART459_SUB4_SERVICES = {   # п. 2 пп. 4): перечень работ, услуг по месту деятельности покупателя
    'ip_rights', 'software_support', 'internet_access', 'consulting', 'audit', 'engineering', 'design', 'marketing', 'legal', 'accounting', 'advertising', 'information',
    'advocacy', 'personnel', 'movable_rent', 'agent_services', 'communication', 'non_compete', 'radio_tv', 'wagon_container_rent',
}


def place_of_goods_in_kz(transport_starts_in_kz: bool | None, handed_over_in_kz: bool = False) -> bool:
    """НК ст. 459 п. 1: товар реализуется в РК, если транспортировка начинается в РК (пп. 1), а без перевозки товар передаётся получателю в РК (пп. 2)."""
    if transport_starts_in_kz is None:
        return handed_over_in_kz
    return transport_starts_in_kz


def place_of_service_in_kz(kind: str, immovable_in_kz: bool = False, movable_service_in_kz: bool = False, performed_in_kz: bool = False,
                           buyer_in_kz: bool = False, seller_in_kz: bool = False, transport_links_kz: bool = False, nonresident_pe_to_kz_taxpayer: bool = False,
                           ancillary_main_in_kz: bool | None = None) -> bool:
    """НК ст. 459 п. 2-5: место реализации работ, услуг по первому подходящему подпункту (п. 5): 1) недвижимость в РК; 2) движимое имущество, монтаж, сборка, ремонт, оказаны в РК;
    3) культура, развлечения, наука, образование, спорт, оказаны в РК; 4) перечисленные услуги, покупатель ведёт деятельность в РК; 5) прочие, поставщик ведёт деятельность в РК, а для перевозок
    ещё и ввоз, вывоз или перевозка по РК. Вспомогательные услуги следуют за основными (п. 3). Постоянное учреждение нерезидента без подразделения: РК (п. 4)."""
    if nonresident_pe_to_kz_taxpayer:    # п. 4 «несмотря на положения настоящей статьи»: проверяется первой
        return True
    if ancillary_main_in_kz is not None:
        return ancillary_main_in_kz
    if kind == REAL_ESTATE_SERVICES:
        return immovable_in_kz
    if kind in ('mounting', 'assembly', 'repair', 'maintenance', 'movable_service'):
        return movable_service_in_kz
    if kind in ('culture', 'entertainment', 'science', 'art', 'education', 'physical_culture', 'sport'):
        return performed_in_kz
    if kind in ART459_SUB4_SERVICES:
        return buyer_in_kz
    if kind in ('passenger_transport', 'cargo_transport'):
        return seller_in_kz and transport_links_kz
    return seller_in_kz


import calendar
from datetime import date


def month_end(d: date) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def goods_turnover_date(delivery_duty: bool, handover_or_loading: date | None = None, signed_doc: date | None = None, made_available: date | None = None,
                        monthly_option: bool = False, actual_transfer: date | None = None) -> date:
    """НК ст. 460 п. 1-2: дата оборота по реализации товаров. Есть обязанность доставки: день передачи перевозчику или погрузки (пп. 1). Нет: дата подписания передаточного документа, а при его
    отсутствии день предоставления товара в распоряжение получателя (пп. 2). П. 2: по товарораспорядительным документам и на АЗС плательщик вправе признать последний день месяца фактической передачи."""
    if monthly_option and actual_transfer:
        return month_end(actual_transfer)
    if delivery_duty:
        return handover_or_loading
    return signed_doc or made_available


def service_turnover_date(kind: str, signed_dates: list[date] | None = None, first_payment: date | None = None, accounting_date: date | None = None,
                          performed: date | None = None, rail_dates: list[date] | None = None) -> date:
    """НК ст. 460 п. 3-6, 13, 15: работы, услуги. Общее: день подписания акта, при нескольких датах наиболее поздняя (п. 3, 15). Банковские операции, кредиты, железная дорога (пассажиры),
    игровые услуги: наиболее ранняя из даты платежа и даты признания в учёте (п. 4). Энергия, вода, газ, коммунальные, связь, воздушные перевозки, трубопроводы, платные дороги, Госкорпорация,
    платёжная информация: последний день месяца (п. 5). Железнодорожные документы: наиболее поздняя дата (п. 6). Работы нерезидента: дата акта или признания затрат (п. 13)."""
    if kind == 'general':
        return max(signed_dates)
    if kind == 'bank_like':
        cand = [d for d in (first_payment, accounting_date) if d]
        return min(cand)
    if kind == 'monthly':
        return month_end(performed)
    if kind == 'rail_docs':
        return max(rail_dates)
    if kind == 'nonresident':
        return max(signed_dates) if signed_dates else accounting_date
    raise ValueError(kind)


def lease_remuneration_date(period_end: date, accrual_stop: date | None = None) -> date:
    """НК ст. 460 п. 11 пп. 4): вознаграждение по финансовому лизингу: наиболее ранняя из последнего дня отчётного налогового периода и последнего дня прекращения начисления."""
    return min(period_end, accrual_stop) if accrual_stop else period_end


def lease_payment_date(part: str, due: date, transfer: date | None = None, actual_payment: date | None = None,
                       reading: str = 'A', art213_met: bool = False) -> date:
    """НК ст. 460 п. 11 пп. 1)-3): периодический платёж без вознаграждения: срок получения; платежи со сроком до передачи имущества: дата передачи; досрочно погашенные: дата получения платежа.
    Развилка Р3.5-11 (Н3.5-39): пп. 3) действует «при соблюдении требований статьи 213», заключительный абзац п. 11 распространяет пункт «также в случае несоблюдения» ст. 213.
    reading='A' (по умолчанию): абзац отменяет условие, досрочный платёж всегда по дате получения; reading='B': при art213_met=False пп. 3) не применяется и действует пп. 1) (срок платежа due).
    reading='K' (государственный текст буквально, Н3.9-RK460-1, А4-28): п. 11 применяется только при несоблюдении ст. 213; при art213_met=True особой даты нет,
    действует п. 1 (дата передачи имущества, пп. 2): все платежи договора на дату передачи transfer; при art213_met=False как 'A'."""
    if reading == 'K' and art213_met:
        return transfer
    if part == 'periodic':
        return due
    if part == 'prepaid_before_transfer':
        return transfer
    if part == 'early_repaid':
        if reading == 'B' and not art213_met:
            return due
        return actual_payment
    raise ValueError(part)


def other_turnover_date(kind: str, d: date) -> date:
    """НК ст. 460 п. 7-10, 12, 14: СМИ: день передачи, пересылки или размещения; экспорт и реимпорт: дата регистрации декларации (п. 8-9); залог: день перехода права собственности (п. 10);
    утрата в свободной таможенной зоне: дата установления утраты (п. 12); снятие с учёта: день до даты ликвидационной отчётности (п. 14)."""
    from datetime import timedelta
    if kind in ('media', 'export_declaration', 'reimport_declaration', 'pledge_transfer', 'free_zone_loss'):
        return d
    if kind == 'deregistration':
        return d - timedelta(days=1)
    raise ValueError(kind)


def installment_pledge_turnover_date(due: date, received: date) -> date:
    """НК ст. 460 п. 16: реализация в рассрочку залогового имущества, ранее принятого на баланс дочерней организации банка (сомнительные и
    безнадёжные активы), в счёт погашения задолженности: оборот по каждому платежу на дату срока получения платежа по договору или на дату
    его получения, что наступит раньше. Пример: платёж 5 000 000 со сроком 01.03.2027 получен 15.02.2027: оборот на 15.02.2027."""
    return min(due, received)


def _not3(x):
    return UNKNOWN if x is UNKNOWN or x is None else (not x)


def is_sale_turnover_3vl(kind, acquired_without_vat=UNKNOWN, goods_474=UNKNOWN):
    """НК ст. 452 п. 1 пп. 7): утрата товара в свободной таможенной зоне оборот, только если товар приобретён без НДС и не относится к ст. 474. Остальные виды: по перечню
    п. 1-2, факты о НДС и ст. 474 не нужны. kind неизвестен: UNKNOWN. Возвращает True, False, UNKNOWN."""
    if kind is UNKNOWN:
        return UNKNOWN
    if kind == 'loss_in_free_zone':
        return and3(acquired_without_vat, _not3(goods_474))
    return kind in GOODS_SALE_KINDS or kind in SERVICE_KINDS


def claim_assignment_is_turnover_3vl(related_to_sale=UNKNOWN, advance_or_penalty=UNKNOWN):
    """НК ст. 452 п. 2 пп. 5): уступка прав требования оборот, если связана с реализацией и это не аванс и не штрафная санкция.
    Установленное «не связана» или «аванс/санкция» даёт False при неизвестном другом факте."""
    return and3(related_to_sale, _not3(advance_or_penalty))


def place_of_goods_in_kz_3vl(transport_starts_in_kz=UNKNOWN, handed_over_in_kz=UNKNOWN):
    """НК ст. 459 п. 1 пп. 1), 2): транспортировка начинается в РК: товар в РК; перевозки нет (None): место передачи получателю.
    Неизвестно, есть ли перевозка и где она начинается: UNKNOWN (возможны оба исхода)."""
    if transport_starts_in_kz is UNKNOWN:
        return UNKNOWN
    if transport_starts_in_kz is None:
        return handed_over_in_kz
    return transport_starts_in_kz


def place_of_service_in_kz_3vl(kind, immovable_in_kz=UNKNOWN, movable_service_in_kz=UNKNOWN, performed_in_kz=UNKNOWN, buyer_in_kz=UNKNOWN,
                               seller_in_kz=UNKNOWN, transport_links_kz=UNKNOWN, nonresident_pe_to_kz_taxpayer=UNKNOWN, ancillary_main_in_kz=None):
    """НК ст. 459 п. 2-5 (как place_of_service_in_kz) с «неизвестно». Нужен только факт того подпункта, под который подпадает вид услуги. Постоянное учреждение нерезидента
    (п. 4) устанавливает РК независимо от остального: True при любом остальном; False учреждения передаёт решение подпункту; UNKNOWN даёт True, если подпункт даёт True, иначе UNKNOWN.
    ancillary_main_in_kz: None вспомогательной услуги нет, True/False основная услуга в РК или нет (п. 3), UNKNOWN неизвестно."""
    if kind is UNKNOWN:
        return UNKNOWN
    if ancillary_main_in_kz is UNKNOWN:
        base = UNKNOWN
    elif ancillary_main_in_kz is not None:
        base = ancillary_main_in_kz
    elif kind == REAL_ESTATE_SERVICES:
        base = immovable_in_kz
    elif kind in ('mounting', 'assembly', 'repair', 'maintenance', 'movable_service'):
        base = movable_service_in_kz
    elif kind in ('culture', 'entertainment', 'science', 'art', 'education', 'physical_culture', 'sport'):
        base = performed_in_kz
    elif kind in ART459_SUB4_SERVICES:
        base = buyer_in_kz
    elif kind in ('passenger_transport', 'cargo_transport'):
        base = and3(seller_in_kz, transport_links_kz)
    else:
        base = seller_in_kz
    return or3(nonresident_pe_to_kz_taxpayer, base)


# --- М-1, часть 51 (исполнитель 16): обязательный список аудитора 5, строки 87-90 ---
_TB_M1 = (True, False)


def nonresident_purchase_turnover_3vl(value: float, place_in_kz=None, excluded_474=None, in_customs_value=None, exempt_legal_art17=None,
                                      in_taxable_import=None, nonresident_branch_turnover=None, vat_included_by_foreign_company=None, year: int = 2026,
                                      buyer_vat_payer=None, for_consideration=None):
    """НК ст. 454 п. 1, 3 (М-1): оборот по приобретению работ, услуг от нерезидента: сумма или UNKNOWN. В nonresident_purchase_turnover место реализации по умолчанию РК,
    а шести исключений п. 3 (ст. 474; таможенная стоимость импорта; лица ст. 17; облагаемый импорт из ЕАЭС; оборот структурного подразделения нерезидента; НДС иностранной
    компании в стоимости электронных услуг) по умолчанию нет; здесь незаданный факт (None или UNKNOWN) не подставляется. Исход известен, если все значения незаданных фактов
    дают одну сумму (nk/core/tri.py::by_cases3): место реализации не РК или установлено хотя бы одно исключение: 0 при любом остальном; нулевая стоимость: 0;
    пп. 3) п. 3 с 2029 года не действует (ст. 848 п. 2 пп. 3)), тогда факт о лицах ст. 17 на ответ не влияет.
    К-1.8: два факта самого п. 1 тоже не подставляются (в исходной функции по умолчанию «да»): buyer_vat_payer (приобретение «плательщиком налога на добавленную
    стоимость») и for_consideration («на возмездной основе»); установленное «нет» по любому из них: 0 при любом остальном."""
    from nk.core.tri import by_cases3
    names = ('place_in_kz', 'excluded_474', 'in_customs_value', 'exempt_legal_art17', 'in_taxable_import', 'nonresident_branch_turnover',
             'vat_included_by_foreign_company', 'buyer_vat_payer', 'for_consideration')
    return by_cases3(nonresident_purchase_turnover, {n: _TB_M1 for n in names}, value=value, place_in_kz=place_in_kz, excluded_474=excluded_474,
                     in_customs_value=in_customs_value, exempt_legal_art17=exempt_legal_art17, in_taxable_import=in_taxable_import,
                     nonresident_branch_turnover=nonresident_branch_turnover, vat_included_by_foreign_company=vat_included_by_foreign_company, year=year,
                     buyer_vat_payer=buyer_vat_payer, for_consideration=for_consideration)


def attorney_turnover_3vl(kind: str, nonresident_principal_not_payer=None, operator_art_507=None, is_goods=None):
    """НК ст. 455 (М-1): есть ли оборот у поверенного: True, False или UNKNOWN. В attorney_turnover по умолчанию доверитель не «нерезидент, не плательщик НДС в РК и без
    структурного подразделения» (п. 2 пп. 1)), случая оператора по ст. 507 п. 3 нет (п. 2 пп. 2)), реализуется товар; здесь незаданный факт (None или UNKNOWN) не подставляется.
    Оператор установлен: оборот есть при любом остальном. Вид операции не «реализация для доверителя»: факты о доверителе и о товаре на ответ не влияют."""
    from nk.core.tri import by_cases3
    return by_cases3(attorney_turnover, {'nonresident_principal_not_payer': _TB_M1, 'operator_art_507': _TB_M1, 'is_goods': _TB_M1}, kind=kind,
                     nonresident_principal_not_payer=nonresident_principal_not_payer, operator_art_507=operator_art_507, is_goods=is_goods)


def commission_turnover_3vl(kind: str, principal_nonresident_not_payer=None, nonresident_service_exception=None, is_goods=None):
    """НК ст. 456 (М-1): есть ли оборот у комиссионера: True, False или UNKNOWN. В commission_turnover по умолчанию комитент не «нерезидент, не плательщик НДС в РК и без
    структурного подразделения» (п. 2), работы, услуги третьего лица не оборот комиссионера по приобретению от нерезидента (п. 1 пп. 3)), реализуется товар; здесь
    незаданный факт (None или UNKNOWN) не подставляется. Для каждого вида операции нужны только его факты: передача комитенту приобретённых товаров: «нет» без фактов."""
    from nk.core.tri import by_cases3
    return by_cases3(commission_turnover, {'principal_nonresident_not_payer': _TB_M1, 'nonresident_service_exception': _TB_M1, 'is_goods': _TB_M1}, kind=kind,
                     principal_nonresident_not_payer=principal_nonresident_not_payer, nonresident_service_exception=nonresident_service_exception,
                     is_goods=is_goods)


def is_not_sale_453_3vl(kind: str, unit_value: float = 0.0, mrp: float = 4325.0, container_months: float = 0.0, charter_capital_limit=UNKNOWN,
                        amount: float = 0.0, exported_in_tolling_procedure=UNKNOWN, processing_outside_eaeu=UNKNOWN, contract_months=UNKNOWN):
    """НК ст. 453 пп. 2), 4), 5) (М-1): операция не является оборотом по реализации: True, False или UNKNOWN. Факты, которые is_not_sale_453 подставляет по умолчанию,
    здесь по умолчанию UNKNOWN:
    пп. 4) давальческие товары: переработка за пределами ЕАЭС (processing_outside_eaeu) и вывоз в процедуре переработки вне таможенной территории
    (exported_in_tolling_procedure): True, False, None или UNKNOWN (не задан); переработка внутри ЕАЭС: «да» без второго факта; вывоз в процедуре: «да» без первого;
    пп. 5) возвратная тара: contract_months срок возврата по договору в месяцах; None как в исходной функции (срок договором не задан, предел шесть месяцев);
    UNKNOWN: срок договора неизвестен, тогда тара возвращена сразу (container_months <= 0): «да», дольше шести месяцев: «нет» при любом сроке договора, иначе UNKNOWN;
    пп. 2) распределение имущества участнику: charter_capital_limit оплаченный уставный капитал на долю; None или UNKNOWN: предел неизвестен, тогда UNKNOWN,
    кроме нулевой стоимости передаваемого (amount <= 0) (исходная функция без предела с p27 отказывает ValueError, ст. 453 пп. 2) «в пределах ...»).
    Остальные виды операций от этих фактов не зависят. Суммы unit_value, container_months, amount задаются числом, как в исходной функции."""
    from nk.core.tri import by_cases3
    if kind not in NOT_SALE_453.values():
        raise ValueError(kind)
    unk = lambda x: x is UNKNOWN
    if kind == 'tolling_shipment':
        cm, cl = (None if unk(contract_months) else contract_months), (None if unk(charter_capital_limit) else charter_capital_limit)
        return by_cases3(is_not_sale_453, {'exported_in_tolling_procedure': _TB_M1, 'processing_outside_eaeu': _TB_M1}, kind=kind, unit_value=unit_value, mrp=mrp,
                         container_months=container_months, charter_capital_limit=cl, amount=amount, exported_in_tolling_procedure=exported_in_tolling_procedure,
                         processing_outside_eaeu=processing_outside_eaeu, contract_months=cm)
    if kind == 'returnable_container' and unk(contract_months):
        if container_months <= 0:
            return True
        return False if container_months > CONTAINER_RETURN_MONTHS else UNKNOWN
    if kind == 'distribution_to_participant' and (unk(charter_capital_limit) or charter_capital_limit is None):
        return True if amount <= 0 else UNKNOWN
    return is_not_sale_453(kind, unit_value=unit_value, mrp=mrp, container_months=container_months,
                           charter_capital_limit=None if unk(charter_capital_limit) else charter_capital_limit, amount=amount,
                           contract_months=None if unk(contract_months) else contract_months)
