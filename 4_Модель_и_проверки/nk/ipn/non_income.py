"""Экономические выгоды, не являющиеся доходом физического лица (НК ст. 365-370).

Количественные пределы закодированы функциями. Остальные подпункты статей 366-370 исключают вид выплаты из
дохода целиком, если выполнены условия, которых в популяции нет (документы, акты, решения суда): они сведены в
реестр NON_INCOME, где ключ вид выплаты, значение ссылка на норму. Выплата вида из реестра в доход не входит.
"""
from .params import Params
from ..core.tri import UNKNOWN, and3, or3

P = Params()
PER_DIEM_RK_MRP = 6          # НК ст. 366 пп. 2) абз. 5: суточные по Казахстану
PER_DIEM_ABROAD_MRP = 8      # НК ст. 366 пп. 2) абз. 6: суточные за границей
PER_DIEM_MAX_DAYS = 40       # НК ст. 366 пп. 2): не более сорока календарных дней командировки
RELOCATION_MAX_DAYS = 30     # НК ст. 366 пп. 5): найм жилья не более тридцати дней
ADVERT_UNIT_MRP = 5          # НК ст. 370 пп. 2): единица рекламного товара до 5 МРП


PER_DIEM_REGIMES = ('trip', 'training', 'state', 'nb', 'board')


def per_diem_taxable(paid: float, days: int, abroad: bool = False, p: Params = P,
                     limit_days: bool = True, reading: str = 'A', regime: str = 'trip', documented: bool = True,
                     travel_paid: float = 0.0, travel_within_locality: bool = False, lodging_paid: float = 0.0,
                     lodging_inpatient: float = 0.0, lodging_norm: float | None = None, related_to_activity: bool = True,
                     board_at_residence: bool = False, state_limit: float | None = None) -> float:
    """Часть суточных, которая является доходом работника: превышение 6 МРП (8 МРП за границей) за день.
    НК ст. 366 пп. 2). reading (развилка Р2-3-20, Ж2-16): A (по умолчанию): первые 40 дней освобождаются; B: при периоде свыше 40 дней освобождения нет совсем. limit_days: дни свыше 40 в командировке не освобождаются (пределом считается 40 дней).
    Те же размеры (6 и 8 МРП за день) в пределах периода, не превышающего сорок календарных дней, для членов органа управления:
    ст. 370 пп. 17) (компенсация расходов, «в течение периода, не превышающего сорок календарных дней»). Обучение без командировки
    (ст. 366 пп. 17)): срок обучения без ограничения в 40 дней. Питание вахтовиков (ст. 366 пп. 8)): shift_work_meals_taxable.
    Виды выплаты (regime), иное значение: ValueError:
    'trip' (по умолчанию, ст. 366 пп. 2), sources/nk/st_0366.txt строки 4-9): компенсации «на основании документов, подтверждающих расходы»: без них
    (documented=False) вся компенсация (суточные, проезд, проживание) доход; проезд «в пределах одного населенного пункта» (travel_within_locality) доход;
    проживание за дни стационарного лечения (lodging_inpatient) доход; проезд и проживание (travel_paid, lodging_paid) с документами не доход.
    'training' (ст. 366 пп. 17), строки 26-32): обучение без командировки, дни без предела 40; не по специальности, связанной с деятельностью
    работодателя (related_to_activity=False): вся сумма доход; проживание сверх норм уполномоченного органа (lodging_norm, сумма за период;
    акт вне sources, передаёт вызывающий) доход. Подробный расчёт пп. 17): training_no_trip_taxable.
    'state', 'nb' (ст. 366 пп. 3), 4), строки 10-11): командировки госучреждений (в том числе Национального Банка) «в размерах и порядке, которые
    предусмотрены законодательством»: предел 6/8 МРП и 40 дней пп. 2) не применяется, доход: превышение компенсаций над размером по законодательству
    (state_limit, сумма за командировку; акт вне sources, без него ValueError).
    'board' (ст. 370 пп. 17), sources/nk/st_0370.txt строки 33-40): члены органа управления; место выполнения обязанностей совпадает с местом
    постоянного проживания (board_at_residence): вся сумма доход; проезд и проживание без документов (documented=False) доход (суточные нет);
    проживание за границей сверх предельных норм для госслужащих (lodging_norm, акт вне sources) доход."""
    if regime not in PER_DIEM_REGIMES:
        raise ValueError(f'regime: одно из {PER_DIEM_REGIMES}, получено {regime!r}')
    if reading not in ('A', 'B'):
        raise ValueError('reading: A или B')
    total = paid + travel_paid + lodging_paid + lodging_inpatient
    if regime in ('state', 'nb'):
        if state_limit is None:
            raise ValueError('ст. 366 пп. 3), 4): нужен размер компенсаций по законодательству о командировках (state_limit), акта нет в sources')
        return max(total - state_limit, 0.0)
    if (regime == 'trip' and not documented) or (regime == 'training' and not related_to_activity) or (regime == 'board' and board_at_residence):
        return max(total, 0.0)
    other = lodging_inpatient if regime == 'trip' else 0.0
    if regime == 'trip' and travel_within_locality:
        other += travel_paid
    if regime == 'board' and not documented:
        other += travel_paid + lodging_paid
    elif lodging_norm is not None:
        other += max(lodging_paid - lodging_norm, 0.0)
    rate = (PER_DIEM_ABROAD_MRP if abroad else PER_DIEM_RK_MRP) * p.mrp
    no_limit = not limit_days or regime == 'training'
    if not no_limit and reading == 'B' and days > PER_DIEM_MAX_DAYS:
        return max(paid, 0.0) + other          # Б (Р2-3-20): при периоде свыше 40 дней освобождения суточных нет совсем
    d = days if no_limit else min(days, PER_DIEM_MAX_DAYS)
    return max(paid - rate * d, 0.0) + other


def per_diem_taxable_3vl(paid: float, days, abroad=UNKNOWN, p: Params = P, limit_days: bool = True, reading: str = 'A'):
    """НК ст. 366 пп. 2) с «неизвестно» (М-1): за границей или по Казахстану (abroad), число дней командировки (days) могут быть не заданы
    (None или UNKNOWN). Выплата не больше нуля: доход 0.0 при любых фактах. Иначе неизвестное число дней: UNKNOWN. Неизвестное направление:
    считаются оба размера (6 и 8 МРП), если результат один, он и возвращается, иначе UNKNOWN. При заданных фактах совпадает с per_diem_taxable."""
    if paid <= 0:
        return 0.0
    if days is None or days is UNKNOWN:
        return UNKNOWN
    if abroad is None or abroad is UNKNOWN:
        a = per_diem_taxable(paid, days, False, p, limit_days, reading)
        b = per_diem_taxable(paid, days, True, p, limit_days, reading)
        return a if a == b else UNKNOWN
    return per_diem_taxable(paid, days, abroad, p, limit_days, reading)


def shift_work_meals_taxable(paid: float, days: int, p: Params = P) -> float:
    """НК ст. 366 пп. 8): расходы работодателя на питание вахтовиков не доход «в пределах суточных в размере, установленном в подпункте 2)»: 6 МРП
    за день (предел по размеру, без ограничения 40 днями); превышение входит в доход."""
    return max(paid - PER_DIEM_RK_MRP * p.mrp * days, 0.0)


def relocation_rent_taxable(paid: float, days_rented: int, per_day: float) -> float:
    """НК ст. 366 пп. 5): компенсация найма жилья при переводе не более 30 календарных дней
    (за более длинный срок компенсация, пропорциональная дням сверх 30, облагается). Документально подтверждённая."""
    if days_rented <= RELOCATION_MAX_DAYS:
        return 0.0
    return min(paid, per_day * (days_rented - RELOCATION_MAX_DAYS))


def field_allowance_taxable(paid_per_day: float, days: int, p: Params = P) -> float:
    """НК ст. 366 пп. 7): полевое довольствие работников на геологоразведочных, топографо-геодезических и изыскательских работах не доход за каждый
    календарный день в пределах установленного размера, но не более размера суточных (6 МРП за день по Казахстану). Пример: 30 000 тг в день, 20 дней:
    доход 20 x (30 000 - 25 950) = 81 000."""
    return max(paid_per_day - PER_DIEM_RK_MRP * p.mrp, 0.0) * days


def debt_forgiveness_not_income(related_to_bank: bool = False, assigned_or_transferred: bool = False, no_property: bool = False,
                                collateral_sold_below_principal: bool = False, reason_basic: bool = False) -> bool:
    """НК ст. 368 пп. 1) ч. 2: прощение долга не доход при условиях основания (reason_basic); абзацы пятый и шестой (нет имущества у заёмщика и
    солидарных лиц: no_property; продажа залога ниже основного долга: collateral_sold_below_principal) не распространяются на кредиты работнику банка,
    ипотечной или микрофинансовой организации, его супругу, близким родственникам, взаимосвязанной стороне (related_to_bank) и на кредиты после уступки
    права требования или перевода долга (assigned_or_transferred). Пример: работнику банка прощено 5 000 000 тг после продажи залога: доход."""
    if reason_basic:
        return True
    if related_to_bank or assigned_or_transferred:
        return False
    return no_property or collateral_sold_below_principal


def gift_or_inheritance_not_income(from_individual: bool = True, received_by_ip_for_business: bool = False) -> bool:
    """НК ст. 370 пп. 9) ч. 2: дарение и наследование от физического лица не доход, но не распространяется на имущество, полученное ИП и предназначенное для
    использования в предпринимательских целях."""
    return from_individual and not received_by_ip_for_business


def _not3(x):
    return UNKNOWN if (x is UNKNOWN or x is None) else (not x)


def debt_forgiveness_not_income_3vl(related_to_bank=UNKNOWN, assigned_or_transferred=UNKNOWN, no_property=UNKNOWN,
                                    collateral_sold_below_principal=UNKNOWN, reason_basic=UNKNOWN):
    """НК ст. 368 пп. 1) ч. 2 (М-1): как debt_forgiveness_not_income, но каждый факт True, False или UNKNOWN (None = UNKNOWN).
    Основание (reason_basic) истинно: не доход, остальные факты не нужны. Иначе: не доход, если нет исключений (связь с банком, уступка) И
    есть абзац пятый или шестой. Связь с банком при неизвестном основании: UNKNOWN (основание может освободить), при ложном основании: доход."""
    excl = or3(related_to_bank, assigned_or_transferred)
    para = or3(no_property, collateral_sold_below_principal)
    return or3(reason_basic, and3(_not3(excl), para))


def gift_or_inheritance_not_income_3vl(from_individual=UNKNOWN, received_by_ip_for_business=UNKNOWN):
    """НК ст. 370 пп. 9) ч. 2 (М-1): дарение и наследование от физлица не доход, кроме имущества ИП для предпринимательских целей.
    Неизвестный источник или неизвестное назначение не заменяются значением по умолчанию."""
    return and3(from_individual, _not3(received_by_ip_for_business))


def advert_gift_taxable(unit_price: float, units: int, p: Params = P, from_tax_agent: bool = True,
                        advertising_purpose: bool = True, unit_reading: str = 'item') -> float:
    """НК ст. 370 пп. 2): рекламный товар не доход, пока стоимость единицы не более 5 МРП; иначе вся стоимость.
    Условия пп. 2) (sources/nk/st_0370.txt, строка 4): товар «безвозмездно переданного налоговым агентом в рекламных целях»: передал не налоговый
    агент (from_tax_agent=False) или не в рекламных целях (advertising_purpose=False): пп. 2) не применяется, вся стоимость доход.
    «Единица» товара в норме не определена (Н3.5-53): unit_reading='item' (по умолчанию: единица - один предмет, unit_price) или 'set'
    (units предметов одного набора - одна единица стоимостью unit_price x units); иное значение: ValueError."""
    if unit_reading not in ('item', 'set'):
        raise ValueError(f"unit_reading: 'item' или 'set', получено {unit_reading!r}")
    if not (from_tax_agent and advertising_purpose):
        return unit_price * units
    unit_value = unit_price * units if unit_reading == 'set' else unit_price
    return 0.0 if unit_value <= ADVERT_UNIT_MRP * p.mrp else unit_price * units


def training_no_trip_taxable(cash_paid: float, days: int, lodging_paid: float = 0.0, lodging_norm_per_day: float | None = None,
                             abroad: bool = False, related_to_activity: bool = True, tuition_paid: float = 0.0,
                             travel_paid: float = 0.0, p: Params = P, with_trip: bool = False, per_law: bool = True,
                             travel_intermediate: float = 0.0, days_abroad: int | None = None) -> float:
    """НК ст. 366 пп. 17): обучение по направлению работодателя без командировки. Не доход: оплата обучения, проезд к месту учёбы,
    проживание в пределах норм уполномоченного органа в области налоговой политики (акта нет в sources, NEED_SOURCES.md; норма
    lodging_norm_per_day передаёт вызывающий: проживание оплачено, норма не задана: ValueError), деньги в пределах 6 МРП (8 МРП за границей)
    за каждый календарный день обучения. Возвращает часть, входящую в доход: превышение денег и проживания над пределами.
    Вводная часть пп. 17): освобождение только при обучении по специальности, связанной с деятельностью работодателя;
    иначе (related_to_activity=False) вся сумма (оплата обучения, проезд, проживание, деньги) доход работника.
    Вводная часть пп. 17) (sources/nk/st_0366.txt, строка 26): обучение «в соответствии с законодательством Республики Казахстан» (per_law=False:
    пп. 17) не применяется, вся сумма доход) и «совершенные без оформления командировки» (with_trip=True: пп. 17) не применяется, деньги идут как
    суточные пп. 2) не более 40 дней, per_diem_taxable; оплата обучения пп. 16), проезд и проживание пп. 2) не доход).
    Абзац четвёртый (строка 29): не доход только проезд «к месту учебы при поступлении и обратно после завершения»; промежуточные поездки
    (travel_intermediate) доход. Абзацы шестой, седьмой (строки 31-32): дни в РК по 6 МРП, за границей по 8 МРП; days_abroad (из days) делит дни
    смешанного обучения (None: все дни по признаку abroad)."""
    if not related_to_activity or not per_law:
        return cash_paid + lodging_paid + tuition_paid + travel_paid + travel_intermediate
    if with_trip:
        return per_diem_taxable(cash_paid, days, abroad, p)
    if days_abroad is not None:
        if not 0 <= days_abroad <= days:
            raise ValueError(f'days_abroad от 0 до days, получено {days_abroad!r}')
        limit = (PER_DIEM_RK_MRP * (days - days_abroad) + PER_DIEM_ABROAD_MRP * days_abroad) * p.mrp
    else:
        limit = (PER_DIEM_ABROAD_MRP if abroad else PER_DIEM_RK_MRP) * p.mrp * days
    over_cash = max(cash_paid - limit, 0.0)
    if lodging_norm_per_day is None and lodging_paid > 0 and days > 0:
        raise ValueError('ст. 366 пп. 17): проживание освобождается в пределах норм уполномоченного органа; норма (lodging_norm_per_day) не задана, акта нет в sources')
    over_lodging = 0.0 if lodging_norm_per_day is None else max(lodging_paid - lodging_norm_per_day * days, 0.0)
    return over_cash + over_lodging + travel_intermediate


NON_INCOME = {
    'командировка: проезд, проживание, визы': 'НК ст. 366 пп. 2)',
    'компенсации разъездной работы по коллективному договору': 'НК ст. 366 пп. 1)',
    'командировка госорганов по законам': 'НК ст. 366 пп. 3), 4)',
    'расходы работодателя без распределения по лицам': 'НК ст. 366 пп. 6)',
    'полевое довольствие': 'НК ст. 366 пп. 7)',
    'вахта: жильё (питание в пределах 6 МРП в день: shift_work_meals_taxable)': 'НК ст. 366 пп. 8)',
    'доставка работников на работу': 'НК ст. 366 пп. 9)',
    'профессиональная выплата': 'НК ст. 366 пп. 10)',
    'спецодежда и средства защиты': 'НК ст. 366 пп. 11)',
    'форменная одежда': 'НК ст. 366 пп. 12)',
    'медосмотры, прививки': 'НК ст. 366 пп. 13)',
    'технические средства лицам с инвалидностью от трудового увечья': 'НК ст. 366 пп. 14)',
    'протезно-ортопедическая помощь': 'НК ст. 366 пп. 15)',
    'обучение по направлению работодателя': 'НК ст. 366 пп. 16), 17)',
    'обязательные пенсионные взносы работодателя': 'НК ст. 366 пп. 18)',
    'пени налоговому агенту по соцплатежам': 'НК ст. 366 пп. 19), ст. 370 пп. 16)',
    'условия труда, медпункты, места отдыха': 'НК ст. 366 пп. 20)',
    'бюджетная материальная выгода: образование, медицина, санатории': 'НК ст. 367 пп. 1)',
    'медпомощь при чрезвычайных ситуациях': 'НК ст. 367 пп. 2)',
    'медпомощь в системе ОСМС': 'НК ст. 367 пп. 3)',
    'возмещение вреда при чрезвычайных ситуациях': 'НК ст. 367 пп. 4)',
    'госпрограммы АПК': 'НК ст. 367 пп. 5)',
    'вознаграждение за информацию о нарушениях ККМ': 'НК ст. 367 пп. 6)',
    'прекращённый кредит по основаниям ст. 368 пп. 1)': 'НК ст. 368 пп. 1)',
    'прощение долга организации оздоровления портфелей (до 01.01.2029)': 'НК ст. 368 пп. 2)',
    'списание при банкротстве гражданина': 'НК ст. 368 пп. 3)',
    'пенсионный аннуитет': 'НК ст. 369 пп. 1)-3)',
    'представительские расходы': 'НК ст. 370 пп. 1)',
    'продажа личного имущества физлица': 'НК ст. 370 пп. 3)',
    'продажа имущества ИП вне предпринимательства': 'НК ст. 370 пп. 4)',
    'ИПН, ОПВ, ВОСМС, исчисленные и уплаченные агентом за счёт собственных средств без удержания': 'НК ст. 370 пп. 5)',
    'кэшбэк банка и оператора связи': 'НК ст. 370 пп. 6)',
    'экономия на стоимости товаров, кредиты юрлиц': 'НК ст. 370 пп. 7)',
    'опцион: превышение стоимости базового актива': 'НК ст. 370 пп. 8)',
    'безвозмездное имущество от физлица (дарение)': 'НК ст. 370 пп. 9)',
    'расходы арендатора жилья отдельно от аренды': 'НК ст. 370 пп. 10)',
    'проезд госслужащих по приказу': 'НК ст. 370 пп. 11)',
    'доход от доверительного управления': 'НК ст. 370 пп. 12)',
    'целевые накопления детей': 'НК ст. 370 пп. 13)',
    'обучение по ст. 337 п. 1 пп. 5)': 'НК ст. 370 пп. 14)',
    'дивиденды из прибыли КИК': 'НК ст. 370 пп. 15)',
    'компенсации членам органа управления': 'НК ст. 370 пп. 17)',
    'выплаты конфиденциальным помощникам': 'НК ст. 370 пп. 18)',
    'госпошлина заёмщика за банк': 'НК ст. 370 пп. 19)',
}


# виды, у которых срок действия нормы ограничен: ключ таблицы nk/core/sunset.py (НК ст. 848 п. 2)
NON_INCOME_SUNSET = {'прощение долга организации оздоровления портфелей (до 01.01.2029)': '368/2'}


def taxable_amount(kind: str, amount: float, year: int = 2026) -> float:
    """Часть выплаты вида kind, входящая в доход: для видов из реестра 0 (пределы суточных и 5 МРП: функции выше).
    НК ст. 368 пп. 2) действует до 01.01.2029 (ст. 848 п. 2 пп. 3), ключ '368/2'): с 2029 года (year) прощённый долг входит в доход.
    Пример: прощение долга 1 000 000 тг: в 2028 в доход входит 0, в 2029 1 000 000."""
    key = NON_INCOME_SUNSET.get(kind)
    if key:
        from nk.core.sunset import sunset_active
        if not sunset_active(key, year):
            return amount
    return 0.0 if kind in NON_INCOME else amount



def training_no_trip_taxable_3vl(cash_paid: float, days: int, lodging_paid: float = 0.0, lodging_norm_per_day=UNKNOWN, abroad=UNKNOWN,
                                 related_to_activity=UNKNOWN, tuition_paid: float = 0.0, travel_paid: float = 0.0, p: Params = P):
    """Вариант training_no_trip_taxable с «неизвестно» (М-1 часть 60, НК ст. 366 пп. 17)): связь специальности с деятельностью работодателя
    (related_to_activity, вводная часть пп. 17)), обучение за пределами РК (abroad: 8 МРП в день вместо 6) и норма проживания уполномоченного органа
    (lodging_norm_per_day, акта нет в sources) по умолчанию не заданы (None или UNKNOWN). Перебор доопределений в training_no_trip_taxable: исход известен, если он один.
    Норма проживания не задана: превышение неизвестно, если проживание оплачено и дней больше нуля (исходная функция считала бы проживание необлагаемым
    целиком); при обучении не по специальности вся сумма доход при любой норме.
    Пример: деньги 100 000 за 3 дня, место обучения не задано, связь с деятельностью есть: UNKNOWN (22 150 или 0 при МРП 4 325); деньги 50 000 за 3 дня: 0.0 при любом месте."""
    norm_unknown = lodging_norm_per_day is None or lodging_norm_per_day is UNKNOWN

    def one(abroad_v, related_v):
        if not related_v:
            return training_no_trip_taxable(cash_paid, days, lodging_paid, 0.0, abroad_v, False, tuition_paid, travel_paid, p)
        norm = lodging_norm_per_day
        if norm_unknown:
            if days != 0 and (lodging_paid > 0 or days < 0):
                return UNKNOWN
            norm = 0.0        # норма не влияет: проживание не оплачено или дней нет
        return training_no_trip_taxable(cash_paid, days, lodging_paid, norm, abroad_v, True, tuition_paid, travel_paid, p)
    outs = [one(a, r) for a in ((True, False) if abroad is None or abroad is UNKNOWN else (abroad,))
            for r in ((True, False) if related_to_activity is None or related_to_activity is UNKNOWN else (related_to_activity,))]
    if any(o is UNKNOWN for o in outs) or any(o != outs[0] for o in outs):
        return UNKNOWN
    return outs[0]
