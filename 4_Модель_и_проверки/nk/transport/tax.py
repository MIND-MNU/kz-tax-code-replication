"""Налог на транспортные средства (НК ст. 563-569, главы 59-61).
Деньги: тенге; ставки в МРП на 1 января года (ст. 565 п. 2)."""
from dataclasses import dataclass, replace
from math import floor

MRP_2026 = 4325                      # sources/budget2026_rus.txt ст. 7 пп. 4)
SURCHARGE_TENGE = 7                  # НК ст. 565 п. 4: 7 тенге за каждую единицу превышения нижней границы градации
CAR_SURCHARGE_FROM_CC = 1500         # НК ст. 565 п. 4: легковые свыше 1500 куб. см
AGRI_REDUCTION = 0.70                # НК ст. 566 п. 2: уменьшение на 70 процентов суммы налога
AIRCRAFT_RATE_PER_KW = 0.04          # НК ст. 565 п. 1 таблица, п. 7: 4 процента МРП с каждого киловатта
RAIL_RATE_PER_KW = 0.01              # НК ст. 565 п. 1 таблица, п. 8: 1 процент МРП с каждого киловатта общей мощности
KINDS = ('car', 'truck', 'special', 'tractor', 'bus', 'moto', 'small_boat', 'boat', 'aircraft', 'rail', 'trailer',
         'quarry_dump_truck', 'medical', 'sea_ship_international', 'special_property_taxed')

# Ставки легковых по объёму двигателя: (верхняя граница включительно, МРП, нижняя граница градации для надбавки)
CAR_GRADES = ((1100, 1, 0), (1500, 2, 1100), (2000, 3, 1500), (2500, 6, 2000), (3000, 9, 2500), (4000, 15, 3000), (float('inf'), 117, 4000))
TRUCK_GRADES = ((1.0, 3), (1.5, 5), (5.0, 7), (float('inf'), 9))             # по грузоподъёмности, тонн, включительно
BUS_GRADES = ((12, 9), (25, 14), (float('inf'), 20))                          # по посадочным местам, включительно
MOTO_GRADES = ((55.0, 1), (float('inf'), 10))                                 # кВт включительно (ст. 565 п. 1 строка 5)
BOAT_GRADES = ((160, 6), (500, 18), (1000, 32), (float('inf'), 55))           # лошадиные силы включительно (строка 6)
TRACTOR_MRP = 3                                                               # строка 3


@dataclass
class Vehicle:
    kind: str
    engine_cc: int = 0           # легковые
    payload_t: float = 0.0       # грузовые и специальные: грузоподъёмность (ст. 565 п. 7)
    seats: int = 0               # автобусы
    power_kw: float = 0.0        # мотоциклы, летательные, ж/д
    power_hp: float = 0.0        # катера, суда
    year_made: int = 2026        # год выпуска (ст. 565 п. 6)
    aircraft_bought_abroad_after_1999_04_01: bool = False   # ст. 565 п. 5
    dump_truck_payload_t: float = 0.0                       # ст. 564 п. 2 пп. 1)
    agri_specialized: bool = False                          # ст. 563 п. 3 пп. 1): специализированная сельхозтехника из перечня, используется в собственном производстве
    pickup: bool = False                                    # ст. 563 п. 3 пп. 2) абз. 3: легковой автомобиль-пикап (облагается как легковой по ст. 565 п. 3)
    wheelchair: bool = False                                # ст. 563 п. 3 пп. 6): мотоколяска (kind 'moto' с этим признаком); мотоцикл, мотороллер, мотосани мотоколяской не являются
    used_in_regime: bool = True                             # ст. 563 п. 3 пп. 2): используется в деятельности, на которую распространяется спецрежим КФХ

    def __post_init__(self):
        _check_kind(self)


def _check_kind(v: 'Vehicle') -> None:
    """Вид средства только из перечня KINDS (НК ст. 564 п. 1, ст. 565 п. 1 таблица): опечатка в виде ('легковой', 'прицеп') не должна молча
    менять объект, надбавку или льготу."""
    if v.kind not in KINDS:
        raise ValueError(f'вид транспортного средства {v.kind!r}: допустимы {KINDS}')


def is_object(v: Vehicle, registered_in_kz: bool = True) -> bool:
    """НК ст. 564 п. 1: транспортные средства (кроме прицепов), зарегистрированные и (или) состоящие на учёте в РК;
    п. 2: не объекты: карьерные самосвалы от 40 т, специализированные медицинские, морские суда международного реестра,
    специальные автомобили, облагаемые налогом на имущество. Вид вне KINDS: ValueError."""
    _check_kind(v)
    if not registered_in_kz or v.kind == 'trailer':
        return False
    if v.kind == 'quarry_dump_truck' and v.dump_truck_payload_t >= 40:
        return False
    return v.kind not in ('medical', 'sea_ship_international', 'special_property_taxed')


def service_years(v: Vehicle, year: int) -> int:
    """НК ст. 565 п. 6: срок эксплуатации исходя из года выпуска (разница календарных лет). Развилка Р2-1."""
    return year - v.year_made


# НК ст. 565 п. 3 (sources/nk/st_0565.txt:71-78): легковые категория B (BE, B1), грузовые C (CE, C1E, C1), автобусы D (DE, D1E, D1);
# «для целей налогообложения применяется категория на право управления транспортным средством».
LICENSE_KIND = {'B': 'car', 'BE': 'car', 'B1': 'car', 'C': 'truck', 'CE': 'truck', 'C1E': 'truck', 'C1': 'truck',
                'D': 'bus', 'DE': 'bus', 'D1E': 'bus', 'D1': 'bus'}


def kind_by_license(v: Vehicle, license_category: str | None = None) -> str:
    """НК ст. 565 п. 3: вид легкового, грузового автомобиля и автобуса определяется категорией на право управления (license_category);
    None: вид задаёт вызывающий (v.kind). Категория меняет только виды 'car', 'truck', 'bus'; специальные автомобили (п. 3 пп. 3)) по
    оборудованию, прочие виды категорией не определяются. Категория вне перечня: ValueError."""
    _check_kind(v)
    if license_category is None:
        return v.kind
    if license_category not in LICENSE_KIND:
        raise ValueError(f'категория {license_category!r}: допустимы {tuple(LICENSE_KIND)}')
    return LICENSE_KIND[license_category] if v.kind in ('car', 'truck', 'bus') else v.kind


def rate_mrp(v: Vehicle, license_category: str | None = None) -> float:
    """НК ст. 565 п. 1 таблица: ставка в МРП (для летательных и ж/д на 1 кВт, дробное значение).
    license_category: категория на право управления (ст. 565 п. 3, kind_by_license); None: по v.kind, как раньше.
    Пример: фургон kind 'truck' 1 т, 2 400 куб. см, категория B: легковой, 6 МРП (без категории 3 МРП)."""
    k = kind_by_license(v, license_category)
    if k == 'car':
        return next(m for hi, m, _ in CAR_GRADES if v.engine_cc <= hi)
    if k in ('truck', 'special'):
        return next(m for hi, m in TRUCK_GRADES if v.payload_t <= hi)
    if k == 'tractor':
        return TRACTOR_MRP
    if k == 'bus':
        return next(m for hi, m in BUS_GRADES if v.seats <= hi)
    if k in ('moto', 'small_boat'):
        return next(m for hi, m in MOTO_GRADES if v.power_kw <= hi)
    if k == 'boat':
        return next(m for hi, m in BOAT_GRADES if v.power_hp <= hi)
    if k == 'aircraft':
        return AIRCRAFT_RATE_PER_KW * v.power_kw
    if k == 'rail':
        return RAIL_RATE_PER_KW * v.power_kw
    raise ValueError(k)


def payload_when_not_stated(max_permitted_mass_kg: float, unladen_mass_kg: float) -> float:
    """НК ст. 565 п. 7 часть вторая: если грузоподъёмность не указана в инструкции (руководстве), она равна разности между разрешённой максимальной массой и массой
    без нагрузки (массой снаряжённого транспортного средства). Возвращает тонны. Пример: 7 500 кг и 4 100 кг: 3,4 т (ставка 7 МРП, градация свыше 1,5 до 5 т)."""
    return max(max_permitted_mass_kg - unladen_mass_kg, 0.0) / 1000.0


def surcharge(v: Vehicle) -> float:
    """НК ст. 565 п. 4: легковые свыше 1500 куб. см: 7 тенге за каждую единицу превышения нижней границы градации п. 1. Вид вне KINDS: ValueError."""
    _check_kind(v)
    if v.kind != 'car' or v.engine_cc <= CAR_SURCHARGE_FROM_CC:
        return 0.0
    lo = next(low for hi, _, low in CAR_GRADES if v.engine_cc <= hi)
    return SURCHARGE_TENGE * (v.engine_cc - lo)


def car_age_coef(years: int) -> float:
    """НК ст. 565 п. 8: свыше 10 до 20 лет включительно 0,7; свыше 20 лет 0,5."""
    return 0.5 if years > 20 else (0.7 if years > 10 else 1.0)


def aircraft_age_coef(v: Vehicle, years: int) -> float:
    """НК ст. 565 п. 5: приобретённые после 1 апреля 1999 за пределами РК: свыше 5 до 15 лет включительно 2,0; свыше 15 лет 3,0."""
    if v.kind != 'aircraft' or not v.aircraft_bought_abroad_after_1999_04_01:
        return 1.0
    return 3.0 if years > 15 else (2.0 if years > 5 else 1.0)


def annual_tax(v: Vehicle, year: int = 2026, mrp: float = MRP_2026, coef_on_surcharge: bool = True, license_category: str | None = None) -> float:
    """Годовая сумма налога по одному транспортному средству (НК ст. 565, 566 п. 1).
    coef_on_surcharge: развилка Р2-2. True: поправочный коэффициент п. 8 применяется ко всей сумме налога (ставка + надбавка п. 4);
    False: только к ставке в МРП, надбавка не уменьшается.
    license_category: категория на право управления (ст. 565 п. 3): вид по категории, затем ставка, надбавка п. 4 и коэффициент п. 8
    как у этого вида; None: по v.kind. Пример: грузовой фургон 1,5 т, 2 900 куб. см, категория B: 9 x 4 325 + 7 x 400 = 41 725 (без категории 5 МРП)."""
    if license_category is not None:
        kind = kind_by_license(v, license_category)
        if kind != v.kind:
            v = replace(v, kind=kind)
    if not is_object(v):
        return 0.0
    years = service_years(v, year)
    base = rate_mrp(v) * mrp
    if v.kind == 'car':
        c = car_age_coef(years)
        add = surcharge(v)
        return round((base + add) * c if coef_on_surcharge else base * c + add, 2)
    return round(base * aircraft_age_coef(v, years), 2)


def legal_entity_agri_reduction(tax: float, vehicle_is_specialized_machinery: bool, agri_producer_or_coop: bool) -> float:
    """НК ст. 566 п. 2: производители сельхозпродукции, аквакультуры, сельхозкооперативы (ст. 357 п. 2 пп. 1), 2)) уменьшают
    налог на 70 процентов, кроме транспортных средств, указанных в ст. 563 п. 3 пп. 1) (спецтехника из перечня: она освобождена совсем)."""
    if not agri_producer_or_coop or vehicle_is_specialized_machinery:
        return tax
    return round(tax * (1 - AGRI_REDUCTION), 2)


def months_taxed(months_owned: int) -> int:
    if not 0 <= months_owned <= 12:
        raise ValueError('месяцев 0..12')
    return months_owned


def tax_for_period(annual: float, months: int) -> float:
    """НК ст. 566 п. 3: за период фактического нахождения: годовая сумма / 12 * число месяцев."""
    return round(annual / 12 * months_taxed(months), 2)


def months_for_transfer(acquired_month: int | None, transferred_month: int | None) -> int:
    """НК ст. 566 п. 4, 5, 7: месяц (1..12) приобретения и месяц передачи права. Приобретающая сторона платит с 1-го числа месяца
    приобретения, передающая - до 1-го числа месяца передачи (месяц передачи у передающей не считается, месяц приобретения у
    приобретающей считается). None: право было на начало года (приобретение) или сохранено до конца года (передача).
    Один и тот же месяц приобретения и передачи: 0 месяцев (с 1-го числа до 1-го числа)."""
    start = (acquired_month - 1) if acquired_month else 0
    end = (transferred_month - 1) if transferred_month else 12
    return max(0, end - start)


def stolen_months(months_in_period: int, stolen_registration_month: int | None, returned_month: int | None = None) -> int:
    """НК ст. 566 п. 6: начисление прекращается с даты регистрации заявления об угоне, возобновляется с даты прекращения дела
    и возврата. Считаем по целым месяцам: месяц регистрации заявления не начисляется (допущение; п. 6 говорит о дате, а не о
    месяце: развилка Р2-3), месяц возврата начисляется."""
    if stolen_registration_month is None:
        return months_in_period
    stop = stolen_registration_month - 1
    resume = (returned_month - 1) if returned_month else 12
    return max(0, months_in_period - max(0, resume - stop))


def stolen_year_share(year_days: int, stolen_doy: int | None, returned_doy: int | None = None, reading: str = 'A', months: int | None = None) -> float:
    """НК ст. 566 п. 6, развилка Р2-3 (А2-35): доля года, за которую начисляется налог при угоне. Вариант А: целыми месяцами (months = результат stolen_months, доля months / 12);
    вариант Б: по дням с даты регистрации заявления (stolen_doy, номер дня года) до даты возврата (returned_doy; нет возврата: до конца года), начислено year_days - дни угона.
    Пример: угон 15 марта (74-й день), возврат 10 августа (222-й): А 7/12, Б (365 - 148) / 365."""
    if reading == 'A':
        if months is None:
            raise ValueError('months')
        return months / 12
    if reading != 'B':
        raise ValueError(reading)
    if stolen_doy is None:
        return 1.0
    stop = (returned_doy if returned_doy else year_days) - stolen_doy
    return max(0, year_days - stop) / year_days


# --- Освобождения (ст. 563 п. 3-6) ---

def kfh_trucks_exempt_units(arable_ha: float, truck_power_kw: float) -> float:
    """НК ст. 563 п. 3 пп. 2): КФХ на спецрежиме: грузовые автомобили с предельной суммарной мощностью 1000 кВт на 1000 га пашни
    (сенокосов, пастбищ), соотношение 1:1, на одно КФХ. Число единиц = норма мощности / мощность одного грузового автомобиля
    (однотипные автомобили; для разных мощностей норма не определена: развилка Р2-4). Округление по round_units;
    менее одной единицы: освобождается один грузовой автомобиль с наименьшей мощностью (возвращаем 1.0)."""
    norm_kw = 1000.0 * arable_ha / 1000.0
    units = norm_kw / truck_power_kw
    return 1.0 if units < 1 else round_units(units)


def kfh_trucks_exempt_set(arable_ha: float, truck_powers_kw: list[float]) -> int:
    """НК ст. 563 п. 3 пп. 2), развилка Р2-4, вариант Б (А2-35): освобождаются любые грузовые автомобили, пока суммарная мощность не превысит норму (1000 кВт на 1000 га);
    набор жадно с наименьшей мощности; если не помещается ни один: освобождается один с наименьшей мощностью. Возвращает число освобождаемых единиц.
    Пример: 500 га (норма 500 кВт), машины 200, 250, 300: освобождаются 200 и 250 (450), третья не помещается: 2."""
    if not truck_powers_kw:
        return 0
    norm = arable_ha
    total, n = 0.0, 0
    for w in sorted(truck_powers_kw):
        if total + w > norm:
            break
        total += w
        n += 1
    return max(n, 1)


def round_units(x: float) -> float:
    """НК ст. 563 п. 3 пп. 2) (последние части): если по итогам расчёта более одной единицы с дробной частью 0,5 и выше, округление до целых;
    ниже 0,5 не округляется (остаётся дробным); менее одной единицы: освобождается одна единица с наименьшей мощностью (обрабатывает вызывающий)."""
    if x > 1:
        frac = x - floor(x)
        return floor(x) + 1 if frac >= 0.5 else x
    return x


def person_exempt_count(category5_or_6: bool) -> int:
    """НК ст. 563 п. 3 пп. 5), 6), п. 4: освобождение по одному автотранспортному средству (независимо от числа категорий)."""
    return 1 if category5_or_6 else 0


def _best(taxes: list[float], idxs: list[int]) -> int | None:
    """Индекс средства с наибольшей суммой налога среди idxs (норма не говорит, какое из нескольких освобождать, берём по аналогии с п. 5 то, что выгоднее)."""
    return max(idxs, key=lambda i: taxes[i]) if idxs else None


def org_tax(vehicles: list[Vehicle], year: int, person: str, transferred_to_use: bool = False, arable_ha: float = 0.0,
            truck_reading: str = 'A', mrp: float = MRP_2026, coef_on_surcharge: bool = True) -> float:
    """Налог плательщика-организации (или КФХ) с учётом освобождений НК ст. 563 п. 3 части первой пп. 1)-4) (Б2-1, Б2-2).
    person: 'agri_legal' (пп. 1): юрлицо-производитель по ст. 357 п. 2 пп. 1), 2), глава или член КФХ: освобождена специализированная сельхозтехника из перечня, agri_specialized);
    'state' (пп. 3): государственные учреждения и государственные учебные заведения среднего образования: все средства;
    'disabled_ngo' (пп. 4): общественные объединения лиц с инвалидностью: один легковой до 3000 куб. см и один автобус;
    'kfh_regime' (пп. 2): глава и члены КФХ на спецрежиме по средствам, используемым в деятельности режима (used_in_regime): один легковой до 2500 куб. см,
    один пикап, грузовые по мощности (1000 кВт на 1000 га пашни, arable_ha). Часть вторая п. 3: при передаче в пользование, доверительное управление, аренду
    пп. 1), 2), 4) не применяются (transferred_to_use); пп. 3) применяется. Развилка Р2-Б2-2 (truck_reading): дробное число грузовых ниже 0,5: 'A' дробная часть
    освобождается долей (2,4 единицы), 'B' отбрасывается (2 единицы). Пример: комбайн из перечня у производителя: 0 вместо 12 975.
    'kfh_regime' включает и пп. 1): глава и члены КФХ названы в пп. 1) без условия о режиме, поэтому спецтехника из перечня (agri_specialized)
    у КФХ на спецрежиме тоже освобождена (раньше облагалась), такие средства в норматив грузовых пп. 2) не входят."""
    taxes = [annual_tax(v, year, mrp, coef_on_surcharge) for v in vehicles]
    return round(sum(taxes) - sum(_org_exempt(vehicles, taxes, person, transferred_to_use, arable_ha, truck_reading)), 2)


def _org_exempt(vehicles: list[Vehicle], taxes: list[float], person: str, transferred_to_use: bool = False, arable_ha: float = 0.0,
                truck_reading: str = 'A') -> list[float]:
    """Освобождённая сумма по каждому средству по НК ст. 563 п. 3 пп. 1)-4) (правила в докстринге org_tax)."""
    exempt = [0.0] * len(vehicles)
    if person == 'state':
        exempt = list(taxes)
    elif transferred_to_use:
        pass
    elif person == 'agri_legal':
        exempt = [t if v.agri_specialized else 0.0 for v, t in zip(vehicles, taxes)]
    elif person == 'disabled_ngo':
        for idx in (_best(taxes, [i for i, v in enumerate(vehicles) if v.kind == 'car' and v.engine_cc <= 3000]),
                    _best(taxes, [i for i, v in enumerate(vehicles) if v.kind == 'bus'])):
            if idx is not None:
                exempt[idx] = taxes[idx]
    elif person == 'kfh_regime':
        # НК ст. 563 п. 3 пп. 1) (sources/nk/st_0563.txt:8): «глава и (или) члены крестьянского или фермерского хозяйства – по ...
        # специализированной сельскохозяйственной технике, включенной в перечень»: условия о режиме нет, действует и на спецрежиме КФХ
        for i, v in enumerate(vehicles):
            if v.agri_specialized:
                exempt[i] = taxes[i]
        use = [i for i, v in enumerate(vehicles) if v.used_in_regime and not v.agri_specialized]
        for idx in (_best(taxes, [i for i in use if vehicles[i].kind == 'car' and not vehicles[i].pickup and vehicles[i].engine_cc <= 2500]),
                    _best(taxes, [i for i in use if vehicles[i].kind == 'car' and vehicles[i].pickup])):
            if idx is not None:
                exempt[idx] = taxes[idx]
        trucks = sorted((i for i in use if vehicles[i].kind == 'truck'), key=lambda i: -taxes[i])
        if trucks and arable_ha > 0:
            norm_kw = arable_ha                      # 1000 кВт на 1000 га
            avg_kw = sum(vehicles[i].power_kw for i in trucks) / len(trucks)
            units = norm_kw / avg_kw if avg_kw else 0.0
            if units < 1:
                small = min(trucks, key=lambda i: vehicles[i].power_kw)       # пп. 2) ч. последняя: один грузовой с наименьшей мощностью
                exempt[small] = taxes[small]
            else:
                u = round_units(units) if truck_reading == 'A' else (floor(units) + 1 if units - floor(units) >= 0.5 else floor(units))
                for i in trucks:
                    take = min(1.0, u)
                    exempt[i] = taxes[i] * take
                    u -= take
                    if u <= 0:
                        break
    else:
        raise ValueError(person)
    return exempt


def benefit_target(taxes: list[float], excluded: list[bool] | None = None) -> int | None:
    """НК ст. 563 п. 5: при нескольких автотранспортных средствах освобождение по тому, у которого наибольшая сумма исчисленного налога.
    excluded: НК ст. 563 п. 4: нельзя применять к легковому автомобилю свыше 4000 куб. см, по которому регистрационные действия по смене
    собственника после 31.12.2013. Возвращает индекс или None."""
    excluded = excluded or [False] * len(taxes)
    cand = [(t, i) for i, t in enumerate(taxes) if not excluded[i]]
    return max(cand)[1] if cand else None


def excluded_from_person_benefit(v: Vehicle, owner_change_registered_after_2013: bool) -> bool:
    """НК ст. 563 п. 4: исключение: легковой автомобиль свыше 4000 куб. см со сменой собственника после 31.12.2013. Вид вне KINDS: ValueError."""
    _check_kind(v)
    return v.kind == 'car' and v.engine_cc > 4000 and owner_change_registered_after_2013


def benefit_months(right_from_month: int | None, right_to_month: int | None) -> int:
    """НК ст. 563 п. 6: право возникло: применяется с 1-го числа месяца возникновения; прекратилось: не применяется с 1-го числа месяца
    прекращения. right_from_month None: право на начало года; right_to_month None: до конца года."""
    start = (right_from_month - 1) if right_from_month else 0
    end = (right_to_month - 1) if right_to_month else 12
    return max(0, end - start)


AUTO_KINDS_5 = ('car', 'truck', 'special', 'tractor', 'bus', 'moto')   # ст. 563 п. 3 пп. 5): автотранспортные средства (без катеров, судов, летательных, ж/д)
# тракторы: ст. 565 п. 1 строка 3 (sources/nk/st_0565.txt:36) «Тракторы, ... и другие автотранспортные средства»: трактор автотранспортное средство
AUTO_KINDS_6 = ('car', 'truck', 'special', 'bus')              # пп. 6): автомобили (ст. 565 п. 3 пп. 2)-4): легковые, грузовые, специальные, автобусы); мотоколяски: 'moto' с признаком wheelchair (Б2-10)


def person_tax(vehicles: list[Vehicle], year: int, benefit: bool, benefit_months_n: int = 12, owner_change_after_2013=None,
               mrp: float = MRP_2026, coef_on_surcharge: bool = True, transferred_to_use: bool = False, category: str = '5',
               kfh: str | None = None, arable_ha: float = 0.0, truck_reading: str = 'A') -> float:
    """Налог физического лица по всем объектам с учётом освобождения по одному средству (ст. 563 п. 3 пп. 5), 6), п. 4-6).
    transferred_to_use: передача в пользование, доверительное управление или аренду лишает освобождения пп. 1), 2), 4) части первой
    п. 3 (на пп. 5), 6) это ограничение не распространяется, ст. 563 п. 3 часть вторая).
    category '5' | '6': пп. 5) (ветераны и др.) по автотранспортным средствам, пп. 6) (лица с инвалидностью) только по мотоколяскам и автомобилям; катера, суда, летательные аппараты
    из выбора исключены (п. 5: «одного из автотранспортных средств с наибольшей суммой»). Пример: легковой 1600 куб. см (13 675) и катер 200 л. с. (77 850): налог 77 850, а не 13 675.
    Категория вне ('5', '6'): ValueError. Трактор (ст. 565 п. 1 строка 3) автотранспортное средство пп. 5).
    kfh: физлицо глава или член КФХ (ст. 563 п. 3 пп. 1), 2)): None (по умолчанию, не КФХ); 'member' (пп. 1): спецтехника из перечня,
    agri_specialized); 'regime' (КФХ на спецрежиме: пп. 1) и пп. 2), нормативы легкового до 2 500 куб. см, пикапа и грузовых по arable_ha,
    truck_reading: развилка Р2-Б2-2). Освобождения считает org_tax (_org_exempt, person 'agri_legal' или 'kfh_regime'), transferred_to_use их
    снимает (ч. 2 п. 3); освобождение пп. 5), 6) затем применяется к оставшимся суммам. Пример: глава КФХ на спецрежиме, легковой
    2 000 куб. см 2020 года: 0 вместо 16 475."""
    if category not in ('5', '6'):
        raise ValueError(f"category {category!r}: допустимы '5', '6'")
    if kfh not in (None, 'member', 'regime'):
        raise ValueError(f"kfh {kfh!r}: допустимы None, 'member', 'regime'")
    taxes = [annual_tax(v, year, mrp, coef_on_surcharge) for v in vehicles]
    if kfh is not None:
        ex = _org_exempt(vehicles, taxes, 'agri_legal' if kfh == 'member' else 'kfh_regime', transferred_to_use, arable_ha, truck_reading)
        taxes = [t - e for t, e in zip(taxes, ex)]
    total = sum(taxes)
    if not benefit or not vehicles:
        return round(total, 2)
    ch = owner_change_after_2013 or [False] * len(vehicles)
    eligible = AUTO_KINDS_6 if category == '6' else AUTO_KINDS_5       # Б2-3: освобождение только по автотранспорту (пп. 5)) или мотоколяскам и автомобилям (пп. 6))
    idx = benefit_target(taxes, [excluded_from_person_benefit(v, c) or not (v.kind in eligible or (category == '6' and v.kind == 'moto' and v.wheelchair)) for v, c in zip(vehicles, ch)])
    if idx is None:
        return round(total, 2)
    relief = taxes[idx] / 12 * benefit_months_n
    return round(total - relief, 2)


# --- Плательщик (ст. 563 п. 1-2, 7) ---

OWNERSHIPS = ('owner', 'economic_mgmt', 'operational_mgmt', 'user_only')
# НК ст. 563 п. 3 часть первая: основания «не являются плательщиками» (по этому средству)
EXEMPT_BASES = {'agri_specialized': 'пп. 1)', 'kfh_regime': 'пп. 2)', 'state': 'пп. 3)', 'disabled_ngo': 'пп. 4)', 'p5': 'пп. 5)', 'p6': 'пп. 6)'}


def payer(ownership: str, is_legal: bool, financial_lease: bool = False, trust_state: bool = False, contract_other_payer: bool = False,
          electric_grid_exception: bool = False, exempt_basis: str | None = None, transferred_to_use: bool = False,
          year: int | None = None, subdivision_decision_year: int | None = None, subdivision_end_year: int | None = None,
          subdivision_created_year: int | None = None, subdivision_from_creation: bool = False, trust_in_force: bool = True) -> str:
    """НК ст. 563 п. 1: физические лица: собственник; юридические: собственник, хозяйственное ведение, оперативное управление;
    п. 2: по финансовому лизингу плательщик лизингополучатель. ownership: 'owner' | 'economic_mgmt' | 'operational_mgmt' | 'user_only';
    иное значение: ValueError.
    П. 7: по транспортным средствам, переданным государственными учреждениями в доверительное управление, плательщик определяется по ст. 67 п. 1: доверительный управляющий ('manager'),
    если иное не установлено договором (contract_other_payer: тогда собственник по общим правилам). Ст. 67 п. 2 (sources/nk/st_0067.txt:3-5): управляющий
    исполняет обязательство с даты государственной регистрации права доверительного управления (если она требуется) или с даты договора (акта);
    trust_in_force=False: эта дата в периоде ещё не наступила, плательщик по общим правилам.
    П. 1 части вторая-четвёртая (sources/nk/st_0563.txt:3-5): юрлицо решением признаёт самостоятельным плательщиком структурное подразделение
    по средствам, зарегистрированным за ним ('subdivision'): решение (subdivision_decision_year) и его прекращение (subdivision_end_year)
    вводятся в действие с 1 января следующего года; вновь созданное подразделение (subdivision_created_year): со дня создания
    (subdivision_from_creation=True) или с 1 января года, следующего за годом создания. year: налоговый год (None: решение действует).
    П. 3 часть первая (sources/nk/st_0563.txt:7-18), exempt_basis: основание «не являются плательщиками» по этому средству: 'agri_specialized'
    (пп. 1), спецтехника из перечня у юрлица-сельхозпроизводителя или главы, члена КФХ), 'kfh_regime' (пп. 2), средство в пределах
    нормативов КФХ-спецрежима: нормативы считает org_tax), 'state' (пп. 3), госучреждение, госшкола), 'disabled_ngo' (пп. 4), в пределах одного
    легкового до 3 000 куб. см и одного автобуса), 'p5', 'p6' (пп. 5), 6), физлицо, по одному средству: выбор средства benefit_target):
    плательщика нет ('none'). Часть вторая п. 3 (:19): при передаче в пользование, доверительное управление, аренду (transferred_to_use)
    пп. 1), 2), 4) не применяются. Основание вне EXEMPT_BASES: ValueError."""
    if ownership not in OWNERSHIPS:
        raise ValueError(f'ownership {ownership!r}: допустимы {OWNERSHIPS}')
    if exempt_basis is not None:
        if exempt_basis not in EXEMPT_BASES:
            raise ValueError(f'exempt_basis {exempt_basis!r}: допустимы {tuple(EXEMPT_BASES)}')
        if (exempt_basis in ('state', 'disabled_ngo') and not is_legal) or (exempt_basis in ('p5', 'p6') and is_legal):
            raise ValueError(f'exempt_basis {exempt_basis!r} ({EXEMPT_BASES[exempt_basis]}) не для is_legal={is_legal}')
    if trust_state and trust_in_force and not contract_other_payer and not electric_grid_exception:
        return 'manager'
    if financial_lease:
        res = 'lessee'
    elif ownership == 'owner' or (is_legal and ownership in ('economic_mgmt', 'operational_mgmt')):
        res = 'owner'
    else:
        return 'none'
    if exempt_basis is not None and not (transferred_to_use and exempt_basis in ('agri_specialized', 'kfh_regime', 'disabled_ngo')):
        return 'none'
    if is_legal and res == 'owner' and (subdivision_decision_year is not None or subdivision_created_year is not None):
        if subdivision_created_year is not None:
            start = subdivision_created_year if subdivision_from_creation else subdivision_created_year + 1
        else:
            start = subdivision_decision_year + 1
        end = subdivision_end_year + 1 if subdivision_end_year is not None else None
        if year is None or (year >= start and (end is None or year < end)):
            return 'subdivision'
    return res


# --- Сроки (ст. 567, 569) ---

def due_dates(year: int, is_legal: bool, kfh_special_regime: bool = False, payment_reading: str = 'A') -> dict:
    """НК ст. 569 п. 1: декларация юрлиц не позднее 31 марта года, следующего за отчётным; ст. 567 п. 1: уплата не позднее
    10 календарных дней после срока представления декларации; ст. 567 п. 2: физлица не позднее 1 апреля.
    Ст. 569 п. 2: КФХ-спецрежим: отчётность приложением к декларации спецрежима, она представляется не позднее 31 марта (ст. 733 п. 2,
    sources/nk/st_0733.txt:3); К-3.20: п. 2 ст. 569 без ограничения юридическими лицами, поэтому при is_legal=False и kfh_special_regime=True
    срок приложения тоже 31 марта (раньше None), срок уплаты физического лица прежний (ст. 567 п. 2).
    НК ст. 64 п. 2 (sources/nk/st_0064.txt:7): последний день срока на нерабочем дне переносится на ближайший рабочий
    (nk/core/calendar.py::next_workday): к декларации и к уплате.
    payment_reading (юрлица, ст. 567 п. 1 «после наступления срока представления декларации», та же конструкция, что развилка Р3.9-170
    по ст. 818 п. 8): 'A' (по умолчанию) десять дней от 31 марта, переносится только последний день; 'B' от перенесённого срока декларации.
    Пример за 2028 год: 31.03.2029 суббота, декларация 02.04.2029; уплата А 10.04.2029, Б 12.04.2029."""
    from datetime import date, timedelta
    from nk.core.calendar import next_workday
    if payment_reading not in ('A', 'B'):
        raise ValueError(f"payment_reading {payment_reading!r}: допустимы 'A', 'B'")
    nominal = date(year + 1, 3, 31)
    decl = next_workday(nominal)
    if is_legal:
        pay = next_workday((nominal if payment_reading == 'A' else decl) + timedelta(days=10))
        return {'declaration': decl, 'payment': pay, 'form': 'приложение к декларации КФХ' if kfh_special_regime else 'декларация'}
    pay = next_workday(date(year + 1, 4, 1))
    if kfh_special_regime:
        return {'declaration': decl, 'payment': pay, 'form': 'приложение к декларации КФХ'}
    return {'declaration': None, 'payment': pay, 'form': 'исчисляет орган не позднее 1 мая (ст. 566 п. 8)'}
