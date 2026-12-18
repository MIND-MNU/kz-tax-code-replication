"""Рентный налог на экспорт (НК ст. 746-752, глава 85)."""
from datetime import date
from typing import Optional

# ст. 749: (верхняя граница мировой цены, долл. США за баррель включительно, ставка). Последняя строка: до 200 и выше.
RATE_TABLE = [(20, 0.0), (30, 0.0), (40, 0.0), (50, 0.07), (60, 0.11), (70, 0.14), (80, 0.16), (90, 0.17), (100, 0.19), (110, 0.21),
              (120, 0.22), (130, 0.23), (140, 0.25), (150, 0.26), (160, 0.27), (170, 0.29), (180, 0.30), (190, 0.32), (200, 0.32)]
HS_CODE = '2709 00'   # ст. 746 часть вторая


def suspension_active(year: int) -> bool:
    """НК ст. 746 примечание, ст. 835: действие абзаца третьего части первой ст. 746 приостановлено до 1 января 2027 года (последний год приостановления 2026)."""
    return year < 2027


def is_payer(sells_export_crude_or_products: bool, year: int, ndpi_hydrocarbons_payer: bool = False, ant_payer: bool = False,
             all_export_own_production: bool = False) -> bool:
    """НК ст. 746 часть первая: плательщики: лица, реализующие на экспорт нефть сырую и нефтепродукты сырые (субпозиция 2709 00 ТН ВЭД ЕАЭС), кроме объёмов
    сырой нефти и газового конденсата, добытых: абзац второй: недропользователями по контрактам п. 1 ст. 755 (флаг stable_contract_volume в exempt_volume);
    абзац третий: недропользователями-плательщиками НДПИ по углеводородам или АНН. В 2026 году абзац третий приостановлен и действует в редакции ст. 835:
    только плательщики АНН (плательщик НДПИ по углеводородам, не плательщик АНН, в 2026 году остаётся плательщиком рентного налога). С 2027 года: НДПИ или АНН.
    Пример: недропользователь, платящий НДПИ по нефти, в 2026 платит рентный налог на экспорт, в 2027 не платит.
    Г2-8: исключение установлено для ОБЪЁМОВ, добытых такими недропользователями, а не для лиц: плательщик АНН (НДПИ), экспортирующий купленную нефть, остаётся
    плательщиком. Освобождение лица целиком только при all_export_own_production=True (весь экспорт из собственной добычи); при частичной собственной добыче
    облагаемый объём даёт taxable_volume."""
    if not sells_export_crude_or_products:
        return False
    if not all_export_own_production:
        return True
    if suspension_active(year):
        return not ant_payer
    return not (ndpi_hydrocarbons_payer or ant_payer)


def taxable_volume(exported_total: float, stable_contract_volume: float = 0.0, ndpi_or_ant_own_volume: float = 0.0, in_kind_sold_for_state: float = 0.0,
                   year: int = 2026, ndpi_hydrocarbons_payer: bool = False, ant_payer: bool = False) -> float:
    """НК ст. 746 абзацы 2-3 и ст. 747 часть первая: из экспортируемого объёма исключаются: добытые по контрактам п. 1 ст. 755; добытые недропользователем -
    плательщиком АНН (с 2027 и НДПИ по углеводородам; до 2027 только АНН); объёмы, переданные недропользователем в счёт натурального налогового обязательства
    и реализуемые получателем от имени государства. ndpi_or_ant_own_volume берётся в расчёт только при действии соответствующего абзаца."""
    excl = max(stable_contract_volume, 0.0) + max(in_kind_sold_for_state, 0.0)
    excl_own = False
    if suspension_active(year):
        excl_own = ant_payer
    else:
        excl_own = ant_payer or ndpi_hydrocarbons_payer
    if excl_own:
        excl += max(ndpi_or_ant_own_volume, 0.0)
    return max(exported_total - excl, 0.0)


def is_export(customs_export_procedure: bool = False, to_eaeu_state: bool = False, sold_in_eaeu_processed_tolling: bool = False) -> bool:
    """НК ст. 747 часть первая пп. 1)-3): экспорт: вывоз в таможенной процедуре экспорта; вывоз на территорию другого государства ЕАЭС; реализация в другом государстве
    ЕАЭС продуктов переработки давальческого сырья, ранее вывезенного для переработки."""
    return bool(customs_export_procedure or to_eaeu_state or sold_in_eaeu_processed_tolling)


def volume_source(to_eaeu: bool) -> str:
    """НК ст. 747 части вторая-третья: объём берётся: за пределы ЕАЭС - из графы 35 полной декларации на товары; в государство ЕАЭС - из акта приёма-сдачи
    транспортной организации в начале экспортного маршрута."""
    return 'акт приёма-сдачи' if to_eaeu else 'графа 35 декларации на товары'


def weighted_barrel_coefficient(batches: list) -> float:
    """НК ст. 748 п. 1 часть вторая: K барр. ср. = (V1*K1 + ... + Vn*Kn) / V общ., с точностью до четырёх знаков после запятой.
    batches: список (объём партии, коэффициент баррелизации из паспорта качества). Пример: [(100, 7.3), (300, 7.5)] -> 7.45."""
    v = sum(b[0] for b in batches)
    if v <= 0:
        return 0.0
    return round(sum(b[0] * b[1] for b in batches) / v, 4)


def rate_for_price(price_usd_bbl: float) -> float:
    """НК ст. 749: ставка по мировой цене, долл. США за баррель, «до N включительно». Вариант А (Р2-4-5, по умолчанию): ставка строки применяется ко всей
    стоимости (обрыв: при 40,00 долл. 0%, при 40,01 долл. 7%). Цена выше 200: строка 19 (32%)."""
    for ub, r in RATE_TABLE:
        if price_usd_bbl <= ub:
            return r
    return RATE_TABLE[-1][1]


def effective_marginal_rate(price_usd_bbl: float) -> float:
    """Вариант Б (Р2-4-5): ставки строк применяются к приращению цены по ступеням, итоговая средняя ставка к стоимости:
    sum(ставка_i x (часть цены в ступени i)) / цена. Цена выше 200 попадает в последнюю ступень."""
    if price_usd_bbl <= 0:
        return 0.0
    acc, lo = 0.0, 0.0
    for k, (ub, r) in enumerate(RATE_TABLE):
        hi = price_usd_bbl if (k == len(RATE_TABLE) - 1 or price_usd_bbl <= ub) else ub
        hi = min(hi, price_usd_bbl)
        if hi > lo:
            acc += r * (hi - lo)
        lo = ub
        if price_usd_bbl <= ub:
            break
    return acc / price_usd_bbl


def tax(value_kzt: float, price_usd_bbl: float, marginal: bool = False, product: str = 'crude_oil', crude_price_usd_bbl: Optional[float] = None) -> float:
    """НК ст. 748 п. 1, ст. 749: налог = налоговая база (стоимость экспортируемого объёма по мировой цене) x ставка по таблице. marginal=True: вариант Б.
    ст. 748 п. 1 ч. 1 (sources/nk/st_0748.txt:2): «для нефти сырой и нефтепродуктов сырых мировая цена определяется исходя из мировой цены сырой нефти».
    product: 'crude_oil' (по умолчанию, price_usd_bbl - мировая цена сырой нефти, прежнее поведение) или 'crude_products' (нефтепродукты сырые): ставка
    по мировой цене сырой нефти crude_price_usd_bbl (обязательна, без неё ValueError), а не по цене нефтепродукта. crude_price_usd_bbl, переданная для
    'crude_oil', тоже заменяет price_usd_bbl. Пример: нефтепродукт по 45 долл. при цене сырой нефти 38: ставка 0% (до 40 включительно), было 7%."""
    if product not in ('crude_oil', 'crude_products'):
        raise ValueError(f"product: допустимо 'crude_oil' или 'crude_products' (ст. 748 п. 1), получено {product!r}")
    if crude_price_usd_bbl is not None:
        price_usd_bbl = crude_price_usd_bbl
    elif product == 'crude_products':
        raise ValueError('нефтепродукты сырые: ставка по мировой цене сырой нефти (ст. 748 п. 1), нужна crude_price_usd_bbl')
    r = effective_marginal_rate(price_usd_bbl) if marginal else rate_for_price(price_usd_bbl)
    return max(value_kzt, 0.0) * r


def rent_export_tax(tonnes: float, price_usd_bbl: float, fx_kzt_per_usd: float, batches: Optional[list] = None, k_barrel: Optional[float] = None, marginal: bool = False) -> dict:
    """НК ст. 748 п. 1, ст. 749: стоимость = объём в тоннах x коэффициент баррелизации (баррелей в тонне) x мировая цена (долл. за баррель) x средний курс
    за период (ст. 776 п. 3: мировая цена - произведение средней котировки и среднего официального курса). Налог по таблице ст. 749 (вариант А).
    К-3.3: коэффициент баррелизации обязателен (ст. 748 п. 1 ч. 2: перевод из барреля в тонну «на основе средневзвешенного коэффициента баррелизации»): при положительном
    объёме без k_barrel и без партий batches (или при нулевом коэффициенте) ошибка ValueError, а не налог 0."""
    k = k_barrel if k_barrel is not None else weighted_barrel_coefficient(batches or [])
    if tonnes > 0 and k <= 0:
        raise ValueError('нет коэффициента баррелизации: НК ст. 748 п. 1 ч. 2 требует k_barrel или партии batches')
    value = tonnes * k * price_usd_bbl * fx_kzt_per_usd
    return {'k': k, 'value': value, 'rate': rate_for_price(price_usd_bbl), 'tax': tax(value, price_usd_bbl, marginal)}


def in_kind_allowed(government_decision: bool, additional_agreement: bool, commodity: str) -> bool:
    """НК ст. 748 п. 2: денежная форма может быть заменена натуральной по решению Правительства и допсоглашению; только по сырой нефти и газовому конденсату."""
    return bool(government_decision and additional_agreement and commodity in ('crude_oil', 'gas_condensate'))


def period(year: int, quarter: int) -> tuple:
    """НК ст. 750: налоговый период - календарный квартал: (первый день, последний день)."""
    start = date(year, 3 * quarter - 2, 1)
    end = {1: date(year, 3, 31), 2: date(year, 6, 30), 3: date(year, 9, 30), 4: date(year, 12, 31)}[quarter]
    return start, end


def delivery_shares(delivery_start: date, delivery_end: date) -> dict:
    """Доли поставки по налоговым периодам (кварталам) пропорционально числу дней: {(год, квартал): доля}. Пример: 15.03-14.04.2026: 1 кв. 17/31, 2 кв. 14/31."""
    from datetime import timedelta
    days = (delivery_end - delivery_start).days + 1
    if days <= 0:
        raise ValueError('конец поставки раньше начала')
    out: dict = {}
    d = delivery_start
    while d <= delivery_end:
        key = (d.year, (d.month - 1) // 3 + 1)
        out[key] = out.get(key, 0) + 1
        d += timedelta(days=1)
    return {k: v / days for k, v in out.items()}


def period_of_obligation(temp_decl: date, full_decl: date, delivery_start: date | None = None, delivery_end: date | None = None, reading: str = 'A'):
    """НК ст. 750 часть вторая: при разных периодах временной и полной деклараций обязательство возникает в периоде, на который приходится период времени, указанный в декларациях,
    в течение которого осуществляется поставка. Г2-9: если даты поставки (delivery_start, delivery_end) из деклараций заданы, берётся они; без них (прежнее поведение) квартал даты временной декларации.
    Поставка в двух кварталах: развилка Р2-9б: 'A' (по умолчанию) квартал начала поставки, возвращается (год, квартал); 'B' пропорционально дням: {(год, квартал): доля} (delivery_shares).
    Пример: временная декларация 30.03.2026 на поставку 01-30.04.2026, полная 05.05.2026: (2026, 2), раньше (2026, 1)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if delivery_start is None:
        d = temp_decl
        return d.year, (d.month - 1) // 3 + 1
    end = delivery_end or delivery_start
    if reading == 'B':
        return delivery_shares(delivery_start, end)
    return delivery_start.year, (delivery_start.month - 1) // 3 + 1


def _second_month_day(year: int, quarter: int, day: int, reading_2421: str = 'B') -> date:
    """День day второго месяца, следующего за кварталом (ст. 751, 752). quarter вне 1-4: ValueError (ст. 750: период - календарный квартал).
    Последний день срока, пришедшийся на нерабочий, переносится на ближайший следующий рабочий (ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt:7;
    nk/core/calendar.py::next_workday). Развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос; 'A' без переноса (прежнее поведение).
    Пример: декларация за II кв. 2026: 15.08.2026 суббота, срок 17.08.2026."""
    if quarter not in (1, 2, 3, 4):
        raise ValueError(f'quarter: допустимо 1, 2, 3, 4 (ст. 750: календарный квартал), получено {quarter!r}')
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421: допустимо 'A' или 'B' (развилка Р2-4-21), получено {reading_2421!r}")
    m = 3 * quarter + 2
    y = year + (1 if m > 12 else 0)
    d = date(y, m - 12 if m > 12 else m, day)
    if reading_2421 == 'B':
        from nk.core.calendar import next_workday
        d = next_workday(d)          # НК ст. 64 п. 2 ч. 2
    return d


def payment_due(year: int, quarter: int, reading_2421: str = 'B') -> date:
    """НК ст. 751: не позднее 25 числа второго месяца, следующего за налоговым периодом. 1 кв. 2026 -> 25.05.2026; 4 кв. -> 25.02 следующего года.
    Перенос с нерабочего дня (ст. 64 п. 2, Р2-4-21) и проверка квартала: _second_month_day. Пример: III кв. 2028: 25.11.2028 суббота, срок 27.11.2028."""
    return _second_month_day(year, quarter, 25, reading_2421)


def return_due(year: int, quarter: int, reading_2421: str = 'B') -> date:
    """НК ст. 752: декларация не позднее 15 числа второго месяца, следующего за налоговым периодом. Перенос и проверка квартала: _second_month_day."""
    return _second_month_day(year, quarter, 15, reading_2421)
