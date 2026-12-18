"""Государственная пошлина: общие положения, суды, визы и документы (НК ст. 662-666, глава 71). Текст в sources - редакция с изменениями Закона от 11.06.2026 № 308-VIII (вводится с 01.07.2026)."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP = 4325.0     # на дату уплаты; 2026 год: sources/budget2026_rus.txt, ст. 7 пп. 4)
COURT_PROPERTY = {'individual': (0.01, 10_000), 'entity': (0.03, 20_000)}     # ст. 665 п. 1 пп. 1): доля иска, предел в МРП
TAX_NOTICE = {'ip_or_farm': (0.001, 500), 'entity': (0.01, 20_000)}           # пп. 4)
FIXED_MRP = {'complaint_individual': 0.3, 'complaint_entity': 5, 'divorce': 0.3, 'non_property': 0.5, 'special_proceedings': 0.5, 'enforcement_duplicate_or_foreign': 5,
             'bankruptcy_entity': 0.5, 'solvency_restoration': 0.3}
COPY_FEE_MRP = (0.1, 0.03)       # пп. 12): 0,1 за документ и 0,03 за страницу
VISA_MRP = {'exit': 0.5, 'entry_exit': 7, 'multi_entry_exit': 30, 'leave_for_permanent': 1, 'invitation_per_person': 0.5, 'citizenship': 1, 'permanent_residence_permit': 4}   # ст. 666


def payer_of_fee(person_applying: bool, entity_assigned_to_division: bool = False) -> str:
    """НК ст. 663: плательщики - лица, обращающиеся за юридически значимыми действиями; юридическое лицо вправе своим решением возложить уплату на своё структурное подразделение при действиях в интересах такого подразделения."""
    return 'структурное подразделение' if entity_assigned_to_division else ('обратившееся лицо' if person_applying else '')


def info_report_deadline(year: int, quarter: int, reading_64: str = 'B') -> date:
    """НК ст. 662 п. 2: уполномоченные органы и должностные лица ежеквартально не позднее 20 числа месяца, следующего за кварталом, представляют налоговому органу информацию о плательщиках и исчисленных суммах пошлины.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = 3 * quarter + 1
    return shift_64(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 20), reading_64)


def rate_basis(rate_in_mrp: bool = True) -> str:
    """НК ст. 664 п. 2: ставки определяются в размере, кратном МРП на дату уплаты, или в процентах от суммы иска, если иное не установлено ст. 665."""
    return 'МРП на дату уплаты' if rate_in_mrp else 'процент от суммы иска'


def property_claim_fee(amount: float, party: str, mrp: float = MRP) -> float:
    """НК ст. 665 п. 1 пп. 1): иск имущественного характера: физические лица 1% суммы иска, не более 10 000 МРП; юридические лица 3%, не более 20 000 МРП. Пример: юрлицо, иск 1 000 000 000 тг: 3% = 30 000 000,
    предел 20 000 x 4 325 = 86 500 000: пошлина 30 000 000."""
    share, cap = COURT_PROPERTY[party]
    return min(amount * share, cap * mrp)


def tax_notice_claim_fee(disputed_amount: float, party: str, mrp: float = MRP) -> float:
    """НК ст. 665 п. 1 пп. 4): административный иск об оспаривании уведомления по акту проверки: ИП и КХ - 0,1% оспариваемой суммы (налоги, таможенные платежи, пени), не более 500 МРП; юрлица - 1%, не более
    20 000 МРП. Пример: ИП оспаривает 100 000 000: 100 000 (предел 500 МРП = 2 162 500); юрлицо оспаривает 100 000 000: 1 000 000."""
    share, cap = TAX_NOTICE[party]
    return min(disputed_amount * share, cap * mrp)


def court_fee(kind: str, amount: float = 0.0, party: str = 'individual', mrp: float = MRP, pages: int = 0, documents: int = 0, base_fee: Optional[float] = None) -> float:
    """НК ст. 665 п. 1: ставки пошлины в судах: имущественный иск пп. 1), оспаривание уведомления пп. 4), фиксированные в МРП пп. 2), 3), 5), 7), 8), 11), 13), 14); арбитраж пп. 9): 50% от пошлины по иску (base_fee);
    судебный приказ пп. 10): 50% от пп. 1); копии пп. 12): 0,1 МРП за документ и 0,03 МРП за страницу; моральный вред физлица пп. 15): 1% иска; убытки юрлица от порочащих сведений пп. 16): 3% иска."""
    if kind == 'property':
        return property_claim_fee(amount, party, mrp)
    if kind == 'tax_notice':
        return tax_notice_claim_fee(amount, 'ip_or_farm' if party == 'ip_or_farm' else 'entity', mrp)
    if kind in FIXED_MRP:
        return FIXED_MRP[kind] * mrp
    if kind == 'arbitration_annulment':
        return 0.5 * (base_fee or 0.0)
    if kind == 'court_order':
        return 0.5 * property_claim_fee(amount, party, mrp)
    if kind == 'copies':
        return (COPY_FEE_MRP[0] * documents + COPY_FEE_MRP[1] * pages) * mrp
    if kind == 'moral_damage_individual':
        return 0.01 * amount
    if kind == 'defamation_losses_entity':
        return 0.03 * amount
    raise ValueError(kind)


def cassation_fee(fee_in_first_instance: float) -> float:
    """НК ст. 665 п. 3: кассационные жалобы по вопросам арбитража, исполнительных листов на решения арбитража и иностранных судов и по решениям судов по спорам имущественного и неимущественного характера: 50% от
    соответствующей ставки пункта 1 для субъекта обращения."""
    return 0.5 * fee_in_first_instance


def combined_claim_fee(property_part: float, party: str, non_property_kind: str = 'non_property', mrp: float = MRP) -> float:
    """НК ст. 665 п. 4: иски, содержащие одновременно требования имущественного и неимущественного характера: взимаются одновременно пошлина для имущественных и для неимущественных исков. Пример: 10 000 000
    имущественная часть (юрлицо) и неимущественная часть: 300 000 + 0,5 x 4 325 = 302 162,5."""
    return property_claim_fee(property_part, party, mrp) + FIXED_MRP[non_property_kind] * mrp


def visa_and_documents_fee(kind: str, persons: int = 1, mrp: float = MRP) -> float:
    """НК ст. 666: визы (выезд 0,5 МРП; въезд и выезд 7; многократная 30), документы на выезд на ПМЖ 1 МРП, приглашения 0,5 МРП за каждого приглашаемого, документы о гражданстве 1 МРП, разрешение на постоянное
    проживание 4 МРП."""
    return VISA_MRP[kind] * mrp * (persons if kind == 'invitation_per_person' else 1)


OBJECTS = ('court', 'notary', 'leave_for_permanent_residence', 'invitations', 'visas', 'citizenship', 'hunter_card', 'identity_documents', 'weapon_permits', 'weapon_import_export_conclusions',
           'weapon_registration', 'apostille', 'driver_licences_and_vehicle_certificates', 'plates', 'pyrotechnics_permits', 'permanent_residence_permit')


# Значения переключателей (иное значение: ValueError, чтобы опечатка в виде изъятия не превращала его в объект и наоборот).
NON_OBJECT_ACTIONS = ('other', 'civil_registry')   # действия, не названные в ст. 664 п. 1 (перечень закрытый): не объект
ID_DOCUMENTS = ('refugee_card', 'citizen_id', 'passport', 'residence', 'stateless_id', 'travel_document', 'other')   # пп. 8)
WEAPON_KINDS = ('cold_hunting', 'signal', 'mechanical_sprayer', 'aerosol_irritant', 'pneumatic', 'rifle', 'smoothbore', 'civil', 'service', 'other')   # пп. 11)
PLATE_VEHICLES = ('car', 'motorcycle', 'truck', 'bus', 'trailer', 'tractor', 'other')   # пп. 14)
CONSTITUTIONAL_COURT_UNTIL = date(2026, 7, 1)   # пп. 1) в редакции до Закона от 11.06.2026 № 308-VIII (сноска ст. 664, sources/nk/st_0664.txt строка 20)


def is_fee_object(action: str, *, document: str | None = None, first_issue: bool = False, expired_replacement: bool = False, weapon_kind: str | None = None,
                  muzzle_energy_j: float | None = None, caliber_mm: float | None = None, plate_vehicle: str | None = None, plate_stored_within_term: bool = False,
                  constitutional_court_appeal: bool = False, filing_date: date | None = None) -> bool:
    """НК ст. 664 п. 1 пп. 1)-16): объекты взимания: иски и заявления в суд; нотариальные действия; документы на выезд на ПМЖ; приглашения; визы; гражданство; удостоверение охотника; документы, удостоверяющие личность
    (кроме удостоверения беженца и первой выдачи и по истечении срока удостоверения личности гражданина РК); разрешения на оружие и заключения о ввозе и вывозе; регистрация оружия (кроме холодного охотничьего,
    сигнального, механических распылителей, пневматического до 7,5 Дж и 4,5 мм); апостиль; водительские удостоверения и свидетельства о регистрации ТС; номерные знаки (кроме хранившихся в пределах срока);
    пиротехника; разрешение на ПМЖ.
    Исключения условиями: пп. 8) 'identity_documents': document 'refugee_card' (удостоверение беженца) не объект; document 'citizen_id' при first_issue (впервые) или expired_replacement (по истечении срока)
    не объект; пп. 11) 'weapon_registration': weapon_kind 'cold_hunting', 'signal', 'mechanical_sprayer', 'aerosol_irritant' не объект; 'pneumatic' с энергией не более 7,5 Дж и калибром до 4,5 мм
    включительно не объект; пп. 14) 'plates': номерные знаки на автомобиль (plate_vehicle 'car'), находившиеся на хранении в пределах срока (plate_stored_within_term), не объект.
    action вне OBJECTS и NON_OBJECT_ACTIONS, document вне ID_DOCUMENTS, weapon_kind вне WEAPON_KINDS, plate_vehicle вне PLATE_VEHICLES: ValueError.
    пп. 1) 'court' с constitutional_court_appeal=True (обращение гражданина в Конституционный Суд): объект только при подаче до 01.07.2026 (filing_date;
    редакция пп. 1) до Закона от 11.06.2026 № 308-VIII, sources/versions/nk_2025-07-18_rus.txt строка 14541 «с подаваемых в Конституционный Суд
    Республики Казахстан обращений граждан»; в действующем тексте sources/nk/st_0664.txt строка 3 этих слов нет); filing_date=None: действующая редакция, не объект."""
    if action not in OBJECTS:
        if action in NON_OBJECT_ACTIONS:
            return False
        raise ValueError(f'action {action!r}: допустимы {OBJECTS + NON_OBJECT_ACTIONS}')
    for name, value, allowed in (('document', document, ID_DOCUMENTS), ('weapon_kind', weapon_kind, WEAPON_KINDS), ('plate_vehicle', plate_vehicle, PLATE_VEHICLES)):
        if value is not None and value not in allowed:
            raise ValueError(f'{name} {value!r}: допустимы {allowed}')
    if action == 'court' and constitutional_court_appeal:
        return filing_date is not None and filing_date < CONSTITUTIONAL_COURT_UNTIL
    if action == 'identity_documents':
        if document == 'refugee_card':
            return False
        if document == 'citizen_id' and (first_issue or expired_replacement):
            return False
    if action == 'weapon_registration':
        if weapon_kind in ('cold_hunting', 'signal', 'mechanical_sprayer', 'aerosol_irritant'):
            return False
        if weapon_kind == 'pneumatic' and muzzle_energy_j is not None and caliber_mm is not None and muzzle_energy_j <= 7.5 and caliber_mm <= 4.5:
            return False
    if action == 'plates' and plate_vehicle == 'car' and plate_stored_within_term:
        return False
    return True
