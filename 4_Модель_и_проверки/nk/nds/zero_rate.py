"""НДС: обороты по нулевой ставке (НК ст. 467-473). Нулевая ставка применяется при наличии документов, подтверждающих оборот."""

from typing import Optional

from nk.core.tri import UNKNOWN, and3, or3

EXPORT_DOCS = {'contract', 'declaration_with_marks', 'shipping_docs'}      # ст. 467 п. 2 пп. 1), 2), 4)
INTL_TRANSPORT_KINDS = {'export_import_cargo', 'transit_cargo', 'passenger_international', 'train_passage'}   # ст. 468 п. 1 пп. 1)-4)
ZERO_RATE_KINDS = {'export_goods': 467, 'intl_transport': 468, 'aircraft_fuel_foreign': 469, 'sez_goods': 470, 'sez_border_goods': 471, 'refined_gold_to_nbk': 472,
                   'subsoil_goods': 473, 'unstable_condensate': 473, 'tolling_eaeu_gas': 473}
RATE_P1_503 = 0.16     # НК ст. 503 п. 1: 16 %; по п. 4 ч. 2 неподтверждённый оборот по нулевой ставке облагается по ней


def export_is_zero_rate(excluded_474: bool, docs: set[str], electronic_declaration_notified: bool = False, ip_object: bool = False, ip_confirmation: bool = False,
                        pipeline_or_power_line: bool = False, act_of_acceptance: bool = False, further_export_after_tolling: bool = False, periodic_declaring: bool = False) -> bool:
    """НК ст. 467: экспорт (кроме товаров ст. 474) по нулевой ставке при документах: договор (п. 2 пп. 1)), декларация с отметками (пп. 2)),
    товаросопроводительные (пп. 4); при трубопроводе или ЛЭП акт приёма-сдачи), для интеллектуальной собственности подтверждение уполномоченного органа.
    П. 4: электронная декларация с уведомлением о вывозе снимает только документы пп. 2), 3), 6) п. 2 и пп. 1), 2) п. 3 (декларации); договор,
    товаросопроводительные (или акт приёма-сдачи) остаются.
    П. 3: дальнейший экспорт после переработки вне таможенной территории: дополнительно пп. 1)-4): 'tolling_change_decl', 'tolling_decl' (снимаются
    электронной декларацией), 'foreign_import_decl', 'foreign_change_decl' (остаются)."""
    if excluded_474:
        return False
    need = {'contract'}
    if not electronic_declaration_notified:
        need.add('declaration_with_marks')
    if not pipeline_or_power_line:
        need.add('shipping_docs')
    elif not act_of_acceptance:
        return False
    if ip_object and not ip_confirmation:
        return False
    if periodic_declaring:     # п. 2 пп. 7): декларация с изменениями о фактическом количестве; электронная декларация её не заменяет (п. 4)
        need.add('periodic_change_decl')
    if further_export_after_tolling:
        need |= {'foreign_import_decl', 'foreign_change_decl'}
        if not electronic_declaration_notified:
            need |= {'tolling_change_decl', 'tolling_decl'}
    return need <= docs


def intl_transport_kind(cargo_export_import: bool = False, transit: bool = False, passenger_intl: bool = False, train_passage: bool = False, unified_docs: bool = True) -> bool:
    """НК ст. 468 п. 1: международная перевозка: груз на экспорт и импорт, транзит, пассажиры, багаж в международном сообщении, проследование поездов; нужны единые международные перевозочные документы."""
    return unified_docs and (cargo_export_import or transit or passenger_intl or train_passage)


def intl_carrier_leg_is_international(carrier_to_kz_border_or_importer: bool, rail_ferry_or_water_combo: bool = False, carrier_in_combo: bool = False,
                                      transit: bool = False, transit_reading: str = 'A', combo_transshipment: str = 'rail_to_water',
                                      intl_transport: bool = True, docs_confirmed: bool = True) -> bool:
    """НК ст. 468 п. 2-3: при нескольких перевозчиках международной считается перевозка перевозчиком до границы РК или тем, чьим транспортом ввезены пассажиры, товары; в прямом
    железнодорожно-паромном и железнодорожно-водном сообщении перевозка международная у всех железнодорожных и водных перевозчиков.
    Развилка Р3.5-10 (Н3.5-37), НК ст. 468 п. 1 пп. 2) и п. 2: 'A' (по умолчанию, буква п. 2): средний перевозчик транзитного груза не «до границы» и не ввозивший, нулевой ставки нет;
    'B': транзитный груз по пп. 2) п. 1 весь по нулевой ставке, у каждого перевозчика. Другие значения: ValueError.
    combo_transshipment (п. 3, sources/nk/st_0468.txt строка 10: «с перевалкой груза с железнодорожного на водный транспорт»): 'rail_to_water' (по умолчанию; для прямого
    железнодорожно-паромного сообщения оставить его) или 'water_to_rail' (ввоз водным транспортом, дальше по железной дороге): тогда п. 3 не применяется, действует п. 2.
    intl_transport (п. 1 пп. 1)-4) и ч. 2): перевозка относится к видам п. 1 и оформлена едиными международными перевозочными документами (считает intl_transport_kind);
    False: перевозка не международная. docs_confirmed (п. 4 пп. 1), 2); п. 5: электронная декларация с уведомлением о вывозе заменяет документы абзаца восьмого пп. 1)
    п. 4): подтверждающие документы есть; False: нулевой ставки нет. Оба факта по умолчанию True (прежнее поведение), их передаёт вызывающий."""
    if transit_reading not in ('A', 'B'):
        raise ValueError(f"transit_reading: {transit_reading!r}, допустимо 'A' или 'B'")
    if combo_transshipment not in ('rail_to_water', 'water_to_rail'):
        raise ValueError(f"combo_transshipment: {combo_transshipment!r}, допустимо 'rail_to_water' или 'water_to_rail'")
    if not (intl_transport and docs_confirmed):      # НК ст. 468 п. 1 (виды и единые документы), п. 4-5 (подтверждающие документы)
        return False
    if transit and transit_reading == 'B':
        return True
    if rail_ferry_or_water_combo and combo_transshipment == 'rail_to_water':     # НК ст. 468 п. 3
        return carrier_in_combo
    return carrier_to_kz_border_or_importer                                       # НК ст. 468 п. 2


def is_international_flight(departure_country: str, destination_country: str, stop_countries: tuple[str, ...] = ()) -> bool:
    """НК ст. 469 п. 2 пп. 3): международная воздушная перевозка: пункты отправления и назначения на территории двух и более государств или одного государства с остановкой в другом;
    не применяется, если и отправление, и назначение в РК."""
    if departure_country == 'KZ' and destination_country == 'KZ':
        return False
    return departure_country != destination_country or any(c != departure_country for c in stop_countries)


def aircraft_fuel_is_zero_rate(seller_kind: str, buyer_foreign_airline: bool, international_flight: bool, docs: Optional[set] = None,
                               regular_flight: bool = True, force_majeure: bool = False, no_customs_clearance_flight: bool = False, reading: str = 'A') -> bool:
    """Развилка Р-20 (reading): 'A' при форс-мажоре нужен договор; 'B' документ пп. 1) п. 3 при форс-мажоре не нужен.
    НК ст. 469 п. 1: ГСМ, реализуемые аэропортами, поставщиками наземного обслуживания, розничными реализаторами нефтепродуктов при заправке самолётов иностранных авиакомпаний
    (включая государства ЕАЭС) на международных рейсах: нулевая ставка.
    П. 3 (docs задан): пп. 1) 'contract' (регулярный рейс) или 'request' (заявка с названием авиакомпании и датой посадки, нерегулярный рейс;
    не нужна при форс-мажоре) вместе с договором; пп. 2) 'fuel_order' с отметкой таможни, кроме рейсов без таможенного оформления;
    пп. 3) 'payment_doc'; пп. 4) 'aviation_conclusion' для рейсов без таможенного оформления. docs=None: документы не проверяются."""
    if not (seller_kind in ('airport', 'ground_handler', 'retail_fuel') and buyer_foreign_airline and international_flight):
        return False
    if docs is None:
        return True
    # пп. 1): регулярный рейс: договор; нерегулярный: заявка и (или) договор; при форс-межоре заявка не заполняется (нужен договор)
    if reading == 'B' and force_majeure:
        ok1 = True
    else:
        ok1 = 'contract' in docs if (regular_flight or force_majeure) else bool(docs & {'request', 'contract'})
    ok2 = no_customs_clearance_flight or 'fuel_order' in docs
    ok4 = 'aviation_conclusion' in docs if no_customs_clearance_flight else True
    return ok1 and ok2 and 'payment_doc' in docs and ok4


def refined_gold_is_zero_rate(seller_is_precious_metal_producer: bool, own_raw_material: bool, buyer_is_national_bank: bool, docs_ok: bool = True,
                            refiner_owner: bool = False, reading: str = 'A') -> bool:
    """Развилка Р-21 (reading): 'A' продавец обязан быть субъектом производства драгметаллов; 'B' два круга лиц, переработчик-собственник
    аффинированного золота (refiner_owner) тоже вправе. НК ст. 472: аффинированное золото, реализованное Национальному Банку субъектами производства драгоценных металлов из сырья собственного производства: нулевая ставка (при документах п. 2)."""
    seller_ok = seller_is_precious_metal_producer or (reading == 'B' and refiner_owner)
    return seller_ok and own_raw_material and buyer_is_national_bank and docs_ok


def zero_rate_applies(kind: str, docs_ok: bool) -> bool:
    """НК ст. 467-473: нулевая ставка применяется только при подтверждающих документах."""
    if kind not in ZERO_RATE_KINDS:
        raise ValueError(kind)
    return docs_ok


def zero_rate_vat(turnover: float, applies: bool, standard_rate: float = 0.16, zero_rate_turnover: bool = True,
                  exempt_kind: Optional[int] = None, exempt_conds: Optional[dict] = None, year: int = 2026) -> float:
    """НДС с оборота: при нулевой ставке 0, но право на зачёт входного НДС сохраняется (отличие от освобождения ст. 474); иначе по общей ставке (НК ст. 503 п. 1).
    zero_rate_turnover=True (по умолчанию): оборот главы 47, заявленный по нулевой ставке; не подтверждён (applies=False): по ставке п. 1 ст. 503 (16 %) при любой ставке
    самого товара (НК ст. 503 п. 4 ч. 2, sources/nk/st_0503.txt строка 12): standard_rate в этой ветви не применяется. zero_rate_turnover=False: обычный оборот, налог
    по переданной ставке standard_rate (ст. 503 п. 1-3: 16, 5/10, 10 %).
    exempt_kind: номер подпункта ст. 474 (освобождённый оборот налога не даёт, sources/nk/st_0474.txt строка 2); место реализации, срок действия подпункта (ст. 848 п. 2)
    и условия подпункта проверяет nk/nds/exempt.py::is_exempt (year, exempt_conds: place_in_kz, periods для пп. 7), condition_met и др.). Освобождённые по пп. 28)
    лекарства и медицинские услуги не облагаются и по 5 % (ст. 503 п. 2 пп. 1), 2)). Развилку Р4.2в-1 (лицензия у продавца лекарств пп. 28)) задаёт вызывающий
    через exempt_conds['condition_met']; при невыполненном условии и варианте А 5 % не применяется: вызывающий передаёт standard_rate=0.16."""
    if exempt_kind is not None:
        from nk.nds.exempt import is_exempt
        if is_exempt(exempt_kind, year=year, **(exempt_conds or {})):     # НК ст. 474
            return 0.0
    if applies:
        return 0.0
    if zero_rate_turnover:
        return turnover * RATE_P1_503                                      # НК ст. 503 п. 4 ч. 2: ставка п. 1
    return turnover * standard_rate


SUBSOIL_SUPPLIER_DOCS = {'contract', 'shipping_docs', 'receipt_docs'}     # ст. 473 п. 4 пп. 1)-3)


def subsoil_supplier_zero_rate(own_production: bool, origin_certificate: bool, buyer_in_subsoil_list: bool, buyer_import_exempt_by_contract: bool,
                               goods_in_contract_list: Optional[bool] = None, docs: Optional[set] = None) -> bool:
    """НК ст. 473 п. 1, 4: нулевая ставка у поставщика обычного производителя: товары собственного производства (произведены налогоплательщиком, есть сертификат
    происхождения), покупатель в перечне налогоплательщиков по контракту на недропользование или СРП, по условиям которого импортируемые товары освобождены от НДС;
    если контрактом определён перечень импортируемых товаров, только товары из него (goods_in_contract_list: True/False, None: перечня нет). Документы п. 4:
    договор с указанием назначения товаров, товаросопроводительные, документы о получении (docs=None: не проверяются)."""
    if not (own_production and origin_certificate and buyer_in_subsoil_list and buyer_import_exempt_by_contract):
        return False
    if goods_in_contract_list is False:
        return False
    return True if docs is None else SUBSOIL_SUPPLIER_DOCS <= docs


# --- М-1, часть 21: варианты с третьим значением «неизвестно» ---
def _unk(x) -> bool:
    return x is UNKNOWN or x is None


def export_is_zero_rate_3vl(excluded_474=UNKNOWN, docs=None, electronic_declaration_notified=UNKNOWN, ip_object=UNKNOWN, ip_confirmation=UNKNOWN,
                            pipeline_or_power_line=UNKNOWN, act_of_acceptance=UNKNOWN, further_export_after_tolling=UNKNOWN,
                            periodic_declaring=UNKNOWN):
    """НК ст. 467 п. 2-4 (М-1): нулевая ставка на экспорт; True, False или UNKNOWN. docs: набор имеющихся документов (None: набор не задан, UNKNOWN).
    Условия те же, что в export_is_zero_rate; каждый факт, не заданный и влияющий на исход, даёт UNKNOWN (метод Клини)."""
    if _unk(docs):
        docs_has = lambda name: UNKNOWN
    else:
        docs_has = lambda name: name in docs
    not3 = lambda x: UNKNOWN if _unk(x) else (not x)
    # товар ст. 474: нулевой ставки нет
    if excluded_474 is True:
        return False
    parts = [not3(excluded_474), docs_has('contract')]
    # декларация с отметками нужна, если нет электронной декларации с уведомлением
    parts.append(or3(electronic_declaration_notified, docs_has('declaration_with_marks')))
    # трубопровод или ЛЭП: акт приёма-сдачи вместо товаросопроводительных
    parts.append(or3(and3(not3(pipeline_or_power_line), docs_has('shipping_docs')),
                     and3(pipeline_or_power_line, act_of_acceptance)))
    # интеллектуальная собственность: подтверждение уполномоченного органа
    parts.append(or3(not3(ip_object), ip_confirmation))
    # периодическое декларирование: декларация с изменениями, электронная не заменяет (п. 4)
    parts.append(or3(not3(periodic_declaring), docs_has('periodic_change_decl')))
    # дальнейший экспорт после переработки (п. 3)
    tolling = and3(docs_has('foreign_import_decl'), docs_has('foreign_change_decl'),
                   or3(electronic_declaration_notified, and3(docs_has('tolling_change_decl'), docs_has('tolling_decl'))))
    parts.append(or3(not3(further_export_after_tolling), tolling))
    return and3(*parts)


# --- М-1, часть 22: ст. 468, 469, 472 ---
def intl_transport_kind_3vl(cargo_export_import=UNKNOWN, transit=UNKNOWN, passenger_intl=UNKNOWN, train_passage=UNKNOWN, unified_docs=UNKNOWN):
    """НК ст. 468 п. 1 (М-1): международная перевозка, True, False или UNKNOWN: нужны единые перевозочные документы и один из видов перевозки."""
    return and3(unified_docs, or3(cargo_export_import, transit, passenger_intl, train_passage))


def aircraft_fuel_is_zero_rate_3vl(seller_kind=None, buyer_foreign_airline=UNKNOWN, international_flight=UNKNOWN, docs=None, regular_flight=UNKNOWN,
                                   force_majeure=UNKNOWN, no_customs_clearance_flight=UNKNOWN, reading='A'):
    """НК ст. 469 п. 1, 3 (М-1): ГСМ для самолётов иностранных авиакомпаний; True, False или UNKNOWN. seller_kind None: вид продавца не задан.
    docs None: набор документов не задан, UNKNOWN (в aircraft_fuel_is_zero_rate None означает «документы не проверяются»; здесь нет).
    Развилка Р-20 (reading): 'A' при форс-мажоре нужен договор; 'B' документ пп. 1) при форс-мажоре не нужен."""
    seller = UNKNOWN if seller_kind is None else seller_kind in ('airport', 'ground_handler', 'retail_fuel')
    head = and3(seller, buyer_foreign_airline, international_flight)
    if head is False:
        return False
    has = (lambda name: UNKNOWN) if _unk(docs) else (lambda name: name in docs)
    not3 = lambda x: UNKNOWN if _unk(x) else (not x)
    contract, request = has('contract'), has('request')
    # пп. 1): регулярный рейс или форс-мажор: договор; иначе заявка или договор
    # (договор годится в обоих случаях, заявка только при нерегулярном рейсе без форс-мажора)
    ok1 = or3(contract, and3(not3(force_majeure), not3(regular_flight), request))
    if reading == 'B':
        ok1 = or3(and3(force_majeure, True), and3(not3(force_majeure), ok1))
    ok2 = or3(no_customs_clearance_flight, has('fuel_order'))
    ok4 = or3(not3(no_customs_clearance_flight), has('aviation_conclusion'))
    return and3(head, ok1, ok2, has('payment_doc'), ok4)


def refined_gold_is_zero_rate_3vl(seller_is_precious_metal_producer=UNKNOWN, own_raw_material=UNKNOWN, buyer_is_national_bank=UNKNOWN, docs_ok=UNKNOWN,
                                  refiner_owner=UNKNOWN, reading='A'):
    """НК ст. 472 (М-1): аффинированное золото Национальному Банку; True, False или UNKNOWN. Документы (п. 2) по умолчанию не заданы (UNKNOWN), в
    refined_gold_is_zero_rate по умолчанию True. Развилка Р-21 (reading): 'B' даёт право и переработчику-собственнику."""
    seller_ok = or3(seller_is_precious_metal_producer, refiner_owner) if reading == 'B' else seller_is_precious_metal_producer
    return and3(seller_ok, own_raw_material, buyer_is_national_bank, docs_ok)


# --- М-1, часть 53 (исполнитель 16): обязательный список аудитора 5, строки 97-98 ---
def intl_carrier_leg_is_international_3vl(carrier_to_kz_border_or_importer=None, rail_ferry_or_water_combo=None, carrier_in_combo=None, transit=None,
                                          transit_reading: str = 'A'):
    """НК ст. 468 п. 2-3 (М-1): перевозка данного перевозчика международная (нулевая ставка): True, False или UNKNOWN. В intl_carrier_leg_is_international по умолчанию
    сообщение не прямое железнодорожно-паромное и не железнодорожно-водное, перевозчик не из такого сообщения, груз не транзитный; здесь незаданный факт (None или UNKNOWN)
    не подставляется, исход известен, если все значения незаданных фактов дают один ответ (nk/core/tri.py::by_cases3). transit_reading это переключатель развилки Р3.5-10,
    не факт: в варианте 'A' транзит на ответ не влияет, в варианте 'B' установленный транзит даёт «да» при любом остальном. Сообщение п. 3 установлено: решает только
    carrier_in_combo; установлено, что сообщение обычное: только carrier_to_kz_border_or_importer."""
    from nk.core.tri import by_cases3
    tb = (True, False)
    return by_cases3(intl_carrier_leg_is_international, {'carrier_to_kz_border_or_importer': tb, 'rail_ferry_or_water_combo': tb, 'carrier_in_combo': tb, 'transit': tb},
                     carrier_to_kz_border_or_importer=carrier_to_kz_border_or_importer, rail_ferry_or_water_combo=rail_ferry_or_water_combo,
                     carrier_in_combo=carrier_in_combo, transit=transit, transit_reading=transit_reading)


def subsoil_supplier_zero_rate_3vl(own_production=UNKNOWN, origin_certificate=UNKNOWN, buyer_in_subsoil_list=UNKNOWN, buyer_import_exempt_by_contract=UNKNOWN,
                                   goods_in_contract_list=UNKNOWN, docs=UNKNOWN):
    """НК ст. 473 п. 1, 4 (М-1): нулевая ставка у поставщика товаров собственного производства недропользователю: True, False или UNKNOWN.
    В subsoil_supplier_zero_rate по умолчанию перечня импортируемых товаров в контракте нет (goods_in_contract_list=None) и документы п. 4 не проверяются (docs=None);
    здесь оба по умолчанию UNKNOWN. Четыре условия п. 1 (товар произведён налогоплательщиком, есть сертификат происхождения, покупатель в перечне, по условиям контракта
    импорт освобождён от НДС): True, False, None или UNKNOWN (не задано). goods_in_contract_list: True или False (товар в перечне контракта или нет), None: перечня
    в контракте нет (п. 1 ч. 2 не применяется), UNKNOWN: не задано. docs: набор имеющихся документов п. 4 ('contract', 'shipping_docs', 'receipt_docs'), None: как
    в исходной функции (не проверяются), UNKNOWN: не задано, есть ли документы. Установленное невыполнение любого условия даёт «нет» при любом остальном."""
    from nk.core.tri import by_cases3
    tb = (True, False)
    known = dict(own_production=own_production, origin_certificate=origin_certificate, buyer_in_subsoil_list=buyer_in_subsoil_list,
                 buyer_import_exempt_by_contract=buyer_import_exempt_by_contract, goods_in_contract_list=goods_in_contract_list, docs=docs)
    cases = {n: tb for n in ('own_production', 'origin_certificate', 'buyer_in_subsoil_list', 'buyer_import_exempt_by_contract')}
    if goods_in_contract_list is UNKNOWN:      # None здесь значение («перечня нет»), поэтому перебор только при UNKNOWN
        cases['goods_in_contract_list'] = (None, True, False)
    if docs is UNKNOWN:                        # ответ зависит только от того, полон ли набор: достаточно пустого и полного
        cases['docs'] = (frozenset(), frozenset(SUBSOIL_SUPPLIER_DOCS))
    return by_cases3(subsoil_supplier_zero_rate, cases, **known)
