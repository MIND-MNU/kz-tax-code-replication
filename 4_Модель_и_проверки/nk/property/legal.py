"""Налог на имущество юридических лиц и ИП (НК ст. 588-596, глава 66). Деньги: тенге."""
from datetime import date, timedelta

MRP_2026 = 4325
RATE_GENERAL = 0.015      # НК ст. 592 п. 1
RATE_HALF = 0.005         # НК ст. 592 п. 2
RATE_LOW = 0.001          # НК ст. 592 п. 3
RATE_ZERO = 0.0           # НК ст. 592 п. 5
AGRI_REDUCTION = 0.70     # НК ст. 593 п. 1 ч. 2
CURRENT_PAYMENTS_MRP = 300          # НК ст. 596 п. 1
CURRENT_DATES = ((2, 25), (5, 25), (8, 25), (11, 25))       # НК ст. 593 п. 6
CONCESSION_EXEMPT_MRP = 50_000_000  # НК ст. 590 п. 3 пп. 8)
LOW_RATE_KINDS = ('nko', 'social_sphere', 'disabled_org', 'library', 'reservoir', 'irrigation', 'drinking_water', 'airfield_strip', 'tech_park', 'expo')
HALF_RATE_KINDS = ('ip', 'simplified_declaration_legal', 'social_entrepreneur')
ZERO_RATE_KINDS = ('social_sphere_p2_9', 'sez', 'investment_agreement', 'oda_operator', 'sez_management')
NO_RENT_PENALTY = ('nko', 'social_sphere', 'disabled_org', 'expo')       # НК ст. 592 п. 4: пп. 1), 2), 3), 10) остаются по 0,1 при передаче в пользование


# --- Плательщики (ст. 588, 589) ---

def is_payer(kind: str, right: str = 'owner', leases_out: bool = False, used_in_own_farm_production: bool = False) -> bool:
    """НК ст. 588 п. 1: юрлица (собственность, хозяйственное ведение, оперативное управление), ИП (только собственность), концессионер (владение, пользование
    объектом концессии). п. 3: не плательщики: КФХ-спецрежим по объектам, используемым непосредственно в производстве, хранении и переработке собственной
    сельхозпродукции (прочие объекты облагаются); госучреждения и госучебные заведения среднего образования; госпредприятия исправительных учреждений и
    религиозные объединения (они плательщики по объектам, переданным в пользование, доверительное управление, аренду); недропользователи по сложным
    углеводородным проектам (кроме газовых проектов на суше) в рамках контрактной деятельности (ст. 588 п. 3 пп. 5), ст. 591 п. 8: nk/subsoil).
    kind: 'legal', 'ip', 'concessionaire', 'kfh_ip', 'state_institution', 'prison_enterprise', 'religious', 'subsoil_complex'."""
    if kind == 'kfh_ip':
        return not used_in_own_farm_production and right == 'owner'
    if kind in ('state_institution', 'subsoil_complex'):
        return False
    if kind in ('prison_enterprise', 'religious'):
        return leases_out
    if kind == 'ip':
        return right == 'owner'
    if kind == 'concessionaire':
        return right in ('possession', 'use')
    return right in ('owner', 'economic_mgmt', 'operational_mgmt')


def payer_in_case(case: str, contract_other_payer: bool = False, electric_grid_exception: bool = False, *, trust_started: bool = True,
                  joint_agreed: bool = True, finance_rent_compliant: bool = True, unregistered_basis: bool = True,
                  registration_required: bool = True) -> str:
    """НК ст. 589: п. 1 доверительное управление госучреждения: по ст. 67; п. 2 общая долевая: каждый; п. 3 общая совместная: один по согласованию;
    п. 4 финансовая аренда (по МСФО): арендодатель, финансовый лизинг: лизингополучатель; п. 5 ПИФ: управляющая компания; п. 6 нет госрегистрации:
    фактический владелец и пользователь. case: 'trust_state', 'shared', 'joint', 'finance_rent', 'finance_lease', 'pif', 'unregistered'.
    Ж2-13 п. 1, НК ст. 67 п. 1: доверительный управляющий исполняет обязательства, если иное не установлено договором или актом об учреждении доверительного управления (contract_other_payer: плательщик по общим правилам,
    'by_general_rules'); исключение: электрические сети на праве хозяйственного ведения или оперативного управления государственных юрлиц, переданные в доверительное управление или безвозмездное пользование
    энергопередающим организациям (electric_grid_exception=True): плательщик по общим правилам.
    p33: ст. 67 п. 2 (sources/nk/st_0067.txt:3-5): управляющий исполняет обязательства с даты госрегистрации права доверительного управления (если она требуется)
    или с даты договора (акта); до неё trust_started=False: 'by_general_rules'. ст. 589 п. 3 (sources/nk/st_0589.txt:4): один собственник платит «по согласованию
    между ними»; joint_agreed=False (согласования нет): плательщик каждый собственник по ст. 588 п. 1, 'each_owner' (вариант Б Р3.5-19). п. 4 (st_0589.txt:5): арендодатель
    платит по финансовой аренде, «соответствующей» МСФО или законодательству о бухучёте; finance_rent_compliant=False: 'by_general_rules'. п. 6 (st_0589.txt:8-10):
    здания, сооружения, «подлежащие такой регистрации» (registration_required), владение на основании акта приёмки (новые объекты) или сделки, иного законного
    основания (unregistered_basis); иначе 'by_general_rules'."""
    if case == 'trust_state':
        if not trust_started:
            return 'by_general_rules'
        return 'by_general_rules' if (contract_other_payer or electric_grid_exception) else 'manager'
    if case == 'joint' and not joint_agreed:
        return 'each_owner'
    if case == 'finance_rent' and not finance_rent_compliant:
        return 'by_general_rules'
    if case == 'unregistered' and not (unregistered_basis and registration_required):
        return 'by_general_rules'
    return {'shared': 'each_owner', 'joint': 'one_by_agreement', 'finance_rent': 'lessor',
            'finance_lease': 'lessee', 'pif': 'management_company', 'unregistered': 'actual_user'}[case]


# --- Объект (ст. 590) ---

IS_OBJECT_KINDS = ('building', 'structure', 'other', 'art316_asset')

def is_object(has_accounting: bool, kind: str, *, conserved=False, state_road=False, unfinished=False, unfinished_exception=False, metro=False,
              islamic_company=False, business_physical=False, concession_availability_over_limit=False, nuclear_zone=False,
              land=False, concession_value: float | None = None, concession_special_significance: bool = False, mrp: float = 4325,
              fixed_asset: bool = True, in_kz: bool = True) -> bool:
    """НК ст. 590: п. 1 объект ИП с бухучётом и юрлиц: здания и сооружения (основные средства и инвестиции в недвижимость), долгосрочная аренда жилища с правом
    выкупа, объекты концессии, активы ст. 316, имущество, перешедшее банкам в результате обращения взыскания, незарегистрированные здания ст. 589 п. 6, объекты
    финансовой аренды (дебиторская задолженность); п. 2: ИП без бухучёта: здания и сооружения - основные средства (пп. 9) ст. 218);
    п. 3: не объекты: земля, консервация, госавтодороги, незавершённое строительство (кроме п. 6 ст. 589 и пп. 4) п. 1), метро, имущество исламской компании,
    жильё физлиц в предпринимательской деятельности (ст. 600, 603, 604), концессия с платой за доступность свыше 50 000 000 МРП, зона ядерной безопасности.
    Здесь kind: 'building' | 'structure' | 'other' (прочее не объект).
    Пп. 8) п. 3 (Б2-9): концессия не объект, только если плата за доступность по проекту особой значимости (concession_special_significance) и стоимость объектов
    концессии (concession_value) больше CONCESSION_EXEMPT_MRP x МРП на 1 января (50 000 000 x 4 325 = 216 250 000 000 тг в 2026); флаг concession_availability_over_limit оставлен
    для совместимости. Пример: стоимость 216 250 000 001 тг при проекте особой значимости: не объект; ровно 216 250 000 000: объект.
    p33: kind 'art316_asset': активы ст. 316 (п. 1 пп. 4), sources/nk/st_0590.txt:6) объект при любом виде, в том числе незавершённые (п. 3 пп. 4)),
    но только у лиц с бухучётом (п. 2, st_0590.txt:10: у ИП без бухучёта только здания и сооружения - основные средства); kind вне
    IS_OBJECT_KINDS: ValueError. fixed_asset=False: здание (сооружение) не учитывается в составе основных средств, инвестиций в недвижимость
    (п. 1 пп. 1)) и не относится к пп. 2), 3), 5)-7) п. 1 (например, запасы, построено для продажи; у ИП без бухучёта не основное средство
    по ст. 218 пп. 9)): не объект. in_kz=False: находится не на территории РК (п. 1, 2 «находящиеся на территории Республики Казахстан»): не объект."""
    if kind not in IS_OBJECT_KINDS:
        raise ValueError(f'kind {kind!r}: допустимо {IS_OBJECT_KINDS}')
    if concession_value is not None and concession_special_significance and concession_value > CONCESSION_EXEMPT_MRP * mrp:
        return False
    if land or conserved or state_road or metro or islamic_company or business_physical or concession_availability_over_limit or nuclear_zone:
        return False
    if not in_kz:
        return False        # НК ст. 590 п. 1, 2: объекты, находящиеся на территории РК
    if kind == 'art316_asset':
        return bool(has_accounting)     # НК ст. 590 п. 1 пп. 4), п. 3 пп. 4) (незавершённые тоже объект); п. 2: не у ИП без бухучёта
    if unfinished and not unfinished_exception:
        return False
    if not fixed_asset:
        return False        # НК ст. 590 п. 1 пп. 1) (основные средства, инвестиции в недвижимость), п. 2 (ст. 218 пп. 9))
    return kind in ('building', 'structure')


# --- База (ст. 591) ---

NKO_EXCLUDED_FORMS = ('ao', 'institution', 'consumer_coop', 'religious')     # НК ст. 592 п. 3 пп. 1)


def average_annual_value(values_13: list[float], excluded_obligations_13: list[float] | None = None, excluded_networks_13: list[float] | None = None) -> float:
    """НК ст. 591 п. 3, 4: одна тринадцатая суммы балансовых стоимостей на 1 число каждого месяца налогового периода (12 значений) и на 1 число месяца
    следующего периода, то есть на 1 января следующего года (13-е значение). Тот же порядок для дебиторской задолженности (п. 4).
    Б2-12: excluded_obligations_13 (ст. 591 п. 3 ч. 2, 3): оценка обязательств по демонтажу и удалению объектов (контракт на недропользование), ликвидационному фонду полигонов
    захоронения отходов и ликвидации магистрального трубопровода при отдельном учёте не включается в балансовую стоимость (вычитается по тем же 13 датам).
    Пример: стоимость 100 000 000 на все даты, оценка обязательства 8 000 000: база 92 000 000.
    p33, ст. 591 п. 3 ч. 4 (sources/nk/st_0591.txt:8): excluded_networks_13: стоимость электрических сетей энергопередающей организации, бесхозяйных или
    безвозмездно полученных, на те из 13 дат, когда налог по ним ещё не учтён в тарифной смете (иначе 0); вычитается (условия: network_in_base).
    Пример: 30 000 000 на все даты, сети 10 000 000: 20 000 000."""
    if len(values_13) != 13:
        raise ValueError('нужно 13 значений: 1 числа 12 месяцев и 1 января следующего года')
    if excluded_obligations_13 is not None:
        if len(excluded_obligations_13) != 13:
            raise ValueError('нужно 13 значений оценки обязательств')
        values_13 = [v - e for v, e in zip(values_13, excluded_obligations_13)]
    if excluded_networks_13 is not None:
        if len(excluded_networks_13) != 13:
            raise ValueError('нужно 13 значений стоимости сетей')
        values_13 = [v - e for v, e in zip(values_13, excluded_networks_13)]
    return sum(values_13) / 13


def base_receivable(values_13: list[float]) -> float:
    """НК ст. 591 п. 2: по объектам пп. 2), 7) п. 1 ст. 590 (аренда жилища с выкупом, финансовая аренда) база: среднегодовая дебиторская задолженность."""
    return average_annual_value(values_13)


def base_leased_share(base: float, share_leased: float) -> float:
    """НК ст. 591 п. 5: для религиозных объединений и госпредприятий исправительных учреждений база по доле объектов, переданной в пользование, управление, аренду."""
    return base * share_leased


LESSOR_KINDS = ('religious', 'prison_enterprise', 'other')


def leased_share(area_leased: float, area_total: float, value_leased: float, value_total: float, reading: str = 'area', *,
                 lessor_kind: str = 'religious', leased_dates_13: int = 13) -> float:
    """НК ст. 591 п. 5: «доля объектов, переданных в пользование, доверительное управление или аренду» не определена (развилка Р3.5-17, находка Н3.5-55).
    reading='area' (вариант А): доля по площади, как для земли в ст. 585 п. 2 («удельного веса площади»); reading='value' (вариант Б): доля по балансовой стоимости переданной части.
    p33: lessor_kind: п. 5 только для лиц ст. 588 п. 3 пп. 3), 4) (sources/nk/st_0591.txt:10): 'religious', 'prison_enterprise'; 'other' (иное юрлицо, плательщик по
    ст. 588 п. 1 со всего объекта): 1,0; иное значение: ValueError. leased_dates_13: на скольких из 13 дат среднегодовой стоимости (ст. 591 п. 3 ч. 1) объект был
    передан: передача с 1 июля: 7 (1 июля ... 1 декабря и 1 января следующего года), доля x 7/13."""
    if reading not in ('area', 'value'):
        raise ValueError(reading)
    if lessor_kind not in LESSOR_KINDS:
        raise ValueError(f'lessor_kind {lessor_kind!r}: допустимо {LESSOR_KINDS}')
    if lessor_kind == 'other':
        return 1.0
    if not 0 <= leased_dates_13 <= 13:
        raise ValueError('leased_dates_13 от 0 до 13')
    share = area_leased / area_total if reading == 'area' else value_leased / value_total
    return share * leased_dates_13 / 13


def network_in_base(networks_value: float, tax_covered_share: float, reading: str = 'whole', *, energy_transmission_org: bool = True,
                    electric: bool = True, covered_from_month: int | None = None, per_power_law: bool = True) -> float:
    """НК ст. 591 п. 3 ч. 4: стоимость безвозмездно полученных или бесхозяйных электросетей «не включается в налоговую базу до учета суммы налога на имущество
    по таким сетям в тарифной смете» (развилка Р3.5-18, находка Н3.5-54). tax_covered_share: доля налога по сетям, уже учтённая в тарифной смете (0..1).
    reading='whole' (вариант А): сети исключены целиком, пока налог не учтён полностью; reading='part' (вариант Б): в базу входит доля стоимости, равная учтённой доле налога.
    p33 (sources/nk/st_0591.txt:8): исключение только если «энергопередающая организация» (energy_transmission_org) принимает «электрические сети» (electric);
    иначе сети в базе целиком. covered_from_month: налог учтён в смете с 1 числа месяца m: сети в балансовой стоимости на 14 - m датах из 13 (п. 3 ч. 1):
    500 000 000 с 1 июля: 500 000 000 x 7/13 = 269 230 769,23. per_power_law=False: налог включён не в порядке п. 8 ст. 13-1 Закона «Об электроэнергетике»
    (закона в sources нет, факт задаёт вызывающий): учёта нет, сети вне базы."""
    if reading not in ('whole', 'part'):
        raise ValueError(reading)
    if not (energy_transmission_org and electric):
        return networks_value
    if not per_power_law:
        return 0.0
    if reading == 'whole':
        v = networks_value if tax_covered_share >= 1 else 0.0
    else:
        v = networks_value * min(max(tax_covered_share, 0.0), 1.0)
    if covered_from_month is not None:
        if not 1 <= covered_from_month <= 12:
            raise ValueError('covered_from_month от 1 до 12')
        v = v * (14 - covered_from_month) / 13      # НК ст. 591 п. 3 ч. 1: даты 1 числа месяцев m..12 и 1 января следующего года
    return v


def base_ip_no_accounting(first_three_years: bool, cost: float | None, market_value: float | None, acquired_without_docs: bool = False) -> float:
    """НК ст. 591 п. 6: ИП без бухучёта: первые три года после признания: затраты (приобретение, строительство, монтаж, реконструкция, модернизация);
    далее: рыночная стоимость (оценка не реже раза в три года по состоянию на 1 января); нет документов или безвозмездное получение: рыночная стоимость на
    дату возникновения права (или признания плательщиком по п. 6 ст. 589)."""
    if acquired_without_docs or cost is None:
        return market_value
    return cost if first_three_years else market_value


def base_trust(avg_value_from_trustee: float | None, handover_act_value: float) -> float:
    """НК ст. 591 п. 7: доверительное управление: среднегодовая балансовая стоимость у управляющего или переданная госучреждением до 1 февраля; нет данных: стоимость по акту приёма-передачи."""
    return avg_value_from_trustee if avg_value_from_trustee is not None else handover_act_value


def base_subsoil_minus_contract(avg_value_total: float, avg_value_contract: float) -> float:
    """НК ст. 591 п. 8: недропользователь по сложным углеводородным проектам: база за вычетом доли стоимости, приходящейся на контракт."""
    return avg_value_total - avg_value_contract


def base_elec_networks(avg_value: float, in_tariff_estimate: bool, ownerless_or_free: bool, *, energy_transmission_org: bool = True, electric: bool = True,
                       covered_share: float | None = None, reading: str = 'whole', covered_from_month: int | None = None,
                       excluded_obligations: float = 0.0) -> float:
    """НК ст. 591 п. 3 ч. 4: электрические сети, принятые на баланс как бесхозяйные или безвозмездно: стоимость не включается в базу до учёта налога в тарифной смете.
    Частный случай network_in_base (вариант А Р3.5-18, доля учёта 0 или 1); порядок учёта задаёт п. 8 ст. 13-1 Закона «Об электроэнергетике», его текста в sources нет (NEED_SOURCES.md).
    p33: условия и переключатели network_in_base прокинуты (energy_transmission_org, electric, covered_share вместо булева признака, reading Р3.5-18,
    covered_from_month); excluded_obligations: среднегодовая оценка обязательств п. 3 ч. 2, 3 (демонтаж, ликвидационный фонд полигонов, ликвидация магистрального
    трубопровода при отдельном учёте; считается average_annual_value(excluded_obligations_13)) вычитается: 1 000 000 - 200 000 = 800 000."""
    # вариант А Р3.5-18 (network_in_base, reading='whole'): сети исключены целиком, пока налог не учтён полностью; булев признак = доля учёта 1 или 0
    value = avg_value - excluded_obligations       # НК ст. 591 п. 3 ч. 2, 3
    if not ownerless_or_free:
        return value
    share = covered_share if covered_share is not None else (1.0 if in_tariff_estimate else 0.0)
    return network_in_base(value, share, reading, energy_transmission_org=energy_transmission_org, electric=electric,
                           covered_from_month=covered_from_month)


# --- Ставки (ст. 592) ---

RATE_KINDS = HALF_RATE_KINDS + LOW_RATE_KINDS + ZERO_RATE_KINDS
OBJECT_RATE_KINDS = ('reservoir', 'irrigation', 'drinking_water', 'airfield_strip', 'tech_park', 'sez', 'sez_management')   # ставка «по объектам»


def rate(kinds: set[str], leases_out: bool = False, housing_program_602: bool = False, nko_legal_form: str | None = None, p7_reading: str = 'A', *,
         object_qualifies: bool = True, state_owned: bool = True, budget_funded: bool = True, irrigation_for_agri: bool = True,
         city: str | None = None, tech_park_created_under_law: bool = True, tech_park_institute_share: float = 1.0, year: int = 2026,
         expo_state_100: bool = True, library_main_activity: bool = True, housing_list_member: bool = True,
         object_value: float | None = None) -> float | None:
    """НК ст. 592. Базовая ставка 1,5% (п. 1); 0,5%: ИП, юрлица на упрощённой декларации, субъекты социального предпринимательства (п. 2);
    0,1% по перечню п. 3; 0% по перечню п. 5; п. 4: по переданным в пользование, управление, аренду объектам плательщики по п. 3 (кроме пп. 1), 2), 3), 10)) платят
    1,5%; п. 7: при совпадении нескольких положений п. 2, 3, 4, 5 для субъекта социального предпринимательства применяется одна из наименьших ставок;
    п. 6: перечневые юрлица по жилью долгосрочной аренды: ставки ст. 602 (шкала, без стоимости объекта возвращаем None).
    Б2-12: nko_legal_form: НКО по п. 3 пп. 1) только не в форме АО, учреждения, потребительского кооператива, религиозного объединения (иначе признак 'nko' отбрасывается).
    Развилка Р2-7 (p7_reading): 'A' (по умолчанию): минимум из совпавших ставок для всех; 'B': минимум только для субъекта социального предпринимательства, иначе первая подходящая
    ставка по порядку пунктов (п. 2, 3, 5). Пример: юрлицо на упрощёнке и 'library': A 0,1%, B 0,5% (п. 2 раньше п. 3).
    p33 (sources/nk/st_0592.txt): признак вне RATE_KINDS: ValueError. п. 3 «Юридические лица, указанные ниже» (строка 7): при 'ip' признаки п. 3 отбрасываются (ИП 0,5%).
    Условия подпунктов п. 3 и п. 5 (по умолчанию выполнены, прежний результат): object_qualifies=False: объект не тот, по которому дана ставка «по объектам»
    (пп. 5)-9) п. 3: не водохранилище (гидроузел), не гидромелиоративное сооружение, не питьевое водоснабжение, не ВПП (терминал), не объект основного вида деятельности
    технопарка; п. 5 пп. 2): не используется в приоритетной деятельности СЭЗ; пп. 5): не для обслуживания зоны), признаки OBJECT_RATE_KINDS отбрасываются;
    пп. 5): state_owned, budget_funded («находящимся в государственной собственности и финансируемым за счет средств бюджета»); пп. 6): irrigation_for_agri
    (орошение земель сельхозтоваропроизводителей и КФХ); пп. 8): city 'Астана' | 'Алматы' исключены (airfield_strip_rate); пп. 9): tech_park_created_under_law
    (Закон «О промышленной политике», в sources нет), tech_park_institute_share (50% и более у национального института, tech_park_conditions); пп. 10): year
    (действует до 01.01.2029, ст. 848 п. 2 пп. 3), expo_org_active), expo_state_100 (стопроцентное участие государства); пп. 4): library_main_activity
    (библиотечное обслуживание основной вид деятельности). п. 6 (строка 32): housing_list_member (юрлицо в перечне уполномоченного органа, перечень вне sources)
    и housing_program_602 (объект предоставлен участнику программы по договору долгосрочной аренды): при object_value ставка ст. 602 п. 1 эффективная,
    налог по шкале / стоимость (2 000 000: 0,05%; 4 000 000: 2 600 / 4 000 000 = 0,065%); без object_value None (одной ставки у шкалы нет)."""
    if p7_reading not in ('A', 'B'):
        raise ValueError(p7_reading)
    unknown = set(kinds) - set(RATE_KINDS)
    if unknown:
        raise ValueError(f'признаки {sorted(unknown)} вне перечня {RATE_KINDS}')
    if housing_program_602 and housing_list_member:
        # НК ст. 592 п. 6, ст. 593 п. 2, ст. 602 п. 1: шкала по стоимости каждого объекта
        if object_value is None:
            return None
        if object_value <= 0:
            raise ValueError('стоимость объекта должна быть положительной')
        from nk.property.individual import progressive_tax
        return progressive_tax(object_value) / object_value
    kinds = set(kinds)
    if nko_legal_form in NKO_EXCLUDED_FORMS:
        kinds -= {'nko'}
    if 'ip' in kinds:
        kinds -= set(LOW_RATE_KINDS)            # НК ст. 592 п. 3: ставку 0,1% исчисляют юридические лица, ИП платит по п. 2 пп. 1)
    if not (state_owned and budget_funded):
        kinds -= {'reservoir'}                  # п. 3 пп. 5)
    if not irrigation_for_agri:
        kinds -= {'irrigation'}                 # п. 3 пп. 6)
    if city is not None and airfield_strip_rate(city) == RATE_GENERAL:
        kinds -= {'airfield_strip'}             # п. 3 пп. 8): кроме Астаны и Алматы
    if not tech_park_conditions(tech_park_created_under_law, tech_park_institute_share, False):
        kinds -= {'tech_park'}                  # п. 3 пп. 9) ч. 2 (передача в аренду: ч. 3 и п. 4 дают 1,5% через leases_out)
    if not (expo_org_active(year) and expo_state_100):
        kinds -= {'expo'}                       # п. 3 пп. 10), ст. 848 п. 2 пп. 3)
    if not library_main_activity:
        kinds -= {'library'}                    # п. 3 пп. 4) «основным видом деятельности»
    if not object_qualifies:
        kinds -= set(OBJECT_RATE_KINDS)         # п. 3 пп. 5)-9), п. 5 пп. 2), 5): ставка только по названным объектам
    ordered = []                # порядок пунктов: п. 2, п. 3 (с п. 4), п. 5
    if kinds & set(HALF_RATE_KINDS):
        ordered.append(RATE_HALF)
    if kinds & set(LOW_RATE_KINDS):
        ordered.append(RATE_GENERAL if (leases_out and not (kinds & set(NO_RENT_PENALTY))) else RATE_LOW)
    if kinds & set(ZERO_RATE_KINDS):
        ordered.append(RATE_ZERO)
    if p7_reading == 'B' and 'social_entrepreneur' not in kinds:
        return ordered[0] if ordered else RATE_GENERAL
    cands = []
    if kinds & set(ZERO_RATE_KINDS):
        cands.append(RATE_ZERO)
    if kinds & set(LOW_RATE_KINDS):
        if leases_out and not (kinds & set(NO_RENT_PENALTY)):
            cands.append(RATE_GENERAL)
        else:
            cands.append(RATE_LOW)
    if kinds & set(HALF_RATE_KINDS):
        cands.append(RATE_HALF)
    if not cands:
        return RATE_GENERAL
    return min(cands)      # п. 7 прямо задаёт минимум только для субъекта социального предпринимательства; для остальных случаев совпадения норма молчит: Р2-7


def airfield_strip_rate(city: str) -> float:
    """НК ст. 592 п. 3 пп. 8): 0,1% по взлётно-посадочным полосам и терминалам, кроме Астаны и Алматы (там 1,5%)."""
    return RATE_GENERAL if city in ('Астана', 'Алматы') else RATE_LOW


def tech_park_conditions(created_under_industry_law: bool, national_institute_share: float, leases_out: bool) -> bool:
    """НК ст. 592 п. 3 пп. 9): технопарк создан по Закону о промышленной политике; 50% и более принадлежит национальному институту; передача в аренду лишает ставки."""
    return created_under_industry_law and national_institute_share >= 0.5 and not leases_out


def expo_org_active(year: int) -> bool:
    """НК ст. 592 п. 3 пп. 10): действует до 01.01.2029 (ст. 848 п. 2 пп. 3))."""
    return year < 2029


# --- Исчисление (ст. 593) ---

ANNUAL_PAYER_KINDS = ('legal', 'ip')


def annual_tax(base: float, r: float | None, agri_producer_reduction: bool = False, share: float = 1.0, *, payer_kind: str = 'legal',
               housing_program_602: bool = False, months: int = 12, year: int | None = None):
    """НК ст. 593 п. 1, 3: налог = ставка × база; производители сельхозпродукции и аквакультуры (ст. 357 п. 2 пп. 1)) вправе уменьшить на 70%;
    общая долевая собственность: пропорционально доле.
    p33 (sources/nk/st_0593.txt): п. 1 ч. 2 (строка 3) «Юридические лица - производители сельскохозяйственной продукции»: уменьшение на 70% только при
    payer_kind='legal' (ИП 'ip' не уменьшает; иное значение: ValueError). п. 2 (строка 4): housing_program_602=True (лица п. 6 ст. 592): налог по шкале ст. 602 п. 1
    к базе объекта (nk/property/individual.py::progressive_tax; base одного объекта: по п. 1 ст. 591 без выкупа, по п. 2 с выкупом), r не используется;
    объект 3 000 000: 1 000 + 0,08% x 1 000 000 = 1 800. п. 9 (строки 18-20): months: число месяцев периода владения незарегистрированным объектом
    (unregistered_transfer_months), налог x months / 12: передача в июле, передающий 6 месяцев, приобретающий 6 месяцев: 12 000 000 x 1,5% x 6/12 = 90 000.
    п. 8 (строка 17): year: вернуть (налог, срок уплаты): 31 марта следующего года (ст. 596 п. 3) плюс десять календарных дней, срок на нерабочем дне
    переносится (ст. 64 п. 2, nk/core/calendar.py::next_workday): за 2026 год 10.04.2027 (суббота) -> 12.04.2027."""
    if payer_kind not in ANNUAL_PAYER_KINDS:
        raise ValueError(f'payer_kind {payer_kind!r}: допустимо {ANNUAL_PAYER_KINDS}')
    if not 0 <= months <= 12:
        raise ValueError('months от 0 до 12')
    if housing_program_602:
        from nk.property.individual import progressive_tax
        t = progressive_tax(base) * share          # НК ст. 593 п. 2, ст. 602 п. 1
    else:
        t = base * r * share
    t = t * months / 12                             # НК ст. 593 п. 9
    res = round(t * (1 - AGRI_REDUCTION) if (agri_producer_reduction and payer_kind == 'legal') else t, 2)
    if year is None:
        return res
    from nk.core.calendar import next_workday
    decl = next_workday(date(year + 1, 3, 31))
    return res, next_workday(decl + timedelta(days=10))


def current_payer(base_start: float, r: float, mrp: float = MRP_2026, ip_simplified: bool = False) -> bool:
    """НК ст. 596 п. 1: плательщики текущих платежей: юрлица и ИП (кроме упрощённой декларации), если расчётная сумма (ставка × балансовая стоимость на начало периода)
    свыше 300 МРП. Условие строгое: 300 МРП ровно не платят."""
    return (not ip_simplified) and base_start * r > CURRENT_PAYMENTS_MRP * mrp


def _current_due_dates(year: int) -> list[tuple[date, date]]:
    """Сроки текущих платежей (НК ст. 593 п. 6) и сроки дополнительного расчёта к ним (ст. 596 п. 2 ч. 1: не позднее десяти календарных дней до срока уплаты);
    срок на нерабочем дне переносится на ближайший рабочий (ст. 64 п. 2, nk/core/calendar.py::next_workday)."""
    from nk.core.calendar import next_workday
    return [(next_workday(date(year, m, d)), next_workday(date(year, m, d) - timedelta(days=10))) for m, d in CURRENT_DATES]


def current_payments(base_start: float, r: float, additions: list[tuple[int, float]] = (), disposals: list[tuple[int, float]] = (), *,
                     mrp: float = MRP_2026, ip_simplified: bool = False, year: int | None = None) -> list[float] | None:
    """НК ст. 593 п. 5-7: размер текущих платежей = ставка × балансовая стоимость на начало периода; корректировка: поступление увеличивает на
    ставку × (1/13 первоначальной стоимости) × число месяцев с месяца поступления до конца периода; выбытие уменьшает так же (стоимость выбывшего: первоначальная
    для поступивших в этом периоде, иначе на начало периода). Платежи равными долями (4 срока: 25 февраля, мая, августа, ноября).
    Б2-13, ст. 596 п. 2 ч. 2: корректировка при поступлении (выбытии) учитывается в дополнительном расчёте к первому сроку после месяца события и распределяется поровну на предстоящие сроки.
    Пример: база 100 000 000, ставка 1,5%, поступление 13 000 000 в январе: 420 000 x 4 (корректировка 180 000 / 4 = 45 000); в апреле: 375 000 (февраль), затем 420 000 в мае, августе, ноябре (корректировка за год 135 000 / 3 = 45 000).
    p33, ст. 596 п. 1 (sources/nk/st_0596.txt:2), ст. 593 п. 5, 6: текущие платежи только у плательщика текущих платежей (current_payer: расчётная сумма свыше 300 МРП на 1 января,
    ИП на упрощённой декларации не плательщик, ip_simplified); иначе None. Пример: 86 500 000 x 1,5% = 1 297 500 ровно 300 МРП: None; 86 600 000: 324 750 x 4.
    Событие: (месяц, стоимость) или (месяц, стоимость, день); день 1 в месяце срока: объект есть «по состоянию на первое число месяца» срока (ст. 596 п. 2 ч. 2),
    корректировка идёт уже в этот срок (поступление 1 мая 13 000 000: 415 000 в мае, августе, ноябре; 2 мая: 435 000 в августе и ноябре); по умолчанию день не первый.
    Выбытие (ст. 593 п. 7 ч. 4, 5, st_0593.txt:14-16): (месяц, балансовая стоимость на начало периода, день, первоначальная стоимость) для объекта, поступившего в текущем
    периоде: берётся первоначальная (4-й элемент); без 4-го элемента стоимость задаёт вызывающий. Пример: выбытие в июле, начало периода 10 000 000, первоначальная
    13 000 000 при поступлении в этом периоде: 330 000 в августе и ноябре (иначе 340 384,62).
    year: вернуть список (срок уплаты, сумма, срок дополнительного расчёта или None) по ст. 593 п. 6 и ст. 596 п. 2 ч. 1 с переносом с нерабочего дня (ст. 64 п. 2)."""
    if not current_payer(base_start, r, mrp, ip_simplified):
        return None

    def _ev(e, sign):
        m, v = e[0], e[1]
        day = e[2] if len(e) > 2 and e[2] is not None else 2
        if sign < 0 and len(e) > 3 and e[3] is not None:
            v = e[3]          # ст. 593 п. 7 ч. 5 абз. 2: поступивший в текущем периоде объект выбывает по первоначальной стоимости
        return m, day, sign * r * v / 13 * (12 - m + 1)
    events = [_ev(e, 1) for e in additions] + [_ev(e, -1) for e in disposals]
    pay = [base_start * r / 4] * 4
    extra = [None] * 4
    done = set()
    for i, due_month in enumerate((2, 5, 8, 11)):
        # Б2-35: поступление (выбытие) в январе есть на 1 февраля, корректировка идёт с первого срока (25 февраля) на 4 срока
        # Б2-13, ст. 596 п. 2 ч. 2: дополнительный расчёт по объектам, поступившим и (или) выбывшим по состоянию на 1 число месяца срока (месяц поступления раньше месяца срока
        # или первое число месяца срока); корректировка делится поровну на предстоящие сроки, включая очередной
        new = [j for j, (m, day, _) in enumerate(events) if j not in done and (m < due_month or (m == due_month and day == 1))]
        if not new:
            continue
        adj = sum(events[j][2] for j in new)
        done.update(new)
        extra[i] = True
        for k in range(i, 4):
            pay[k] += adj / (4 - i)
    amounts = [round(max(x, 0.0), 2) for x in pay]
    if year is None:
        return amounts
    dates = _current_due_dates(year)
    return [(dates[k][0], amounts[k], dates[k][1] if extra[k] else None) for k in range(4)]


def payment_dates(year: int, reading_2421: str = 'B'):
    """НК ст. 593 п. 6, 8: 25 февраля, 25 мая, 25 августа, 25 ноября; итоговая уплата не позднее 10 календарных дней после срока декларации (31 марта) = 10 апреля.
    НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): последний день срока нерабочий: срок в ближайший следующий рабочий день
    (nk/core/calendar.py::next_workday). Развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос, 'A' без переноса (прежнее поведение); иное: ValueError.
    Пример: 2026 год: итоговая уплата 10.04.2027 суббота -> 12.04.2027; 2028 год: текущий платёж 25.11.2028 суббота -> 27.11.2028."""
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421 {reading_2421!r}: допустимы ('A', 'B') (Р2-4-21)")
    current = [date(year, m, d) for m, d in CURRENT_DATES]
    final = date(year + 1, 3, 31) + timedelta(days=10)
    if reading_2421 == 'B':
        from nk.core.calendar import next_workday   # НК ст. 64 п. 2 ч. 2
        current, final = [next_workday(d) for d in current], next_workday(final)
    return current, final


def period_for_lessor(kind: str, start_month: int, end_month: int | None) -> int:
    """НК ст. 595 п. 2: для религиозных объединений и госпредприятий исправительных учреждений налоговый период от передачи в пользование до окончания (месяцы)."""
    return max(0, (end_month if end_month else 13) - start_month)


def unregistered_transfer_months(first_month: int, transfer_month: int | None) -> tuple[int, int | None]:
    """НК ст. 593 п. 9: передача незарегистрированного объекта: передающий с 1 числа месяца фактического владения до 1 числа месяца передачи, приобретающий с 1 числа месяца передачи."""
    return first_month, transfer_month


def ip_business_use(object_is_housing_with_art_600: bool, rented_only_for_living_not_removed_from_fund: bool) -> bool:
    """НК ст. 594: объект используется в предпринимательской деятельности (ИП платит по главе 66), кроме случая одновременно: жильё с базой по ст. 600
    (налог исчисляют органы) и сдано исключительно для проживания и не выведено из жилого фонда."""
    return not (object_is_housing_with_art_600 and rented_only_for_living_not_removed_from_fund)


def housing_program_tax(book_values_13: list[float], receivable_values_13: list[float], with_purchase_right: bool) -> float:
    """НК ст. 593 п. 2: юрлица из перечня (ст. 592 п. 6) исчисляют налог по ставкам ст. 602 (шкала п. 1, `progressive_tax`) к базе объекта: без права выкупа по п. 1 ст. 591
    (среднегодовая балансовая стоимость), с правом выкупа по п. 2 ст. 591 (среднегодовая дебиторская задолженность). Один объект; несколько: `housing_program_tax_by_objects`.
    Пример: база 10 000 000: 11 600 (одна ставка 1% дала бы 100 000)."""
    from nk.property.individual import progressive_tax
    base = base_receivable(receivable_values_13) if with_purchase_right else average_annual_value(book_values_13)
    return progressive_tax(base)


def housing_program_tax_by_objects(objects: list[tuple[list[float], list[float], bool]]) -> float:
    """НК ст. 593 п. 2, ст. 602 п. 1: «ставки, установленные статьей 602» (прогрессивная шкала `progressive_tax`) применяются к базе КАЖДОГО объекта отдельно, налог = сумма.
    objects: список (балансовые стоимости на 13 дат, дебиторская задолженность на 13 дат, право выкупа). Пример: база 10 000 000 -> 11 600; база 50 000 000 -> 196 600; два объекта по 10 000 000 -> 23 200 (не шкала на 20 000 000)."""
    from nk.property.individual import progressive_tax
    total = 0.0
    for book, recv, with_right in objects:
        base = base_receivable(recv) if with_right else average_annual_value(book)
        total += progressive_tax(base)
    return round(total, 2)
