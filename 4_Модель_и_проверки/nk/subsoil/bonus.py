"""Подписной бонус (НК ст. 759-765, глава 87). МРП 2026: 4 325 тг (sources/budget2026_rus.txt, ст. 7 пп. 4))."""
import math
from datetime import date, timedelta
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP = 4325.0
FIXED = {'exploration_hc_no_reserves': 2800, 'exploration_solid_no_reserves': 280, 'exploration_common_water_mud_no_reserves': 40,
         'prod_hc_no_reserves': 3000, 'prod_minerals_no_reserves': 500, 'subsoil_space': 400}   # ст. 761 п. 1
BLOCK_STEP = 10     # МРП за каждый блок после трёхсотого
BLOCK_FREE = 300
LICENSE_RATE = {'exploration': 100, 'production': 200, 'geological_study': 50, 'subsoil_space': 400}   # ст. 762 (строки 1, 2, 4, 5 таблицы)
ARTISAN_MIN_HC = 10_000   # п. 1 пп. 2) углеводороды, запасы утверждены: не менее 10 000 МРП


PP3_INSTRUMENTS = ('exploration_contract', 'production_contract', 'combined_contract', 'license_geological_study', 'license_subsoil_space',
                   'license_artisanal')   # НК ст. 760 пп. 3)
OTHER_INSTRUMENTS = ('license_exploration', 'license_production')   # лицензии вне перечня пп. 3) (твёрдые ПИ: разведка, добыча)


def is_payer(auction_winner: bool = False, direct_negotiation_protocol: bool = False, contract_or_license: bool = False,
             exclusive_right_after_commercial_discovery: bool = False, exploration_bonus_paid: bool = True,
             instrument: Optional[str] = None, territory_expansion: bool = False) -> bool:
    """НК ст. 760 пп. 1)-3): победитель конкурса (аукциона), подписавший протокол прямых переговоров, либо заключивший (получивший) контракт на разведку,
    добычу, совмещённый, лицензию на геологическое изучение, использование пространства недр, старательство. Часть вторая: заключивший контракт на добычу
    по исключительному праву в связи с коммерческим обнаружением в рамках контракта на разведку - не плательщик, но только «при его уплате при заключении такого контракта на разведку»
    (exploration_bonus_paid): если бонус по контракту на разведку не уплачивался, остаётся плательщиком.
    instrument: вид контракта или лицензии при contract_or_license (None: не проверяется, прежнее поведение); пп. 3) называет только PP3_INSTRUMENTS,
    лицензия на разведку или добычу твёрдых ПИ (OTHER_INSTRUMENTS) по пп. 3) плательщиком не делает (только через пп. 1), 2)); иное значение: ValueError.
    НК ст. 759: бонус уплачивается и при расширении контрактной территории (territory_expansion=True: плательщик)."""
    if instrument is not None and instrument not in PP3_INSTRUMENTS + OTHER_INSTRUMENTS:
        raise ValueError(f'instrument: допустимо {PP3_INSTRUMENTS + OTHER_INSTRUMENTS}, получено {instrument!r}')
    if exclusive_right_after_commercial_discovery and exploration_bonus_paid:
        return False
    if territory_expansion:                       # НК ст. 759
        return True
    by_pp3 = contract_or_license and (instrument is None or instrument in PP3_INSTRUMENTS)
    return bool(auction_winner or direct_negotiation_protocol or by_pp3)


def reserves_value(c_a_b_c1: float, c2_c3: float = 0.0) -> tuple:
    """НК ст. 761 п. 2: стоимость запасов (С по категориям А, В, С1; Сп по С2 и С3) вход: котировки по ст. 776 (углеводороды) или ст. 780 (ТПИ) на день,
    предшествующий публикации условий конкурса, по официальному курсу на последний день перед датой уплаты (здесь значения уже в тенге)."""
    return c_a_b_c1, c2_c3


def gas_reserves_value(v1_domestic: float, v2_rest: float, price_domestic: float, price_quote: float) -> float:
    """НК ст. 761 п. 2 пп. 2): сырой газ с обязательством минимальных поставок на внутренний рынок: С = V1 x Ц1 + V2 x Ц2 (для Сп те же по категории С2, С3)."""
    return v1_domestic * price_domestic + v2_rest * price_quote


def start_hc_production(reserves_approved: bool, mrp: float = MRP, c: float = 0.0, cp: float = 0.0, blocks_total: int = 0,
                        blocks_approved: Optional[int] = None, unapproved_pro_rata: bool = False) -> float:
    """НК ст. 761 п. 1 пп. 2) абзацы 2-4: контракт на добычу, совмещённый, углеводороды: запасы не утверждены: 3 000 МРП плюс 10 МРП за каждый блок после 300-го;
    утверждены: (С x 0,04%) + (Сп x 0,01%), не менее 10 000 МРП, плюс 10 МРП за блок после 300-го; смешанные блоки: утверждённые и неутверждённые считаются
    каждые по своему порядку, итог не менее 10 000 МРП (blocks_approved: число блоков с утверждёнными запасами, остальные без).
    Р2-4-8: часть по неутверждённым запасам: вариант А (по умолчанию) полные 3 000 МРП, вариант Б (unapproved_pro_rata) пропорционально числу блоков.
    Пример: запасы утверждены, С = 100 млрд тг, Сп = 50 млрд: 40 млн + 5 млн = 45 млн; но не менее 10 000 x 4325 = 43 250 000: 45 000 000."""
    extra = BLOCK_STEP * mrp * max(blocks_total - BLOCK_FREE, 0)
    if blocks_approved is not None and 0 < blocks_approved < blocks_total:
        approved = c * 0.0004 + cp * 0.0001
        unapproved_blocks = blocks_total - blocks_approved
        unapproved = FIXED['prod_hc_no_reserves'] * mrp * ((unapproved_blocks / blocks_total) if unapproved_pro_rata else 1.0)   # Р2-4-8
        return max(approved + unapproved + extra, ARTISAN_MIN_HC * mrp)
    if not reserves_approved:
        return FIXED['prod_hc_no_reserves'] * mrp + extra
    return max(c * 0.0004 + cp * 0.0001, ARTISAN_MIN_HC * mrp) + extra


def start_bonus(kind: str, mrp: float = MRP, c: float = 0.0, cp: float = 0.0, reserves_approved: bool = False) -> float:
    """НК ст. 761 п. 1 (стартовый размер подписного бонуса, тг), МРП на дату публикации условий конкурса или подписания протокола переговоров.
    kind: exploration_hc, exploration_solid, exploration_common (общераспространённые ПИ, воды, грязи) - без запасов 2800 / 280 / 40 МРП, с запасами - как по пп. 2);
    prod_minerals - минеральное сырьё: без запасов 500 МРП, с запасами (С x 0,01%) + (Сп x 0,005%), не менее 500 МРП;
    prod_common - (С x 0,01%), не менее 120 МРП; technogenic - (С1 x 0,01%), не менее 300 МРП (c = С1); subsoil_space - 400 МРП;
    для добычи углеводородов см. start_hc_production."""
    if kind == 'exploration_hc':
        return FIXED['exploration_hc_no_reserves'] * mrp if not reserves_approved else start_hc_production(True, mrp, c, cp)
    if kind == 'exploration_solid':
        return FIXED['exploration_solid_no_reserves'] * mrp if not reserves_approved else start_bonus('prod_minerals', mrp, c, cp, True)
    if kind == 'exploration_common':
        return FIXED['exploration_common_water_mud_no_reserves'] * mrp if not reserves_approved else start_bonus('prod_common', mrp, c, cp, True)
    if kind == 'prod_minerals':
        return 500 * mrp if not reserves_approved else max(c * 0.0001 + cp * 0.00005, 500 * mrp)
    if kind == 'prod_common':
        return max(c * 0.0001, 120 * mrp)
    if kind == 'technogenic':
        return max(c * 0.0001, 300 * mrp)
    if kind == 'subsoil_space':
        return FIXED['subsoil_space'] * mrp
    raise ValueError(kind)


def start_without_exchange_price(kind: str, mrp: float = MRP) -> float:
    """НК ст. 761 п. 2 часть последняя: если на ПИ не установлена биржевая цена, стартовый бонус для контрактов на добычу - минимальный по пп. 2) и 3) п. 1."""
    mins = {'prod_hc': 10_000 * mrp, 'prod_minerals': 500 * mrp, 'prod_common': 120 * mrp, 'technogenic': 300 * mrp}
    return mins[kind]


def final_bonus(start: float, set_by_commission: float) -> float:
    """НК ст. 761 п. 3, 4: стартовый размер может быть увеличен конкурсной комиссией до конкурса; окончательный - по результатам конкурса или переговоров,
    не ниже стартового (возвращает максимум)."""
    return max(start, set_by_commission)


def expansion_bonus(reserves_approved_on_added: bool, original_bonus: float, added_area: float, original_area: float, approved_calc: float = 0.0) -> float:
    """НК ст. 761 п. 5: расширение контрактной территории: если на расширяемой части утверждены запасы - по пп. 1, 2 этой статьи (approved_calc входом);
    иначе: коэффициент расширения (площадь расширения / первоначальная площадь, до 4 знаков) x первоначальный бонус; при коэффициенте выше 0,1 (суммарно по всем
    расширениям) часть, приходящаяся на превышение, умножается на 3. Пример: первоначальный 100 млн, коэффициент 0,15: 0,1 x 100 + 0,05 x 100 x 3 = 25 млн."""
    if reserves_approved_on_added:
        return approved_calc
    k = round(added_area / original_area, 4) if original_area > 0 else 0.0
    return original_bonus * (min(k, 0.1) + 3 * max(k - 0.1, 0.0))


def expansion_bonus_cumulative(original_bonus: float, original_area: float, prior_added_area: float, added_area: float) -> float:
    """НК ст. 761 п. 5 часть последняя: порог 0,1 действует независимо от числа расширений: учитывается накопленный коэффициент. Бонус за текущее расширение =
    разность накопленных значений."""
    def f(a):
        k = round(a / original_area, 4)
        return original_bonus * (min(k, 0.1) + 3 * max(k - 0.1, 0.0))
    return f(prior_added_area + added_area) - f(prior_added_area)


def license_bonus(kind: str, mrp: float = MRP, area_m2: Optional[float] = None, upper_exclusive: bool = True) -> float:
    """НК ст. 762: лицензии, кроме выданных по аукциону: разведка 100 МРП, добыча 200, геологическое изучение 50, использование пространства недр 400;
    старательство по площади: до 17 000 м2 - 9; от 17 000 до 33 000 - 12; от 33 000 до 50 000 - 15 МРП. МРП на дату уплаты. Границы пересекаются (Н2-4-13):
    upper_exclusive=True: 17 000 относится к 12 МРП, 33 000 к 15; False: к меньшей ставке. Площадь свыше 50 000: не определено (ValueError)."""
    if kind in LICENSE_RATE:
        return LICENSE_RATE[kind] * mrp
    if kind == 'artisan':
        if area_m2 is None or area_m2 < 0:
            raise ValueError('нужна площадь')
        lo = (lambda a, b: a < b) if upper_exclusive else (lambda a, b: a <= b)
        if lo(area_m2, 17_000):
            return 9 * mrp
        if lo(area_m2, 33_000):
            return 12 * mrp
        if area_m2 <= 50_000:        # верхняя граница последней строки включается при обоих прочтениях (иначе ровно 50 000 м2 не попадает ни в одну строку, Р2-4-7)
            return 15 * mrp
        raise ValueError('площадь свыше 50 000 м2: ставка не установлена (ст. 762)')
    raise ValueError(kind)


def add_workdays(start: date, n: int, reading: str = 'two', weekends_only: bool = False) -> date:
    """Рабочие дни по календарю закона о праздниках (nk/core/calendar.py, Р3.5-15); раньше только суббота и воскресенье (Р2-4-9).
    reading: прочтение ст. 5 ч. 3 закона о праздниках (развилка Р3.5-15), передаётся в nk/core/calendar.py: 'two' (по умолчанию) или 'one'.
    weekends_only=True: вариант А развилки Р2-4-9 (только суббота и воскресенье); по умолчанию False (вариант Б, календарь праздников).
    Пример: 19.03.2027 + 1: календарь 25.03.2027, только выходные 22.03.2027; 20.03.2026 + 1: 'two' 26.03.2026, 'one' 25.03.2026."""
    if weekends_only:
        d, k = start, 0
        while k < n:
            d += timedelta(days=1)
            if d.weekday() < 5:
                k += 1
        return d
    from nk.core.calendar import add_workdays as _add
    return _add(start, n, reading)


def due_date(event: date, kind: str) -> date:
    """НК ст. 764: п. 1: не позднее 20 рабочих дней с даты объявления победителем конкурса или подписания протокола прямых переговоров, внесения изменений в контракт
    о расширении, получения письменного разрешения на добычу общераспространённых ПИ для строительства и ремонта дорог, железных дорог и гидросооружений,
    получения разрешения на добычу подземных вод; п. 2: по лицензиям (кроме аукционных) не позднее 10 рабочих дней со дня выдачи лицензии.
    kind: 'contract' (20) или 'license' (10)."""
    return add_workdays(event, 20 if kind == 'contract' else 10)


EVENTS_20 = ('winner_or_protocol', 'auction_license', 'expansion', 'common_minerals_permit', 'groundwater_permit')   # НК ст. 764 ч. 1
EVENTS_10 = ('license',)                                                                                      # НК ст. 764 п. 2


def tax_period(due: date, term_start=None, reading: str = 'A', event: Optional[date] = None, event_kind: Optional[str] = None) -> tuple:
    """НК ст. 763: налоговый период - календарный квартал, в котором наступил срок уплаты: (год, квартал).
    Развилка Р3.9-151 (В4-58 п. 9): срок ст. 764 это окно в двадцать рабочих дней. reading='A' (по умолчанию, прежнее поведение, русский текст «наступил срок уплаты»):
    квартал последнего дня срока due. reading='B' (государственный текст «төлеу мерзімі басталатын»): квартал, в котором срок начинается (term_start: дата объявления
    победителем, подписания протокола, изменения контракта; при reading='B' обязательна).
    Срок по событию (event, event_kind): ст. 764 ч. 1 двадцать рабочих дней (EVENTS_20: объявление победителем конкурса (аукциона), в том числе лицензия
    по результатам аукциона, протокол прямых переговоров, расширение территории, разрешение на ОПИ для дорог и гидросооружений, разрешение на подземные воды);
    п. 2 десять рабочих дней со дня выдачи лицензии не по аукциону ('license'); due тогда вычисляется (due_date), term_start по умолчанию event.
    Срок, пришедшийся на нерабочий день, переносится на ближайший рабочий (ст. 64 п. 2 ч. 2). Пример: событие 16.09.2027: 20 дней 14.10.2027 (IV квартал),
    10 дней 30.09.2027 (III квартал); due 31.03.2029 (суббота): 02.04.2029, II квартал."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if event_kind is not None or event is not None:
        if event is None or event_kind not in EVENTS_20 + EVENTS_10:
            raise ValueError(f'event и event_kind: допустимо {EVENTS_20 + EVENTS_10}, получено {event_kind!r}')
        due = due_date(event, 'contract' if event_kind in EVENTS_20 else 'license')
        term_start = event if term_start is None else term_start
    from nk.core.calendar import next_workday
    due = next_workday(due)                        # НК ст. 64 п. 2 ч. 2
    if reading == 'B':
        if term_start is None:
            raise ValueError('reading B: нужна дата начала срока term_start')
        return term_start.year, (term_start.month - 1) // 3 + 1
    return due.year, (due.month - 1) // 3 + 1


def return_due(year: int, quarter: int, reading_64: str = 'B') -> date:
    """НК ст. 765: декларация не позднее 15 числа второго месяца, следующего за налоговым периодом.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = 3 * quarter + 2
    return shift_64(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 15), reading_64)
