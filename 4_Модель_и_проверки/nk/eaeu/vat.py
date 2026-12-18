"""НДС при экспорте и импорте в ЕАЭС (НК глава 52, ст. 511-519: определения, объект, место и дата, база). Остальные статьи главы: nk/eaeu/vat_payment.py (пункт 8.4б)."""
from datetime import date
from nk.nds.payment import RATE_STD


# --- Лизинг (ст. 511 п. 2) ---

def is_lease(term_years: float, fixed_price_transfer: bool, term_share_of_useful_life: float, pv_share_of_value: float, terminated_before_3y: bool = False) -> bool:
    """НК ст. 511 п. 2: лизингом (для главы 52) признаётся передача на срок свыше трёх лет при одном из условий: передача в собственность по фиксированной цене; срок свыше 75% срока службы;
    приведённая стоимость платежей свыше 90% стоимости имущества. Расторжение до истечения трёх лет лишает признания."""
    if terminated_before_3y or term_years <= 3:
        return False
    return fixed_price_transfer or term_share_of_useful_life > 0.75 or pv_share_of_value > 0.90


# --- Плательщики (ст. 512) ---

PAYER_KINDS_512 = ('legal_resident', 'branch', 'nonres_pe', 'nonres_branch', 'nonres_no_pe', 'trustee', 'diplomat', 'private_practice', 'individual')


def is_payer_eaeu_import(kind: str, business_purpose: bool = True, branch_is_party: bool = True, branch_is_recipient_by_decision: bool = False,
                         practice_purpose: bool = True, vat_registered: bool = False, pe_registered: bool = True) -> bool:
    """НК ст. 512: плательщики: лица по пп. 1) п. 1 ст. 447; импортирующие товары с территории ЕАЭС: юрлицо-резидент (в т. ч. подразделение по договору или решению), нерезидент через постоянное учреждение,
    подразделение или без образования постоянного учреждения, доверительные управляющие, дипломатические представительства (в части ввоза не для официальных нужд: условие в тексте не принято), лица частной практики, физлица при импорте в
    целях предпринимательской деятельности. kind: 'legal_resident','branch','nonres_pe','nonres_branch','nonres_no_pe','trustee','diplomat','private_practice','individual'
    (иное значение: ValueError).
    vat_registered: пп. 1) ст. 512 и ст. 447 п. 1 пп. 1) (sources/nk/st_0447.txt строка 3): лицо, поставленное на регистрационный учёт по НДС, плательщик
    независимо от вида и цели ввоза (по умолчанию False: как раньше, только по пп. 2)).
    pe_registered: пп. 2) абзац пятый: нерезидент через постоянное учреждение без структурного подразделения плательщик, если он «зарегистрированный
    в качестве налогоплательщика в налоговых органах Республики Казахстан» (по умолчанию True, прежний результат)."""
    if kind not in PAYER_KINDS_512:
        raise ValueError(f'kind {kind!r}: допустимо {PAYER_KINDS_512}')
    if vat_registered:      # НК ст. 512 пп. 1), ст. 447 п. 1 пп. 1)
        return True
    if kind == 'nonres_pe':
        return pe_registered
    if kind == 'individual':
        return business_purpose
    # Е2-12, пп. 2) части: подразделение резидента - только если оно сторона договора или получатель товаров по решению юрлица
    if kind == 'branch':
        return branch_is_party or branch_is_recipient_by_decision
    # лицо частной практики - только при импорте для нотариальной, исполнительной, адвокатской деятельности, деятельности медиатора; иначе как физлицо по цели
    if kind == 'private_practice':
        return True if practice_purpose else business_purpose
    return kind in ('legal_resident', 'nonres_pe', 'nonres_branch', 'nonres_no_pe', 'trustee', 'diplomat')


# --- Объект (ст. 514) ---

IMPORT_KINDS_514 = ('goods', 'tolling_product', 'vehicle')     # ст. 514 п. 4 пп. 1) ч. 1, 2, пп. 2)

def is_taxable_import(kind: str, exempt_525_p2: bool = False, individual_not_business: bool = False, intra_entity_transfer: bool = False,
                      temporary: bool = False, months_in_kz: float = 0.0, sold_in_kz: bool = False, registered_vehicle: bool = False,
                      temporary_purpose: str = 'lease', intl_transport_468: bool = False, properties_changed: bool = False,
                      reimport_after_temporary_export: bool = False, misused_525_p3: bool = False) -> bool:
    """НК ст. 514 п. 4-6: облагаемый импорт: ввозимые товары (кроме освобождённых п. 2 ст. 525), транспорт с государственной регистрацией, продукты переработки давальческого сырья; не облагаемый
    импорт: временный ввоз для аренды движимого имущества и выставок, ярмарок с последующим вывозом без изменения свойств (но при реализации в РК или после двух лет в РК ввоз облагается);
    косвенные налоги не взимаются при ввозе физлицами не для предпринимательства и при передаче внутри одного юрлица. kind: 'goods','tolling_product','vehicle'
    (иное значение: ValueError).
    properties_changed: ст. 514 п. 5 пп. 1), 2) (sources/nk/st_0514.txt строки 10-11) «без изменения их свойств и характеристик»: временный ввоз (обратный
    ввоз) с изменением свойств облагаемый импорт (по умолчанию False, прежнее).
    reimport_after_temporary_export: п. 5 пп. 2): ввоз без изменения свойств товаров, «которые ранее были временно вывезены» на территорию ЕАЭС, не облагаемый
    импорт (по умолчанию False, прежнее). Ч. 2 п. 5 (аренда, выставки) названа для «временного ввоза», обратный ввоз им не является и ею не ограничен.
    misused_525_p3: ст. 525 п. 3 (sources/nk/st_0525.txt строка 17): товар, ввезённый с освобождением, использован «в иных целях, чем те, в связи с которыми
    ... предоставлено освобождение»: налог подлежит уплате, освобождение exempt_525_p2 не действует (по умолчанию False, прежнее)."""
    if kind not in IMPORT_KINDS_514:
        raise ValueError(f'kind {kind!r}: допустимо {IMPORT_KINDS_514} (НК ст. 514 п. 4)')
    if individual_not_business or intra_entity_transfer or (exempt_525_p2 and not misused_525_p3):
        return False
    if reimport_after_temporary_export and not properties_changed:      # ст. 514 п. 5 пп. 2)
        return False
    if temporary and properties_changed:                                # ст. 514 п. 5 пп. 1): только без изменения свойств
        return True
    # Е2-13, ст. 514 п. 5 ч. 2, 3: необлагаемый временный ввоз только по аренде (найму) движимого имущества и ТС ('lease') и на выставки, ярмарки ('exhibition');
    # иная цель (ремонт и т. п.) и транспорт международных перевозок (ст. 468 п. 2) - облагаемый импорт
    if temporary and (temporary_purpose not in ('lease', 'exhibition') or intl_transport_468):
        return kind in ('goods', 'tolling_product', 'vehicle')
    if temporary:
        return sold_in_kz or months_in_kz > 24
    return kind in ('goods', 'tolling_product', 'vehicle')


def is_export_turnover(exported_to_eaeu: bool, temporary_export_returns: bool = False) -> bool:
    """НК ст. 514 п. 1, 2: оборот по реализации: экспорт на территорию другого государства ЕАЭС; временный вывоз с возвратом оборотом не является."""
    return exported_to_eaeu and not temporary_export_returns


# --- Место реализации работ и услуг (ст. 515 п. 2) ---

EAEU_STATES = ('KZ', 'RU', 'BY', 'AM', 'KG')        # государства – члены ЕАЭС (коды ISO 3166-1 alpha-2)
SERVICE_KINDS_515 = ('immovable', 'movable', 'culture_sport_edu', 'b2b_list', 'other')


def service_place(kind: str, supplier_state: str, buyer_state: str, object_state: str | None = None, section21_applies: bool = False,
                  personnel_at_buyer_site: bool = True, main_service_place: str | None = None) -> str:
    """НК ст. 515 п. 2: местом реализации работ и услуг признаётся государство ЕАЭС: пп. 1) где недвижимость (включая аренду); пп. 2) где движимое имущество и транспорт (кроме аренды и лизинга);
    пп. 3) где оказаны услуги культуры, образования, спорта, туризма; пп. 4) где покупатель-налогоплательщик (консультационные, юридические, бухгалтерские, аудиторские, инжиниринговые, рекламные, ИТ-услуги,
    персонал, передача прав, аренда движимого имущества кроме транспорта); пп. 5) где поставщик, если иное не предусмотрено пп. 1)-4) (в т. ч. аренда транспорта).
    kind: 'immovable','movable','culture_sport_edu','b2b_list','other'. object_state для пп. 1)-3).
    П. 5: положения статьи не применяются в случаях раздела 21 (иностранная компания в электронной торговле): section21_applies=True возвращает 'section_21', место определяет
    nk/ecom/foreign_vat.py::kz_buyer, а не правило ст. 515.
    kind вне SERVICE_KINDS_515: ValueError.
    Пп. 4) (sources/nk/st_0515.txt строки 11, 14): место по покупателю, если услугу приобретает «налогоплательщик этого государства», то есть государства – члена
    ЕАЭС (п. 2: «Местом ... признается территория государства – члена ЕАЭС»): покупатель вне EAEU_STATES (например 'CN'): пп. 4) не применяется, место по
    пп. 5) (поставщик). personnel_at_buyer_site: «услуги по предоставлению персонала в случае, если персонал работает в месте деятельности покупателя»:
    False: место поставщика по пп. 5) (по умолчанию True, прежнее; признак передаёт вызывающий только для услуг персонала).
    main_service_place: п. 4 (строка 25): услуга вспомогательная к основной, место основной (nk/eaeu/vat_docs.py::auxiliary_service_place); по умолчанию
    None (услуга самостоятельная, прежнее). Код государства не из двух заглавных латинских букв (опечатка): ValueError."""
    if kind not in SERVICE_KINDS_515:
        raise ValueError(f'kind {kind!r}: допустимо {SERVICE_KINDS_515} (НК ст. 515 п. 2)')
    for st in (supplier_state, buyer_state, object_state, main_service_place):
        if st is not None and not (isinstance(st, str) and len(st) == 2 and st.isascii() and st.isalpha() and st.isupper()):
            raise ValueError(f'код государства {st!r}: ожидается код из двух заглавных латинских букв')
    if section21_applies:
        return 'section_21'
    if main_service_place is not None:          # НК ст. 515 п. 4
        from nk.eaeu.vat_docs import auxiliary_service_place
        return auxiliary_service_place(main_service_place)
    if kind in ('immovable', 'movable', 'culture_sport_edu'):
        if object_state is None:
            # К-3.19: пп. 1)-3) п. 2 привязаны к государству, где находится имущество или оказаны услуги; без него место не определить (раньше возвращалось None)
            raise ValueError('нужен object_state: НК ст. 515 п. 2 пп. 1)-3)')
        return object_state
    if kind == 'b2b_list' and buyer_state in EAEU_STATES and personnel_at_buyer_site:
        return buyer_state
    return supplier_state       # пп. 5)


# --- Дата (ст. 516) ---

def export_turnover_date(first_shipping_document: date) -> date:
    """НК ст. 516 п. 1: дата экспорта: дата отгрузки = дата первого по времени первичного документа на отгрузку, оформленного на покупателя (первого перевозчика)."""
    return first_shipping_document


def import_accept_date(accounting_date: date | None, import_date: date | None, document_date: date | None = None, no_accounting_duty: bool = False,
                       carrier_transfer_date: date | None = None, accounting_dates: tuple = (), transport_mode: str | None = None,
                       transport_event_date: date | None = None) -> date:
    """НК ст. 516 п. 2: дата принятия на учёт импортированных товаров: при наличии обеих дат (наиболее ранняя дата отражения в бухучёте по МСФО и дата ввоза) наиболее поздняя; нет даты ввоза: дата бухучёта;
    нет отражения в бухучёте: дата ввоза; иные случаи и лица без обязанности вести учёт (no_accounting_duty): дата выписки документа о получении (а не дата ввоза), а при документах,
    подтверждающих доставку, дата передачи товаров перевозчиком покупателю (carrier_transfer_date) (Е2-14, ст. 516 п. 2 ч. 8).
    Ч. 8 (sources/nk/st_0516.txt строка 17): «При этом» относится ко всей части: и к лицам без обязанности вести учёт, и к «иным случаям» (нет ни даты
    бухучёта, ни даты ввоза): при документах о доставке дата передачи перевозчиком, иначе дата документа о получении.
    accounting_dates: п. 2 ч. 2 пп. 1) (строка 5) «наиболее ранняя из дат признания (отражения) таких товаров в бухгалтерском учете»: все даты отражения
    (например, в пути и оприходование), берётся наиболее ранняя вместе с accounting_date (по умолчанию пусто, прежнее).
    transport_mode, transport_event_date: ч. 4-6 (строки 8-14): дата ввоза по виду транспорта (import_date_by_transport: аэропорт или порт, пересечение
    границы по талону, первый приграничный пункт, пункт сдачи, почтовый штемпель); если заданы, заменяют import_date."""
    acc = [d for d in (accounting_date, *accounting_dates) if d]
    accounting_date = min(acc) if acc else None
    if transport_mode is not None and transport_event_date is not None:
        import_date = import_date_by_transport(transport_mode, transport_event_date)
    if no_accounting_duty:
        if carrier_transfer_date:
            return carrier_transfer_date
        if document_date:
            return document_date
    if accounting_date and import_date:
        return max(accounting_date, import_date)
    if accounting_date:
        return accounting_date
    if import_date:
        return import_date
    if carrier_transfer_date:       # ч. 8 предложение второе для иных случаев
        return carrier_transfer_date
    if document_date:
        return document_date
    raise ValueError('нет ни одной даты')


def import_date_by_transport(mode: str, d: date) -> date:
    """НК ст. 516 п. 2 часть пятая: дата ввоза: воздушным или морским транспортом: в аэропорт или порт РК; автомобильным: пересечение границы по талону; железной дорогой: первый приграничный пункт (станция);
    трубопровод и ЛЭП: пункт сдачи товаров; международные почтовые отправления: дата почтового штемпеля на территории РК. Входом служит дата соответствующего события."""
    if mode not in ('air_sea', 'road', 'rail', 'pipeline_line', 'post'):
        raise ValueError(mode)
    return d


def service_turnover_date(signed_act: date, continuous: bool = False, invoice_date: date | None = None, first_payment_date: date | None = None, from_nonresident_eaeu: bool = False) -> date:
    """НК ст. 516 п. 4: дата выполнения работ, оказания услуг: день подписания документа; непрерывная реализация (контракт от 12 месяцев): первая из дат выписки счёта-фактуры и получения каждого платежа;
    приобретение у нерезидента-плательщика ЕАЭС, не плательщика НДС в РК: дата подписания документов."""
    if from_nonresident_eaeu or not continuous:
        return signed_act
    cands = [d for d in (invoice_date, first_payment_date) if d]
    return min(cands) if cands else signed_act


def is_continuous_supply(contract_months: int, recipient_can_use_same_day: bool) -> bool:
    """НК ст. 516 п. 4 ч. 4: непрерывная основа: контракт на срок 12 месяцев и более и получатель вправе использовать результат в день выполнения."""
    return contract_months >= 12 and recipient_can_use_same_day


# --- База (ст. 517-519) ---

def export_base(contract_price: float, lease_with_transfer_original_cost: float | None = None) -> float:
    """НК ст. 517 п. 1, 2: база экспорта: стоимость реализуемых товаров по ценам сторон; для лизинга с переходом права собственности: первоначальная стоимость предмета лизинга (без вознаграждения)."""
    return lease_with_transfer_original_cost if lease_with_transfer_original_cost is not None else contract_price


def export_lease_turnover_per_payment(original_cost: float, payments: int) -> float:
    """НК ст. 517 п. 2 (Е2-15): экспорт предмета лизинга с переходом собственности: оборот определяется на дату каждого лизингового платежа по договору в размере части первоначальной стоимости
    (стоимость по договору без вознаграждения), приходящейся на платёж. Пример: 36 000 000, 36 платежей: 1 000 000 в месяц (при равных частях; НДС 160 000 с платежа)."""
    if payments <= 0:
        raise ValueError(payments)
    return round(original_cost / payments, 2)


def import_base(price: float, excise: float = 0.0, other_expenses_in_price: float = 0.0, minimum_price_value: float | None = None, separately_stated: bool = False, gap_reading: str = 'A',
                accepted_on: date | None = None, lease: bool = False, price_increase_month: date | None = None, reading_64: str = 'B') -> dict:
    """НК ст. 518 п. 1-3: облагаемый импорт: стоимость приобретённых товаров по принципу цены сделки; сумма акциза по подакцизным товарам включается; при заявленной стоимости ниже минимального уровня цен (для товаров
    из перечня) налог уплачивается с учётом разницы по ставке п. 1 ст. 503 (16%) в срок ст. 530. Возвращает {'base', 'extra_tax_on_min_price_gap'}. gap_reading: 'A' (по умолчанию) налог с разницы по ч. 7, 'B' буква ч. 8: сумма разницы цен (Р3.2-13).
    П. 2 части третья и четвёртая: если стоимость товаров и других расходов (перевозка и т. п., other_expenses_in_price) указаны в договоре отдельно (separately_stated=True), облагаемый
    импорт - исключительно стоимость приобретённых товаров (price - other_expenses_in_price); если не указаны отдельно - вся цена сделки. Пример: цена 1 000, расходы 200: отдельно 800,
    не отдельно 1 000 (плюс акциз).
    П. 2 ч. 7 (sources/nk/st_0518.txt строка 9): с минимальным уровнем сравнивается «заявленная стоимость по импортируемому товару», то есть стоимость
    приобретённых товаров (при расходах, указанных отдельно, без них), а не вся цена сделки. Пример: цена 1 000 000, расходы 200 000 отдельно, уровень 900 000:
    товар 800 000, налог с разницы 100 000 x 16% = 16 000.
    Сроки (если задана дата принятия на учёт accepted_on): 'payment_deadline' по ст. 530 п. 5 (налог и налог с разницы по ч. 7 «в срок, предусмотренный
    статьей 530»; при увеличении цены по п. 8 ст. 518 от месяца изменения price_increase_month; перенос с нерабочего дня по ст. 64 п. 2, reading_64,
    nk/eaeu/vat_docs.py::import_vat_payment_deadline); при лизинге (lease=True) 'excise_date': акциз включается в размер импорта на дату принятия на
    учёт (п. 3 ч. 2). Без accepted_on ключей сроков нет (прежний результат)."""
    # Р3.2-13 (Н3.2-42): НК ст. 518 п. 2 ч. 7 (налог с учётом разницы по ставке п. 1 ст. 503, вариант А) против ч. 8 по букве
    # (на лицевой счёт начисляется «сумма разницы между минимальным уровнем цены и суммой заявленной стоимости», вариант Б: разница без ставки)
    if gap_reading not in ('A', 'B'):
        raise ValueError(f'gap_reading {gap_reading!r}: допустимо A, B (Р3.2-13)')
    goods_value = price - max(other_expenses_in_price, 0.0) if separately_stated else price
    base = goods_value + excise
    gap = 0.0
    if minimum_price_value is not None and goods_value < minimum_price_value:
        gap = (minimum_price_value - goods_value) * (RATE_STD if gap_reading == 'A' else 1.0)
    out = {'base': base, 'extra_tax_on_min_price_gap': round(gap, 2)}
    if accepted_on is not None:
        from nk.eaeu.vat_docs import import_vat_payment_deadline
        out['payment_deadline'] = import_vat_payment_deadline(accepted_on.year, accepted_on.month, price_increase_month, reading_64)
        if lease:
            out['excise_date'] = accepted_on
    return out


def import_base_tolling(processing_cost: float) -> float:
    """НК ст. 518 п. 5: продукты переработки давальческого сырья: на основе стоимости работ по переработке (полный текст п. 5 приведён в docs; здесь только стоимость работ)."""
    return processing_cost


def services_base_reference() -> str:
    """НК ст. 519: база работ и услуг по ст. 461, 462, 463 (nk/nds/turnover_size.py)."""
    return 'ст. 461-463: nk/nds/turnover_size.py'


def to_tenge(amount_foreign: float, official_rate_on_turnover_date: float) -> float:
    """НК ст. 511 п. 1 часть седьмая: стоимость в иностранной валюте пересчитывается в тенге по официальному курсу на дату совершения оборота (облагаемого импорта)."""
    return round(amount_foreign * official_rate_on_turnover_date, 2)


# --- Ставка экспорта, перевозки, давальческое сырьё, зачёт (ст. 520, 522, 524, 526) ---

def export_rate(kind: str = 'goods') -> float:
    """НК ст. 520 п. 1-3: нулевая ставка при экспорте товаров на территорию ЕАЭС, в том числе изготовленных по договору об изготовлении (кроме продуктов переработки давальческого сырья), предметов лизинга с переходом
    права собственности, займа в виде вещей; право на зачёт сохраняется (глава 49). Подтверждение: ст. 521 (пункт 8.4б, не разобрано): без подтверждения ставка 16% (nk/nds/payment.py zero_rate_effective)."""
    if kind not in ('goods', 'manufactured', 'lease_with_transfer', 'loan_in_kind'):
        raise ValueError('давальческое сырьё: ст. 523, 524')
    return 0.0


def pipeline_transport_international(docs: set[str], direction: str) -> bool:
    """НК ст. 522 п. 2-4: перевозка по трубопроводам считается международной, если оформлена документами: экспорт: копия заявления о ввозе товаров и уплате косвенных налогов от импортёра; импорт: копия заявления от
    импортёра в РК; акты выполненных работ и приёма-сдачи грузов; счета-фактуры. Транзит через территорию РК между государствами ЕАЭС: акты и счета-фактуры. direction: 'export','import','transit'."""
    base = {'acts', 'invoices'}
    if direction == 'transit':
        return base <= docs
    return ('declaration_copy' in docs) and base <= docs


def tolling_deadline_exceeded(months_since_acceptance: float, contract_months: float | None = None, months_since_shipment: float | None = None,
                              direction: str = 'import', reading_114: str = 'A') -> bool:
    """НК ст. 524 п. 1: срок переработки «определяется согласно условиям договора (контракта) ... и не может превышать два года с даты принятия на учёт и (или) отгрузки»: превышение - позже
    меньшего из срока договора и 24 месяцев (Б2-41; как nk/excise/tax.py::tolling_term_end). Обрыв: Н2-20. Пример: договор 12 месяцев, продукты не вывезены на 13-м месяце: превышен,
    НДС 10 000 000 x 16% = 1 600 000 с даты ввоза (п. 2).
    Развилка Р3.9-114 («с даты принятия на учет и (или) отгрузки»): если задан months_since_shipment, 'A' (по умолчанию) для вывезенного сырья
    (direction='export') срок от отгрузки, для ввезённого ('import') от принятия на учёт; 'B' от более ранней из двух дат (больше месяцев).
    Без months_since_shipment срок считается от принятия на учёт, как раньше. Пример: ввоз, отгрузка 20.12.2026, принятие 15.01.2027, на 01.01.2029:
    от принятия 23,5 месяца, от отгрузки 24,4: А не превышен, Б превышен."""
    limit = 24 if contract_months is None else min(24, contract_months)
    if months_since_shipment is None:
        m = months_since_acceptance
    elif reading_114 == 'B':
        m = max(months_since_acceptance, months_since_shipment)
    elif reading_114 == 'A':
        m = months_since_shipment if direction == 'export' else months_since_acceptance
    else:
        raise ValueError(reading_114)
    return m > limit


def tolling_import_tax(raw_value: float, exceeded: bool, rate: float = RATE_STD) -> float:
    """НК ст. 524 п. 2: ввезённое для переработки в РК сырьё при превышении срока признаётся облагаемым импортом с даты ввоза: НДС по ставке 503 п. 1 (16%) от стоимости сырья (база по ст. 518 п. 5 упрощена)."""
    return round(raw_value * rate, 2) if exceeded else 0.0


def tolling_export_tax(raw_cost_in_unreturned_products: float, exceeded: bool, exception_473_521: bool = False, rate: float = RATE_STD) -> float:
    """НК ст. 524 п. 3: вывезенное для переработки давальческое сырьё при превышении срока облагается как оборот по реализации с даты вывоза по ставке п. 1 ст. 503; база: стоимость сырья в себестоимости
    не ввезённого обратно объёма продуктов переработки по учётной политике; исключения п. 3 ст. 473 и п. 2, 3 ст. 521 (условия вне функции)."""
    if not exceeded or exception_473_521:
        return 0.0
    return round(raw_cost_in_unreturned_products * rate, 2)


def credit_eaeu_import(vat_paid: float, calculated: float, lease: bool = False, vat_on_period_lease_base: float | None = None, prior_periods_paid: float = 0.0) -> float:
    """НК ст. 526 п. 2: при импорте из ЕАЭС в зачёт принимается налог, уплаченный в бюджет РК, в пределах исчисленных сумм; при лизинге: не более налога на облагаемый импорт периода по п. 6 ст. 518
    (за прошлые периоды суммы, уплаченные в текущем, зачитываются в текущем).
    К-3.14: при lease=True предел ч. 2 (vat_on_period_lease_base: налог на облагаемый импорт периода по п. 6 ст. 518) обязателен; раньше без него молча брался общий
    предел ч. 1 (calculated). Теперь ValueError."""
    if lease and vat_on_period_lease_base is None:
        raise ValueError('при лизинге нужен vat_on_period_lease_base: НК ст. 526 п. 2 ч. 2')
    cap = vat_on_period_lease_base if lease else calculated
    # Е2-17, ст. 526 п. 2 ч. 2 предл. 2: начисленные за прошлые периоды и уплаченные в текущем (в т. ч. зачётом по ст. 120-123) суммы зачитываются сверх предела
    return min(vat_paid, cap) + (max(prior_periods_paid, 0.0) if lease else 0.0)


def credit_lessor_per_payment(vat_on_goods: float, payment_cost_without_remuneration: float, total_cost: float) -> float:
    """НК ст. 526 п. 3: лизингодатель из РК, передающий предмет лизинга лизингополучателю из другого государства ЕАЭС: зачёт в части, приходящейся на стоимость товара по каждому лизинговому платежу без вознаграждения."""
    return round(vat_on_goods * payment_cost_without_remuneration / total_cost, 2)


def tolling_work_rate(destination: str, conditions_met: bool, docs_ok: bool = True, reading: str = 'A', currency_proceeds_ok: bool = True,
                      barter_docs_ok: bool = False, currency_exempt_166_7: bool = False) -> float:
    """НК ст. 523 п. 1-5: работы по переработке давальческого сырья, ввезённого из ЕАЭС: вывоз продуктов в другое государство (п. 1), в то же государство ЕАЭС (п. 2), в другое государство ЕАЭС (п. 3), за пределы ЕАЭС (п. 4):
    нулевая ставка при соблюдении условий переработки и срока (п. 7, ст. 524) и подтверждающих документов; реализация продуктов в РК (п. 5): ставка п. 1 ст. 503 (16%).
    destination: 'other_state','same_state','other_eaeu','non_eaeu','kz'.
    Развилка Р2-2-39 (ст. 523 п. 2 пп. 6), п. 3 пп. 8), п. 4 пп. 7): «документы, предусмотренные пунктом 9 статьи 166» о валютной выручке.
    А (по умолчанию): читать как ст. 166 п. 7 пп. 3) (валютная выручка за переработку, currency_proceeds_ok). Б (буквально): документы п. 9 ст. 166 (договор бартера или займа вещами,
    заявление о ввозе, barter_docs_ok); у переработчика их нет, условие нулевой ставки невыполнимо.
    currency_exempt_166_7 (вариант А): ст. 166 п. 7 ч. 2 (sources/nk/st_0166.txt строки 28-30): требование о валютной выручке «не распространяется на
    налогоплательщиков: 1) осуществляющих деятельность в рамках соглашения о разделе продукции, заключенного ... до 1 января 2009 года, реализующих добытый
    нестабильный конденсат ...; 2) осуществляющих разведку и (или) добычу углеводородов на море в рамках соглашения ... о разделе продукции» с натуральной
    уплатой роялти и доли РК. True: плательщик из ч. 2 (факт передаёт вызывающий), выручка не требуется. По умолчанию False (прежний результат)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if destination == 'kz':
        return RATE_STD
    if destination in ('other_state', 'same_state', 'other_eaeu', 'non_eaeu'):
        currency_ok = (currency_proceeds_ok or currency_exempt_166_7) if reading == 'A' else barter_docs_ok
        return 0.0 if (conditions_met and docs_ok and currency_ok) else RATE_STD
    raise ValueError(destination)


def tolling_substitution_allowed(permission_of_tax_authority: bool, same_description_qty_value_quality: bool) -> bool:
    """НК ст. 523 п. 9: по мотивированному запросу с разрешения налогового органа допускается замена продуктов переработки ранее произведёнными, если они совпадают по описанию, количеству, стоимости, качеству и техническим характеристикам."""
    return permission_of_tax_authority and same_description_qty_value_quality


def export_zero_rate_effective(confirmed: bool, late_confirmed: bool = False) -> float:
    """НК ст. 521, ст. 520 п. 1, ст. 503 п. 4: подтверждение экспорта документами (договор, заявление о ввозе с отметкой налогового органа ЕАЭС, товаросопроводительные документы, подтверждения; для давальческого
    сырья и бартера дополнительные документы пп. 2)-4)): подтверждено: 0%, не подтверждено: 16% (по nk/nds/payment.py zero_rate_effective; срок и возврат: ст. 503)."""
    return 0.0 if (confirmed or late_confirmed) else RATE_STD


ART_479_EXEMPT_ITEMS = (1, 2, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18)


EXEMPT_KINDS_525 = ('chapter48_service', 'repair_imported', 'intl_comm', 'lease_remuneration', 'import_479', 'import_warranty', 'import_sez_materials')


def is_exempt_in_eaeu(kind: str, *, place_is_kz: bool = True, in_art_479_list: bool = False, art479_item: int | None = None,
                      free_warehouse_or_qyzyljar: bool = False, sic_contract: bool = False, assembly_agreement: bool = False, docs_ok: bool = True,
                      from_eaeu: bool = True, in_repair_list: bool = True, recipient_eaeu_taxpayer: bool = True, lessor_eaeu: bool = True,
                      used_for_purpose: bool = True, year: int = 2026, p5_procedure_frees_taxes: bool = True,
                      years_since_agreement_registration: float | None = None, agreement_term_years: float | None = None,
                      item16_kind: str = 'equipment', reading_16: str = 'A') -> bool:
    """НК ст. 525: освобождены обороты: работы и услуги главы 48, если место реализации РК (п. 1 пп. 1)); ремонт ввезённых из ЕАЭС товаров по перечню уполномоченного органа (пп. 2)); международная связь
    налогоплательщику ЕАЭС (пп. 3)); вознаграждение лизингополучателя лизингодателю из другого государства ЕАЭС (п. 4). Освобождён импорт: товары по пп. 1), 2), 4)-8), 10)-18) п. 1 ст. 479 (in_art_479_list),
    гарантийное обслуживание (п. 2 пп. 2)), сырьё и материалы в составе транспорта и сельхозтехники в свободном складе или СЭЗ «Qyzyljar» (пп. 3), при соглашении о промышленной сборке).
    kind: 'chapter48_service','repair_imported','intl_comm','lease_remuneration','import_479','import_warranty','import_sez_materials' (иное значение: ValueError).
    docs_ok: НК ст. 525 п. 1 пп. 2) часть вторая: услуги по ремонту подтверждаются документами по п. 3 ст. 515 (договор с налогоплательщиком государства ЕАЭС, документы о выполнении работ);
    без них освобождения нет, оборот облагается по ст. 503 п. 1 (16%). Пример: ремонт 5 000 000 тг: с документами НДС 0, без 800 000 (repair_vat).
    Для 'import_warranty' docs_ok: п. 2 пп. 2) ч. 2 (sources/nk/st_0525.txt строка 12): подтверждение договором с гарантийным обслуживанием, товаросопроводительными
    документами, претензией и дефектным актом; без них освобождения нет.
    Признаки (по умолчанию прежний результат; факты передаёт вызывающий):
    from_eaeu, in_repair_list: п. 1 пп. 2) (строки 4, 6): ремонт товара, «ввезенного ... с территории государств – членов ЕАЭС»; «Перечень услуг ... утверждается
    уполномоченным органом» (акта нет в sources). recipient_eaeu_taxpayer: пп. 3) (строка 7) услуги международной связи «налогоплательщику другого государства – члена
    ЕАЭС». lessor_eaeu: п. 4 (строка 18) «лизингодателю другого государства – члена ЕАЭС». used_for_purpose: п. 3 (строка 17) и ст. 479 п. 1 последний абзац:
    товар использован в иных целях: освобождения импорта нет (налог с пенями; срок: exemption_misuse_deadline).
    'import_479': art479_item вне 1-18 (ст. 479 п. 1): ValueError. year: пп. 11) действует до 01.01.2029 (ст. 848 п. 2 пп. 3), nk/core/sunset.py, ключ '479/1/11').
    p5_procedure_frees_taxes: пп. 5) «с помещением под таможенную процедуру, предусматривающую освобождение от уплаты налогов»: False по варианту Б развилки Р4.5-1
    (процедура освобождения не даёт; ТК ЕАЭС нет в sources), по умолчанию True (вариант А, прежнее).
    Пп. 16): при заданных years_since_agreement_registration и agreement_term_years срок «не более пяти лет с момента его регистрации» проверяет
    nk/nds/exempt_list.py::import_exempt_16 (item16_kind, reading_16: развилка Р2-1-1); срок использования в пределах исковой давности (Р2-1-3) считает
    nk/nds/exempt_list.py::agreement_use_condition_kept, вызывающий передаёт его результат в used_for_purpose."""
    if kind not in EXEMPT_KINDS_525:
        raise ValueError(f'kind {kind!r}: допустимо {EXEMPT_KINDS_525}')
    if kind == 'chapter48_service':
        return place_is_kz
    if kind == 'repair_imported':
        return docs_ok and from_eaeu and in_repair_list
    if kind == 'intl_comm':
        return recipient_eaeu_taxpayer
    if kind == 'lease_remuneration':
        return lessor_eaeu
    # импорт (п. 2): использование в иных целях (п. 3)
    if not used_for_purpose:
        return False
    if kind == 'import_479':
        if art479_item is None:
            return in_art_479_list
        if not 1 <= art479_item <= 18:
            raise ValueError(f'art479_item {art479_item!r}: в ст. 479 п. 1 подпункты 1)-18)')
        if art479_item not in ART_479_EXEMPT_ITEMS:
            return False
        if art479_item == 11:
            from nk.core.sunset import sunset_active
            return sunset_active('479/1/11', year)
        if art479_item == 5:
            return p5_procedure_frees_taxes
        if art479_item == 16 and years_since_agreement_registration is not None and agreement_term_years is not None:
            from nk.nds.exempt_list import import_exempt_16
            return import_exempt_16(True, True, True, years_since_agreement_registration, agreement_term_years, item_kind=item16_kind, reading=reading_16)
        return True
    if kind == 'import_sez_materials':
        return free_warehouse_or_qyzyljar and sic_contract and assembly_agreement
    return docs_ok      # 'import_warranty'


def repair_vat(turnover: float, docs_ok: bool = True) -> float:
    """НК ст. 525 п. 1 пп. 2), ст. 515 п. 3: НДС с оборота по ремонту товара, ввезённого из ЕАЭС: 0 при документах, иначе turnover x RATE_STD. Пример: 5 000 000: 0 и 800 000."""
    return 0.0 if is_exempt_in_eaeu('repair_imported', docs_ok=docs_ok) else turnover * RATE_STD


def exemption_misuse_deadline(last_payment_date: date) -> date:
    """НК ст. 525 п. 3: использование ранее ввезённых товаров не по целям освобождения: налог уплачивается на последнюю дату срока уплаты НДС при ввозе (дата приходится на срок по ст. 530)."""
    return last_payment_date


def sic_exemption_conditions(in_free_zone_or_warehouse: bool, ends_with_domestic_consumption: bool, goods_identified: bool, is_legal_entity_with_sic: bool = True,
                             produced_in_sez_or_warehouse: bool = True, in_finished_product: bool = True) -> bool:
    """НК ст. 525 п. 5: освобождение при импорте товаров в составе готовой продукции у юрлица со специальным инвестиционным контрактом: товары помещены под процедуру свободной таможенной зоны или свободного склада;
    процедура завершается выпуском для внутреннего потребления; товары идентифицированы в составе готовой продукции. Б2-40: применяет только юрлицо со специальным инвестиционным контрактом.
    Ч. 1 п. 5 (sources/nk/st_0525.txt строка 19): освобождение «при импорте товаров в составе готовой продукции, произведенной на территории специальной
    экономической зоны или свободного склада»: in_finished_product (товары импортированы в составе готовой продукции, а не отдельно) и
    produced_in_sez_or_warehouse (продукция произведена в СЭЗ или на свободном складе); по умолчанию True (прежний результат)."""
    return (is_legal_entity_with_sic and in_free_zone_or_warehouse and ends_with_domestic_consumption and goods_identified
            and produced_in_sez_or_warehouse and in_finished_product)
