"""Альтернативный налог на недропользование (НК ст. 812-817, глава 92)."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

# ст. 814: (верхняя граница мировой цены, долл. за баррель включительно, ставка, ставка по сложным морским проектам); последняя строка: свыше 150
TABLE = [(50, 0.0, 0.0), (60, 0.06, 0.02), (70, 0.12, 0.04), (80, 0.18, 0.06), (90, 0.24, 0.08), (100, 0.30, 0.10), (110, 0.32, 0.107),
         (120, 0.34, 0.113), (130, 0.36, 0.12), (140, 0.38, 0.127), (150, 0.40, 0.133), (None, 0.42, 0.14)]
NOTICE_DAYS = 30
COMPLEX_MARINE_CARRY_YEARS = 10


CONTRACT_TYPES = ('production', 'exploration_production', 'exploration')
MINERALS = ('hydrocarbons', 'solid')


def complex_window_active(on_date: Optional[date], registered_on: Optional[date] = None, export_start: Optional[date] = None,
                          concluded_before_2023: bool = False, addendum_registered_on: Optional[date] = None) -> bool:
    """НК ст. 756 п. 4: ч. 2 п. 2 ст. 813 и ч. 2 ст. 814 применяются с даты регистрации контракта по сложному проекту (registered_on), а по контрактам,
    заключённым до 31 декабря 2022 года (concluded_before_2023), с даты регистрации дополнения о новой редакции по типовому контракту (addendum_registered_on;
    без дополнения не применяются), до истечения двадцати календарных лет с даты начала экспорта (export_start). on_date=None: даты не проверяются (True).
    Пример: экспорт с 01.03.2030: на 01.03.2050 окно действует, на 02.03.2050 нет."""
    if on_date is None:
        return True
    if concluded_before_2023:
        if addendum_registered_on is None:
            return False
        start = addendum_registered_on
    else:
        start = registered_on
    if start is not None and on_date < start:
        return False
    if export_start is not None:
        y = export_start.year + 20
        end = export_start.replace(year=y) if not (export_start.month == 2 and export_start.day == 29) else date(y, 2, 28)
        if on_date > end:
            return False
    return True


def eligible(caspian_fully: bool = False, top_depth_m: Optional[float] = None, bottom_depth_m: Optional[float] = None, depleting_field: bool = False,
             is_legal_entity: bool = True, complex_project: bool = False, top_at_least: bool = True, individual_reading: str = 'A',
             contract_type: str = 'production', mineral: str = 'hydrocarbons', allotment_top_m: Optional[float] = None,
             allotment_bottom_m: Optional[float] = None, on_date: Optional[date] = None, contract_from: Optional[date] = None,
             contract_end: Optional[date] = None, complex_from: Optional[date] = None, notified: Optional[bool] = None,
             days_after_registration: Optional[int] = None, signed_before_2018: bool = False, notified_by_1_march_2018: bool = False,
             addendum: bool = False, registered_on: Optional[date] = None, notified_on: Optional[date] = None) -> bool:
    """НК ст. 812 п. 1, 4: вправе применить АНН взамен платежа по возмещению исторических затрат, НДПИ и налога на сверхприбыль юрлица - недропользователи по контракту на
    добычу (разведку и добычу) углеводородов: пп. 1) участок полностью в казахстанском секторе Каспия; пп. 2) глубина верхней точки залежей «не выше 4500 м», нижней 5000 м и
    ниже (Р2-4-6, как в ст. 753 п. 5); пп. 3) месторождение, отнесённое к истощающимся. п. 4: по сложным проектам - обязаны применять с даты регистрации контракта.
    Развилка Р3.9-К812 (К-3.5): ст. 812 п. 1 называет «юридические лица – недропользователи», а по ст. 754 п. 4 физические лица, имеющие право недропользования,
    исполняют обязательства по специальным платежам и налогам недропользователей «в порядке, определенном для недропользователей – юридических лиц».
    individual_reading='A' (по умолчанию, прежнее поведение): физическое лицо (is_legal_entity=False) применить альтернативный налог не вправе;
    'B': физическое лицо с правом недропользования приравнено к юридическому, условия п. 1 и п. 4 проверяются так же.
    Вид контракта (contract_type: 'production', 'exploration_production', 'exploration') и ископаемого (mineral: 'hydrocarbons', 'solid'): п. 1 и п. 4 только
    контракт на добычу или разведку и добычу углеводородов; разведка или твёрдые ПИ: False. п. 1 пп. 2): глубина «указанной в горном отводе», контракт только при
    отсутствии отвода: allotment_top_m, allotment_bottom_m заменяют top_depth_m, bottom_depth_m. п. 4 ч. 2: контракт в новой редакции сложный с даты
    регистрации дополнения (complex_from): до неё, при on_date < complex_from, проверяется п. 1. п. 1 ч. 2: право с даты заключения контракта или дополнения
    (contract_from) до окончания контракта (contract_end), если задана on_date. п. 1 ч. 3, п. 2, п. 3: уведомление в срок (notified задан: проверка через
    right_period_ok с теми же фактами, вид подпункта по условию: 1), 2) или 3)); без уведомления в срок права нет (главы 88, 89, 91). notified=None:
    уведомление не проверяется (прежнее поведение)."""
    if individual_reading not in ('A', 'B'):
        raise ValueError(individual_reading)
    if contract_type not in CONTRACT_TYPES:
        raise ValueError(f'contract_type: допустимо {CONTRACT_TYPES}, получено {contract_type!r}')
    if mineral not in MINERALS:
        raise ValueError(f'mineral: допустимо {MINERALS}, получено {mineral!r}')
    if not is_legal_entity and individual_reading == 'A':
        return False
    if contract_type == 'exploration' or mineral != 'hydrocarbons':      # НК ст. 812 п. 1 пп. 1)-3), п. 4: добыча (разведка и добыча) углеводородов
        return False
    if on_date is not None and ((contract_from is not None and on_date < contract_from) or (contract_end is not None and on_date > contract_end)):
        return False                                                     # НК ст. 812 п. 1 ч. 2: с даты заключения до окончания контракта
    if complex_project and not (on_date is not None and complex_from is not None and on_date < complex_from):
        return True                                                      # п. 4 (ч. 2: с даты регистрации дополнения)
    if allotment_top_m is not None or allotment_bottom_m is not None:   # п. 1 пп. 2): глубина по горному отводу, контракт при его отсутствии
        top_depth_m, bottom_depth_m = allotment_top_m, allotment_bottom_m
    from nk.subsoil.general import ant_available
    if caspian_fully:
        sub = 1
    elif ant_available(False, top_depth_m, bottom_depth_m, top_at_least):
        sub = 2
    elif depleting_field:
        sub = 3
    else:
        return False
    if notified is None:
        return True
    return right_period_ok(notified, days_after_registration if days_after_registration is not None else 0, signed_before_2018,
                           notified_by_1_march_2018, False, addendum, subparagraph=sub, registered_on=registered_on, notified_on=notified_on)


def right_period_ok(notified: bool, days_after_registration: int, signed_before_2018: bool = False, notified_by_1_march_2018: bool = False,
                    complex_project: bool = False, addendum: bool = False, reading_163: str = 'A', subparagraph: Optional[int] = None,
                    registered_on: Optional[date] = None, notified_on: Optional[date] = None, reading_2421: str = 'B',
                    on_date: Optional[date] = None, contract_end: Optional[date] = None) -> bool:
    """НК ст. 812 п. 1 части вторая-третья, п. 2, п. 3, п. 4: право применяется со дня заключения контракта (дополнения) до окончания контракта и не меняется; уведомление налогового
    органа в течение 30 календарных дней с даты регистрации контракта (дополнения). По контрактам до 1.1.2018 (пп. 1), 2)): уведомление до 1 марта 2018 года. Без уведомления в срок
    порядок по главам 88, 89, 91 (п. 3). По сложным проектам уведомление не нужно (п. 4).
    Развилка Р3.9-163 (В4-58 п. 7): контракт до 1.1.2018, уведомление по п. 2 пропущено, позже зарегистрировано дополнение (addendum=True; notified и
    days_after_registration тогда относятся к дополнению). reading_163='A' (по умолчанию, прежнее поведение): пропуск по п. 2 переводит весь контракт на главы 88, 89, 91,
    уведомление по дополнению права не возвращает. reading_163='B': после дополнения действует отдельное право п. 1 по уведомлению в 30 дней с даты его регистрации.
    subparagraph: подпункт ч. 1 п. 1 ст. 812, по которому контракт даёт право (1, 2, 3; None: не проверяется, прежнее поведение; 0: ни один, права нет).
    п. 2 только для пп. 1), 2): контракт пп. 3) до 2018 года уведомляет по п. 1 (30 дней с регистрации).
    Даты registered_on и notified_on (обе заданы): срок 30 календарных дней с даты регистрации (ст. 64 п. 1: со следующего дня); последний день
    нерабочий переносится на ближайший рабочий (ст. 64 п. 2 ч. 2; развилка Р2-4-21: reading_2421='B' по умолчанию перенос, 'A' без переноса).
    Пример: регистрация 06.03.2026, 30-й день 05.04.2026 воскресенье: уведомление 06.04.2026 в срок (B), не в срок (A).
    on_date после contract_end: права нет (п. 1 ч. 2: до даты окончания действия контракта)."""
    if reading_163 not in ('A', 'B'):
        raise ValueError(reading_163)
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421: допустимо 'A' или 'B' (развилка Р2-4-21), получено {reading_2421!r}")
    if subparagraph not in (None, 0, 1, 2, 3):
        raise ValueError(f'subparagraph: допустимо None, 0, 1, 2, 3, получено {subparagraph!r}')
    if on_date is not None and contract_end is not None and on_date > contract_end:
        return False
    if complex_project:
        return True
    if subparagraph == 0:                          # НК ст. 812 п. 1: контракт не из пп. 1)-3)
        return False

    def in_time() -> bool:
        if not notified:
            return False
        if registered_on is not None and notified_on is not None:
            from datetime import timedelta
            last = registered_on + timedelta(days=NOTICE_DAYS)
            if reading_2421 == 'B':
                from nk.core.calendar import next_workday
                last = next_workday(last)          # НК ст. 64 п. 2 ч. 2
            return notified_on <= last
        return days_after_registration <= NOTICE_DAYS

    if signed_before_2018 and subparagraph != 3:   # НК ст. 812 п. 2: только контракты пп. 1), 2)
        if reading_163 == 'B' and addendum and not notified_by_1_march_2018:
            return in_time()
        return bool(notified_by_1_march_2018)
    return in_time()


def tax_base(sce: float, deductions_: float, fx_gain_excess: float = 0.0, art255_reduction: float = 0.0, interest_in_deductions: float = 0.0,
             fx_loss_excess_in_deductions: float = 0.0, kpn_in_deductions: float = 0.0, art256_288_adj: float = 0.0, overlap: float = 0.0,
             fx_gain_writeoff_excess: float = 0.0, reading_165: str = 'A') -> float:
    """НК ст. 813 п. 2-5: объект = СГД для АНН минус вычеты для АНН с корректировками ст. 256 и 288. СГД по правилам КПН, но без превышения положительной курсовой разницы над отрицательной
    и без уменьшения СГД по ст. 255 (art255_reduction возвращается в доход). Вычеты по правилам КПН, но не вычитаются: вознаграждения (в том числе по ст. 263 и капитализируемые), превышение
    отрицательной курсовой разницы над положительной, исчисленный КПН; одни расходы вычитаются один раз (overlap).
    Развилка Р3.9-165 (А4-53 п. 4, ст. 813 п. 3 ч. 2: превышение положительной курсовой разницы, возникшее при списании стратегическим партнёром обязательства
    национальной компании, fx_gain_writeoff_excess). reading_165='A' (по умолчанию, прежнее поведение): ч. 2 частный случай общего исключения, fx_gain_excess
    вычитается один раз. reading_165='B': ч. 2 самостоятельное исключение, fx_gain_writeoff_excess вычитается дополнительно.
    Пример: СГД 2 000 000 000, вычеты 400 000 000, чистое превышение 700 000 000, из положительной разницы 600 000 000 от списания: А 900 000 000, Б 300 000 000."""
    if reading_165 not in ('A', 'B'):
        raise ValueError(reading_165)
    if reading_165 == 'B':
        fx_gain_excess = fx_gain_excess + fx_gain_writeoff_excess
    gross = sce - fx_gain_excess + art255_reduction
    ded = deductions_ - interest_in_deductions - fx_loss_excess_in_deductions - kpn_in_deductions - overlap
    return gross - ded + art256_288_adj


def carry_forward(base: float, carry_in: dict, year: int, complex_marine: bool = False, claim_on: Optional[date] = None,
                  window_end: Optional[date] = None, window_reading: str = 'A', window_start: Optional[date] = None,
                  concluded_before_2023: bool = False, addendum_registered_on: Optional[date] = None) -> dict:
    """НК ст. 813 п. 2 часть вторая: по сложным морским проектам превышение вычетов над СГД переносится на последующие десять лет включительно для погашения за счёт налогооблагаемого
    дохода (carry_in: год убытка -> сумма). Для остальных контрактов норма переноса в главе 92 не содержит (Н2-4-30): убыток не переносится.
    Возвращает налоговую базу после погашения и остатки переноса.
    Р-31 (ст. 756 п. 4: часть вторая п. 2 ст. 813 применяется до истечения двадцати календарных лет с даты начала экспорта, window_end):
    убыток, возникший после окончания окна, не переносится ни в A, ни в B (Е4-2);
    вариант A (по умолчанию): десять лет переноса ранее возникших убытков идут и после окончания окна; вариант B (window_reading='B'): перенос после даты окончания окна
    (claim_on позже window_end) не применяется. Без обеих дат окно не учитывается. Иное значение window_reading: ValueError.
    Начало окна (ст. 756 п. 4): превышение периода до даты регистрации контракта по сложному проекту (window_start; claim_on раньше неё) не переносится;
    контракт, заключённый до 31.12.2022 (concluded_before_2023=True): только с даты регистрации дополнения о новой редакции (addendum_registered_on;
    без дополнения превышение не переносится). В варианте B после окна остаток переноса старше десяти лет отбрасывается, как и в варианте A."""
    if window_reading not in ('A', 'B'):
        raise ValueError(f"window_reading: допустимо 'A' или 'B' (развилка Р-31), получено {window_reading!r}")
    if concluded_before_2023:
        if addendum_registered_on is None:
            if base < 0:
                complex_marine = False   # ст. 756 п. 4: без дополнения о новой редакции ч. 2 п. 2 ст. 813 не применяется
        else:
            window_start = addendum_registered_on
    if base < 0 and complex_marine and claim_on is not None and window_start is not None and claim_on < window_start:
        complex_marine = False       # НК ст. 756 п. 4: до даты регистрации (дополнения) ч. 2 п. 2 ст. 813 не применяется
    carry = dict(carry_in)
    if base < 0 and complex_marine and claim_on is not None and window_end is not None and claim_on > window_end:
        complex_marine = False       # Е4-2: убыток периода после окончания окна не возникает при обоих вариантах (ст. 756 п. 4, ст. 813 п. 2 ч. 2)
    if window_reading == 'B' and complex_marine and claim_on is not None and window_end is not None and claim_on > window_end:
        if base >= 0:                # после окна убыток не погашается; остаток старше десяти лет (ст. 813 п. 2 ч. 2) отбрасывается
            return {'base': base, 'carry': {k: v for k, v in carry.items() if v > 0 and year - k <= COMPLEX_MARINE_CARRY_YEARS}}
    if base < 0:
        if complex_marine:
            carry[year] = carry.get(year, 0.0) - base
        return {'base': 0.0, 'carry': carry}
    left = base
    if complex_marine:
        for y in sorted(carry):
            if year - y > COMPLEX_MARINE_CARRY_YEARS:
                carry[y] = 0.0
                continue
            use = min(left, carry[y])
            carry[y] -= use
            left -= use
    return {'base': left, 'carry': {k: v for k, v in carry.items() if v > 0}}


def rate(price_usd_bbl: float, complex_marine: bool = False, on_date: Optional[date] = None, registered_on: Optional[date] = None,
         export_start: Optional[date] = None, concluded_before_2023: bool = False, addendum_registered_on: Optional[date] = None) -> float:
    """НК ст. 814: ставка АНН по мировой цене нефти (ст. 776 п. 3), долларов США за баррель: до 50 включительно 0%; до 60 - 6%; до 70 - 12%; до 80 - 18%; до 90 - 24%; до 100 - 30%;
    до 110 - 32%; до 120 - 34%; до 130 - 36%; до 140 - 38%; до 150 - 40%; свыше 150 - 42%. Для сложных морских проектов (п. 4 ст. 756): 0; 2; 4; 6; 8; 10; 10,7; 11,3; 12,0; 12,7; 13,3; 14,0.
    Ставка строки применяется ко всей базе (обрыв у порога, Н2-4-29).
    Окно ст. 756 п. 4 (complex_window_active): при заданной on_date таблица ч. 2 только с даты регистрации контракта (registered_on; по контракту до 31.12.2022
    с даты регистрации дополнения addendum_registered_on) и до истечения 20 лет с начала экспорта (export_start); вне окна таблица ч. 1.
    Пример: 65 долл., экспорт с 01.03.2030, на 01.06.2050: 12%, а не 4%."""
    if complex_marine and not complex_window_active(on_date, registered_on, export_start, concluded_before_2023, addendum_registered_on):
        complex_marine = False
    for ub, r, rm in TABLE:
        if ub is None or price_usd_bbl <= ub:
            return rm if complex_marine else r


def ant(base: float, price_usd_bbl: float, complex_marine: bool = False) -> float:
    """НК ст. 813 п. 6: АНН = объект обложения x ставка (ст. 814)."""
    return max(base, 0.0) * rate(price_usd_bbl, complex_marine)


def tax_period(contract_start: date, contract_end: Optional[date], year: int, contract_concluded: Optional[date] = None, reading: str = 'B') -> Optional[tuple]:
    """НК ст. 815: календарный год; контракт заключён в течение года - с дня вступления в силу до 31 декабря; истёк до конца года - с 1 января до дня завершения; оба - с дня
    вступления до дня завершения. contract_start: дата вступления контракта в силу.
    Развилка Р3.9-167 (В4-58, ст. 815 п. 2: условие «был заключен в течение календарного года», начало «со дня вступления контракта ... в силу»). reading='B' (по умолчанию,
    прежнее поведение): условие и начало связаны, первый период в году вступления в силу; дата заключения не нужна. reading='A': условие по дате заключения contract_concluded:
    в году заключения период с дня вступления в силу до 31 декабря этого года (вступление в следующем году: период обращён назад, None); в следующих годах полный
    календарный год; исключение п. 4 (В4-61): контракт вступил в силу и истёк в одном и том же году: период со дня вступления в силу до дня завершения в обеих ветках.
    Даты заключения и вступления в одном году (или дата заключения не задана): ветки совпадают."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    a, b = date(year, 1, 1), date(year, 12, 31)
    if reading == 'A' and contract_concluded is not None and contract_concluded.year != contract_start.year:
        if year < contract_concluded.year:
            return None
        s = contract_start if year == contract_concluded.year else a
        # В4-61, НК ст. 815 п. 4: контракт вступил в силу после начала года и истёк до конца этого же года: период со дня вступления в силу до дня завершения,
        # условие п. 4 привязано к вступлению в силу, а не к заключению, поэтому от чтения п. 2 не зависит.
        if contract_end is not None and contract_start.year == contract_end.year == year:
            s = contract_start
        e = min(contract_end, b) if contract_end else b
        return (s, e) if s <= e else None
    s = max(contract_start, a)
    e = min(contract_end, b) if contract_end else b
    return (s, e) if s <= e else None


def return_due(year: int, reading_64: str = 'B') -> date:
    """НК ст. 817: декларация не позднее 31 марта года, следующего за отчётным периодом.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 1, 3, 31), reading_64)


def payment_due(year: int, reading_a139: str = 'A', reading_2421: str = 'B') -> date:
    """НК ст. 816: «не позднее десяти календарных дней после срока, установленного для сдачи декларации» (ст. 817: 31 марта года, следующего за
    отчётным периодом); последний день, пришедшийся на нерабочий, переносится по ст. 64 п. 2 («днем окончания установленного срока исполнения
    налогового обязательства считается ближайший следующий за таким днем рабочий день», nk/core/calendar.py::next_workday).
    Развилка Р3.9-A139 (та же конструкция, что Р3.9-170 по ст. 818 п. 8): 'A' (по умолчанию, прежнее чтение) десять дней от номинальной даты
    31 марта; 'B' от срока декларации после переноса по ст. 64 п. 2. Пример: 2026 год: 10.04.2027 суббота, оба варианта 12.04.2027;
    2028 год: 31.03.2029 суббота, А 10.04.2029, Б 02.04.2029 + 10 = 12.04.2029.
    Развилка Р2-4-21 (docs/v2/razvilki.md: переносится ли срок, исчисленный календарными днями): reading_2421='B' (по умолчанию, прежнее поведение)
    перенос по ст. 64 п. 2 ч. 2; 'A' без переноса (и срок декларации в варианте Б Р3.9-A139 тогда не переносится). Пример: 2026 год: B 12.04.2027, A 10.04.2027."""
    from datetime import timedelta
    from nk.core.calendar import next_workday
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421: допустимо 'A' или 'B' (развилка Р2-4-21), получено {reading_2421!r}")
    move = next_workday if reading_2421 == 'B' else (lambda d: d)
    decl = date(year + 1, 3, 31)
    if reading_a139 == 'B':
        decl = move(decl)
    elif reading_a139 != 'A':
        raise ValueError(reading_a139)
    return move(decl + timedelta(days=10))


def vs_ndpi_route(base_ant: float, price_usd_bbl: float, ndpi_tax: float, excess_tax: float, historic_payment: float = 0.0) -> dict:
    """Для Н2-4-29: сравнение налогового бремени АНН с НДПИ + налог на сверхприбыль + платёж исторических затрат при тех же данных (входом передаются суммы по главам 88, 89, 91)."""
    a = ant(base_ant, price_usd_bbl)
    other = ndpi_tax + excess_tax + historic_payment
    return {'ant': a, 'other': other, 'diff': a - other}


def ant_form_600(sce: float, deductions_: float, price_usd_bbl: float, complex_marine: bool = True, carry_in: float = 0.0, year: int = 2026,
                 form_line: str = '005') -> float:
    """Форма 600.00 (sources/forms/formy_nalogovoy_otchetnosti_rus.txt:8435-8439): 600.00.003 = 001 - 002, строки для перенесённого превышения нет
    (В3-63 п. 1, Н3.7-50); но строка 600.00.005 это сумма налога, «исчисленного в соответствии со статьей 813» (строка 8439), то есть с переносом
    ст. 813 п. 2 ч. 2. form_line='005' (по умолчанию): сумма строки 005 по ст. 813 (равна ant_law_600); 'product': 003 x 004 без переноса (прежний расчёт,
    carry_in не учитывается). Пример Н3.7-50: СГД 1 500 млн, вычеты 1 000 млн, 65 долл., перенос 200 млн: 005 = 12 000 000, 003 x 004 = 20 000 000."""
    if form_line == '005':
        return ant_law_600(sce, deductions_, price_usd_bbl, complex_marine, carry_in, year)
    if form_line != 'product':
        raise ValueError(f"form_line: допустимо '005' или 'product', получено {form_line!r}")
    return max(sce - deductions_, 0.0) * rate(price_usd_bbl, complex_marine)


def ant_law_600(sce: float, deductions_: float, price_usd_bbl: float, complex_marine: bool = True, carry_in: float = 0.0, year: int = 2026) -> float:
    """Закон: тот же расчёт с погашением превышения прошлого года (carry_in, год year - 1) по ст. 813 п. 2 ч. 2."""
    r = carry_forward(sce - deductions_, {year - 1: carry_in} if carry_in else {}, year, complex_marine)
    return r['base'] * rate(price_usd_bbl, complex_marine)
