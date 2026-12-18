"""КПН: признание контролируемой иностранной компании и ПУ КИК, эффективная ставка, пассивные доходы (НК ст. 332)."""
from typing import Optional

MRP_2026 = 4325
OWNERSHIP_THRESHOLD = 0.25          # п. 1 пп. 2)
EFFECTIVE_RATE_LOW = 0.10           # п. 1 пп. 3), п. 2 пп. 2)
SMALL_INCOME_MRP = 195              # п. 2 часть пятая
CONTROLLED_PERSON_SHARE = 0.50      # п. 3 пп. 2)
NOMINAL_RATE_TREATY_SHARE = 0.75    # п. 1 пп. 1)
BASE_KPN_RATE = 0.20                # ст. 357 п. 2 пп. 5)
PASSIVE_KINDS = ('dividends', 'interest', 'gain', 'royalty', 'insurance_not_main', 'services_not_main')
MAIN_ACTIVITY_SHARE = 0.50          # п. 3 пп. 16)


def treaty_exclusion(treaty_in_force: bool, nominal_rate: float, kpn_rate: float = BASE_KPN_RATE) -> bool:
    """НК ст. 332 п. 1 пп. 1): исключается юрлицо-нерезидент или иная форма организации из государства, с которым вступил в силу договор об избежании двойного налогообложения, при номинальной ставке налога на прибыль более
    75% от ставки КПН по пп. 5) п. 2 ст. 357 (т. е. выше 15% при 20%). Список таких стран утверждает уполномоченный орган не позднее 31 декабря года, следующего за отчётным периодом."""
    return treaty_in_force and nominal_rate > NOMINAL_RATE_TREATY_SHARE * kpn_rate


PROFIT_TAX_KINDS = ('profit', 'excess_profit', 'subsoil_special')    # ст. 332 п. 3 пп. 14)


def nominal_rate(levels: list, progressive_top: Optional[float] = None, level_kinds: Optional[list] = None, special_regime: bool = False,
                 general_levels: Optional[list] = None) -> float:
    """НК ст. 332 п. 3 пп. 15): номинальная ставка: «фиксированная ставка налога на прибыль или иного иностранного налога, аналогичного корпоративному подоходному налогу»;
    ч. 2: при прогрессивной шкале «в качестве номинальной ставки налога на прибыль принимается верхний уровень ставки налога на прибыль»; ч. 3: при нескольких налоговых
    уровнях (национальный, федеральный, местный и т. д.) «номинальная ставка налога на прибыль рассчитывается как сумма соответствующих ставок налогов на прибыль».
    levels: фиксированные ставки налоговых уровней (у государства с одним уровнем и шкалой: пустой список); progressive_top: верхняя ставка шкалы того уровня, где шкала
    прогрессивная (ставки этой шкалы ниже верхней в levels не передаются). Результат: сумма ставок уровней и верхней ставки шкалы (К-1.14: раньше при заданном progressive_top
    ставки остальных уровней отбрасывались). Пример: федеральная шкала с верхней ставкой 0,30 и местный налог 0,05: 0,35; только шкала: nominal_rate([], progressive_top=0.30) = 0,30.
    special_regime: переданные levels льготная ставка специального режима компании; номинальная берётся «без учета специальных налоговых режимов и других льгот» (пп. 15) ч. 2,
    sources/nk/st_0332.txt, строка 60): нужны ставки общего режима general_levels (иначе ValueError). Пример: льготная 10% при общей 20%: 0,20.
    level_kinds: вид налога каждого уровня (по умолчанию все 'profit'): по пп. 14) (строка 58) налог на прибыль «не включая налог на сверхприбыль или специальные платежи и налоги
    недропользователей»: уровни 'excess_profit' и 'subsoil_special' в сумму не входят. Пример: 20% налог на прибыль и 10% налог на сверхприбыль: 0,20 (местный налог на прибыль: 0,30)."""
    if special_regime:
        if general_levels is None:
            raise ValueError('ст. 332 п. 3 пп. 15): при специальном режиме нужны ставки общего режима general_levels')
        levels = general_levels
    if level_kinds is not None:
        if len(level_kinds) != len(levels) or any(k not in PROFIT_TAX_KINDS for k in level_kinds):
            raise ValueError(f'level_kinds: по одному на уровень из {PROFIT_TAX_KINDS}')
        levels = [x for x, k in zip(levels, level_kinds) if k == 'profit']
    return sum(levels) + (progressive_top if progressive_top is not None else 0.0)


def constructive_ownership(direct: float, indirect_via_controlled_persons: float = 0.0, close_relatives_direct_and_indirect: float = 0.0) -> float:
    """НК ст. 332 п. 3 пп. 10), 11), 20), 21): конструктивное владение = прямое (в т. ч. через доверительного управляющего и номинального держателя, если фактически принадлежит резиденту) + косвенное (через
    контролируемых лиц) + доли ближайших родственников (супруг, дети, внуки, иждивенцы, родители, братья и сёстры, включая родственников супруга) прямо и косвенно (сложение долей)."""
    return max(direct, 0.0) + max(indirect_via_controlled_persons, 0.0) + max(close_relatives_direct_and_indirect, 0.0)


CLOSE_RELATIVES = ('spouse', 'child', 'spouse_child', 'grandchild', 'spouse_grandchild', 'dependant', 'spouse_dependant',
                   'parent', 'spouse_parent', 'sibling', 'spouse_sibling')


def is_close_relative(kind: str) -> bool:
    """НК ст. 332 п. 3 пп. 7): ближайшие родственники: супруг(а); дети (в т. ч. усыновлённые, удочерённые); дети супруга; внуки; внуки супруга;
    иждивенцы; иждивенцы супруга; родители; родители супруга; полнородные и неполнородные братья, сёстры; они же у супруга. Прочие родственники не входят."""
    return kind in CLOSE_RELATIVES


def is_person_art332(is_individual: bool, is_nonresident_legal_entity: bool, is_other_form: bool) -> bool:
    """НК ст. 332 п. 3 пп. 19): «лицо» для глав 33-34, 36: физическое лицо, юридическое лицо - нерезидент, иная форма организации (уже, чем ст. 3 пп. 16):
    резидентное юрлицо лицом в этом смысле не является)."""
    return is_individual or is_nonresident_legal_entity or is_other_form


def controlled_person(controlled_by_resident: bool, resident_share: float, close_relative_of_resident_individual: bool) -> bool:
    """НК ст. 332 п. 3 пп. 2): контролируемое лицо: связанное с резидентом контролем; в котором доля резидента прямо, косвенно или конструктивно более 50%; ближайший родственник физлица-резидента."""
    return controlled_by_resident or resident_share > CONTROLLED_PERSON_SHARE or close_relative_of_resident_individual


def effective_rate_one_period(current_income_tax: float, paid_income_tax: float, profit_before_tax: float) -> Optional[float]:
    """НК ст. 332 п. 3 пп. 18): эффективная ставка периода = наименьшая из: текущий налоговый расход (без отсроченных налогов) / положительная финансовая прибыль до налогообложения по п. 3 ст. 335;
    уплаченный налог / та же прибыль. Налог включает территориальные налоги и налог у источника. Нет положительной прибыли: None (период не учитывается)."""
    if profit_before_tax <= 0:
        return None
    return min(current_income_tax / profit_before_tax, paid_income_tax / profit_before_tax)


def consolidated_rate_inputs(profit_before_tax: float, income_tax: float, subsidiaries_profit: float = 0.0, intragroup_profit: float = 0.0,
                             associates_share: float = 0.0, subsidiaries_current_tax: float = 0.0, profit_includes_them: bool = True,
                             tax_includes_them: bool = True) -> tuple:
    """НК ст. 332 п. 3 пп. 3) часть третья: КИК обязана по законам своего государства составлять консолидированную отчётность без отдельной неконсолидированной: показатели для
    эффективной ставки пересчитываются. Из прибыли до налогообложения исключаются прибыль (убыток) дочерних организаций, уменьшенная на прибыль (убытки) от внутригрупповых операций,
    и доля в доходах ассоциированных (совместных) организаций, при условии, что консолидированная прибыль их учитывает (profit_includes_them); из налога на прибыль исключается
    текущий налоговый расход дочерних, без отсроченных налогов, если консолидированный налог его включает (tax_includes_them). Возвращает (прибыль, налог) для effective_rate_one_period.
    Пример: консолидированная прибыль 100 000 000 (дочерние 90 000 000), налог 25 000 000 (весь у дочерних): без пересчёта ставка 25%, после: 10 000 000 и 0, ставка 0%."""
    sub_part = (subsidiaries_profit - intragroup_profit) + max(associates_share, 0.0)
    p = profit_before_tax - (sub_part if profit_includes_them else 0.0)
    t = income_tax - (max(subsidiaries_current_tax, 0.0) if tax_includes_them else 0.0)
    return (p, t)


def effective_rate(periods: list, reading: str = 'A') -> Optional[float]:
    """НК ст. 332 п. 3 пп. 3): эффективная ставка КИК или ПУ КИК = среднеарифметическое эффективных ставок за отчётный и два предыдущих периода; периоды с нулевой прибылью или убытком в расчёте не
    учитываются. periods: список (текущий налог, уплаченный налог, прибыль до налогообложения), до трёх периодов.
    Р2-3-26 снята нормой: НК ст. 332 п. 3 пп. 3) часть вторая прямо исключает периоды с нулевой финансовой прибылью или убытком, ставка определяется по оставшимся периодам (вариант A, единственный по норме).
    B (ставка такого периода 0%) оставлен только для сравнения, нормой исключён.
    Пример: 2024 убыток, 2025 24%, 2026 прибыли нет: остаётся один период, 24%. 2026 прибыль есть, налог 0 (ставка 0%): A (24% + 0%) / 2 = 12%, B (0 + 24 + 0) / 3 = 8%."""
    if reading not in ('A', 'B'):
        raise ValueError('reading: A или B')
    one = [effective_rate_one_period(*p) for p in periods[-3:]]
    rates = [r for r in one if r is not None] if reading == 'A' else [0.0 if r is None else r for r in one]
    return sum(rates) / len(rates) if rates else None


def total_income_for_threshold(total_income: float, income_analogous_art238_p1_pp2_and_8: float = 0.0, document_signed: bool = True) -> float:
    """НК ст. 332 п. 3 пп. 12): совокупная сумма доходов по утверждённой отдельной неконсолидированной отчётности за период; исключаются доходы, аналогичные пп. 2) и 8) п. 1 ст. 238, при наличии документа за подписью
    первого руководителя."""
    return max(total_income - (max(income_analogous_art238_p1_pp2_and_8, 0.0) if document_signed else 0.0), 0.0)


def small_exclusion(not_haven_registered: bool, total_income_tenge: float, mrp: int = MRP_2026) -> bool:
    """НК ст. 332 п. 2 часть пятая: условия п. 1 и частей первой и второй п. 2 не распространяются на КИК и ПУ КИК, одновременно: не зарегистрированные в государстве с льготным налогообложением; с совокупной суммой
    дохода каждой менее 195 МРП на первое число налогового периода. Сумма пересчитывается по официальному курсу на последний день периода (ст. 358)."""
    return not_haven_registered and total_income_tenge < SMALL_INCOME_MRP * mrp


def is_cfc(legal_entity_or_other_form: bool, treaty_excluded: bool, resident_share_constructive: float, resident_controls: bool, effective_rate_value: Optional[float], haven_registered: bool,
           loss_in_approved_statements: bool = False, small_not_haven: bool = False) -> bool:
    """НК ст. 332 п. 1-2: КИК = лицо (юрлицо-нерезидент или иная форма организации, кроме исключаемых по пп. 1) п. 1: договор и номинальная ставка выше 15%), которое на 31 декабря отчётного периода: резидент
    владеет прямо, косвенно или конструктивно 25% и более долей либо контролирует; и: эффективная ставка менее 10% либо регистрация в государстве с льготным налогообложением. Не КИК: малая (п. 2 часть пятая)
    и лицо с финансовым убытком в утверждённой отдельной неконсолидированной отчётности (п. 2 часть шестая)."""
    if not legal_entity_or_other_form or treaty_excluded or small_not_haven or loss_in_approved_statements:
        return False
    owned = resident_share_constructive >= OWNERSHIP_THRESHOLD or resident_controls
    low_tax = (effective_rate_value is not None and effective_rate_value < EFFECTIVE_RATE_LOW) or haven_registered
    return owned and low_tax


def pe_of_cfc(haven_registered: bool, effective_rate_value: Optional[float], created_by_cfc_like_person: bool = True, small_not_haven: bool = False, loss: bool = False) -> bool:
    """НК ст. 332 п. 2: ПУ КИК: структурное подразделение или ПУ, зарегистрированное в государстве с льготным налогообложением либо с эффективной ставкой менее 10%, созданное лицом, отвечающим условиям пп. 1) и 2)
    части первой п. 1; те же исключения (малое, убыток)."""
    if not created_by_cfc_like_person or small_not_haven or loss:
        return False
    return haven_registered or (effective_rate_value is not None and effective_rate_value < EFFECTIVE_RATE_LOW)


def passive_income(items: dict, total_income: float) -> float:
    """НК ст. 332 п. 3 пп. 16): пассивные доходы: дивиденды, вознаграждения, доход от прироста стоимости, роялти; доход от страховой деятельности и от консультационных, юридических, бухгалтерских, аудиторских,
    инжиниринговых, рекламных, маркетинговых услуг и НИОКР, если это не основная деятельность (основной признаётся деятельность, дающая более 50% совокупного годового дохода). items: {вид: сумма};
    для видов 'insurance_not_main', 'services_not_main' передать сумму; основную деятельность вызывающий исключает через main_activity_income."""
    return sum(max(v, 0.0) for k, v in items.items() if k in PASSIVE_KINDS)


def is_main_activity(activity_income: float, total_annual_income: float) -> bool:
    """НК ст. 332 п. 3 пп. 16) часть последняя: основная деятельность: доход по ней более 50% всей суммы совокупного годового дохода."""
    return total_annual_income > 0 and activity_income / total_annual_income > MAIN_ACTIVITY_SHARE


def passive_share(passive: float, total_income: float, haven_registered: bool = False) -> Optional[float]:
    """НК ст. 332 п. 3 пп. 17): доля пассивных доходов = пассивные / совокупная сумма доходов; не определяется у КИК и ПУ КИК, зарегистрированных в государствах с льготным налогообложением (None)."""
    if haven_registered or total_income <= 0:
        return None
    return max(passive, 0.0) / total_income


def consolidated_group_member(is_individual: bool, owned_directly_or_indirectly_or_constructively: bool, indirectly_via_other_resident: bool = False,
                              is_other_resident_directly_owned: bool = False) -> bool:
    """НК ст. 332 п. 3 пп. 23): единая организационная структура консолидированной группы: лица иные, чем физические, которыми прямо или косвенно и (или) конструктивно владеет и (или) контролирует
    резидент. Часть вторая: не включает лиц, которые косвенно принадлежат и (или) контролируются через другого резидента; если резидент прямо владеет и (или) контролирует другого резидента, этот
    другой резидент в структуру не входит. Состав группы определяет входные данные для cfc_profit.consolidated_adjustment."""
    if is_individual or not owned_directly_or_indirectly_or_constructively:
        return False
    if indirectly_via_other_resident or is_other_resident_directly_owned:
        return False
    return True

