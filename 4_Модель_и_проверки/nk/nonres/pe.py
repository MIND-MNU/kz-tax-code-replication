"""Постоянное учреждение нерезидента (НК ст. 226-231): когда образуется, исключения, срок 183 дня, зависимый агент, совместная деятельность, регистрация."""
from datetime import date, timedelta
from typing import Optional
from nk.residency import days_in_kz_12_months

DAYS_THRESHOLD = 183            # ст. 228 п. 1 пп. 1)
EXHIBITION_DAYS = 10            # ст. 227 п. 2
STAFF_MARGIN_LIMIT = 0.10       # ст. 226 п. 2 пп. 2)
GAP_MONTHS = 12                 # ст. 228 п. 3 пп. 2), ст. 231 п. 5
BASES = ('fixed_place', 'staff_services', 'dependent_agent', 'joint_activity')
FIXED_PLACE_KINDS = ('production_or_trade', 'management_office_mine_field', 'subsoil_exploration_or_supervision', 'pipeline', 'gaming_networks_infrastructure',
                     'construction_or_supervision', 'branch_not_representative_with_art226_activity', 'insurance_intermediary_ru', 'resident_joint_activity_participant')


# --- ст. 226 ---
def pe_formed(basis: str, treaty_definition: Optional[bool] = None, preparatory_only: bool = False, staff_provision_exclusion: bool = False,
              registration_purpose: Optional[str] = None, **conditions) -> bool:
    """НК ст. 226 п. 1: ПУ образуется при: постоянном месте деятельности (ст. 227), услугах и работах через нанятый персонал (ст. 228), деятельности через зависимого агента (ст. 229), совместной
    деятельности (ст. 230). При наличии международного договора ПУ определяется по договору: treaty_definition (True/False) главнее. conditions: передаются в функции соответствующих статей.
    А-123, ст. 226 п. 2: «к образованию ПУ не приводит» действует на все основания п. 1: preparatory_only (пп. 1): исключительно подготовительная или вспомогательная деятельность, результат
    `preparatory_or_auxiliary(...)`), staff_provision_exclusion (пп. 2): результат `staff_provision_no_pe(...)`), registration_purpose (пп. 3), 4): 'bank_account', 'agent_property_purchase').
    Пример: офис нерезидента исключительно для изучения рынка: place_kind='management_office_mine_field', preparatory_only=True: ПУ нет."""
    if basis not in BASES:
        raise ValueError(basis)
    if treaty_definition is not None:
        return treaty_definition
    if preparatory_only or staff_provision_exclusion or (registration_purpose is not None and registration_only_exclusion(registration_purpose)):
        return False
    return {'fixed_place': fixed_place_pe, 'staff_services': staff_services_pe, 'dependent_agent': dependent_agent_pe, 'joint_activity': joint_activity_pe}[basis](**conditions)


def preparatory_or_auxiliary(storage_display_only_without_sale: bool = False, information_advertising_research_only: bool = False, for_nonresident_itself: bool = True,
                             part_of_main_activity: bool = False, goods_owned_by_nonresident: bool = True) -> bool:
    """НК ст. 226 п. 2 пп. 1): исключительно подготовительная или вспомогательная деятельность: хранение и (или) демонстрация товара нерезидента без реализации; сбор, обработка, распространение информации,
    реклама, изучение рынка. Только для самого нерезидента и не как часть основных видов деятельности.
    goods_owned_by_nonresident (sources/nk/st_0226.txt строка 11, «товара, принадлежащего нерезиденту»): False, если хранится или демонстрируется товар третьего лица
    (например, комитента): первая форма не применяется; по умолчанию True (прежнее поведение)."""
    storage = storage_display_only_without_sale and goods_owned_by_nonresident
    return (storage or information_advertising_research_only) and for_nonresident_itself and not part_of_main_activity


def staff_provision_no_pe(acts_for_recipient: bool, no_liability_for_results: bool, income: float, total_costs: float) -> bool:
    """НК ст. 226 п. 2 пп. 2): предоставление иностранного персонала не образует ПУ при одновременном: персонал действует от имени и в интересах получателя; нерезидент не отвечает за результаты;
    доход нерезидента (услуги минус общие затраты, положительная разница) за период не превышает 10% общей суммы затрат. Такие услуги признаются оказанными за пределами РК (для КПН)."""
    margin = max(income - total_costs, 0.0)
    return acts_for_recipient and no_liability_for_results and margin <= STAFF_MARGIN_LIMIT * total_costs


def registration_only_exclusion(purpose: str) -> bool:
    """НК ст. 226 п. 2 пп. 3), 4): регистрация налогоплательщиком исключительно для открытия банковского счёта в банках РК ('bank_account') либо для исполнения обязательств налогового агента,
    приобретающего имущество в РК ('agent_property_purchase') ПУ не образует."""
    return purpose in ('bank_account', 'agent_property_purchase')


# --- ст. 227 ---
def fixed_place_pe(place_kind: str = '', is_representative_office_doing_art226_p2_pp1: bool = False, exhibition_goods_sale_days: Optional[int] = None) -> bool:
    """НК ст. 227 п. 1-2: постоянное место деятельности (любое место: производство, переработка, фасовка, реализация; управление, офис, контора, фабрика, мастерская, шахта, скважина, карьер;
    геологическое изучение, разведка, добыча и надзор за ними; трубопровод; игровые автоматы, компьютерные сети, каналы связи, аттракционы, транспортная и иная инфраструктура; строительство и
    надзор; структурное подразделение нерезидента, кроме представительства с деятельностью ст. 226 п. 2 пп. 1); посредник по Закону «О страховой деятельности»; резидент-участник договора о
    совместной деятельности) образует ПУ независимо от сроков, кроме реализации товаров на выставках и ярмарках: только если она длится более 10 календарных дней."""
    if exhibition_goods_sale_days is not None:
        return exhibition_goods_sale_days > EXHIBITION_DAYS
    if place_kind == 'branch_not_representative_with_art226_activity':
        return not is_representative_office_doing_art226_p2_pp1
    return place_kind in FIXED_PLACE_KINDS


# --- ст. 228 ---
def related_contracts(interrelated: bool = False, interdependent: bool = False, similar: bool = False) -> bool:
    """НК ст. 228 п. 2: связанными проектами признаются контракты взаимосвязанные, взаимозависимые или схожие (любой из признаков)."""
    return interrelated or interdependent or similar


def interrelated_contracts(identical_or_similar_services_same_agent_or_affiliate: bool, gap_months: float) -> bool:
    """НК ст. 228 п. 3: взаимосвязанные контракты при одновременном: идентичные или аналогичные услуги (работы) одному налоговому агенту или его взаимосвязанной стороне; период между датой завершения
    по одному контракту и датой заключения другого не более 12 последовательных месяцев."""
    return identical_or_similar_services_same_agent_or_affiliate and gap_months <= GAP_MONTHS


def interdependent_contracts(nonperformance_of_one_affects_other: bool) -> bool:
    """НК ст. 228 п. 4: взаимозависимые: между нерезидентом или его взаимосвязанной стороной и агентом или его взаимосвязанной стороной, если неисполнение одного влияет на исполнение другого."""
    return nonperformance_of_one_affects_other


def similar_contracts(similar_nature_and_purpose: bool = False, similar_content: bool = False, same_technology: bool = False, same_infrastructure: bool = False,
                      same_resources: bool = False, identical_or_analogous: bool = False, reading: str = 'A') -> bool:
    """НК ст. 228 п. 5: схожие: схожие характер и цель; содержание; одна технология; одна инфраструктура; одни ресурсы (оборудование, работники, инфраструктура); идентичные или аналогичные
    Перечень п. 5 дан без союза «и»/«или» между пунктами: Р2-3-10: вариант А (reading='A', по умолчанию): достаточно любого признака; вариант Б ('B'): нужны все признаки
    одновременно (Н2.3-13)."""
    if reading == 'B':
        return all((similar_nature_and_purpose, similar_content, same_technology, same_infrastructure, same_resources, identical_or_analogous))
    if reading != 'A':
        raise ValueError(reading)
    return any((similar_nature_and_purpose, similar_content, same_technology, same_infrastructure, same_resources, identical_or_analogous))


def days_in_any_12_months(stays: list, from_day: date, to_day: date) -> int:
    """НК ст. 228 п. 1 пп. 1): наибольшее число дней деятельности в РК в любом последовательном двенадцатимесячном периоде (окна, оканчивающиеся в каждый день диапазона)."""
    best, d = 0, from_day
    while d <= to_day:
        best = max(best, days_in_kz_12_months(stays, d))
        d += timedelta(days=1)
    return best


def staff_services_pe(max_days_12m: int = 0, one_project_or_related: bool = False) -> bool:
    """НК ст. 228 п. 1: ПУ при одновременном: деятельность продолжается более 183 календарных дней в пределах любого последовательного 12-месячного периода; в рамках одного проекта или
    связанных проектов с даты начала деятельности."""
    return max_days_12m > DAYS_THRESHOLD and one_project_or_related


# --- ст. 229 ---
def dependent_agent(authorized_to_represent_or_act: bool, only_preparatory: bool = False, customs_rep_or_broker: bool = False, insurance_broker: bool = False,
                    stores_or_delivers_goods: bool = False, reading: str = 'A') -> bool:
    """НК ст. 229 п. 2-3 (развилка Р-27, reading 'A' или 'B'): зависимый агент: лицо, уполномоченное по договору представлять интересы нерезидента и (или) действовать от его имени и за его счёт, в т. ч. заключать договоры; деятельность
    не ограничена подготовительной или вспомогательной; не применяется к таможенному представителю, профессиональному участнику рынка ценных бумаг и иной брокерской деятельности (кроме страхового
    брокера); также лицо, обеспечивающее сохранность запасов товаров в РК и (или) регулярно доставляющее товары от своего или нерезидента имени.
    Р-27: A: only_preparatory исключает признание агента; B: only_preparatory не влияет (ч. 2 описывает объём деятельности)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if stores_or_delivers_goods:
        return True
    if customs_rep_or_broker and not insurance_broker:
        return False
    return authorized_to_represent_or_act and not (only_preparatory and reading == 'A')


def dependent_agent_pe(is_dependent_agent: bool = False, via_subsidiary: bool = False, subsidiary_is_dependent_agent: bool = False, only_equity_participation: bool = False) -> bool:
    """НК ст. 229 п. 1, 4: деятельность через зависимого агента образует ПУ независимо от сроков; через дочернюю организацию: если она признаётся зависимым агентом; участие в капитале резидента
    само не делает его зависимым агентом."""
    if via_subsidiary:
        return subsidiary_is_dependent_agent and not only_equity_participation
    return is_dependent_agent


# --- ст. 230 ---
def joint_activity_pe(activity_in_kz_directly: bool = False, customer_in_kz: bool = False) -> bool:
    """НК ст. 230 п. 1: деятельность по договору о совместной деятельности образует ПУ, если осуществляется в РК: непосредственно в РК либо заказчик товаров, работ, услуг находится в РК. Налоговое
    обязательство каждый участник исполняет самостоятельно (п. 2)."""
    return activity_in_kz_directly or customer_in_kz


# --- ст. 231 ---
def pe_start_date(contract_date: date) -> date:
    """НК ст. 231 п. 2: деятельность, приводящая к ПУ, считается деятельностью ПУ независимо от постановки на учёт с даты начала; датой начала признаётся дата заключения контракта (договора)."""
    return contract_date


def registrations_required(pes_in_same_tax_office: int) -> int:
    """НК ст. 231 п. 3: два и более ПУ, подлежащих регистрации в одном налоговом органе: регистрируется одно ПУ совокупно по группе."""
    return 1 if pes_in_same_tax_office >= 1 else 0


def separate_pe_at_other_place(has_registered_pe: bool, same_activity_other_place: bool) -> bool:
    """НК ст. 231 п. 4: при зарегистрированном ПУ аналогичная или такая же деятельность в ином месте образует отдельное ПУ, регистрируется по месту деятельности с даты начала."""
    return has_registered_pe and same_activity_other_place


def pe_after_deregistration(months_since_deregistration: float, resumed_art228_or_exhibition: bool) -> bool:
    """НК ст. 231 п. 5: деятельность по ст. 228 и п. 2 ст. 227 возобновлена после исключения ПУ из базы налогоплательщиков в течение последовательных 12 месяцев: ПУ образовано, регистрация с даты начала."""
    return resumed_art228_or_exhibition and months_since_deregistration <= GAP_MONTHS


def branch_without_pe_treated_as_pe(unit_forms_no_pe_by_treaty_or_art226_p2: bool) -> dict:
    """НК ст. 231 п. 6: структурное подразделение, не образующее ПУ по договору или п. 2 ст. 226: применяются положения Кодекса о ПУ (налог на чистый доход, КПН), право на договор по ст. 699-701
    (возврат). Возвращает режим."""
    if unit_forms_no_pe_by_treaty_or_art226_p2:
        return {'pe_rules_apply': True, 'treaty_refund_art699_701': True}
    return {'pe_rules_apply': False, 'treaty_refund_art699_701': False}
