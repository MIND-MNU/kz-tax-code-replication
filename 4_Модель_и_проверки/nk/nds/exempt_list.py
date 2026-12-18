"""НДС: освобождения по статьям 475-479 НК (виды оборота, условия, импорт). Перечень ст. 474 и сроки: nk/nds/exempt.py.
Освобождение без права на зачёт входного НДС (ст. 450 пп. 3))."""
from datetime import date
from typing import Optional

CUTOFF_2026 = date(2026, 1, 1)

# --- ст. 475: услуги при международных перевозках (место реализации РК) ---
INTL_TRANSPORT_SERVICES = {1: 'handling', 2: 'rail_gauge_change', 3: 'forwarding', 4: 'wagon_operator', 5: 'airport_ground',
                           6: 'seaport_intl_flights', 7: 'universal_post', 8: 'registered_post'}      # п. 1 пп. 1)-8)
WAGON_OPERATOR_COMPLEX = {'usage_plan', 'provision_of_wagons', 'dispatching'}                           # п. 2 пп. 1)-3)


def intl_transport_service_exempt(sub: int, intl_transport: bool, place_in_kz: bool = True, eaeu_border_crossing: bool = True,
                                  wagon_complex: bool = True, airport_activity_part: bool = True, operator_named_in_transport_doc: bool = True,
                                  transit_middle_carrier: bool = False, transit_reading: str = 'A') -> bool:
    """НК ст. 475 п. 1 пп. 1)-8): освобождены перечисленные услуги, если перевозка международная (ст. 468, 522) и место реализации РК.
    Пп. 2) (перестановка вагонов на тележки или колёсные пары другой ширины колеи) только при пересечении таможенной границы государств ЕАЭС
    (eaeu_border_crossing). Пп. 4) (услуги оператора вагонов) это комплекс трёх услуг по п. 2 (wagon_complex, см. wagon_operator_services),
    оказываемых оператором, «указанным в перевозочном документе в качестве участника перевозочного процесса» (п. 2, sources/nk/st_0475.txt
    строка 10; operator_named_in_transport_doc). Пп. 5) (строка 7): только товары, работы, услуги, «входящие в состав аэропортовской деятельности
    в соответствии с законодательством ... об использовании воздушного пространства» (airport_activity_part; закона в sources нет, факт передаёт
    вызывающий). transit_middle_carrier: услуга относится к участку транзитной перевозки у перевозчика не до границы РК и не ввозившего груз;
    международность такого участка решает nk/nds/zero_rate.py::intl_carrier_leg_is_international по развилке Р3.5-10 (ст. 468 п. 1 пп. 2), п. 2):
    transit_reading 'A' (по умолчанию, буква п. 2) участок не международный, освобождения нет; 'B' весь транзит международный. Иное: ValueError."""
    if sub not in INTL_TRANSPORT_SERVICES:
        raise ValueError(sub)
    if transit_reading not in ('A', 'B'):
        raise ValueError(f"transit_reading: {transit_reading!r}, допустимо 'A' или 'B'")
    if sub == 2 and not eaeu_border_crossing:
        return False
    if sub == 4 and not (wagon_complex and operator_named_in_transport_doc):      # НК ст. 475 п. 2
        return False
    if sub == 5 and not airport_activity_part:      # НК ст. 475 п. 1 пп. 5)
        return False
    if transit_middle_carrier:      # НК ст. 468 п. 2, развилка Р3.5-10
        from nk.nds.zero_rate import intl_carrier_leg_is_international
        intl_transport = intl_transport and intl_carrier_leg_is_international(False, transit=True, transit_reading=transit_reading)
    return intl_transport and place_in_kz


def wagon_operator_services(provided: set[str], named_in_transport_doc: bool) -> bool:
    """НК ст. 475 п. 2: услугами оператора вагонов (контейнеров) признаются три услуги, оказываемые в комплексе, оператором,
    указанным в перевозочном документе участником перевозочного процесса."""
    return named_in_transport_doc and WAGON_OPERATOR_COMPLEX <= set(provided)


# --- ст. 476: жильё, общежития, земля ---
def housing_sale_exempt(construction_started: date | None = None, accepted: date | None = None,
                        only_nonresidential_part: bool = False, seller_is_builder: bool = True) -> bool:
    """НК ст. 476 п. 1 пп. 1): реализация жилого здания (части), строительство которого начато и (или) приемка в эксплуатацию
    осуществлена до 01.01.2026, застройщиком; кроме части из одних нежилых помещений. Достаточно любой из дат до 2026 года."""
    early = any(d is not None and d < CUTOFF_2026 for d in (construction_started, accepted))
    return early and seller_is_builder and not only_nonresidential_part


def housing_lease_exempt(contract_date: date) -> bool:
    """НК ст. 476 п. 1 пп. 2): аренда жилья с правом выкупа по договору долгосрочной аренды, заключённому до 01.01.2026."""
    return contract_date < CUTOFF_2026


DORMITORY_SALES = {'student_dorm', 'school_dorm', 'children_rest_home'}                                    # п. 1 пп. 3)
DORMITORY_SERVICES = {'student_dorm', 'school_dorm', 'workers_settlement', 'children_rest_home', 'rail_sleeping_car'}   # п. 1 пп. 4)


def dormitory_sale_exempt(kind: str) -> bool:
    """НК ст. 476 п. 1 пп. 3): реализация студенческих и школьных общежитий, детских домов отдыха."""
    return kind in DORMITORY_SALES


def accommodation_service_exempt(kind: str) -> bool:
    """НК ст. 476 п. 1 пп. 4): услуги проживания в общежитиях, рабочих поселках, детских домах отдыха, железнодорожных спальных вагонах."""
    return kind in DORMITORY_SERVICES


def land_transfer_exempt(parking: bool = False, with_nonresidential_part_sale: bool = False,
                         with_taxable_housing_sale: bool = False) -> bool:
    """НК ст. 476 п. 2: передача права на землю и аренда земельного участка (доли) освобождены, кроме пп. 1) платных автостоянок,
    пп. 2) при реализации части жилого здания из одних нежилых помещений, пп. 3) при реализации облагаемого НДС жилого здания."""
    return not (parking or with_nonresidential_part_sale or with_taxable_housing_sale)


# --- ст. 477: финансовые операции ---
FINANCIAL_OPS = {1: 'securities', 2: 'securities_professionals', 3: 'derivatives', 4: 'insurance', 5: 'gfss_assets', 6: 'mortgage_claims_management',
                 7: 'equity_sale', 8: 'credit_partnership_guarantees', 9: 'investment_gold_metal_accounts', 10: 'loan_claim_assignment',
                 11: 'islamic_markup', 12: 'pension_funds', 13: 'sme_guarantee_fund', 14: 'social_health_fund', 15: 'currency_exchange',
                 16: 'payment_cards'}      # п. 2 пп. 1)-16)


def financial_op_exempt(sub: int, place_in_kz: bool = True) -> bool:
    """НК ст. 477 п. 1-2: операции по перечню пп. 1)-16) освобождены от НДС (место реализации РК)."""
    if sub not in FINANCIAL_OPS:
        raise ValueError(sub)
    return place_in_kz


def islamic_markup_exempt(scheme: str, buyer_refused_third_party_sale: bool = False) -> bool:
    """НК ст. 477 п. 3: наценка исламского банка по коммерческому кредиту: без условия последующей продажи ('no_resale') или с условием
    ('resale'); не освобождается реализация товара третьему лицу при отказе покупателя от договора."""
    return scheme in ('no_resale', 'resale') and not buyer_refused_third_party_sale


def digital_asset_exchange_exempt(aifc_permit: bool) -> bool:
    """НК ст. 477 п. 4: услуги биржи цифровых активов (организация и техническое обеспечение торгов, выпуск, обращение, хранение),
    имеющей разрешение на деятельность на территории МФЦА."""
    return aifc_permit


# --- ст. 478: финансовый лизинг ---
def finance_lease_remuneration_exempt(meets_art_213: bool) -> bool:
    """НК ст. 478 п. 1: в части вознаграждения лизингодателя, если передача соответствует ст. 213."""
    return meets_art_213


def finance_lease_payments_exempt(meets_art_213: bool, bought_without_vat_474_29: bool = False,
                                  imported_with_vat_offset: bool = False) -> bool:
    """НК ст. 478 п. 2: периодические платежи без вознаграждения освобождены при соответствии ст. 213 и одном из условий:
    имущество приобретено без НДС по ст. 474 пп. 29) или импортировано с уплатой НДС методом зачёта (ст. 508, 509)."""
    return meets_art_213 and (bought_without_vat_474_29 or imported_with_vat_offset)


# --- ст. 479: импорт ---
IMPORT_EXEMPT = {1: 'banknotes_securities', 2: 'banknote_raw_material', 3: 'individuals_duty_free_norms', 4: 'diplomatic', 5: 'customs_procedure_free',
                 6: 'space_objects', 7: 'investment_gold', 8: 'religious_items', 10: 'raw_precious_metals', 11: 'astana_hub', 12: 'oda_operator',
                 13: 'humanitarian', 14: 'charity_technical_aid', 15: 'grants', 17: 'medicines', 18: 'aviation_fuel'}   # п. 1; пп. 9), 16) вне модели
IMPORT_NO_EXCISE = {13, 14}          # «за исключением подакцизных»
IMPORT_SUNSET = {11: 2029}           # пп. 11) действует до 01.01.2029 (ст. 848 п. 2 пп. 3))
IMPORT_START_YEAR = 2026             # НК вводится в действие с 01.01.2026 (ст. 848 п. 1)


def import_exempt(sub: int, year: int = 2026, documents_ok: bool = True, excise_goods: bool = False,
                  used_for_purpose: bool = True, cultural_historical_value: bool = False, sub_condition_met: bool = True,
                  astana_hub_participant: bool = True) -> bool:
    """НК ст. 479 п. 1: импорт по пп. 1)-8), 10)-15), 17), 18) освобождён при наличии подтверждающих документов; пп. 13), 14) не для подакцизных;
    пп. 11) до 01.01.2029; последний абзац п. 1: при использовании в иных целях НДС подлежит уплате с пенями (освобождение утрачено).
    Пп. 9) и пп. 16) и п. 2 ст. 479 см. `import_exempt_9`, `import_exempt_16`, `import_exempt_p2` (Ж2-22).
    Статья 479 НК 2025 действует с 01.01.2026 (ст. 848 п. 1, sources/nk/st_0848.txt строка 2): year < 2026: False (импорт до 2026 года по НК 2017, вне функции).
    sub_condition_met (sources/nk/st_0479.txt строки 3-30): условие подпункта о ввозящем лице, предмете или акте, которое функция сама не проверяет
    (факт передаёт вызывающий; акты вне sources названы): пп. 2) ввозит Национальный Банк или его организация; пп. 3) в пределах норм беспошлинного
    ввоза (таможенное законодательство ЕАЭС и РК); пп. 4) освобождение по ратифицированному международному договору; пп. 6) ввозящий в перечне
    участников космической деятельности (Правительство РК); пп. 7) Национальный Банк, банк второго уровня или профессиональный участник рынка ценных
    бумаг; пп. 8) религиозное объединение, зарегистрированное в РК, и предмет в перечне Правительства; пп. 10) ввозящий в перечне субъектов
    производства драгоценных металлов (закон «О драгоценных металлах и драгоценных камнях»); пп. 11) товар в перечне уполномоченного органа в сфере
    информатизации; пп. 12) ввоз в рамках программы официальной помощи развитию; пп. 13) гуманитарная помощь по закону «О гражданской защите»;
    пп. 14) благотворительная помощь и техническое содействие по линии государств, правительств и международных организаций; пп. 15) грант
    по линии государств, правительств государств и международных организаций (не любой грант ст. 9 пп. 1)); пп. 17) лекарство в перечне
    Правительства. False: освобождения нет. astana_hub_participant (пп. 11), НК ст. 17 п. 1 пп. 1)-3): регистрация в фонде, доля дохода не менее
    90%, собственное производство; считает nk/kpn/status.py::astana_hub_participant): False: освобождения по пп. 11) нет."""
    if sub not in IMPORT_EXEMPT:
        raise ValueError(sub)
    if year < IMPORT_START_YEAR:      # НК ст. 848 п. 1
        return False
    if not sub_condition_met:
        return False
    if sub == 11 and not astana_hub_participant:      # НК ст. 479 п. 1 пп. 11), ст. 17 п. 1
        return False
    if sub == 1 and cultural_historical_value:      # пп. 1): «кроме банкнот и монет, представляющих собой культурно-историческую ценность»
        return False
    if sub in IMPORT_NO_EXCISE and excise_goods:
        return False
    if sub in IMPORT_SUNSET and year >= IMPORT_SUNSET[sub]:
        return False
    return documents_ok and used_for_purpose


def import_exempt_9(under_free_warehouse_or_qyzyljar_procedure: bool, sic_with_authorized_body: bool, assembly_agreement: bool,
                    documents_ok: bool = True, used_for_purpose: bool = True) -> bool:
    """НК ст. 479 п. 1 пп. 9): сырьё и материалы в составе транспортных средств и сельхозтехники и их компоненты, помещённые под процедуру свободного склада или свободной
    таможенной зоны СЭЗ «Qyzyljar» юрлицом в рамках специального инвестиционного контракта (СИК); условия: СИК с уполномоченным органом и соглашение о промышленной сборке
    (транспортных средств, сельхозтехники или компонентов) с органом по инновационной деятельности; подтверждающие документы и целевое использование (последний абзац п. 1).
    Пример: СИК есть, соглашения о сборке нет: НДС платится."""
    return (under_free_warehouse_or_qyzyljar_procedure and sic_with_authorized_body and assembly_agreement and documents_ok and used_for_purpose)


def agreement_use_condition_kept(period_end: date, other_use_date: Optional[date], large_entrepreneur: bool = False, subsoil_contract: bool = False,
                                 vat_import_offset_part: bool = False, agreement_end: Optional[date] = None, other_termination: bool = False, reading: str = 'A') -> bool:
    """НК ст. 479 п. 1 пп. 16) абз. 4: условие «использование исключительно в деятельности по соглашению в пределах срока исковой давности». Срок давности для налога, по которому
    предусмотрены преференции и льготы по разделу 17 (глава 84, ст. 745 п. 1 пп. 4): освобождение импорта оборудования для соглашения о переработке твёрдых полезных ископаемых),
    задаёт ст. 65 п. 4 пп. 2) (п. 3 уступает ему: «если иное не предусмотрено пунктами 4 - 7»): период действия соглашения и пять лет (`nk.admin.obligation.limitation_end_special('agreement')`:
    с даты истечения срока соглашения, при иной прекращении с 1 января года, следующего за годом прекращения). Срок одинаков для крупного и не крупного предпринимательства.
    Возвращает True, если условие сохранено: иного использования нет (other_use_date None) или оно позже окончания срока. Значение подставляется в used_in_agreement_activity_only функции import_exempt_16.
    reading 'A' (по умолчанию) и agreement_end задана: срок по ст. 65 п. 4 пп. 2) (agreement_end: дата истечения срока соглашения или дата иного прекращения при other_termination=True).
    Пример: оборудование на 100 000 000 тг ввезено в 2026 году, соглашение на 10 лет до 31.12.2035, продано вне соглашения 01.06.2030: срок до 31.12.2040, условие нарушено, НДС 100 000 000 x 16% =
    16 000 000 тг с пенями (у крупного и не крупного одинаково); продажа 01.06.2041: условие сохранено.
    reading 'B' или agreement_end не задана: общий срок по ст. 65 п. 2, 3 (три года, пять лет для крупного, лиц по контракту на недропользование и плательщиков НДС в части налога на импорт,
    `limitation_years`) от конца периода ввоза period_end. Развилка Р2-1-3 (docs/v2/razvilki.md): п. 4 пп. 2) говорит о праве исчислить и начислить налог в течение срока соглашения плюс пять
    лет, а пп. 16) о сроке использования, поэтому возможно чтение, что п. 4 пп. 2) к условию пп. 16) не относится. Тот же пример при reading 'B': не крупный срок до 31.12.2029, условие сохранено,
    НДС нет; крупный до 31.12.2031, нарушено, 16 000 000 тг."""
    if other_use_date is None:
        return True
    from nk.admin.obligation import limitation_years, limitation_expiry, limitation_end_special
    if reading == 'A' and agreement_end is not None:
        return other_use_date > limitation_end_special('agreement', agreement_end, other_termination)
    years = limitation_years(large_entrepreneur=large_entrepreneur, subsoil_contract=subsoil_contract, vat_import_offset_part=vat_import_offset_part)
    return other_use_date > limitation_expiry(period_end, years)


def import_exempt_16(listed_in_agreement: bool, customs_docs_ok: bool, used_in_agreement_activity_only: bool, years_since_agreement_registration: float,
                     agreement_term_years: float, used_for_purpose: bool = True, item_kind: str = 'equipment', reading: str = 'A') -> bool:
    """НК ст. 479 п. 1 пп. 16): технологическое оборудование, комплектующие и запасные части в рамках соглашения о переработке твёрдых полезных ископаемых при одновременных
    условиях: перечень установлен соглашением; ввоз оформлен документами; использование исключительно в деятельности по соглашению в пределах исковой давности (срок по НК ст. 65 п. 2, 3: три года, пять лет для крупного
    предпринимательства и др., nk/admin/obligation.py::limitation_years; признак used_in_agreement_activity_only считает `agreement_use_condition_kept` или вызывающий определяет по этому сроку). Освобождение
    на срок действия соглашения, но не более пяти лет с момента его регистрации (ввоз позже min(срок соглашения, 5 лет): НДС платится).
    Пример: соглашение на 10 лет, ввоз на 6-м году: освобождения нет.
    Развилка Р2-1-1: последний абзац ограничивает пятью годами «технологическое оборудование и комплектующие», запасные части не названы. А (по умолчанию): пять лет ко всем
    видам (item_kind 'equipment', 'components', 'spare_parts'); Б: запасные части ('spare_parts') только на срок соглашения. Запчасти на 100 000 000 на 7-м году при
    соглашении на 10 лет: А НДС 16 000 000 (ставка 16%), Б 0."""
    limit = agreement_term_years if (reading == 'B' and item_kind == 'spare_parts') else min(agreement_term_years, 5.0)
    in_term = years_since_agreement_registration <= limit
    return listed_in_agreement and customs_docs_ok and used_in_agreement_activity_only and in_term and used_for_purpose


def import_exempt_p2(sic_with_authorized_body: bool, under_free_zone_or_warehouse: bool, ends_with_domestic_consumption: bool, goods_identified: bool) -> bool:
    """НК ст. 479 п. 2: юрлицо с СИК вправе применить освобождение при импорте товаров в составе готовой продукции, произведённой в СЭЗ или на свободном складе, при условиях:
    пп. 1) помещены под процедуру свободной таможенной зоны или свободного склада; пп. 2) процедура завершается выпуском для внутреннего потребления; пп. 3) идентификация
    товаров в составе готовой продукции. Совпадает с `nk.eaeu.vat.sic_exemption_conditions` (ст. 525 п. 5)."""
    return sic_with_authorized_body and under_free_zone_or_warehouse and ends_with_domestic_consumption and goods_identified


# --- М-1, часть 22: ст. 478 ---
def finance_lease_payments_exempt_3vl(meets_art_213=None, bought_without_vat_474_29=None, imported_with_vat_offset=None):
    """НК ст. 478 п. 2 (М-1): True, False или UNKNOWN; факт None или UNKNOWN: не задан (в finance_lease_payments_exempt по умолчанию False)."""
    from nk.core.tri import UNKNOWN, and3, or3
    f = lambda x: UNKNOWN if x is None else x
    return and3(f(meets_art_213), or3(f(bought_without_vat_474_29), f(imported_with_vat_offset)))


# --- М-1 часть 31 (исполнитель 5): варианты «неизвестно» для освобождений ст. 475-479 ---
_TB = (True, False)


def intl_transport_service_exempt_3vl(sub: int, intl_transport=None, place_in_kz=None, eaeu_border_crossing=None, wagon_complex=None):
    """НК ст. 475 п. 1 (М-1 часть 31): True, False или UNKNOWN. Факты, которые intl_transport_service_exempt подставляет по умолчанию (место реализации РК, пересечение
    таможенной границы государств ЕАЭС для пп. 2), комплекс трёх услуг для пп. 4)), и признак международной перевозки здесь не подставляются: None или UNKNOWN значит
    не задан. Исход известен, если все значения незаданных фактов дают один ответ (nk/core/tri.py::by_cases3)."""
    from nk.core.tri import by_cases3
    cases = {'intl_transport': _TB, 'place_in_kz': _TB, 'eaeu_border_crossing': _TB, 'wagon_complex': _TB}
    return by_cases3(intl_transport_service_exempt, cases, sub=sub, intl_transport=intl_transport, place_in_kz=place_in_kz,
                     eaeu_border_crossing=eaeu_border_crossing, wagon_complex=wagon_complex)


def housing_sale_exempt_3vl(construction_started=None, accepted=None, only_nonresidential_part=None, seller_is_builder=None):
    """НК ст. 476 п. 1 пп. 1) (М-1 часть 31): True, False или UNKNOWN. Дата: date (известна), None (события не было, как в housing_sale_exempt) или UNKNOWN (не известна:
    перебор «до 01.01.2026» и «с 01.01.2026»). Признаки «часть из одних нежилых помещений» и «продавец застройщик» по умолчанию не подставляются (None или UNKNOWN: не задан)."""
    from nk.core.tri import UNKNOWN, by_cases3
    reps = (date(2025, 12, 31), CUTOFF_2026)
    outs = set()
    for cs in (reps if construction_started is UNKNOWN else (construction_started,)):
        for ac in (reps if accepted is UNKNOWN else (accepted,)):
            outs.add(by_cases3(lambda only_nonresidential_part, seller_is_builder: housing_sale_exempt(cs, ac, only_nonresidential_part, seller_is_builder),
                               {'only_nonresidential_part': _TB, 'seller_is_builder': _TB},
                               only_nonresidential_part=only_nonresidential_part, seller_is_builder=seller_is_builder))
    return outs.pop() if len(outs) == 1 else UNKNOWN


def land_transfer_exempt_3vl(parking=None, with_nonresidential_part_sale=None, with_taxable_housing_sale=None):
    """НК ст. 476 п. 2 (М-1 часть 31): True, False или UNKNOWN. Три исключения (платная автостоянка, реализация части из одних нежилых помещений, реализация облагаемого
    жилого здания) по умолчанию не считаются отсутствующими: None или UNKNOWN значит не задан; одно известное исключение даёт False при любых остальных."""
    from nk.core.tri import by_cases3
    cases = {'parking': _TB, 'with_nonresidential_part_sale': _TB, 'with_taxable_housing_sale': _TB}
    return by_cases3(land_transfer_exempt, cases, parking=parking, with_nonresidential_part_sale=with_nonresidential_part_sale,
                     with_taxable_housing_sale=with_taxable_housing_sale)


def financial_op_exempt_3vl(sub: int, place_in_kz=None):
    """НК ст. 477 п. 1-2 (М-1 часть 31): место реализации не задано: UNKNOWN (financial_op_exempt подставляет РК)."""
    from nk.core.tri import by_cases3
    return by_cases3(financial_op_exempt, {'place_in_kz': _TB}, sub=sub, place_in_kz=place_in_kz)


def islamic_markup_exempt_3vl(scheme: str, buyer_refused_third_party_sale=None):
    """НК ст. 477 п. 3 (М-1 часть 31): отказ покупателя от договора с продажей товара третьему лицу не задан: UNKNOWN для схем 'no_resale' и 'resale'
    (islamic_markup_exempt подставляет «отказа нет»); иная схема: False при любом значении."""
    from nk.core.tri import by_cases3
    return by_cases3(islamic_markup_exempt, {'buyer_refused_third_party_sale': _TB}, scheme=scheme, buyer_refused_third_party_sale=buyer_refused_third_party_sale)


def import_exempt_3vl(sub: int, year: int = 2026, documents_ok=None, excise_goods=None, used_for_purpose=None, cultural_historical_value=None):
    """НК ст. 479 п. 1 (М-1 часть 31): True, False или UNKNOWN. Факты, которые import_exempt подставляет по умолчанию (документы есть, товар не подакцизный, использован
    по назначению, банкноты и монеты не культурно-историческая ценность), не подставляются: None или UNKNOWN значит не задан. Факт, не относящийся к подпункту
    (подакцизность вне пп. 13), 14), ценность вне пп. 1)), на ответ не влияет."""
    from nk.core.tri import by_cases3
    cases = {'documents_ok': _TB, 'excise_goods': _TB, 'used_for_purpose': _TB, 'cultural_historical_value': _TB}
    return by_cases3(import_exempt, cases, sub=sub, year=year, documents_ok=documents_ok, excise_goods=excise_goods, used_for_purpose=used_for_purpose,
                     cultural_historical_value=cultural_historical_value)


def import_exempt_9_3vl(under_free_warehouse_or_qyzyljar_procedure=None, sic_with_authorized_body=None, assembly_agreement=None, documents_ok=None, used_for_purpose=None):
    """НК ст. 479 п. 1 пп. 9) (М-1 часть 31): пять условий одновременно; документы и целевое использование по умолчанию не подставляются. Одно известное невыполненное
    условие даёт False, все пять известны и выполнены: True, иначе UNKNOWN."""
    from nk.core.tri import by_cases3
    names = ('under_free_warehouse_or_qyzyljar_procedure', 'sic_with_authorized_body', 'assembly_agreement', 'documents_ok', 'used_for_purpose')
    vals = (under_free_warehouse_or_qyzyljar_procedure, sic_with_authorized_body, assembly_agreement, documents_ok, used_for_purpose)
    return by_cases3(import_exempt_9, {n: _TB for n in names}, **dict(zip(names, vals)))


def import_exempt_16_3vl(years_since_agreement_registration: float, agreement_term_years: float, listed_in_agreement=None, customs_docs_ok=None,
                         used_in_agreement_activity_only=None, used_for_purpose=None, item_kind: str | None = None, reading: str = 'A'):
    """НК ст. 479 п. 1 пп. 16) (М-1 часть 31): четыре условия (перечень в соглашении, документы ввоза, использование только в деятельности по соглашению, целевое
    использование) по умолчанию не подставляются; сроки (годы с регистрации соглашения и срок соглашения) обязательны. Ввоз за пределом срока: False при любых
    условиях. Развилка Р2-1-1 (reading, item_kind) как в import_exempt_16. Вид товара item_kind по умолчанию не подставляется (Е4-22): None или UNKNOWN перебирает
    'equipment', 'components', 'spare_parts'. При reading='B' вид решает исход за пятью годами: 7-й год при соглашении на 10 лет, четыре условия выполнены: без вида
    UNKNOWN (оборудование False, запасные части True); при reading='A' вид на исход не влияет."""
    from nk.core.tri import by_cases3
    names = ('listed_in_agreement', 'customs_docs_ok', 'used_in_agreement_activity_only', 'used_for_purpose')
    vals = (listed_in_agreement, customs_docs_ok, used_in_agreement_activity_only, used_for_purpose)
    return by_cases3(import_exempt_16, {**{n: _TB for n in names}, 'item_kind': ('equipment', 'components', 'spare_parts')},
                     years_since_agreement_registration=years_since_agreement_registration,
                     agreement_term_years=agreement_term_years, item_kind=item_kind, reading=reading, **dict(zip(names, vals)))


# --- М-1 часть 90 (исполнитель 5): № 79 обязательного списка ---
def agreement_use_condition_kept_3vl(period_end: date, other_use_date: Optional[date], large_entrepreneur=None, subsoil_contract=None, vat_import_offset_part=None,
                                     agreement_end=None, other_termination=None, reading: str = 'A'):
    """НК ст. 479 п. 1 пп. 16) абз. 4, ст. 65 п. 2-4 (М-1 часть 90): True, False или UNKNOWN. Факты, которые agreement_use_condition_kept подставляет по умолчанию
    (не крупный предприниматель, нет контракта на недропользование, не НДС на импорт методом зачёта, срок соглашения не задан, прекращение не «иное»), не подставляются.
    other_use_date None (иного использования нет): True при любых фактах. reading 'A': срок по ст. 65 п. 4 пп. 2) считается от даты истечения или прекращения
    соглашения; дата не задана (None или UNKNOWN): UNKNOWN (исходная функция в этом случае молча переходит на общий срок ст. 65 п. 2, 3); задана: перебор по
    признаку «иное прекращение», признаки лица на ответ не влияют. reading 'B': общий срок три года или пять лет, перебор по трём признакам лица (ст. 65 п. 2),
    дата соглашения на ответ не влияет."""
    from nk.core.tri import UNKNOWN, by_cases3
    if other_use_date is None:
        return True
    if agreement_end is UNKNOWN:
        agreement_end = None
    if reading == 'A' and agreement_end is None:
        return UNKNOWN
    names = ('large_entrepreneur', 'subsoil_contract', 'vat_import_offset_part', 'other_termination')
    vals = (large_entrepreneur, subsoil_contract, vat_import_offset_part, other_termination)
    return by_cases3(agreement_use_condition_kept, {n: _TB for n in names}, period_end=period_end, other_use_date=other_use_date, agreement_end=agreement_end,
                     reading=reading, **dict(zip(names, vals)))

