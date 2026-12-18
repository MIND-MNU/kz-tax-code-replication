"""Государственная пошлина: нотариальные и прочие действия, освобождения, порядок уплаты; консульский сбор (НК ст. 667-678, глава 71).
Текст в sources: редакция с изменениями Закона от 11.06.2026 № 308-VIII (с 01.07.2026). Все ставки взяты из текста статей."""
from datetime import date
from typing import Optional

MRP = 4325.0     # МРП на дату уплаты (ст. 664 п. 2); 2026: sources/budget2026_rus.txt, ст. 7 пп. 4)

# --- номерные знаки, ст. 667 п. 3 пп. 7): группы цифровых обозначений (из текста, 118 обозначений), МРП без и с одинаковыми буквами ---
PLATE_GROUPS = {
    # группа: (цифры, МРП при разных буквах, МРП при одинаковых буквах)
    'A': (('010', '020', '030', '040', '050', '060', '070', '077', '080', '090', '707'), 57, 114),     # пп. 7) абзацы 6-7: 010, 020, ..., 707
    'B': (('100', '111', '200', '222', '300', '333', '400', '444', '500', '555', '600', '666', '700', '800', '888', '900', '999'), 137, 194),    # абзацы 8-9: 100, 111, ..., 999
    'C': (('001', '002', '003', '004', '005', '006', '007', '008', '009', '777'), 228, 285),    # абзацы 10-11: 001-009, 777
    'D': (('101', '121', '131', '141', '151', '161', '171', '181', '191', '202', '212', '232', '242', '252', '262', '272', '282', '292', '303', '313', '323', '343', '353', '363', '373', '383', '393', '404', '414', '424', '434', '454', '464', '474', '484', '494', '505', '515', '525', '535', '545', '565', '575', '585', '595', '606', '616', '626', '636', '646', '656', '676', '686', '696', '717', '727', '737', '747', '757', '767', '787', '797', '808', '818', '828', '838', '848', '858', '868', '878', '898', '909', '919', '929', '939', '949', '959', '969', '979', '989'), 15, 72),      # абзацы 12-13: 101, 121, ..., 989
}
PLATE_DEFAULT = 2.8          # пп. 7) абзац 3: на автомобиль, если иное не установлено подпунктом
PLATE_OTHER_SAME_LETTERS = 57   # абзац 14: остальные цифры, одинаковые буквы
PLATE_ANY_CHOSEN = 10        # абзац 15: любой желаемый цифровой и (или) буквенный, кроме перечисленных и одинаковых букв
PLATE_DUP_BOTH = 2.8; PLATE_DUP_ONE = 1.4
PLATE_MOTO_TRAILER = 1.4; PLATE_TRANSIT = 0.35; PLATE_STATE_BODY = 2.8


def plate_fee(digits: str, same_letters: bool = False, chosen: bool = False, vehicle: str = 'car', state_body: bool = False, duplicate_units: int = 0,
              transit: bool = False) -> float:
    """НК ст. 667 п. 3 пп. 7): пошлина за выдачу государственного регистрационного номерного знака (МРП).
    Автомобиль: номер из групп PLATE_GROUPS по цифрам (при одинаковых буквах выше); цифры вне групп: одинаковые буквы 57, желаемый (chosen) 10, обычный 2,8
    (автомобиль государственного органа 2,8: абзац после перечня). Дубликат: 2 знака 2,8, один 1,4. Мототранспорт и прицеп к автомобилю 1,4 (и дубликат 1,4);
    транзитный для перегона 0,35. Трактора, самоходные машины: ст. 667 п. 3 пп. 8) (tractor_plate_fee). Пример: цифры 777, разные буквы: 228 МРП = 986 100 тг."""
    if transit:
        return PLATE_TRANSIT
    if vehicle in ('moto', 'trailer'):
        return PLATE_MOTO_TRAILER
    if duplicate_units:
        return PLATE_DUP_BOTH if duplicate_units >= 2 else PLATE_DUP_ONE
    if state_body:
        return PLATE_STATE_BODY
    for dig, plain, same in PLATE_GROUPS.values():
        if digits in dig:
            return same if same_letters else plain
    if same_letters:
        return PLATE_OTHER_SAME_LETTERS
    return PLATE_ANY_CHOSEN if chosen else PLATE_DEFAULT


def tractor_plate_fee() -> float:
    """НК ст. 667 п. 3 пп. 8): знак на тракторы, самоходные шасси и механизмы, прицепы к ним, самоходные сельскохозяйственные, мелиоративные и дорожно-строительные машины 1 МРП."""
    return 1.0


# --- ст. 667 п. 1: нотариальные действия (МРП) ---
RELATIVES = ('дети', 'супруг (супруга)', 'родители', 'родные братья и сёстры', 'внуки')   # круг льготной ставки п. 1 пп. 1)-3)
NOTARY_MRP = {   # пп. 4)-27), единая ставка (МРП)
    '4': 5, '5': 2, '6': 1, '7': 1, '8': 1, '9': 0.5, '10': 1, '11': 2, '13': 0.5, '14': 1, '15': 0.5, '18': 0.2, '19': 0.2, '20': 1, '23': 0.5,
    '24': 0.5, '26': 0.5, '27': 0.2,
}
NOTARY_BY_PERSON = {   # пп. с разными ставками: (физлица, юрлица)
    '12': (0.1, 0.5), '16': (0.05, 0.1), '17': (0.03, 0.1), '21': (0.1, 0.5),
}


# Кем приобретатель приходится отчуждающему (п. 1 пп. 1)-3): «детям, супругу (супруге), родителям, родным братьям и сестрам, внукам», sources/nk/st_0667.txt строки 6, 9, 14, 18)
RELATION_KINDS = RELATIVES + ('дедушки и бабушки', 'иные родственники', 'не родственник')
RELATIVE_READINGS = ('recipient', 'kinship')   # прочтение направления перечня: по получателю (буквально, дательный падеж) или по родству в любую сторону (Н3.6-22)
MORTGAGE_READINGS = ('A', 'B')   # Р2-4-18


def _relative_by_relation(recipient_relation: str, relative_reading: str) -> bool:
    """НК ст. 667 п. 1 пп. 1)-3): закрытый перечень родственников льготной ставки. 'recipient': приобретатель сам в перечне («детям ... внукам»);
    'kinship': достаточно родства из перечня в любую сторону (дедушка или бабушка покупает у внука). Выбор прочтения в норме не разрешён: переключатель."""
    if relative_reading not in RELATIVE_READINGS:
        raise ValueError(f'relative_reading {relative_reading!r}: допустимы {RELATIVE_READINGS}')
    if recipient_relation not in RELATION_KINDS:
        raise ValueError(f'recipient_relation {recipient_relation!r}: допустимы {RELATION_KINDS}')
    if recipient_relation in RELATIVES:
        return True
    return relative_reading == 'kinship' and recipient_relation == 'дедушки и бабушки'


def _exempt_by_flags(flags: Optional[dict]) -> bool:
    """НК ст. 667 п. 2 пп. 1)-9): освобождение от пошлины по флагам notary_exempt (любой подпункт)."""
    if not flags:
        return False
    return any(notary_exempt(pp, **flags) for pp in range(1, 10))


def notary_real_estate_fee(value_mrp: float, entity_party: bool = False, relative: bool = False, urban: bool = True, mortgage_purchase: bool = False,
                           mortgage_reading: str = 'A', mrp: float = MRP, recipient_relation: Optional[str] = None, relative_reading: str = 'recipient',
                           exempt: Optional[dict] = None) -> float:
    """НК ст. 667 п. 1 пп. 1), 2): удостоверение договоров об отчуждении недвижимого имущества (земли, жилища, дачи, гаража, сооружения).
    Городская местность пп. 1): если одной из сторон юрлицо 10 МРП; стоимостью до 30 МРП включительно: родственникам (relative: дети, супруг, родители, родные братья и сёстры, внуки) 1, другим 3;
    свыше 30 МРП: родственникам 5, другим 7; сделка за счёт ипотечного жилищного займа 2 МРП. Сельская местность пп. 2): юрлицо 1; родственники 0,5; другие 0,7 (порога стоимости нет).
    Р2-4-18 (mortgage_reading): ипотека и юрлицо в одной сделке: А (по умолчанию) 2 МРП (ипотека специальная), Б 10 МРП (юрлицо первым абзацем).
    Пример: квартира 4 000 000 тг (924,9 МРП) между друзьями в городе: 7 МРП = 30 275 тг; сделка с застройщиком-юрлицом за ипотеку: 2 МРП = 8 650 тг.
    mortgage_reading вне ('A', 'B'): ValueError. recipient_relation (RELATION_KINDS, None: флаг relative как есть): кем приобретатель приходится отчуждающему;
    если задан, заменяет relative по закрытому перечню; relative_reading 'recipient' (по умолчанию, буквально) или 'kinship' (Н3.6-22).
    exempt: флаги notary_exempt (п. 2): физлицо, дарение государству (action='дарение государству'), ветераны и лица с инвалидностью, многодетные матери,
    общества лиц с инвалидностью и т. п.; освобождён: 0. individual по умолчанию True (пошлину платит физлицо)."""
    if mortgage_reading not in MORTGAGE_READINGS:
        raise ValueError(f'mortgage_reading {mortgage_reading!r}: допустимы {MORTGAGE_READINGS}')
    if recipient_relation is not None:
        relative = _relative_by_relation(recipient_relation, relative_reading)
    if _exempt_by_flags(exempt):       # НК ст. 667 п. 2 (sources/nk/st_0667.txt строки 52-65)
        return 0.0
    if not urban:
        return (1 if entity_party else 0.5 if relative else 0.7) * mrp
    if mortgage_purchase and not (entity_party and mortgage_reading == 'B'):
        return 2 * mrp
    if entity_party:
        return 10 * mrp
    if value_mrp <= 30:
        return (1 if relative else 3) * mrp
    return (5 if relative else 7) * mrp


def notary_vehicle_sale_fee(entity_party: bool = False, relative: bool = False, mrp: float = MRP, exempt: Optional[dict] = None) -> float:
    """НК ст. 667 п. 1 пп. 3): удостоверение договоров отчуждения автомототранспортных средств: сторона юрлицо 7 МРП; родственникам 2; другим лицам 5.
    exempt: флаги notary_exempt (п. 2: ветераны и лица с инвалидностью пп. 4), многодетные матери пп. 6), общества лиц с инвалидностью пп. 8) и т. п.): освобождён: 0."""
    if _exempt_by_flags(exempt):       # НК ст. 667 п. 2 (sources/nk/st_0667.txt строки 52-65)
        return 0.0
    return (7 if entity_party else 2 if relative else 5) * mrp


def notary_fee(item: str, legal_entity: bool = False, units: float = 1.0, mrp: float = MRP, exempt: Optional[dict] = None) -> float:
    """НК ст. 667 п. 1 пп. 4)-27): единые ставки NOTARY_MRP, различающиеся для физических и юридических лиц NOTARY_BY_PERSON (пп. 12), 16), 17), 21)),
    units: страниц (пп. 16), документов (пп. 17), 21), месяцев хранения (пп. 25: 0,1 МРП за каждый месяц), выданных свидетельств о праве на наследство (пп. 7): 1 МРП за каждое).
    пп. 22): залог недвижимости, прав требования и ипотечных свидетельств по ипотечным жилищным займам 2 МРП, иные залоги 7 МРП: ключи '22a', '22b'.
    Пример: свидетельствование подписи на 3 документах для юрлица: 3 x 0,1 x 4 325 = 1 297,5 тг; три свидетельства о праве на наследство: 3 x 4 325 = 12 975 тг.
    Освобождения п. 2 (notary_exempt): завещание физлица (пп. 6), legal_entity=False) освобождено по п. 2 пп. 1) без флагов: 0. exempt: флаги notary_exempt
    (state_institution, inheritance_kind, veteran_or_disabled, kandas с citizenship_action, large_family_mother_honored, under_guardianship, disability_society,
    orphan с age); по умолчанию individual = not legal_entity, для пп. 7) inheritance_certificate и state_inheritance = True. Подпункты п. 2 о свидетельствах
    о праве на наследство (пп. 3), 7), 9)) применяются только к пп. 7) п. 1. Освобождён: 0."""
    if item not in ('22a', '22b', '25') and item not in NOTARY_BY_PERSON and item not in NOTARY_MRP:
        raise ValueError('нет ставки для пп. ' + item)
    flags = {'individual': not legal_entity, 'action': 'завещание' if item == '6' else None,
             'inheritance_certificate': item == '7', 'state_inheritance': item == '7'}
    flags.update(exempt or {})
    if item != '7':     # пп. 3), 7), 9) п. 2: «за выдачу им свидетельств о праве на наследство» (sources/nk/st_0667.txt строки 55, 63, 65)
        flags['inheritance_kind'] = None
        flags['inheritance_certificate'] = False
    if _exempt_by_flags(flags):        # НК ст. 667 п. 2 (sources/nk/st_0667.txt строки 52-65)
        return 0.0
    if item == '22a':
        return 2 * mrp
    if item == '22b':
        return 7 * mrp
    if item == '25':
        return 0.1 * units * mrp
    if item in NOTARY_BY_PERSON:
        return NOTARY_BY_PERSON[item][1 if legal_entity else 0] * units * mrp
    if item == '7':          # пп. 7): за каждое выданное свидетельство о праве на наследство
        return NOTARY_MRP[item] * units * mrp
    if item in NOTARY_MRP:
        return NOTARY_MRP[item] * mrp
    raise ValueError('нет ставки для пп. ' + item)


# --- ст. 667 п. 2: освобождения при нотариальных действиях ---
NOTARY_EXEMPT_3 = {
    'a': 'имущество лиц, погибших при защите РК, при выполнении иных государственных или общественных обязанностей, спасении человеческой жизни, охране собственности и правопорядка',
    'b': 'жилище или пай в ЖСК, если наследник проживал с наследодателем не менее трёх лет на день смерти и продолжает проживать',
    'c': 'страховые выплаты, облигации госзаймов, оплата труда, авторские права, гонорар и вознаграждение за открытия, изобретения и промышленные образцы',
    'd': 'имущество реабилитированных граждан',
}


def notary_exempt(pp: int, **f) -> bool:
    """НК ст. 667 п. 2: освобождение от пошлины при нотариальных действиях (True: освобождён). Флаги f по подпунктам:
    1) физлицо: action in ('завещание', 'дарение государству'); 2) государственное учреждение: свидетельство о праве государства на наследство и документы к нему (state_inheritance);
    3) физлицо, свидетельство о праве на наследство: inheritance_kind in 'a'..'d' (NOTARY_EXEMPT_3; 'b' требует lived_with_3y и still_lives);
    4) ветераны, лица с инвалидностью, один из родителей лица с инвалидностью с детства или ребёнка с инвалидностью (veteran_or_disabled): по всем нотариальным действиям;
    5) кандас, действия по приобретению гражданства (kandas, citizenship_action); 6) многодетные матери (Мать-героиня, Алтын алқа, Күміс алқа): по всем действиям;
    7) физлицо под опекой с психическим заболеванием или слабоумием: получение свидетельства о наследовании (under_guardianship, inheritance_certificate);
    8) союз Добровольное общество лиц с инвалидностью Казахстана, общества глухих и слепых и их производственные предприятия: по всем действиям (disability_society);
    9) дети-сироты и оставшиеся без попечения до 18 лет: свидетельство о праве на наследство (orphan, age < 18)."""
    if pp == 1:
        return bool(f.get('individual', True) and f.get('action') in ('завещание', 'дарение государству'))
    if pp == 2:
        return bool(f.get('state_institution') and f.get('state_inheritance'))
    if pp == 3:
        k = f.get('inheritance_kind')
        if k == 'b':
            return bool(f.get('individual', True) and f.get('lived_with_3y') and f.get('still_lives'))
        return bool(f.get('individual', True) and k in ('a', 'c', 'd'))
    if pp == 4:
        return bool(f.get('veteran_or_disabled'))
    if pp == 5:
        return bool(f.get('kandas') and f.get('citizenship_action'))
    if pp == 6:
        return bool(f.get('large_family_mother_honored'))
    if pp == 7:
        return bool(f.get('under_guardianship') and f.get('inheritance_certificate'))
    if pp == 8:
        return bool(f.get('disability_society'))
    if pp == 9:
        return bool(f.get('orphan') and f.get('inheritance_certificate') and f.get('age', 99) < 18)
    raise ValueError(pp)


# --- ст. 667 п. 3: прочие действия (МРП) ---
OTHER_MRP = {
    'hunter_card': 2,                       # пп. 1)
    'passport_24_child': 4, 'passport_36': 8, 'passport_48': 12,   # пп. 2): 24 стр. для детей до 16 лет
    'stateless_id_or_travel_doc': 8, 'id_card': 0.2, 'id_card_lost_more_than_2_in_year': 1, 'residence_permit_foreigner': 0.2,
    'weapon_import_conclusion_entity': 2, 'weapon_export_conclusion_entity': 2, 'weapon_storage_entity': 1, 'weapon_storage_carry_entity': 1,
    'weapon_transport_entity': 2, 'weapon_purchase_entity': 3, 'pyrotechnics_purchase_entity': 3,       # пп. 3), юрлица
    'weapon_purchase_individual': 0.5, 'weapon_storage_individual': 0.5, 'weapon_storage_carry_individual': 0.5, 'weapon_transport_individual': 0.1,   # физлица
    'weapon_registration_per_unit': 0.1,    # пп. 4): кроме холодного охотничьего, сигнального, распылителей, пневматического до 7,5 Дж и калибра до 4,5 мм
    'id_amendment': 0.1,                    # пп. 5)
    'apostille_per_document': 0.5,          # пп. 6)
    'driver_license': 1.25, 'vehicle_registration_certificate': 1.25,   # пп. 7)
    'tractor_driver_license': 0.5, 'tractor_technical_passport': 0.5,   # пп. 8)
}


def other_action_fee(kind: str, mrp: float = MRP, units: float = 1.0) -> float:
    """НК ст. 667 п. 3: пошлина за прочие действия (паспорта, удостоверения, оружие, апостиль, водительское, регистрация ТС, тракторы), в тенге. units: единиц оружия (пп. 4), документов (пп. 6).
    Пример: паспорт на 36 страниц: 8 МРП = 34 600 тг; апостиль на 3 документах: 1,5 МРП = 6 487,5 тг."""
    if kind in ('weapon_registration_per_unit', 'apostille_per_document'):
        return OTHER_MRP[kind] * units * mrp
    return OTHER_MRP[kind] * mrp


# --- ст. 668: освобождения в судах ---
COURT_EXEMPT_ITEMS = 34
CODE_IN_FORCE = date(2026, 1, 1)         # НК ст. 848 п. 1
COURT_SUNSET = {32: date(2030, 1, 1)}      # пп. 32) действует до 01.01.2030 (ст. 848 п. 2 пп. 4))


def court_exempt(pp: int, today: date = date(2026, 12, 5), appeal: bool = False, **f) -> bool:
    """НК ст. 668: освобождение от пошлины в судах по подпунктам части первой; часть вторая: те же лица освобождаются и при обжаловании судебных актов (appeal=True: тот же результат,
    отдельного условия нет). Условия по пп.: 1) иск по оплате труда и трудовой деятельности; 2) авторы, исполнители, организации коллективного управления; 3) авторы объектов промсобственности;
    4) алименты; 5) вред здоровью или смерть кормильца; 6) ущерб от уголовного правонарушения; 7) выдача документов по уголовным делам и по алиментам, кроме лиц, не имеющих отношения к делу
    (related_to_case); 8) иск в доход государства о вреде окружающей среде; 9) избирательные права, референдум; 10) профессиональные школы и лицеи: возврат расходов на учащегося, ушедшего или исключённого;
    11) защита прав других лиц или государства в предусмотренных законом случаях; 12) поверенный (агент) по бюджетным кредитам и займам; 13) ветераны и приравненные;
    14) кандасы по гражданству; 15) заявления и жалобы по перечню (процессуальные); 16) органы прокуратуры по всем искам; 17) государственные учреждения и госучебные заведения среднего образования,
    кроме защиты интересов третьих лиц (protects_third_parties); 18) общественные объединения лиц с инвалидностью и их организации с долей лиц с инвалидностью по потере слуха, речи, зрения не менее 35% (disabled_share >= 0.35), иски в своих интересах;
    19) страхователи и страховщики по обязательному страхованию; 20) споры о возмещении ущерба от незаконного осуждения, меры пресечения, ареста; 21) Нацбанк; 22) Уполномоченный по правам человека;
    23)-25) ликвидационные комиссии и временные администрации; 26) банки реализации госинвестполитики по трём видам исков; 27) представители держателей облигаций; 28) банкротные и реабилитационные управляющие;
    29) ЕНПФ и добровольные накопительные пенсионные фонды; 30) органы внутренних дел: выдворение иностранцев; 31) иски об охране окружающей среды и природопользовании;
    32) организация улучшения качества кредитных портфелей БВУ, единственный акционер Правительство, до 01.01.2030; 33) иски о недобросовестном поставщике госзакупок; 34) фонд гарантирования депозитов по взносам и неустойке.
    По пп. 7), 17), 18), 32) условия проверяются флагами f; по остальным f['applies'] (лицо и требование подходят под подпункт).
    pp18_reading вне ('A', 'B'): ValueError. До 01.01.2026 (today) освобождения по ст. 668 нет: Кодекс вводится в действие с 1 января 2026 года
    (НК ст. 848 п. 1, sources/nk/st_0848.txt строка 2), раньше действовал НК 2017 (вне функции): False."""
    if not 1 <= pp <= 34:
        raise ValueError(pp)
    if f.get('pp18_reading', 'B') not in ('A', 'B'):
        raise ValueError(f"pp18_reading {f.get('pp18_reading')!r}: допустимы ('A', 'B') (Р2-4-24)")
    if today < CODE_IN_FORCE:
        return False
    if pp in COURT_SUNSET and today >= COURT_SUNSET[pp]:
        return False
    if pp == 7:
        return bool(f.get('applies')) and bool(f.get('related_to_case', True))
    if pp == 17:
        return bool(f.get('applies')) and not f.get('protects_third_parties')
    if pp == 18:
        # Р2-4-24: вариант Б (по умолчанию, pp18_reading='B'): порог 35% и для объединения, и для созданной им организации;
        # вариант А ('A'): порог 35% только для созданных организаций (is_association=True: объединение освобождено всегда)
        if f.get('pp18_reading', 'B') == 'A' and f.get('is_association'):
            return bool(f.get('applies')) and bool(f.get('own_interests', True))
        return bool(f.get('applies')) and f.get('disabled_share', 0.0) >= 0.35 and bool(f.get('own_interests', True))
    return bool(f.get('applies'))


# --- ст. 669-671 ---
def citizenship_exempt(kind: str, used_before: bool = False) -> bool:
    """НК ст. 669: освобождение при оформлении документов о приобретении гражданства: 1) вынужденно покинувшие РК в периоды репрессий, коллективизации и иных антигуманных акций и их потомки;
    2) кандасы; п. 2: освобождение предоставляется один раз (used_before: уже использовано)."""
    return kind in ('репрессии', 'кандас') and not used_before


VISA_INVITATION_EXEMPT = ('международный договор об отказе от консульских сборов', 'члены иностранных официальных делегаций', 'приглашение высших органов',
                          'гуманитарная помощь', 'иностранные инвесторы', 'этнические казахи', 'дети до 16 лет (взаимность)')
VISA_ISSUE_EXEMPT = ('члены иностранных официальных делегаций', 'приглашение высших органов', 'гуманитарная помощь', 'этнические казахи', 'дети до 16 лет (взаимность)',
                     'ранее состоявшие в гражданстве, на похороны близких родственников', 'иностранные инвесторы')


def visa_exempt(stage: str, category: str, error_by_officials: bool = False) -> bool:
    """НК ст. 670: освобождение при согласовании приглашений (stage='invitation', п. 1) и при выдаче, восстановлении, продлении визы (stage='visa', п. 2) по категориям
    VISA_INVITATION_EXEMPT, VISA_ISSUE_EXEMPT; п. 3: повторная виза взамен первичной с ошибкой сотрудников консульства, МИД, МВД (error_by_officials)."""
    if error_by_officials:
        return True
    return category in (VISA_INVITATION_EXEMPT if stage == 'invitation' else VISA_ISSUE_EXEMPT)


PRIVILEGED_ID = ('герои СССР и Соц. Труда', 'полные кавалеры орденов Славы и Трудовой Славы, Алтын Қыран, Отан, Халық қаһарманы, Қазақстанның Еңбек Ері', 'многодетные матери (Мать-героиня, Алтын алқа, Күмiс алқа)',
                 'ветераны ВОВ и приравненные', 'престарелые в медико-социальных учреждениях, дети-сироты на полном гособеспечении', 'пострадавшие от Чернобыля')


def other_exempt(case: str, category: Optional[str] = None, high_demand_plate: bool = False) -> bool:
    """НК ст. 671: освобождение при прочих действиях: 1) гражданский иск в уголовном деле (case='civil_in_criminal'); 2) апостиль на документах через дипломатические представительства и консульства ('apostille_via_embassy');
    3) повторные свидетельства о регистрации актов гражданского состояния, граждане через загранучреждения ('repeat_civil_certificate_via_embassy');
    4) паспорта, удостоверения личности, виды на жительство, удостоверения лица без гражданства ('id_docs'): категории PRIVILEGED_ID (все шесть);
    5) государственный регистрационный номер на автомобиль, прицеп, мототранспорт ('plate'): герои и кавалеры орденов, ветераны, чернобыльцы без номеров повышенного спроса (high_demand_plate)."""
    if case in ('civil_in_criminal', 'apostille_via_embassy', 'repeat_civil_certificate_via_embassy'):
        return True
    if case == 'id_docs':
        return category in PRIVILEGED_ID
    if case == 'plate':
        return (not high_demand_plate) and category in (PRIVILEGED_ID[0], PRIVILEGED_ID[1], PRIVILEGED_ID[3], PRIVILEGED_ID[5])
    return False


def due_moment(kind: str) -> str:
    """НК ст. 672 п. 1: срок уплаты: суды (пп. 1) до подачи иска, заявления, жалобы, судебного приказа, кроме ст. 135, дел по ч. 3 ст. 106 ГПК и выдачи копий документов судом;
    пп. 2): до выдачи паспортов, удостоверений, вида на жительство, проездного документа, удостоверения охотника, разрешений на оружие и пиротехнику, регистрации оружия, по делам о гражданстве, выезду и въезду;
    пп. 3): до выдачи водительских, тракториста-машиниста, свидетельств о регистрации ТС и прицепов, знаков и дубликата; пп. 4): апостиль до проставления."""
    return {'court': 'до подачи иска, заявления, жалобы или заявления о судебном приказе', 'documents': 'до выдачи документа',
            'vehicle': 'до выдачи документов и знаков', 'apostille': 'до проставления апостиля'}[kind]


def cash_remittance_days(daily_cash: float, mrp: float = MRP) -> int:
    """НК ст. 672 п. 4: наличные суммы пошлины сдаются в банк не позднее следующего операционного дня; если ежедневные поступления менее 10-кратного МРП, один раз в три операционных дня.
    Возвращает число операционных дней."""
    return 3 if daily_cash < 10 * mrp else 1


# --- консульский сбор, ст. 673-678 ---
CONSULAR_OBJECTS = 18     # ст. 675: перечень консульских действий пп. 1)-18)


def consular_payer(foreign_person: bool, kz_person_in_interest: bool) -> bool:
    """НК ст. 674: плательщики: иностранные граждане, лица без гражданства, иностранные юрлица-нерезиденты, физические и юридические лица РК, в интересах которых совершаются консульские действия ст. 675."""
    return bool(foreign_person or kz_person_in_interest)


def consular_exempt(case: str) -> bool:
    """НК ст. 677: консульский сбор не взимается по пп. 1)-13): 1) в случаях ст. 667-671; 2) лица государств с договором о взаимном отказе; 3) истребование документов по договору о правовой помощи;
    4) ноты о визах для членов делегаций РК, депутатов Курултая, госслужащих с дипломатическим, служебным или национальным паспортом по служебным делам, членов семей и близких родственников персонала загранучреждений;
    5) визовая поддержка по перечню; 6) выдача виз по перечню; 7) повторные визы при ошибке сотрудников консульства и МИД; 8) свидетельство на возвращение и справки при утрате документов и денег;
    9) свидетельства о смерти и справки при отправке гробов и урн; 10) истребование по ходатайству иностранных представительств по взаимности; 11) легализация документов граждан РК через загранучреждения;
    12) легализация по взаимности; 13) постановка и снятие с консульского учёта и дети, переданные на усыновление иностранцам. case: номер подпункта строкой '1'..'13'."""
    return case in tuple(str(i) for i in range(1, 14))


def consular_fee_tenge(rate_usd: Optional[float], nbk_rate: float) -> float:
    """НК ст. 678 п. 3: сбор на территории РК, ставка которого установлена в долларах США, платится в тенге по официальному курсу Нацбанка на день уплаты. Ставки консульского сбора
    Кодекс не содержит: ст. 676 поручает МИД их утвердить (NEED_SOURCES.md)."""
    if rate_usd is None:
        raise ValueError('ставку утверждает МИД (ст. 676), в кодексе её нет')
    return rate_usd * nbk_rate


def consular_refund_allowed() -> bool:
    """НК ст. 678 п. 7: уплаченные суммы консульских сборов возврату не подлежат."""
    return False


def consular_paid_before_action(paid: bool) -> bool:
    """НК ст. 678 п. 1, 2: сбор уплачивается до совершения консульских действий; представительства совершают действия после уплаты."""
    return bool(paid)


def consular_remit_deadline_day() -> int:
    """НК ст. 678 п. 6 часть четвёртая: сборы с иностранного счёта переводятся на валютный счёт МИД ежемесячно не позднее 10 числа месяца, следующего за отчётным."""
    return 10
