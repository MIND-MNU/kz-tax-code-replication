"""Платы: радиочастотный спектр, междугородная и сотовая связь, наружная реклама, цифровой майнинг (НК ст. 643-661, параграфы 4-7 главы 70)."""
from datetime import date
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP_2026 = 4325

# ---------- Параграф 4. Радиочастотный спектр (ст. 643-647) ----------
# НК ст. 645 п. 2 таблица: вид радиосвязи -> {территория: МРП}. Территории: cap = столица и город республиканского значения, oblast = область,
# over50 = населённый пункт свыше 50 тыс., other = остальные единицы, rk = вся республика, local = район, город, поселок, село, сельский округ,
# over200 / 50_200 / dist_under50 / small = строки 14.1-14.4. Строки таблицы «столица, область, город республиканского значения» = cap и oblast.
_CAO = ('cap', 'oblast')
RADIO_RATES = {
    'paging': {t: 10 for t in _CAO},                                                   # 1
    'trunking': {'cap': 140, 'over50': 80, 'other': 10},                               # 2.1-2.3
    'vhf_duplex': {'cap': 80, 'over50': 60, 'other': 15},                              # 3.1-3.3
    'vhf_simplex': {'cap': 30, 'over50': 20, 'other': 10},                             # 4.1-4.3
    'hf_up_to_50w': {t: 10 for t in _CAO},                                             # 5, до 50 Вт включительно
    'hf_over_50w': {t: 20 for t in _CAO},                                              # 5, свыше 50 Вт
    'extender': {t: 2 for t in _CAO},                                                  # 6
    'cellular': {t: 2300 for t in _CAO},                                               # 7, за 1 МГц
    'cellular_5g': {t: 1150 for t in _CAO},                                            # 7, 5G/IMT, за 5 МГц
    'global_mobile_sat': {'rk': 20},                                                   # 8, за 100 кГц
    'sat_hub': {'rk': 30},                                                             # 9, за 100 кГц
    'sat_nongeo': {'rk': 1},                                                           # 9.1, за 2 МГц
    'sat_no_hub': {'rk': 100},                                                         # 10
    'relay_local': {'local': 40},                                                      # 11.1
    'relay_trunk': {'rk': 10},                                                         # 11.2
    'wireless_access': {'over50': 25, 'other': 2},                                     # 12
    'wireless_access_spread': {'cap': 140, 'over50': 70, 'other': 5},                  # 13, ШПС
    'tv_cable': {'over200': 300, '50_200': 135, 'dist_under50': 45, 'small': 5},       # 14
    'marine': {'oblast': 10},                                                          # 15
}
# ст. 645 п. 2: ширина полосы в таблице (для пересчёта по п. 4 часть вторая): единица измерения в тех же единицах
RADIO_BAND = {'paging': 25, 'trunking': 25, 'vhf_duplex': 25, 'vhf_simplex': 25, 'cellular': 1000, 'cellular_5g': 5000,
              'global_mobile_sat': 100, 'sat_hub': 100, 'sat_nongeo': 2000, 'wireless_access': 25, 'wireless_access_spread': 2000, 'tv_cable': 8000}   # кГц
# ст. 645 п. 3: цифровое эфирное телерадиовещание: диапазон -> мощность (верхняя граница Вт) -> {территория: МРП}
DIGITAL_TV = {
    'metre': ((50, {'cap': 81, 'oblast': 15}), (250, {'cap': 361, 'oblast': 65}), (500, {'cap': 957, 'oblast': 174}),
              (1000, {'cap': 1353, 'oblast': 245}), (float('inf'), {'cap': 2344, 'oblast': 425})),
    'decimetre': ((50, {'cap': 51, 'oblast': 9}), (250, {'cap': 228, 'oblast': 41}), (500, {'cap': 605, 'oblast': 110}),
                  (1000, {'cap': 855, 'oblast': 155}), (float('inf'), {'cap': 1481, 'oblast': 269})),
}
QUARTER_DEADLINES = ((3, 25), (6, 25), (9, 25), (12, 25))      # ст. 646 п. 4, ст. 652 п. 4


def radio_is_payer(has_right: bool, state_body_main_functions: bool = False, cb_station_27mhz: bool = False, cb_stations: int = 1) -> bool:
    """НК ст. 644 п. 1: плательщик: получивший право использования радиочастотного спектра. П. 3: не плательщики: госучреждения при исполнении основных функций;
    владельцы радиостанций СВ-диапазона (27 МГц) за частоты для одной станции (за вторую и далее станции плата платится: см. radio_free_stations)."""
    if not has_right:
        return False
    if state_body_main_functions:
        return False
    if cb_station_27mhz and cb_stations <= 1:
        return False
    return True


def radio_free_stations(cb_stations: int) -> int:
    """НК ст. 644 п. 3 пп. 2): от платы освобождается одна станция СВ-диапазона."""
    return min(1, cb_stations)


def radio_unit_rate(kind: str, territory: str) -> float:
    """НК ст. 645 п. 2: годовая ставка (МРП) за единицу измерения (канал, полоса) по виду радиосвязи и территории."""
    try:
        return RADIO_RATES[kind][territory]
    except KeyError:
        raise ValueError((kind, territory))


def digital_tv_rate(band: str, power_w: float, territory: str) -> float:
    """НК ст. 645 п. 3: годовая ставка (МРП) цифрового эфирного вещания по диапазону (metre/decimetre), мощности передатчика и территории (cap/oblast)."""
    for upper, row in DIGITAL_TV[band]:
        if power_w <= upper:
            return row[territory]
    raise ValueError(power_w)


def radio_annual_fee(kind: str, territory: str, units: float = 1, mrp: float = MRP_2026, actual_band_khz: float | None = None,
                     spread_spectrum: bool = False) -> float:
    """НК ст. 645 п. 1, п. 4 части 2, 3: годовая плата = ставка x единицы x МРП на 1 число налогового периода. Если полоса канала отличается от указанной в таблице:
    пропорционально фактической полосе к таблице. Технология широкополосного сигнала (ШПС): плата за полосу 2 МГц на приём и 2 МГц на передачу (часть 3 п. 4),
    то есть полоса принимается равной 2000 кГц независимо от фактической. Для видов без ширины в таблице пересчёт не применяется."""
    rate = radio_unit_rate(kind, territory)
    k = 1.0
    if spread_spectrum:
        k = 1.0 if kind in ('wireless_access_spread', 'sat_nongeo') else 2000 / RADIO_BAND[kind]
    elif actual_band_khz is not None and kind in RADIO_BAND:
        k = actual_band_khz / RADIO_BAND[kind]
    return rate * k * units * mrp


def radio_fee_for_months(annual_fee: float, months: int) -> float:
    """НК ст. 646 п. 2: период менее года: годовая сумма / 12 x фактические месяцы (с 1 числа месяца возникновения права до 1 числа месяца прекращения либо до конца периода)."""
    if not 0 <= months <= 12:
        raise ValueError(months)
    return annual_fee / 12 * months


def radio_event_fee(annual_fee: float, months_used: float, event: bool = True) -> float:
    """НК ст. 645 п. 4 часть 1: опытная эксплуатация, соревнования, выставки, иные мероприятия до шести месяцев включительно: плата за срок фактического использования,
    но не менее 1/12 годовой ставки. Свыше 6 месяцев: обычный порядок (ст. 646 п. 2)."""
    if event and months_used <= 6:
        return max(annual_fee / 12 * months_used, annual_fee / 12)
    return radio_fee_for_months(annual_fee, int(months_used))


def radio_nonresident_fee(annual_fee: float, months_of_right: int) -> tuple[float, str]:
    """НК ст. 646 п. 5: нерезидент без деятельности и без регистрации: плата за весь период действия права по разрешению, но не менее чем за 1 месяц;
    срок: до 25 числа месяца, следующего за месяцем получения разрешения; место: по месту нахождения уполномоченного органа. Возвращает (сумма, срок)."""
    return annual_fee / 12 * max(1, months_of_right), '25 число месяца, следующего за месяцем получения разрешения'


def quarterly_schedule(annual_fee: float, year: int, notice_date: date | None = None) -> list[tuple[date, float]]:
    """НК ст. 646 п. 4, ст. 652 п. 4: годовая плата равными долями 25.03, 25.06, 25.09, 25.12. Разрешение получено после одного из сроков: первый срок это следующий
    очередной после получения извещения (извещение не позднее 20 февраля, а после этого срока: не позднее 20 числа месяца, следующего за получением разрешения),
    и сумма, подлежащая уплате, перераспределяется равными долями на предстоящие сроки. notice_date None: извещение до 20 февраля, все четыре срока."""
    dl = [date(year, m, d) for m, d in QUARTER_DEADLINES]
    rest = [x for x in dl if notice_date is None or x > notice_date]
    if not rest:
        return []
    return [(x, annual_fee / len(rest)) for x in rest]


def notice_date_limit(year: int, permit_date: date | None) -> date:
    """НК ст. 646 п. 3, ст. 652 п. 3: извещение не позднее 20 февраля текущего периода, а при получении разрешения после этого срока: не позднее 20 числа месяца,
    следующего за месяцем получения разрешения."""
    f = date(year, 2, 20)
    if permit_date is None or permit_date <= f:
        return f
    m = permit_date.month + 1
    return date(year + (m > 12), (m - 1) % 12 + 1, 20)


def radio_reporting_deadline(year: int, permit_date: date | None, part: int = 1, reading_64: str = 'B') -> date:
    """НК ст. 643 п. 4: сведения территориальных подразделений уполномоченного органа в налоговые органы: пп. 1) не позднее 25 февраля налогового периода (разрешение до срока
    извещения); пп. 2) не позднее 25 числа месяца, следующего за месяцем получения разрешения. Для связи ст. 648 п. 3 и ст. 652 п. 3 срок тот же.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if permit_date is None or permit_date <= date(year, 2, 20):
        return shift_64(date(year, 2, 25), reading_64)
    m = permit_date.month + 1
    return shift_64(date(year + (m > 12), (m - 1) % 12 + 1, 25), reading_64)


def radio_one_time_fee_not_credited() -> str:
    """НК ст. 643 п. 3: разовая плата по Закону «О связи» в счёт платы за использование спектра не засчитывается."""
    return 'не засчитывается'


def radio_structural_unit_start(decision_year: int, created_year: int | None = None, creation_date: date | None = None, from_creation: bool = False) -> date:
    """НК ст. 644 п. 2 ч. 3, ст. 654 п. 2: решение о самостоятельном плательщике (структурное подразделение) вводится с 1 января следующего года; для вновь созданного подразделения
    «со дня создания данного структурного подразделения или с 1 января года, следующего за годом создания» (выбор плательщика): from_creation=True и creation_date: со дня создания;
    иначе с 1 января года, следующего за годом создания (created_year) или за годом решения. Пример: подразделение создано 01.07.2026: 01.07.2026 или 01.01.2027."""
    if from_creation and creation_date is not None:
        return creation_date
    year = created_year if created_year is not None else decision_year
    return date(year + 1, 1, 1)


# ---------- Параграф 5. Междугородная, международная и сотовая связь (ст. 648-652) ----------
def telecom_is_payer(is_legal_entity: bool, is_operator_with_right: bool) -> bool:
    """НК ст. 649: плательщики: юридические лица, операторы междугородной и (или) международной телефонной связи или сотовой связи, получившие право по Закону «О связи»."""
    return is_legal_entity and is_operator_with_right


def telecom_annual_fee(previous_year_income: float, rate: float) -> float:
    """НК ст. 652 п. 1: плата исчисляется уполномоченным органом от дохода плательщика от услуг электрической связи (телекоммуникаций) за предшествующий год и ставки;
    сама ставка устанавливается Правительством (ст. 651), в тексте НК её нет: параметр rate (доля дохода) задаётся извне."""
    return previous_year_income * rate


def telecom_fee_for_months(annual_fee: float, months: int) -> float:
    """НК ст. 652 п. 2: период менее года: плата за год / 12 x фактические месяцы."""
    if not 0 <= months <= 12:
        raise ValueError(months)
    return annual_fee / 12 * months


TELECOM_TAX_PERIOD = 'календарный год (НК ст. 650)'


# ---------- Параграф 6. Наружная (визуальная) реклама (ст. 653-656) ----------
# ст. 655 п. 2: полоса отвода автодорог международного и республиканского значения, сторона до 3 кв. м включительно: категория -> МРП в месяц
ROAD_RATES = {'approach': 8, 'I_II': 7, 'III': 3, 'IV': 2}
# ст. 655 п. 3 таблица: вид -> (в столице и городе республиканского значения, в городе областного значения и полосе отвода областных дорог, в остальных)
AD_RATES = {
    'upto2': (2, 1, 0.5), 'lightbox': (3, 2, 1),
    '2_5': (5, 3, 1), '5_10': (10, 5, 2), '10_20': (20, 10, 3), '20_30': (30, 15, 5), '30_50': (50, 20, 7), '50_70': (70, 30, 12), 'over70': (100, 50, 25),
    'roof_upto30': (30, 20, 6), 'roof_over30': (50, 30, 8),
    'tent_upto5': (1, 1, 0), 'tent_5_10': (2, 1, 0), 'tent_over10': (3, 2, 1),
    'kiosk_upto2': (2, 1, 0), 'kiosk_2_5': (2, 1, 0), 'kiosk_5_10': (3, 2, 1), 'kiosk_over10': (8, 4, 2),
    'mobile': (10, 5, 1), 'video_upto20': (20, 14, 6), 'video_over20': (30, 24, 16), 'ticker': (3, 2, 1),
}
AD_ZONE = {'cap': 0, 'oblast_city': 1, 'small': 2}
LOCAL_LIMIT = {'oblast': (-0.5, 1.0), 'cap': (-0.5, 2.0)}      # ст. 655 п. 3 части 2, 3: понижение не более 50%, повышение не более 100% (области) / 200% (столица, города респ. значения)


def ad_size_class(kind: str, area_m2: float, boundary: str = 'younger_row') -> str:
    """НК ст. 655 п. 3 таблица, строка 3 и строки 4-6: класс по площади стороны: границы «от a до b включительно»: (a, b]. Виды kind: 'plain' (строка 3), 'roof' (4),
    'tent' (5), 'kiosk' (6). Для 'plain' до 2 кв. м включительно строка 1 ('upto2'); 1,5 кв. м в столице: 2 x 4 325 = 8 650, а не по классу 2_5.
    Развилка Р3.2-10 (Б3-86 п. 3): значение a стоит в двух строках («до a включительно» и «от a»). boundary='younger_row' (по умолчанию): граница в младшей строке (a, b];
    'older_row': в старшей, площадь ровно a относится к строке «от a» ([a, b))."""
    if boundary not in ('younger_row', 'older_row'):
        raise ValueError(boundary)
    # Б3-91 п. 1: значение стоит в двух строках («до a включительно» и «от a») только на границах 2, 5, 10, 20, 30, 50 строки 3, на 5 строки 5 и на 2, 5 строки 6;
    # на границах 70 (3.6/3.7), 30 (4.1/4.2), 10 (5.2/5.3, 6.3/6.4), 20 (8.1/8.2) вторая строка «свыше», пересечения нет: там всегда (a, b].
    shared = {'plain': (2, 5, 10, 20, 30, 50), 'roof': (), 'tent': (5,), 'kiosk': (2, 5), 'video': ()}.get(kind, ())

    def le(a, h):
        return a < h if boundary == 'older_row' and h in shared else a <= h
    if kind == 'plain':
        for key, hi in (('upto2', 2), ('2_5', 5), ('5_10', 10), ('10_20', 20), ('20_30', 30), ('30_50', 50), ('50_70', 70)):
            if le(area_m2, hi):
                return key
        return 'over70'
    if kind == 'roof':
        return 'roof_upto30' if le(area_m2, 30) else 'roof_over30'
    if kind == 'tent':
        return 'tent_upto5' if le(area_m2, 5) else 'tent_5_10' if le(area_m2, 10) else 'tent_over10'
    if kind == 'kiosk':
        return 'kiosk_upto2' if le(area_m2, 2) else 'kiosk_2_5' if le(area_m2, 5) else 'kiosk_5_10' if le(area_m2, 10) else 'kiosk_over10'
    if kind == 'video':
        return 'video_upto20' if le(area_m2, 20) else 'video_over20'
    raise ValueError(kind)


def ad_is_payer(owner_of_ad_object: bool, owner_of_building_with_ad: bool, state_body_functions: bool = False, places_ad=None, reading: str = 'B',
                ad_placed: bool | None = None, subdivision_decision: date | None = None, on_date: date | None = None,
                subdivision_created: date | None = None, from_creation: bool = False) -> bool:
    """НК ст. 654 п. 1, 3: плательщики: собственники объектов наружной рекламы или собственники зданий (сооружений), на которых размещена; не плательщики: госорганы РК
    по рекламе, размещаемой в связи с функциональными обязанностями.
    Развилка Р3.9-134 (В4-58 п. 5): объект рекламы и здание у разных собственников. reading='B' (по умолчанию, прежнее поведение): плательщик каждый из двух собственников.
    reading='A': из двух собственников платит тот, кто на деле размещает рекламу (places_ad=True), второй не платит; places_ad при reading='A' обязателен.
    Пачка p10: ad_placed=False (sources/nk/st_0653.txt:2, ст. 653 п. 1 «взимается за размещение»): в периоде реклама не размещена (пустой щит): не плательщик;
    None: признак не задан, прежнее поведение. subdivision_decision (дата решения юрлица о признании структурного подразделения самостоятельным плательщиком,
    ст. 654 п. 2, sources/nk/st_0654.txt:3-5): лицо это подразделение; плательщик с 1 января года, следующего за годом решения, а вновь созданное
    (subdivision_created, дата создания): со дня создания (from_creation=True) или с 1 января года, следующего за годом создания; on_date (дата, на которую
    проверяется статус) обязательна. Пример: решение 10.05.2026: на 01.07.2026 не плательщик, на 01.01.2027 плательщик."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if ad_placed is False:
        return False
    if subdivision_decision is not None:
        if on_date is None:
            raise ValueError('НК ст. 654 п. 2: для структурного подразделения нужна дата on_date')
        start = radio_structural_unit_start(subdivision_decision.year, subdivision_created.year if subdivision_created else None,
                                            subdivision_created, from_creation)
        return on_date >= start and not state_body_functions
    owner = owner_of_ad_object or owner_of_building_with_ad
    if reading == 'A':
        if places_ad is None:
            raise ValueError('reading A: нужен признак places_ad (кто размещает рекламу)')
        return bool(owner and places_ad and not state_body_functions)
    return owner and not state_body_functions


def ad_monthly_fee_road(category: str, area_m2: float, mrp: float = MRP_2026, no_notice: bool = False) -> float:
    """НК ст. 655 п. 2: полоса отвода дорог международного и республиканского значения: до 3 кв. м включительно ставка таблицы; три и более: повышается пропорционально
    площади к 3 кв. м. Местные органы корректировать эти ставки не вправе (п. 3 части 2, 3 относится к рекламе вне этих дорог)."""
    # Ж2-13 п. 4, ст. 653 п. 2 ч. 2: при размещении без уведомления ставки ст. 655 увеличиваются в два раза. Пример: 'approach', 3 кв. м: 34 600, без уведомления 69 200.
    base = ROAD_RATES[category]
    return base * (area_m2 / 3 if area_m2 >= 3 else 1) * mrp * (2 if no_notice else 1)


def ad_monthly_fee(kind_key: str, zone: str, mrp: float = MRP_2026, local_adjust: float = 0.0, local_level: str = 'oblast', no_notice: bool = False,
                   road_oblast_or_district: bool = False) -> float:
    """НК ст. 655 п. 3, ст. 653 п. 2 часть 2: ежемесячная плата за сторону = ставка таблицы (МРП на 1 число месяца размещения) с поправкой местного представительного органа
    в пределах LOCAL_LIMIT, при размещении без уведомления ставки (с учётом решения органа) увеличиваются вдвое. Поправка применяется к рекламе на открытом пространстве
    в населённых пунктах и (для областей) в полосе отвода дорог областного значения; столбец 4 (zone='small') делится: населённый пункт (районный центр, село, посёлок): поправка маслихата
    действует; районные дороги вне населённых пунктов (road_oblast_or_district=True): поправка не действует. Пример: 2-5 кв. м в райцентре, +100%: 8 650 (при road_oblast_or_district 4 325).
    Пачка p10 (sources/nk/st_0655.txt:155-156): полоса отвода дорог областного значения (столбец 4, zone='oblast_city', road_oblast_or_district=True): поправка маслихата
    области действует (2-5 кв. м, +100%: 25 950); поправка не своего уровня (маслихат области к столбцу «в столице», маслихат столицы к столбцам 4, 5): ValueError."""
    lo, hi = LOCAL_LIMIT[local_level]
    if not lo <= local_adjust <= hi:
        raise ValueError(local_adjust)
    # НК ст. 655 п. 3 ч. 2, 3: маслихат области корректирует ставки в населённых пунктах области и в полосе отвода дорог областного значения; маслихат столицы
    # и города республиканского значения: ставки столбца 3 («в столице и городе республиканского значения»). Столица в область не входит.
    if local_adjust != 0 and (zone == 'cap') != (local_level == 'cap'):
        raise ValueError(f'НК ст. 655 п. 3 ч. 2, 3: поправка маслихата уровня {local_level!r} к ставкам зоны {zone!r} не применяется')
    # районные дороги (столбец 5) вне населённых пунктов: права корректировать нет; дороги областного значения (столбец 4): есть (ч. 2)
    if road_oblast_or_district and zone == 'small':
        local_adjust = 0.0
    rate = AD_RATES[kind_key][AD_ZONE[zone]] * (1 + local_adjust) * mrp
    return rate * (2 if no_notice else 1)


def ad_billable_months(days: int | None = None, months: int = 0) -> int:
    """НК ст. 656 п. 1 часть 2: размещение на срок менее одного календарного месяца: плата за один календарный месяц; иначе число месяцев."""
    return max(1, months)


def ad_fee_for_days(monthly_fee: float, full_months: int, extra_days: int, days_in_extra_month: int = 31, reading: str = 'A') -> float:
    """НК ст. 656 п. 1 ч. 1-2: плата «исходя из ставок платы и фактического срока размещения»; при сроке менее одного календарного месяца плата за один месяц. Для срока больше месяца с неполным
    месяцем правила нет: развилка Р2-3-17, Н2.3-31. А (по умолчанию): пропорционально дням неполного месяца (ч. 1). Б ('B'): неполный месяц округляется до полного по аналогии с ч. 2.
    Пример: 35 дней, лайтбокс в Астане 3 МРП = 12 975 в месяц (месяц из 31 дня): А 12 975 + 12 975 x 5/31 = 15 067,74; Б 25 950. Срок менее месяца (full_months=0): 1 месяц в обоих чтениях."""
    if full_months <= 0:
        return monthly_fee * 1
    if extra_days <= 0:
        return monthly_fee * full_months
    frac = 1.0 if reading == 'B' else min(extra_days / days_in_extra_month, 1.0)
    return monthly_fee * (full_months + frac)


def ad_fee_total(monthly_fee: float, months: int) -> float:
    """НК ст. 656 п. 1: плата = ставка x фактический срок (по уведомлению или по решению местного исполнительного органа без уведомления)."""
    return monthly_fee * ad_billable_months(months=months)


def ad_payment_deadline(year: int, month: int, first_month_with_notice: bool = False, reading_64: str = 'B') -> str:
    """НК ст. 656 п. 2, 3: ежемесячно не позднее 25 числа текущего месяца; при размещении по уведомлению плата за первый месяц до направления уведомления
    (подтверждающий документ прилагается к уведомлению). Место уплаты: по месту размещения рекламы (п. 4).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return 'до направления уведомления' if first_month_with_notice else shift_64(date(year, month, 25), reading_64).isoformat()


# ---------- Параграф 7. Цифровой майнинг (ст. 657-661) ----------
MINING_RATE, MINING_RENEWABLE_RATE, MINING_PENALTY_RATE = 2, 1, 25      # тг за кВт·ч (ст. 659 п. 1, п. 2 ч. 1, п. 2 ч. 2)


def mining_is_payer(mines: bool, provides_infrastructure_to_miners: bool) -> bool:
    """НК ст. 658: плательщики: осуществляющие цифровой майнинг на территории РК и оказывающие услуги комплексной вычислительной инфраструктуры лицам, осуществляющим цифровой майнинг."""
    return mines or provides_infrastructure_to_miners


def mining_consumption_kwh(measured_kwh: float | None, max_power_kw: float, hours: float, meter_ok: bool = True) -> float:
    """НК ст. 659 п. 3: при отсутствии или неисправности контрольных приборов учёта объём считается из расчёта круглосуточного потребления максимальной мощности
    (max_power_kw x часы периода)."""
    if meter_ok and measured_kwh is not None:
        return measured_kwh
    return max_power_kw * hours


def mining_fee_with_faulty_meter(max_power_kw: float, hours_total: float, hours_faulty: float, measured_kwh_while_ok: float, reading: str = 'A') -> float:
    """НК ст. 659 п. 2 ч. 2, п. 3: ставка 25 тг при неисправности прибора и расчёт объёма из круглосуточной максимальной мощности. Развилка Р2-3-15, Н2.3-30.
    А (по умолчанию): ставка и расчётный объём на весь отчётный период: max_power_kw x hours_total x 25. Б ('B'): только на период неисправности:
    max_power_kw x hours_faulty x 25 + measured_kwh_while_ok x 2 (на остальное время исправный прибор).
    Пример: 1 000 кВт, квартал 2 184 часа, неисправность 24 часа, за остальное время прибор показал 480 000 кВт·ч: А 54 600 000; Б 24 000 x 25 + 480 000 x 2 = 1 560 000."""
    if reading == 'A':
        return max_power_kw * hours_total * MINING_PENALTY_RATE
    return max_power_kw * hours_faulty * MINING_PENALTY_RATE + measured_kwh_while_ok * MINING_RATE


def mining_payers_for_object(miner: bool, infrastructure_provider: bool, reading: str = 'A', contract_assigns_to: str = 'miner') -> list:
    """НК ст. 658: плательщики: лица, осуществляющие цифровой майнинг, и оказывающие им услуги комплексной вычислительной инфраструктуры. Объект один (электроэнергия при майнинге). Развилка Р2-3-16, Н2.3-30.
    А (по умолчанию): платят оба в полном размере (каждый по своему признаку). Б ('B'): плату вносит один: по договору (contract_assigns_to: 'miner' или 'provider'), по умолчанию майнер.
    Возвращает список плательщиков ('miner', 'provider')."""
    both = [x for x, f in (('miner', miner), ('provider', infrastructure_provider)) if f]
    if reading == 'A' or len(both) < 2:
        return both
    return [contract_assigns_to] if contract_assigns_to in both else ['miner']


def mining_rate(licensed: bool = True, meter_ok: bool = True, renewable_own_or_offgrid: bool = False, reading: str = 'A', trigger: str = 'A',
                renewable: bool | None = None, own_station: bool | None = None, in_rk: bool | None = None, offgrid: bool | None = None) -> float:
    """НК ст. 659 п. 1, 2: 2 тг за кВт·ч; 1 тг при энергии из возобновляемых источников собственных станций в РК или установок вне единой энергосистемы;
    25 тг при отсутствии лицензии, контрольных приборов или их неисправности. Развилка Р2-3-8 (возобновляемая энергия + нет лицензии или счётчика):
    A (по умолчанию) 25 тг (специальная норма ч. 2 п. 2 имеет приоритет), B: 1 тг (ч. 1 п. 2 специальнее по источнику энергии).
    Развилка Р3.9-136 (`trigger`): A (по умолчанию) 25 тг при любом одном событии (нет лицензии, нет прибора, прибор неисправен); B только при сочетании «нет лицензии» и «нет прибора или он неисправен».
    Пачка p10 (sources/nk/st_0659.txt:3): признаки ставки 1 тг раздельно (вместо общего флага renewable_own_or_offgrid, если задан хоть один): renewable
    (возобновляемый источник), own_station (собственная электростанция), in_rk (станция на территории РК), offgrid (генерирующая установка не подключена к
    единой электроэнергетической системе РК). Ставка 1 тг: renewable и own_station и in_rk, либо offgrid. При renewable=True признаки own_station и in_rk
    обязательны. reading, trigger вне ('A', 'B'): ValueError."""
    if reading not in ('A', 'B'):
        raise ValueError(f'reading {reading!r}: допустимо A или B (Р2-3-8)')
    if trigger not in ('A', 'B'):
        raise ValueError(f'trigger {trigger!r}: допустимо A или B (Р3.9-136)')
    if any(x is not None for x in (renewable, own_station, in_rk, offgrid)):
        if renewable and (own_station is None or in_rk is None):
            raise ValueError('НК ст. 659 п. 2 ч. 1: при renewable=True нужны own_station и in_rk')
        renewable_own_or_offgrid = bool(renewable and own_station and in_rk) or bool(offgrid)
    # Р3.9-136: A (по умолчанию): любое из событий ч. 2 п. 2 ведёт к 25 тг; B: только сочетание «нет лицензии» и «нет прибора или неисправен»
    penalty = ((not licensed) or (not meter_ok)) if trigger == 'A' else ((not licensed) and (not meter_ok))
    if penalty and renewable_own_or_offgrid:
        return MINING_PENALTY_RATE if reading == 'A' else MINING_RENEWABLE_RATE
    if penalty:
        return MINING_PENALTY_RATE
    return MINING_RENEWABLE_RATE if renewable_own_or_offgrid else MINING_RATE


def mining_fee(kwh: float, licensed: bool = True, meter_ok: bool = True, renewable_own_or_offgrid: bool = False, reading: str = 'A', trigger: str = 'A',
               other_kwh: float = 0.0, max_power_kw: float | None = None, hours: float | None = None, renewable: bool | None = None,
               own_station: bool | None = None, in_rk: bool | None = None, offgrid: bool | None = None) -> float:
    """НК ст. 661 п. 1: плата = фактический объём электроэнергии за период x ставка.
    Пачка p10: other_kwh (ст. 657 п. 1, sources/nk/st_0657.txt:2: объект только энергия, «потребленная при цифровом майнинге»): энергия на прочие нужды
    вычитается из kwh (1 000 кВт·ч, из них 400 офис: 600 x 2 = 1 200). max_power_kw и hours (ст. 659 п. 3, sources/nk/st_0659.txt:5): прибора нет или он
    неисправен (meter_ok=False): объём = максимальная мощность x часы периода (круглосуточно; mining_consumption_kwh), kwh и other_kwh не используются
    (10 кВт x 2 184 ч x 25 = 546 000); max_power_kw не задан: kwh считается уже расчётным. Признаки ставки 1 тг (renewable, own_station, in_rk, offgrid):
    см. mining_rate."""
    rate = mining_rate(licensed, meter_ok, renewable_own_or_offgrid, reading, trigger, renewable, own_station, in_rk, offgrid)
    if not meter_ok and max_power_kw is not None:
        if hours is None:
            raise ValueError('НК ст. 659 п. 3: нужны часы периода hours')
        return mining_consumption_kwh(None, max_power_kw, hours, meter_ok=False) * rate
    if not 0 <= other_kwh <= kwh:
        raise ValueError(f'other_kwh {other_kwh} вне 0..{kwh}')
    return (kwh - other_kwh) * rate


def mining_deadlines(year: int, quarter: int, reading_64: str = 'B') -> tuple[date, date]:
    """НК ст. 660 п. 2, ст. 661 п. 2: налоговый период квартал (п. 1); декларация не позднее 15 числа второго месяца, следующего за кварталом; уплата не позднее 25 числа того же месяца.
    Место: по месту нахождения налогоплательщика (ст. 661 п. 3).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = quarter * 3 + 2
    y = year + (m > 12)
    m = (m - 1) % 12 + 1
    return shift_64(date(y, m, 15), reading_64), shift_64(date(y, m, 25), reading_64)
