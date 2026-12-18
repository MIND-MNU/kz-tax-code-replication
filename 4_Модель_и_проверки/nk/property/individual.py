"""Налог на имущество физических лиц (НК ст. 597-604, глава 67). Деньги: тенге. Ставки земли за кв. м: nk/land/tables.json (графа 4 ст. 577 совпадает со ст. 602 п. 2)."""
from datetime import date
from nk.land.tax import T as LAND_T
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP_2026 = 4325      # МРП предыдущего года в sources нет: задаётся входом (NEED_SOURCES.md, закон о республиканском бюджете на 2025 год)
LIMIT_VALUE = 450_000_000                  # НК ст. 600 п. 12: предельный размер стоимости
HEAVY_WEAR_STONE, HEAVY_WEAR_OTHER = 0.70, 0.65     # НК ст. 600 п. 4
HEAVY_WEAR_K = 0.2
# НК ст. 600 п. 2: базовая стоимость 1 кв. м, тг, по строкам таблицы (1 Алматы, 2 Шымкент, 3 Астана, 4-20 прочие областные центры, 21, 22, 23, 24)
BASE_COST = {**{1: 60_000, 2: 60_000, 3: 60_000}, **{i: 36_000 for i in range(4, 21)}, 21: 12_000, 22: 6_000, 23: 4_200, 24: 2_700}
DEPR_RATE = {1: 0.7, 2: 0.8, 3: 1.0, 4: 2.0, 5: 3.3, 6: 6.6}          # НК ст. 600 п. 4: Н аморт, % в год, по группам капитальности
K_ETAGE = {'first': 0.95, 'middle': 1.0, 'last': 0.9}
K_CORNER = {'corner': 0.95, 'not_corner': 1.0}
K_WALL = {'brick': 1.1, 'keramzit_block': 1.0, 'keramzit_brick_clad': 1.05, 'rc_panel': 1.0, 'rc_panel_brick_clad': 1.05, 'adobe': 0.5,
          'adobe_brick_clad': 0.6, 'slag_monolith': 0.7, 'rc_block': 1.0, 'prefab_panel': 0.6, 'prefab_panel_brick_clad': 0.75, 'log': 0.85,
          'sleeper': 0.75, 'sleeper_brick_clad': 0.95, 'reed_frame': 0.6, 'other': 1.0}
K_HEAT = {'central': 1.0, 'local_gas_or_fuel_oil': 0.98, 'local_water_solid_fuel': 0.95, 'stove': 0.9}
ANCILLARY_SHARE = {'storage_cold_extension_basement': 0.25, 'garage_parking': 0.15}
PROGRESSIVE = ((2e6, 0, 0.0005, 0), (4e6, 1000, 0.0008, 2e6), (6e6, 2600, 0.001, 4e6), (8e6, 4600, 0.0015, 6e6), (10e6, 7600, 0.002, 8e6),
               (12e6, 11600, 0.0025, 10e6), (14e6, 16600, 0.003, 12e6), (16e6, 22600, 0.0035, 14e6), (18e6, 29600, 0.004, 16e6),
               (20e6, 37600, 0.0045, 18e6), (75e6, 46600, 0.005, 20e6), (100e6, 321600, 0.006, 75e6), (150e6, 471600, 0.0065, 100e6),
               (350e6, 796600, 0.007, 150e6), (450e6, 2196600, 0.0075, 350e6), (float('inf'), 2946600, 0.02, 450e6))   # НК ст. 602 п. 1


# --- Плательщики и льготы (ст. 597, 598) ---

OTHER_READING_MRP = {'veteran': 1500, 'inv3': 1500, 'parent': 0}   # Р3.2-9: группа 'other' популяции: ветеран или труженик тыла, лицо с инвалидностью 3 группы (пп. 2)), родитель (пп. 4), строения без льготы)


def exempt_threshold_mrp(category: str, age: int | None = None, registered_at_address: list[str] | None = None, other_reading: str = 'parent',
                         ip_business_object: bool = False) -> int | None:
    """НК ст. 597 п. 2: часть стоимости объектов пп. 1) ст. 599, не облагаемая в пределах МРП: пп. 1) герои и кавалеры: 1000 МРП; пп. 2) ветераны ВОВ и приравненные: 1500 МРП;
    пп. 5) многодетные матери (Мать-героиня, Алтын алқа), отдельно проживающие пенсионеры: 1000 МРП. None: без предела, вся стоимость (пп. 3) сироты до 18 лет; пп. 6) ИП по объекту
    деятельности, ip_business_object=True). 0: по объектам пп. 1) льготы нет (пп. 4) родитель: только земля; 'ip' по жилищу с базой ст. 600; 'none').
    age: сирота с 18 лет: 0 (пп. 3) «до достижения ими 18-летнего возраста»). registered_at_address: статусы зарегистрированных по адресу пенсионера; не только пенсионеры: 0
    (пп. 5) ч. 2, is_lonely_pensioner). other_reading (Р3.2-9) для группы 'other': 'parent' (по умолчанию, прежний расчёт: 0), 'veteran' или 'inv3' (1500).
    category вне перечня CATEGORIES: ValueError."""
    _check_category(category)
    if category == 'orphan':
        return 0 if (age is not None and age >= 18) else None
    if category == 'lonely_pensioner' and registered_at_address is not None and not is_lonely_pensioner(registered_at_address):
        return 0
    if category == 'other':
        if other_reading not in OTHER_READING_MRP:
            raise ValueError(f'other_reading: {tuple(OTHER_READING_MRP)}')
        return OTHER_READING_MRP[other_reading]
    if category == 'ip':
        return None if ip_business_object else 0
    return {'hero': 1000, 'veteran': 1500, 'disabled': 1500, 'large_family_mother': 1000, 'lonely_pensioner': 1000}.get(category, 0)


LAND_KINDS_ALL = ('housing_fund', 'yard', 'lph_garden_dacha', 'garage')    # НК ст. 597 п. 2 пп. 2)-4): жилищный фонд, придомовые, ЛПХ-садоводство-дача, гаражи
LAND_KINDS_PP5 = ('housing_fund', 'yard')                                     # пп. 5): только жилищный фонд и придомовые


def exempt_land(category: str, land_kind: str | None = None, rented_out: bool = False, age: int | None = None, benefit_parent: bool = True,
                award_holder: bool = True, ip_business_object: bool = False, condo_share: bool = False) -> bool:
    """НК ст. 597 п. 2: освобождены от налога по земельным участкам: пп. 2) ветераны и лица с инвалидностью ('veteran', 'disabled'; с лимитом пп. 1) ст. 599), пп. 3) дети-сироты до 18 лет
    (и по объектам пп. 1)), пп. 4) один из родителей лица с инвалидностью с детства или ребёнка с инвалидностью, пп. 5) многодетные матери и отдельно проживающие пенсионеры.
    Б2-14: land_kind: пп. 2)-4) все четыре вида (жилищный фонд, придомовой, ЛПХ-садоводство-дача, гараж), пп. 5) только жилищный фонд и придомовой; иные участки не освобождаются;
    rented_out: п. 3: пп. 1)-5) не применяются к переданному в пользование или имущественный наём (аренду), в том числе к земле.
    Без land_kind (прежний вызов): только категория.
    age: пп. 3) сирота с 18 лет льготы не имеет. benefit_parent: пп. 4) «один из родителей»: False для второго родителя того же ребёнка. award_holder: пп. 5) многодетная мать
    со званием «Мать-героиня» или подвеской «Алтын алқа» (False: иная многодетная мать, льготы нет). ip_business_object: пп. 6) участок ИП в предпринимательской деятельности
    (база по площади, не по ст. 600; ip_not_payer): не плательщик. condo_share: пп. 7) доля собственника квартиры в участке под многоквартирным домом (condo_land_exempt).
    П. 3 (наём) к пп. 6), 7) не относится."""
    if ip_business_object or condo_share:
        return True
    if (category == 'orphan' and age is not None and age >= 18) or (category == 'parent_disabled_child' and not benefit_parent) \
            or (category == 'large_family_mother' and not award_holder):
        return False
    cats = ('veteran', 'disabled', 'orphan', 'parent_disabled_child', 'large_family_mother', 'lonely_pensioner')
    if category not in cats or rented_out:
        return False
    if land_kind is None:
        return True
    return land_kind in (LAND_KINDS_PP5 if category in ('large_family_mother', 'lonely_pensioner') else LAND_KINDS_ALL)


def exempt_value(category: str, total_value: float, mrp: float = MRP_2026, rented_out: bool = False, age: int | None = None,
                 registered_at_address: list[str] | None = None, wartime_work_months: int | None = None, ip_business_object: bool = False,
                 other_reading: str = 'parent') -> float:
    """НК ст. 597 п. 2, 3: величина необлагаемой стоимости объектов пп. 1) ст. 599; пп. 3) сироты до 18 лет: вся; п. 3: пп. 1)-5) не применяются к объектам, переданным в пользование или аренду.
    ip_business_object: пп. 6) ИП по объекту деятельности (не жилище с базой ст. 600, ip_not_payer) не плательщик: вся стоимость вне налога (п. 3 к пп. 6) не относится).
    wartime_work_months: для лиц пп. 2), «проработавших (прослуживших) не менее шести месяцев с 22 июня 1941 года по 9 мая 1945 года», число месяцев; меньше 6: льготы нет.
    age, registered_at_address, other_reading: как в exempt_threshold_mrp. category вне перечня CATEGORIES: ValueError."""
    _check_category(category)
    if ip_business_object:
        return total_value
    if rented_out:
        return 0.0
    if category == 'veteran' and wartime_work_months is not None and wartime_work_months < 6:
        return 0.0
    k = exempt_threshold_mrp(category, age=age, registered_at_address=registered_at_address, other_reading=other_reading)
    if k is None:
        return total_value
    return min(total_value, k * mrp) if k else 0.0


def is_lonely_pensioner(registered_at_address: list[str]) -> bool:
    """НК ст. 597 п. 2 пп. 5) ч. 2: отдельно проживающие: по адресу места жительства зарегистрированы исключительно пенсионеры (список статусов зарегистрированных)."""
    return len(registered_at_address) > 0 and all(x == 'pensioner' for x in registered_at_address)


def ip_not_payer(business_use: bool, valued_by_state_corp_600: bool) -> bool:
    """НК ст. 597 п. 2 пп. 6): ИП не плательщики по объектам, используемым в предпринимательской деятельности (они платят по главе 66), кроме жилищ и иных объектов с базой по ст. 600
    (налог исчисляют налоговые органы)."""
    return business_use and not valued_by_state_corp_600


def condo_land_exempt() -> bool:
    """НК ст. 597 п. 2 пп. 7): доля собственника квартиры (комнаты) в земельном участке под многоквартирным домом не облагается."""
    return True


def payer_in_case(case: str, contract_other_payer: bool = False, electric_grid_exception: bool = False, grid_connected: bool = True, grid_state_economic_right: bool = True,
                  grid_art13_1: bool = True, trust_effective: bool = True, joint_agreed: bool = True, joint_reading: str = 'A', joint_registered: bool = False,
                  object_kind: str = 'land', basis: bool = True) -> str:
    """НК ст. 598: п. 1 доверительное управление госучреждения: по ст. 67; п. 2 общая долевая: каждый; п. 3 общая совместная: один по согласованию (при регистрации: указанный в заявлении);
    п. 4 нет документов на участок: фактический пользователь.
    Ж2-13 п. 1, НК ст. 67 п. 1: доверительный управляющий исполняет обязательства, если иное не установлено договором или актом об учреждении доверительного управления (contract_other_payer: плательщик по общим правилам,
    'by_general_rules'); исключение: электрические сети на праве хозяйственного ведения или оперативного управления государственных юрлиц, переданные в доверительное управление или безвозмездное пользование
    энергопередающим организациям (electric_grid_exception=True): плательщик по общим правилам. Признаки исключения по отдельности (все нужны): grid_connected (сети переданы
    организации, «непосредственно к электрическим сетям которых они подключены»), grid_state_economic_right (на праве хозяйственного ведения или оперативного управления
    государственных юрлиц), grid_art13_1 (передача по ст. 13-1 Закона «Об электроэнергетике», акта нет в sources: факт передаёт вызывающий).
    trust_effective: ст. 67 п. 2: наступила дата государственной регистрации права доверительного управления (или дата договора, акта, если регистрация не требуется); до неё
    управляющий не плательщик ('by_general_rules').
    Общая совместная (п. 3): joint_registered=True: ч. 2: плательщик указанный в заявлении на регистрацию ('one_named_in_application'); joint_agreed=False (согласования нет),
    развилка Р3.5-19: joint_reading 'A' (по умолчанию, один плательщик) или 'B' ('each_owner', база поровну).
    П. 4: object_kind: только земельный участок ('land'); иной объект: 'by_general_rules'; basis: пп. 1) акт госоргана о предоставлении или пп. 2) сделка, иное основание по
    закону; без основания: 'by_general_rules'. case вне перечня: ValueError."""
    if case == 'trust_state':
        grid = electric_grid_exception and grid_connected and grid_state_economic_right and grid_art13_1
        return 'by_general_rules' if (contract_other_payer or grid or not trust_effective) else 'manager'
    if case == 'joint':
        if joint_reading not in ('A', 'B'):
            raise ValueError(f"joint_reading: 'A' или 'B', получено {joint_reading!r}")
        if joint_registered:
            return 'one_named_in_application'
        return 'each_owner' if (not joint_agreed and joint_reading == 'B') else 'one_by_agreement'
    if case == 'no_documents':
        return 'actual_user' if (object_kind == 'land' and basis) else 'by_general_rules'
    if case == 'shared':
        return 'each_owner'
    raise ValueError(f"case: 'trust_state', 'shared', 'joint', 'no_documents', получено {case!r}")


# --- База: стоимость жилища (ст. 600) ---

def depreciation(year: int, built_year: int, group: int) -> float:
    """НК ст. 600 п. 4: И физ = (Т баз - Т ввода) × Н аморт / 100; Н аморт по группам капитальности (в процентах за год)."""
    return (year - built_year) * DEPR_RATE[group] / 100


def k_phys(year: int, built_year: int, group: int, stone_or_panel: bool = True) -> float:
    """НК ст. 600 п. 4: К физ = 1 - И физ; при износе свыше 70% (каменные, панельные) или 65% (иные) К физ = 0,2 (Н2-9: обрыв у порога)."""
    w = depreciation(year, built_year, group)
    lim = HEAVY_WEAR_STONE if stone_or_panel else HEAVY_WEAR_OTHER
    return HEAVY_WEAR_K if w > lim else 1 - w


def k_functional(etage: str = 'middle', corner: str = 'not_corner', wall: str = 'other', improved: bool = True, heat: str = 'central',
                 multi_floor_up_to_3: bool = False, individual_house: bool = False) -> float:
    """НК ст. 600 п. 5: К функц = К этаж × К угл × К мат.ст × К благ × К отопл. К этаж = 1 для многоквартирных до трёх этажей; индивидуальный дом: 1,00 (К этаж) и 1,0 (К угл);
    К благ 1 при всех системах, 0,8 при отсутствии (водопровод, канализация и др.)."""
    ke = 1.0 if (multi_floor_up_to_3 or individual_house) else K_ETAGE[etage]
    kc = 1.0 if individual_house else K_CORNER[corner]
    return ke * kc * K_WALL[wall] * (1.0 if improved else 0.8) * K_HEAT[heat]


def k_mrp(mrp_current: float, mrp_prev: float) -> float:
    """НК ст. 600 п. 7: К изм. мрп = МРП текущего года / МРП предыдущего года."""
    return mrp_current / mrp_prev


K_MRP_2026 = k_mrp(MRP_2026, 3932)   # НК ст. 600 п. 7: К изм. мрп 2026 = 4 325 / 3 932 = 1,09995 (МРП 2025 = 3 932: подзаконное подтверждение в пояснении формы 250.00, sources/forms, строка 3947; закона о бюджете на 2025 год в sources нет, NEED_SOURCES.md; как в regiony.py)


def k_luxury(local_increase: float = 0.0) -> float:
    """НК ст. 600 п. 8: К роск = 1; решением местного органа может быть увеличен не более чем на 50% по жилищам."""
    if not 0 <= local_increase <= 0.5:
        raise ValueError('повышение коэффициента роскоши не более 50 процентов (НК ст. 600 п. 8)')
    return 1.0 + local_increase


HOUSING_KINDS = ('dwelling', 'dacha')     # НК ст. 600 п. 1: жилища, дачные постройки


def _in_force(decided: date | None, tax_year: int | None) -> bool:
    """НК ст. 600 п. 6, 8: решение (утверждение) не позднее 1 декабря года, предшествующего году введения, вводится с 1 января следующего года."""
    return decided is None or tax_year is None or decided < date(tax_year - 1, 12, 2)


def housing_value(base_row: int, area_m2: float, k_physical: float, k_func: float, k_zone: float, k_mrp_: float, k_lux: float = 1.0, kind: str = 'dwelling',
                  parts: list[tuple[str, float]] | None = None, prev_base_row: int | None = None, tax_year: int | None = None,
                  k_zone_approved: date | None = None, k_zone_prev: float = 1.0, k_lux_decided: date | None = None) -> float:
    """НК ст. 600 п. 1: C = Cб × S × К физ × К функц × К зон × К изм.мрп × К роск.
    k_lux: п. 8: К роск 1, повышение решением местного органа не более чем на 50% по жилищам: вне [1; 1,5] ValueError; для дачной постройки (kind='dacha') К роск 1.
    kind: 'dwelling' (по умолчанию), 'dacha'; виды п. 3 ('garage_parking', 'storage_cold_extension_basement'): стоимость по п. 3 (ancillary_value, 15% или 25% Сб, без К функц и К роск).
    parts: п. 9: части жилища (холодная пристройка, подвал, гараж и т. п.): список (вид п. 3, площадь), их стоимость по п. 3 прибавляется (совокупная стоимость).
    prev_base_row: п. 11: при изменении границ в налоговом периоде Сб по прежней категории населённого пункта.
    tax_year с k_zone_approved: п. 6: К зон, утверждённый позднее 1 декабря предыдущего года, в tax_year не действует (берётся k_zone_prev); с k_lux_decided: п. 8, то же для К роск (берётся 1)."""
    if not 1.0 - 1e-12 <= k_lux <= 1.5 + 1e-12:
        raise ValueError('К роск от 1 до 1,5: повышение не более чем на 50 процентов (НК ст. 600 п. 8)')
    row = prev_base_row if prev_base_row is not None else base_row
    if not _in_force(k_zone_approved, tax_year):
        k_zone = k_zone_prev
    if kind in ANCILLARY_SHARE:
        return ancillary_value(row, kind, area_m2, k_physical, k_zone, k_mrp_)
    if kind not in HOUSING_KINDS:
        raise ValueError(f'kind: {HOUSING_KINDS} или {tuple(ANCILLARY_SHARE)}')
    if kind == 'dacha' or not _in_force(k_lux_decided, tax_year):
        k_lux = 1.0
    v = round(BASE_COST[row] * area_m2 * k_physical * k_func * k_zone * k_mrp_ * k_lux, 2)
    for pk, pa in parts or []:
        v = round(v + ancillary_value(row, pk, pa, k_physical, k_zone, k_mrp_), 2)
    return v


def ancillary_value(base_row: int, kind: str, area_m2: float, k_physical: float, k_zone: float, k_mrp_: float) -> float:
    """НК ст. 600 п. 3: кладовка, холодная пристройка, хозяйственная постройка, цоколь, подвал: 25% от Cб; гараж, парковочное место: 15%; без К функц и К роск."""
    return round(BASE_COST[base_row] * ANCILLARY_SHARE[kind] * area_m2 * k_physical * k_mrp_ * k_zone, 2)


def object_value_share(value: float, share: float) -> float:
    """НК ст. 600 п. 10: общая долевая: стоимость пропорционально доле."""
    return value * share


def shared_object_tax(value: float, shares: list[float], reading: str = 'A', other_values: list[list[float]] | None = None, categories: list[str | None] | None = None,
                      rented_out: list[bool] | None = None, exempt_reading: str = 'A', mrp: float = MRP_2026, months: list[int] | None = None,
                      benefit_months: list[int] | None = None, prev_share_values: list[float | None] | None = None, ip_property: list[str | None] | None = None,
                      ages: list[int | None] | None = None, joint_payer: int | None = None) -> list[float]:
    """НК ст. 600 п. 10 («в налоговую базу каждого такого лица включается стоимость объекта, исчисляемая пропорционально его доле») и ст. 603 п. 4 («налог исчисляется пропорционально
    их доле»), развилка Р2-12 (Б2-47). Вариант А (по умолчанию): шкала ст. 602 п. 1 применяется к доле стоимости каждого (object_value_share). Вариант Б: налог со всей стоимости по шкале,
    делится по долям. Пример: квартира 30 000 000, два собственника по 1/2: А 26 100 каждому (52 200 всего), Б 48 300 каждому (96 600). Дробление объекта между собственниками снижает налог
    при А (стимул к дроблению, Н2-Б2-47).
    Списки по собственникам (порядок как в shares; без них прежний расчёт): other_values: другие объекты пп. 1) ст. 599 собственника на 31 декабря (ст. 600 п. 12: совокупная база,
    доля облагается по ст. 604 п. 1 пп. 2)); categories, ages, rented_out, exempt_reading (Р2-14), mrp: льготы ст. 597 п. 2, 3 (tax_with_exemption); months: месяцы владения
    (ст. 603 п. 3, ст. 602 п. 7); benefit_months: месяцы права на льготу (ст. 603 п. 6); prev_share_values: передающий долю, стоимость доли за предшествующий период
    (ст. 603 п. 8 ч. 2); ip_property: Р4.8-2 для собственника-ИП, сдающего жильё в наём: 'A' (глава 65, шкала) или 'B' (глава 66, 0,5% по ст. 592 п. 2).
    joint_payer: общая совместная собственность, номер собственника, указанного по согласованию (ст. 598 п. 3; Р3.5-19 А): вся база ему, остальным 0; без него: базы по shares (Р3.5-19 Б).
    Вариант Б (reading='B') с льготой или другими объектами: ValueError."""
    if reading not in ('A', 'B') or abs(sum(shares) - 1.0) > 1e-9:
        raise ValueError((reading, shares))
    n = len(shares)
    extra = (other_values, categories, rented_out, months, benefit_months, prev_share_values, ip_property, ages)
    if any(x is not None and len(x) != n for x in extra):
        raise ValueError('списки по собственникам: длина как у shares')
    if joint_payer is not None:                      # НК ст. 598 п. 3: общая совместная, плательщик один по согласованию (Р3.5-19 А): вся база ему
        if not 0 <= joint_payer < n:
            raise ValueError(joint_payer)
        shares = [1.0 if i == joint_payer else 0.0 for i in range(n)]
    if all(x is None for x in extra):
        if reading == 'A':
            return [progressive_tax(object_value_share(value, x)) for x in shares]
        total = progressive_tax(value)
        return [round(total * x, 2) for x in shares]
    out = []
    for i, x in enumerate(shares):
        if x == 0:
            out.append(0.0)
            continue
        pick = lambda lst, d=None: d if lst is None else lst[i]
        if pick(ip_property) not in (None, 'A', 'B'):
            raise ValueError(f"ip_property: None, 'A' или 'B', получено {pick(ip_property)!r}")
        m = pick(months, 12)
        own = object_value_share(pick(prev_share_values) if pick(prev_share_values) is not None else value * x, 1.0)   # НК ст. 603 п. 8 ч. 2: база прошлого периода
        if pick(ip_property) == 'B':                  # Р4.8-2 Б: глава 66, ставка 0,5% (НК ст. 592 п. 2 пп. 1))
            out.append(round(0.005 * own * m / 12, 2))
            continue
        others = list(pick(other_values, []) or [])
        if reading == 'B' and (others or pick(categories) not in (None, 'none')):
            raise ValueError('вариант Б со льготой или другими объектами не закодирован: tax_with_exemption')
        if reading == 'B':
            out.append(round(progressive_tax(value) * x * m / 12, 2))
            continue
        vals = [own] + others
        kw = dict(rented_out_flags=[bool(pick(rented_out, False))] + [False] * len(others), reading=exempt_reading, months=[m] + [12] * len(others),
                  age=pick(ages), by_object=True)
        bm = pick(benefit_months, 12)
        out.append(tax_with_exemption(vals, pick(categories), mrp, benefit_months=bm, **kw)[0])
    return out


def tax_base_choice(values: list[float], held_dec31: list[bool] | None = None, excluded: list[bool] | None = None) -> tuple[str, float]:
    """НК ст. 600 п. 12: объекты пп. 1) ст. 599: стоимость по каждому объекту, если совокупная стоимость на 31 декабря не больше 450 000 000; иначе совокупная стоимость (Н2-10).
    held_dec31: объект у плательщика на 31 декабря (по умолчанию все); excluded: не объект пп. 1) ст. 599 (вне РК, не на праве собственности, земельный участок): в совокупную
    стоимость не входят."""
    held = held_dec31 or [True] * len(values)
    excl = excluded or [False] * len(values)
    total = sum(v for v, h, e in zip(values, held, excl) if h and not e)
    return ('per_object', total) if total <= LIMIT_VALUE else ('aggregate', total)


def land_area_base(area: float) -> float:
    """НК ст. 600 п. 13: для земельных участков база: площадь."""
    return area


# --- Ставки (ст. 602) ---

def progressive_tax(value: float, is_object: bool = True) -> float:
    """НК ст. 602 п. 1: шкала по стоимости объекта: до 2 000 000: 0,05%; далее фиксированная сумма + процент с превышения; свыше 450 000 000: 2 946 600 + 2% с превышения.
    is_object: ст. 599: объект находится на территории РК и принадлежит на праве собственности; иначе не объект налога: 0."""
    if not is_object:
        return 0.0
    for hi, fixed, pct, lo in PROGRESSIVE:
        if value <= hi:
            return round(fixed + pct * (value - lo), 2)


def housing_land_rate(row: int, local_adj: float = 0.0, centre_rate: float | None = None, zoning_based: bool = True, individual: bool = False,
                      decided: date | None = None, tax_year: int | None = None, published: bool = True) -> float:
    """НК ст. 602 п. 2, 6: ставка за кв. м для земель жилищного фонда (графа 4 ст. 577); местный орган вправе повысить или понизить не более чем на 50%.
    Корректировка local_adj не применяется (ставка базовая), если решение: не на основании проектов (схем) зонирования (zoning_based=False); индивидуально для отдельного
    плательщика (individual=True, запрещено); принято позднее 1 декабря года, предшествующего tax_year (decided); не опубликовано (published=False)."""
    from nk.land.tax import settlement_rate
    if abs(local_adj) > 0.5 + 1e-12:
        raise ValueError('корректировка ставки жилой земли не более 50 процентов (НК ст. 602 п. 6)')
    if not zoning_based or individual or not published or not _in_force(decided, tax_year):
        local_adj = 0.0
    return settlement_rate(row, True, centre_rate) * (1 + local_adj)


def yard_plot_tax(area_m2: float, big_city: bool, reduced_above: bool = False, above_rate: float | None = None, settlement_land: bool = True,
                  built_area_m2: float = 0.0, is_object: bool = True) -> float:
    """НК ст. 602 п. 3: придомовой участок: города республиканского и областного значения, столица: до 1000 кв. м 0,20 тг за кв. м, свыше 6,00 (местное снижение до 0,20);
    прочие населённые пункты: до 5000 кв. м 0,20, свыше 1,00 (местное снижение до 0,20).
    settlement_land=False: участок не из земель населённых пунктов придомовым не считается (п. 3 ч. 3): ставка п. 4 (agri_lph_plot_tax). built_area_m2: часть участка, занятая жилым
    домом, строениями и сооружениями при нём, придомовой не является (п. 3 ч. 3; облагается по п. 2): вычитается из площади. is_object: ст. 599 пп. 2) участок на праве
    собственности и на территории РК; иначе 0."""
    if not is_object:
        return 0.0
    if not settlement_land:
        return agri_lph_plot_tax(area_m2 / 10_000)
    if not 0 <= built_area_m2 <= area_m2:
        raise ValueError('площадь застройки от 0 до площади участка')
    area_m2 = area_m2 - built_area_m2
    lim, hi = (1000, 6.0) if big_city else (5000, 1.0)
    if above_rate is not None:      # Б2-14 п. 5: местное снижение до любого значения от 0,20 до базовой ставки (6,00 или 1,00)
        if not 0.2 - 1e-12 <= above_rate <= hi + 1e-12:
            raise ValueError('ставка свыше лимита площади от 0,20 до базовой (НК ст. 602 п. 3)')
        hi = above_rate
    elif reduced_above:
        hi = 0.2
    return round(min(area_m2, lim) * 0.20 + max(0.0, area_m2 - lim) * hi, 2)


def agri_lph_plot_tax(area_ha: float) -> float:
    """НК ст. 602 п. 4: земли сельхозназначения и ЛПХ, садоводство, дачи: до 0,50 га включительно 20 тг за 0,01 га, свыше 100 тг за 0,01 га."""
    first = min(area_ha, 0.5) / 0.01 * 20
    rest = max(0.0, area_ha - 0.5) / 0.01 * 100
    return round(first + rest, 2)


def settlement_nonhousing_land_tax(row: int, area_m2: float, centre_rate: float | None = None) -> float:
    """НК ст. 602 п. 5: прочие земли населённых пунктов (кроме жилищного фонда): ставки графы 3 ст. 577."""
    from nk.land.tax import settlement_rate
    return round(settlement_rate(row, False, centre_rate) * area_m2, 2)


# --- Исчисление и уплата (ст. 603, 604) ---

def tax_for_months(annual: float, months: int) -> float:
    """НК ст. 603 п. 3: за период фактического владения: сумма / 12 × месяцев; месяц передачи не включается, месяц возникновения права включается; уничтожение: месяц включается (ст. 602 п. 7)."""
    return round(annual / 12 * months, 2)


def owned_months(acquired_month: int | None, transferred_month: int | None, destroyed_month: int | None = None) -> int:
    """НК ст. 603 п. 3, ст. 602 п. 7 ч. 2: с 1 числа месяца возникновения до 1 числа месяца передачи; при уничтожении, разрушении, сносе в расчёт включается месяц события."""
    start = (acquired_month - 1) if acquired_month else 0
    if destroyed_month:
        end = destroyed_month
    else:
        end = (transferred_month - 1) if transferred_month else 12
    return max(0, end - start)


def total_tax_aggregate(values: list[float]) -> list[float]:
    """НК ст. 604 п. 1: если совокупная стоимость на 31 декабря выше 450 000 000: совокупная сумма = по шкале ст. 602 п. 1 (строка 16) к совокупной базе; по каждому объекту:
    совокупная сумма × стоимость объекта / база."""
    total = sum(values)
    agg = progressive_tax(total)
    return [round(agg * v / total, 2) for v in values]


CATEGORIES = ('none', 'hero', 'veteran', 'disabled', 'orphan', 'parent_disabled_child', 'large_family_mother', 'lonely_pensioner', 'other', 'ip')   # НК ст. 597 п. 2 пп. 1)-6); None и 'none': без льготы


def _check_category(category) -> None:
    if category is not None and category not in CATEGORIES:
        raise ValueError(f'категория {category!r} вне перечня НК ст. 597 п. 2: None или {CATEGORIES}')


def _tax_less_exempt(v: float, u: float, reading: str) -> float:
    """Развилка Р2-14: налог по шкале ст. 602 п. 1 со стоимости v, из которой u освобождено по ст. 597 п. 2."""
    if v <= 0:
        return 0.0
    if reading == 'A':
        return progressive_tax(v - u)
    if reading == 'B':
        return progressive_tax(v) * (1 - u / v)
    return progressive_tax(v) - progressive_tax(u)


def tax_with_exemption(values: list[float], category: str, mrp: float = MRP_2026, rented_out_flags: list[bool] | None = None, reading: str = 'A',
                       allocation: str = 'largest_first', held_dec31: list[bool] | None = None, months: list[int] | None = None, age: int | None = None,
                       excluded: list[bool] | None = None, by_object: bool = False, benefit_months: int = 12) -> float | list[float]:
    """НК ст. 597 п. 2, 3 вместе со ст. 602 п. 1: налог по объектам пп. 1) ст. 599 с учётом «не плательщиков в пределах N МРП от общей стоимости всех объектов».
    Развилка Р2-14 (как переводить предел в налог): 'A': стоимость уменьшается на предел и шкала применяется к остатку; 'B': налог по шкале уменьшается пропорционально доле освобождённой стоимости;
    'C' (Е3-11 п. 2): освобождается нижняя часть стоимости: налог = налог(V) минус налог(предел), выигрыш постоянный (налог со стоимости, равной пределу) при V не ниже предела.
    allocation: к какому объекту отнести предел (норма молчит, допущение-переключатель): 'largest_first' (по умолчанию, прежний расчёт: по убыванию стоимости) или 'smallest_first'.
    Переданные в пользование или наём (п. 3) не участвуют в пределе (rented_out_flags). category вне перечня CATEGORIES: ValueError. age: возраст сироты (пп. 3), до 18 лет).
    excluded: объект не облагается у этого лица (ИП по объекту деятельности, ст. 597 п. 2 пп. 6), ip_not_payer; объект вне РК или не на праве собственности, ст. 599): не входит ни в налог, ни в базу.
    База (ст. 600 п. 12, sources/nk/st_0600.txt строки 280-283): совокупная стоимость объектов на 31 декабря (held_dec31, по умолчанию все) больше 450 000 000: совокупная база,
    налог по ставке последней части ст. 602 п. 1 (2 946 600 + 2% с превышения; progressive_tax в этой области даёт то же), по объектам: совокупная сумма x стоимость / база (ст. 604 п. 1 пп. 2));
    льгота уменьшает совокупную базу так же, как стоимость объекта (Р2-14). Иначе по каждому объекту отдельно.
    months: месяцы владения по объекту (ст. 603 п. 3, ст. 602 п. 7; считает owned_months; регистрация права после 1 января следующего года: 0, ст. 603 п. 1): налог / 12 x месяцев,
    только для объектов, облагаемых отдельно (ст. 603 п. 3 отсылает к сумме по п. 1 ст. 603; для совокупной суммы ст. 604 пересчёта по месяцам не называет, читается буквально).
    benefit_months: месяцы налогового периода, в которых действует право на льготу (ст. 603 п. 6: с 1 числа месяца возникновения, не с 1 числа месяца прекращения; считает
    benefit_months()): налог с льготой x месяцы / 12 + налог без льготы x (12 - месяцы) / 12.
    by_object=True: список сумм по объектам. Пример: ветеран, квартира 30 000 000: предел 1 500 x 4 325 = 6 487 500: A 64 162,50; B 96 600 x (1 - 6 487 500 / 30 000 000) = 75 710,25;
    две квартиры по 300 000 000 без льготы: 2 946 600 + 2% x 150 000 000 = 5 946 600 (было 3 693 200 по каждой отдельно)."""
    if reading not in ('A', 'B', 'C'):
        raise ValueError(reading)
    if allocation not in ('largest_first', 'smallest_first'):
        raise ValueError(f"allocation: 'largest_first' или 'smallest_first', получено {allocation!r}")
    _check_category(category)
    if benefit_months != 12:
        if not 0 <= benefit_months <= 12:
            raise ValueError('benefit_months 0-12')
        kw = dict(reading=reading, allocation=allocation, held_dec31=held_dec31, months=months, excluded=excluded, by_object=True)
        w = tax_with_exemption(values, category, mrp, rented_out_flags, age=age, **kw)
        wo = tax_with_exemption(values, None, mrp, rented_out_flags, **kw)
        out = [(a * benefit_months + b * (12 - benefit_months)) / 12 for a, b in zip(w, wo)]   # НК ст. 603 п. 6
        return [round(x, 2) for x in out] if by_object else round(sum(out), 2)
    n = len(values)
    flags = rented_out_flags or [False] * n
    excl = excluded or [False] * n
    held = held_dec31 or [True] * n
    mon = months or [12] * n
    if not len(flags) == len(excl) == len(held) == len(mon) == n or any(not 0 <= m <= 12 for m in mon):
        raise ValueError('длины списков и месяцы владения 0-12')
    eligible = [v for v, r, e in zip(values, flags, excl) if not r and not e]
    left = exempt_value(category, sum(eligible), mrp, age=age)
    order = sorted(range(n), key=(lambda i: -values[i]) if allocation == 'largest_first' else (lambda i: values[i]))
    used = [0.0] * n
    for i in order:
        if flags[i] or excl[i]:
            continue
        used[i] = min(values[i], left)
        left -= used[i]
    agg = [i for i in range(n) if held[i] and not excl[i]]
    base = sum(values[i] for i in agg)
    aggregate = base > LIMIT_VALUE                       # НК ст. 600 п. 12 пп. 2)
    out = [0.0] * n
    if aggregate:
        t = _tax_less_exempt(base, sum(used[i] for i in agg), reading)
        for i in agg:
            out[i] = t * values[i] / base                # НК ст. 604 п. 1 пп. 2)
    for i in range(n):
        if excl[i] or (aggregate and i in agg):
            continue
        out[i] = _tax_less_exempt(values[i], used[i], reading) * mon[i] / 12
    if by_object:
        return [round(x, 2) for x in out]
    return round(sum(out), 2)


def assessment_deadline(year: int, reading_64: str = 'B') -> date:
    """НК ст. 603 п. 1, ст. 604 п. 1: исчисление налоговыми органами не позднее 1 июля года, следующего за налоговым периодом (срок органа, не обязательство плательщика: ст. 64 п. 2 не применяется, перенос по закону «О правовых актах», см. reading_64).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 1, 7, 1), reading_64)


def transferor_tax(value_prev_period: float, months: int) -> float:
    """НК ст. 603 п. 8 ч. 2: налог лица, передающего право собственности, за фактический период владения исчисляется по налоговой базе, определённой за налоговый период,
    предшествующий году передачи (value_prev_period), по шкале ст. 602 п. 1: сумма / 12 x месяцев (п. 3). Пример: база прошлого года 30 000 000, передача в августе (7 месяцев): 96 600 / 12 x 7 = 56 350."""
    return tax_for_months(progressive_tax(value_prev_period), months)


def total_tax(values: list[float], held_dec31: list[bool] | None = None, months: list[int] | None = None, excluded: list[bool] | None = None,
              shares: list[float] | None = None, share_reading: str = 'A', owner_kind: str = 'individual', category: str | None = None, mrp: float = MRP_2026,
              rented_out_flags: list[bool] | None = None, reading: str = 'A', age: int | None = None, by_object: bool = False) -> float | list[float]:
    """Налог по объектам пп. 1) ст. 599: по каждому объекту отдельно по шкале (ст. 600 п. 12 пп. 1)) либо совокупно (пп. 2), ст. 604). Без новых параметров: прежний расчёт.
    Расчёт делает tax_with_exemption (одна реализация): held_dec31 (объект на 31 декабря, ст. 600 п. 12), months (месяцы владения, ст. 603 п. 3, ст. 602 п. 7; регистрация права
    после 1 января следующего года: 0, ст. 603 п. 1), excluded (не объект пп. 1) ст. 599 у этого лица: земельный участок, его налог по площади, ст. 600 п. 13; вне РК; не на праве
    собственности; ИП по объекту деятельности, ст. 597 п. 2 пп. 6)), category, mrp, rented_out_flags, reading, age (льготы ст. 597 п. 2, 3), by_object (суммы по объектам, ст. 604 п. 1 пп. 2)).
    owner_kind: 'individual' или 'legal' (собственник юрлицо не плательщик налога физлиц, ст. 597 п. 1: 0).
    shares: доли лица в общей долевой собственности по объектам (values: стоимость всего объекта), развилка Р2-12: share_reading 'A' (по умолчанию, ст. 600 п. 10: шкала к доле стоимости),
    'B' (ст. 603 п. 4: налог со всего объекта x доля, только без льготы и без совокупной базы; совокупная база по п. 10 всегда из долей)."""
    if owner_kind not in ('individual', 'legal'):
        raise ValueError(f"owner_kind: 'individual' или 'legal', получено {owner_kind!r}")
    if share_reading not in ('A', 'B'):
        raise ValueError(f"share_reading: 'A' или 'B', получено {share_reading!r}")
    if owner_kind == 'legal':
        return [0.0] * len(values) if by_object else 0.0
    vals = [v * s for v, s in zip(values, shares)] if shares is not None else list(values)
    kw = dict(rented_out_flags=rented_out_flags, reading=reading, held_dec31=held_dec31, months=months, age=age, excluded=excluded, by_object=True)
    out = tax_with_exemption(vals, category, mrp, **kw)
    if shares is not None and share_reading == 'B':
        if category not in (None, 'none'):
            raise ValueError('share_reading B со льготой не закодировано: shared_object_tax')
        held = held_dec31 or [True] * len(vals)
        excl = excluded or [False] * len(vals)
        if sum(v for v, h, e in zip(vals, held, excl) if h and not e) <= LIMIT_VALUE:
            mon = months or [12] * len(vals)
            out = [0.0 if e else round(progressive_tax(v) * s * m / 12, 2) for v, s, m, e in zip(values, shares, mon, excl)]
    return out if by_object else round(sum(out), 2)


def payment_date(year: int, reading_2421: str = 'B') -> date:
    """НК ст. 603 п. 7, ст. 604 п. 2: не позднее 1 октября года, следующего за периодом; исчисление органами не позднее 1 июля (п. 1).
    НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): последний день срока нерабочий: срок в ближайший следующий рабочий день
    (nk/core/calendar.py::next_workday). Развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос, 'A' без переноса (прежнее поведение); иное: ValueError.
    Пример: 2027 год: 01.10.2028 воскресенье -> 02.10.2028."""
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421 {reading_2421!r}: допустимы ('A', 'B') (Р2-4-21)")
    d = date(year + 1, 10, 1)
    if reading_2421 == 'B':
        from nk.core.calendar import next_workday   # НК ст. 64 п. 2 ч. 2
        d = next_workday(d)
    return d


def transferor_payment_deadline() -> str:
    """НК ст. 603 п. 8: передающий право собственности: не позднее дня государственной регистрации; база за период, предшествующий году передачи."""
    return 'not later than state registration day'


def land_rate_after_category_change(old_row: int) -> float:
    """НК ст. 603 п. 9, 10, ст. 600 п. 11: при изменении границ и переводе населённого пункта в другую категорию за год перехода берётся прежняя категория."""
    return float(old_row)


def benefit_months(right_from_month: int | None, right_to_month: int | None) -> int:
    """НК ст. 603 п. 6: льготы пп. 1)-5) п. 2 ст. 597 при возникновении права применяются с 1 числа месяца возникновения, при прекращении не применяются с 1 числа месяца прекращения."""
    start = (right_from_month - 1) if right_from_month else 0
    end = (right_to_month - 1) if right_to_month else 12
    return max(0, end - start)


def business_use_regime(valued_by_state_corp_600_and_rented_for_living: bool) -> str:
    """НК ст. 601: объекты физлица (в т. ч. частная практика), используемые в предпринимательской деятельности: налог по главам 64, 65, 66 как для ИП на упрощённой декларации
    (база по п. 6 ст. 591); не признаются таковыми жильё и иные объекты с базой по ст. 600 (налог исчисляют органы), а также земельный участок под ними, если сдано исключительно для проживания
    и не выведено из жилого фонда. Возвращает 'chapter_67' или 'chapters_64_66'."""
    return 'chapter_67' if valued_by_state_corp_600_and_rented_for_living else 'chapters_64_66'


# --- Стоимость жилища популяции по ст. 600 (Е3-12) ---
# В популяции категория населённого пункта не задана. Допущение (калибровка приблизительная, источник не загружен, NEED_SOURCES.md):
# доли жилья по строкам ст. 600 п. 2: Алматы, Шымкент, Астана (строки 1-3) около 24% населения (около 4,8 из 20 млн), прочие областные центры
# (строки 4-20) 18%, города областного значения (21) 12%, районного значения (22) 10%, поселки (23) 7%, села (24) 29%.
SETTLEMENT_SHARES = ((1, 0.08), (2, 0.06), (3, 0.10), (4, 0.18), (21, 0.12), (22, 0.10), (23, 0.07), (24, 0.29))   # сумма 1,00


def settlement_row(hh_id: int, shares=SETTLEMENT_SHARES, known_row: int | None = None, row_before_boundary_change: int | None = None) -> int:
    """Строка таблицы ст. 600 п. 2 для домохозяйства: детерминированно по hh_id (равномерная величина от Фибоначчиева хэша), доли shares.
    Строка 4 означает «прочие областные центры»: Сб у всех строк 4-20 одинаковая (36 000).
    Строки вне таблицы п. 2 (1-24) или доли в сумме не 1: ValueError. known_row: категория населённого пункта известна (классификатор административно-территориальных
    объектов, п. 2 ч. 2): берётся она. row_before_boundary_change: п. 11: населённый пункт в налоговом периоде переведён в границы другой единицы: строка прежней категории."""
    for r in [row for row, _ in shares] + [x for x in (known_row, row_before_boundary_change) if x is not None]:
        if r not in BASE_COST:
            raise ValueError(f'строка {r} вне таблицы НК ст. 600 п. 2 (1-24)')
    if abs(sum(x for _, x in shares) - 1.0) > 1e-9:
        raise ValueError('доли строк в сумме должны быть 1')
    if row_before_boundary_change is not None:
        return row_before_boundary_change
    if known_row is not None:
        return known_row
    u = ((hh_id + 1) * 0.6180339887498949) % 1.0
    acc = 0.0
    for row, share in shares:
        acc += share
        if u < acc:
            return row
    return shares[-1][0]


MRP_2025 = 3932      # МРП на 01.01.2025, год установления Сб (как K_MRP_2026)


def statutory_value(area_m2: float, base_row: int, k_physical: float = 1.0, k_func: float = 1.0, k_zone: float = 1.0, k_mrp_: float = K_MRP_2026,
                    k_lux: float = 1.0, mrp_current: float | None = None, mrp_prev: float = MRP_2026, k_mrp_reading: str = 'A') -> float:
    """НК ст. 600 п. 1: стоимость для налога С = Сб x S x К физ x К функц x К зон x К изм.мрп x К роск при К = 1 (в популяции нет года ввода,
    износа, этажа, зоны; К физ = 1 завышает стоимость старого жилья, К функц, К зон = 1 нейтральны). К изм.мрп по умолчанию K_MRP_2026 (п. 7, Б3-8).
    Предел 450 000 000 (п. 12) не ограничивает стоимость, а выбирает базу: по объектам или совокупную (ст. 604, total_tax).
    k_lux: К роск (п. 8, от 1 до 1,5; проверяет housing_value). mrp_current: МРП года начисления; задан: К изм.мрп по развилке Р3.6-1 вместо k_mrp_: k_mrp_reading 'A'
    (по умолчанию: за один год, mrp_current / mrp_prev, п. 7) или 'B' (накопленный с года установления Сб: mrp_current / МРП 2025 = 3 932)."""
    if k_mrp_reading not in ('A', 'B'):
        raise ValueError(f"k_mrp_reading: 'A' или 'B', получено {k_mrp_reading!r}")
    if mrp_current is not None:
        k_mrp_ = mrp_current / (mrp_prev if k_mrp_reading == 'A' else MRP_2025)
    return housing_value(base_row, area_m2, k_physical, k_func, k_zone, k_mrp_, k_lux)
