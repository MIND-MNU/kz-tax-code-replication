"""Роялти на твёрдые полезные ископаемые (НК ст. 790-797, глава 90). Глава вводится в действие с 1.1.2027 (ст. 848 п. 1 пп. 2))."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

RATES = {'crushed_ore_waste': 0.13, 'concentrates_primary': 0.10, 'metals_alloys_chemmet': 0.07}   # ст. 794 строки 1-3
START_YEAR = 2027
COST_UPLIFT = 1.2


def chapter_active(year: int) -> bool:
    """Примечание к главе 90: вводится в действие с 01.01.2027 (ст. 848 п. 1 пп. 2)). В 2026 году роялти нет."""
    return year >= START_YEAR


def is_payer(license_date: date, territory_granted_before_2027: bool, artisan_license: bool = False, uranium_production_contract: bool = False,
             year: int = 2027, sells_minerals: bool = True) -> bool:
    """НК ст. 790 п. 1, ст. 791: плательщик - недропользователь, реализующий минеральное сырьё и ТПИ, добытые по лицензии на разведку или добычу ТПИ, при одновременном:
    лицензия выдана после 31 декабря 2026 года; территория не предоставлялась по праву недропользования до 31 декабря 2026 года. п. 2: не вправе применять лицензии на
    старательство и контракты на добычу урана. Роялти платится с даты получения лицензии до даты окончания её действия (период действия проверяется вызывающим кодом).
    Лицензия, выданная ровно 31.12.2026, ни «после», ни «до»: норма не покрывает (Н2-4-22), не плательщик."""
    if not chapter_active(year) or not sells_minerals or artisan_license or uranium_production_contract:
        return False
    return bool(license_date > date(2026, 12, 31) and not territory_granted_before_2027)


def confirmed_by_lab(lab_accredited_in_kz: bool, confirmed_per_batch: bool) -> bool:
    """НК ст. 790 п. 3: объём и содержание ТПИ в реализуемом сырье подтверждаются данными аккредитованных лабораторий в РК по каждой партии в порядке и сроки
    уполномоченного органа. Без подтверждения объём для расчёта не принимается (последствие в норме не указано: Н2-4-23, вход признак)."""
    return bool(lab_accredited_in_kz and confirmed_per_batch)


def product_value(price: float, volume: float, cost_per_unit: float, exchange_price: Optional[float] = None) -> float:
    """НК ст. 793: база - стоимость реализованных сырья и ТПИ за период: по цене реализации с учётом трансфертного ценообразования, но не ниже себестоимости x 1,2
    (п. 1); для видов с котировками LME/LBMA - по средней биржевой цене периода (п. 2, порядок п. 3 пп. 1) ст. 780: nk/subsoil/ndpi_min.exchange_price)."""
    if exchange_price is not None:
        return volume * exchange_price
    return volume * max(price, cost_per_unit * COST_UPLIFT)


def base_period(operations, floor: str = 'operation') -> float:
    """НК ст. 793 п. 1 части вторая и третья (Р3.9-A132): база за налоговый период по списку операций (цена реализации x объём, себестоимость единицы).
    floor='operation' (вариант А, по умолчанию): нижний предел «себестоимость x 1,2» применяется к каждой операции отдельно (ч. 3: себестоимость «определяется по каждой операции»);
    floor='period' (вариант Б): сумма реализации за период сравнивается с суммой себестоимости x 1,2 по всем операциям (ч. 1: база - стоимость реализованного «за налоговый период»).
    operations: список кортежей (цена за единицу, объём, себестоимость единицы)."""
    if floor == 'operation':
        return sum(vol * max(price, cost * COST_UPLIFT) for price, vol, cost in operations)
    if floor == 'period':
        return max(sum(price * vol for price, vol, cost in operations), sum(vol * cost * COST_UPLIFT for price, vol, cost in operations))
    raise ValueError(floor)


def royalty(product: str, value_: float, year: int = 2027, within_license_period: bool = True, artisan_license: bool = False,
            uranium_production_contract: bool = False, technogenic_from_791_license: Optional[bool] = None, associated_value: float = 0.0,
            ore_processed: bool = True) -> float:
    """НК ст. 794: ставки по виду товарного продукта: 13% - добытое рудное сырьё после дробления, грохочения, измельчения, классификации, государственные и собственные
    отходы горнодобывающего, горно-перерабатывающего или энергетического производства; 10% - концентраты, продукты и отходы первичной переработки; 7% - металлы, сплавы,
    продукты химико-металлургического передела. Объект и база: ст. 792, 793; налог = стоимость x ставка. До 2027 года 0.
    Пачка p40 (по умолчанию прежнее поведение, кроме отрицательной стоимости):
    - ст. 790 п. 1 ч. 2 (sources/nk/st_0790.txt:3) «в период с даты получения такой лицензии до даты окончания ее действия»: within_license_period=False: 0;
    - ст. 791 п. 2 (st_0791.txt:5-7): лицензия на старательство (artisan_license) или контракт на добычу урана (uranium_production_contract): роялти не применяется, 0;
    - ст. 790 п. 2 (st_0790.txt:5): техногенные минеральные образования облагаются, если «образованы при осуществлении деятельности в рамках лицензии ...
      пункта 1 статьи 791»: technogenic_from_791_license=False (образованы по прежнему праву недропользования): 0; None: не техногенные или не проверяется;
    - ст. 792 ч. 2 (st_0792.txt:3): объём определяется «по такому минеральному сырью и каждому попутному полезному ископаемому, содержащемуся в нем»:
      associated_value (стоимость попутных полезных ископаемых того же товарного продукта) прибавляется к базе;
    - ст. 794 строка 1 (st_0794.txt:10) даёт 13% рудному сырью, «прошедшему процесс дробления, грохочения, измельчения, классификацию»: для 'crushed_ore_waste'
      ore_processed=False (руда без такой обработки и не отходы) ставки в таблице нет: ValueError;
    - ст. 793 п. 4 (st_0793.txt:8), ст. 256 п. 2: корректировка (возврат) производится в периоде, в котором наступил случай; нижнего предела базы ноль норма
      не ставит: отрицательная стоимость периода даёт отрицательное роялти (было: обрезка до 0). Порядок зачёта отрицательной суммы глава 90 не указывает.
    Неизвестный product: ValueError."""
    if product not in RATES:
        raise ValueError(f'product: допустимо {sorted(RATES)} (ст. 794), получено {product!r}')
    if product == 'crushed_ore_waste' and not ore_processed:
        raise ValueError('ст. 794: рудное сырьё без дробления, грохочения, измельчения, классификации ставки в таблице не имеет')
    if not chapter_active(year):
        return 0.0
    if not within_license_period or artisan_license or uranium_production_contract or technogenic_from_791_license is False:
        return 0.0
    return (value_ + associated_value) * RATES[product]


def correction_period(case_year_quarter: tuple) -> tuple:
    """НК ст. 793 п. 4: корректировка стоимости и объёмов (случаи п. 2 ст. 256) производится в том периоде, в котором наступили случаи (не задним числом)."""
    return case_year_quarter


def payment_due(year: int, quarter: int, reading_2421: str = 'B') -> Optional[date]:
    """НК ст. 796: не позднее 25 числа второго месяца, следующего за кварталом (ст. 795: налоговый период - квартал).
    quarter вне 1-4: ValueError. За период до 2027 года глава 90 не действует (ст. 848 п. 1 пп. 2), chapter_active): роялти и срока нет, None.
    Последний день срока, пришедшийся на нерабочий, переносится на ближайший следующий рабочий (ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt:7;
    nk/core/calendar.py::next_workday). Развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос; 'A' без переноса (прежнее поведение).
    Пример: IV кв. 2028: 25.02.2029 воскресенье, срок 26.02.2029."""
    if quarter not in (1, 2, 3, 4):
        raise ValueError(f'quarter: допустимо 1, 2, 3, 4 (ст. 795: календарный квартал), получено {quarter!r}')
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421: допустимо 'A' или 'B' (развилка Р2-4-21), получено {reading_2421!r}")
    if not chapter_active(year):
        return None
    m = 3 * quarter + 2
    d = date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 25)
    if reading_2421 == 'B':
        from nk.core.calendar import next_workday
        d = next_workday(d)          # НК ст. 64 п. 2 ч. 2
    return d


def return_due(year: int, quarter: int, reading_64: str = 'B') -> date:
    """НК ст. 797: декларация не позднее 15 числа второго месяца, следующего за кварталом.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = 3 * quarter + 2
    return shift_64(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 15), reading_64)


def vs_ndpi(value_royalty: float, product: str, ndpi_rate: float, year: int = 2027) -> dict:
    """Сопоставление (для Н2-4-24): роялти и НДПИ на ту же стоимость (до 2027 вместо роялти действует НДПИ по ст. 781); возвращает обе суммы и разницу."""
    r = royalty(product, value_royalty, year)
    n = value_royalty * ndpi_rate
    return {'royalty': r, 'ndpi': n, 'diff': r - n}
