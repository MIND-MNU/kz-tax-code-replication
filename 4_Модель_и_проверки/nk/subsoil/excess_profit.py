"""Налог на сверхприбыль (НК ст. 798-811, глава 91)."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

# ст. 808: (процент от вычетов для предельной суммы уровня, ставка); уровень 7: остаток свыше 70% вычетов, ставка 60%
LEVELS = [(25.0, None), (5.0, 0.10), (10.0, 0.20), (10.0, 0.30), (10.0, 0.40), (10.0, 0.50)]
TOP_RATE = 0.60
TOP_THRESHOLD = 0.70
OBJECT_THRESHOLD = 0.25
KPN_RATE = 0.20      # ст. 805 -> ст. 357 п. 1 пп. 1), п. 2 пп. 5)
PE_RATE = 0.15       # ст. 806 -> ст. 357 п. 1 пп. 4)


def is_payer(contract_art755_stable: bool = False, solid_only: bool = False, underground_structures: bool = False) -> bool:
    """НК ст. 799: плательщик - недропользователь по каждому отдельному контракту, кроме: контрактов по п. 1 ст. 755 (стабильный режим до 2009 и утверждённых Президентом),
    контрактов на ТПИ (в том числе общераспространённые ПИ, подземные воды и лечебные грязи), если они не предусматривают добычу других групп ПИ, и контрактов на
    подземные сооружения, не связанные с разведкой и добычей. solid_only: контракт только на ТПИ / ОПИ / воды / грязи."""
    return not (contract_art755_stable or solid_only or underground_structures)


def gross_income(sce_like_income: float, art244_297_full_value: float = 0.0, art250_254_full_value: float = 0.0, deducted_assets_cost: bool = True,
                 art250_254_regular: float = 0.0, deductible_not_deducted: bool = False, gap_reading: str = 'A', art244_297_in_sce: float = 0.0) -> float:
    """НК ст. 803: валовый годовой доход по контракту = доходы по правилам СГД, но доходы по ст. 244 и 297 берутся в размере полной стоимости реализации, передачи, выбытия
    активов (ст. 279, 303-316), доходы по ст. 250-254 - в полной стоимости, если стоимость активов отнесена на вычеты для налога на сверхприбыль; иначе - по ст. 250-254.
    sce_like_income: прочие доходы СГД (без статей 244, 250-254, 297).
    Развилка Р3.9-156 (ст. 803 п. 2 абз. 2-3, С-1 строка 156 таблицы B): стоимость активов могла быть отнесена на вычеты, но фактически не отнесена (deductible_not_deducted=True,
    deducted_assets_cost=False). Абз. 2 требует «отнесения», абз. 3 говорит о стоимости, которая «не подлежит отнесению»: этот случай не назван. Вариант А (gap_reading='A', по умолчанию):
    нет отнесения - доход по ст. 250-254 (art250_254_regular). Вариант Б ('B'): право отнести есть - полная стоимость (art250_254_full_value).
    Пример: полная стоимость 10 000 000, по ст. 250-254 4 000 000: А 4 000 000, Б 10 000 000.
    art244_297_in_sce: доход по ст. 244 и 297, определённый по правилам СГД и оставленный вызывающим в sce_like_income; по ст. 803 п. 1 он исключается
    («за исключением доходов, предусмотренных статьями 244, 250 - 254 и 297», sources/nk/st_0803.txt:2) и заменяется полной стоимостью (п. 2, строка 3).
    Пример: СГД 6 000 000, из них доход по ст. 244 1 000 000, полная стоимость выбытия 3 000 000: 6 000 000 - 1 000 000 + 3 000 000 = 8 000 000."""
    if gap_reading not in ('A', 'B'):
        raise ValueError(gap_reading)
    sce_like_income = sce_like_income - art244_297_in_sce
    if deductible_not_deducted and not deducted_assets_cost:
        part = art250_254_full_value if gap_reading == 'B' else art250_254_regular
    else:
        part = art250_254_full_value if deducted_assets_cost else art250_254_regular
    return sce_like_income + art244_297_full_value + part


def deductions(expenses_kpn: float, capex_in_balances: float, one_time_2018: float = 0.0, year: int = 2026, overlap: float = 0.0,
               shared_assets_cost: float = 0.0, contract_direct_share: float = 1.0) -> float:
    """НК ст. 804: вычеты по контракту = (1) расходы, относимые на вычеты КПН по контрактной деятельности (ст. 257-260, 262-273, 301-302, 317) + (2) фактически понесённые
    в периоде затраты, включаемые в стоимостные балансы групп и подгрупп ФА и отдельные группы амортизируемых активов (ст. 303-316); затраты по общим и косвенным ФА - по
    удельному весу прямых расходов контракта (contract_direct_share); п. 2: за 2018 год единовременный вычет накопленных затрат 2009-2018 (one_time_2018, только year=2018);
    п. 3: одни и те же расходы по нескольким видам вычитаются один раз (overlap)."""
    d = expenses_kpn + capex_in_balances + shared_assets_cost * contract_direct_share - overlap
    if year == 2018:
        d += one_time_2018
    return d


def taxable_income(gross: float, deds: float, art337_adjustment: float = 0.0, carry_in: float = 0.0) -> dict:
    """НК ст. 802: налогооблагаемый доход = валовый годовой доход минус вычеты (с учётом уменьшения на доходы и расходы ст. 337); превышение вычетов над доходом переносится для
    погашения за счёт налогооблагаемого дохода последующих последовательных периодов без срока (п. 2). Возвращает доход после переноса и новый перенос."""
    base = gross - deds - art337_adjustment
    base -= carry_in
    if base >= 0:
        return {'taxable': base, 'carry_out': 0.0}
    return {'taxable': 0.0, 'carry_out': -base}


def kpn_on_contract(taxable_345: float, art337_reduction: float = 0.0, loss_carry: float = 0.0, rate: float = KPN_RATE, reading: str = 'B',
                    art337_kind: str = 'other', monitored: bool = False, horizontal_monitoring: bool = False, loss_kind: str = 'business',
                    loss_age: Optional[int] = None, bank_subsidiary: bool = False, same_kind_gain: float = 0.0) -> float:
    """НК ст. 805: КПН по контракту = ставка п. 1 ст. 357 (20% для налогооблагаемого дохода) x налогооблагаемый доход по ст. 345, уменьшенный на доходы и расходы ст. 337 и на
    переносимые убытки по контракту (ст. 338-344).
    Развилка Р3.9-158 (В4-58 п. 4): ст. 345 сама вычитает суммы ст. 337 и убытки, ст. 805 называет их ещё раз. reading='B' (по умолчанию, прежнее поведение): уменьшение
    ст. 805 применяется к доходу по ст. 345 как отдельное действие (taxable_345 - art337_reduction - loss_carry). reading='A': уменьшение ст. 805 повторяет уже учтённое
    в ст. 345, второго вычета нет (база taxable_345).
    Пределы уменьшения и переноса (только reading='B', где уменьшение считается здесь; расчёт пределов в nk/kpn/reduction_337.py и nk/kpn/losses.py):
    art337_kind: вид уменьшения art337_reduction: 'other' (по умолчанию, без предела, прежнее поведение); 'charity' (ст. 337 п. 1 пп. 1), 2): благотворительность
    и безвозмездно переданное имущество не более 4% налогооблагаемого дохода, при monitored (мониторинг крупных, кроме горизонтального) не более 3%; «применяются
    также в отношении налогооблагаемого дохода по контрактной деятельности недропользователя», sources/nk/st_0337.txt:8, 14); 'lease' (ст. 337 п. 2 пп. 1):
    art337_reduction это уже 50% вознаграждения по лизингу, не более 50% налогооблагаемого дохода, st_0337.txt:36).
    loss_kind: вид убытка loss_carry: 'business' (ст. 339), 'securities' (ст. 341 п. 6: компенсируется только доходом от прироста по тому же виду актива за
    тот же период, same_kind_gain, sources/nk/st_0341.txt:11), 'derivative' (ст. 342 п. 2: только доходами по таким же производным инструментам,
    same_kind_gain, sources/nk/st_0342.txt:7). loss_age: сколько налоговых периодов назад возник убыток (ст. 339 п. 1: переносится на десять периодов
    включительно, sources/nk/st_0339.txt:2; None: не проверяется, прежнее поведение). bank_subsidiary: дочерняя организация банка, приобретающая сомнительные
    и безнадёжные активы (ст. 339 п. 2, st_0339.txt:4: убыток не переносится).
    Пример (доход 1 000 000): благотворительность 100 000: 4% = 40 000, налог 192 000; лизинг 600 000: не более 500 000, налог 100 000; убыток 100 000
    одиннадцатилетней давности: налог 200 000."""
    from nk.kpn.reduction_337 import charity, LEASE_SHARE
    from nk.kpn.losses import CARRY_YEARS, compensate_same_kind
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if art337_kind not in ('other', 'charity', 'lease'):
        raise ValueError(f"art337_kind: допустимо 'other', 'charity', 'lease', получено {art337_kind!r}")
    if loss_kind not in ('business', 'securities', 'derivative'):
        raise ValueError(f"loss_kind: допустимо 'business', 'securities', 'derivative', получено {loss_kind!r}")
    if reading == 'A':
        return max(taxable_345, 0.0) * rate
    if art337_kind == 'charity':
        art337_reduction = charity(art337_reduction, taxable_345, monitored, horizontal_monitoring)
    elif art337_kind == 'lease':
        art337_reduction = min(art337_reduction, LEASE_SHARE * max(taxable_345, 0.0))
    if bank_subsidiary or (loss_age is not None and loss_age > CARRY_YEARS):
        loss_carry = 0.0
    elif loss_kind != 'business':
        loss_carry = compensate_same_kind(loss_carry, same_kind_gain)[0]
    return max(taxable_345 - art337_reduction - loss_carry, 0.0) * rate


def pe_net_income_tax(pe_object_art689: float, rate: float = PE_RATE) -> float:
    """НК ст. 806: расчётная сумма налога на чистый доход постоянного учреждения нерезидента = 15% x объект ст. 689 по контракту (ст. 689: раздел 15, nk/nonres/pe_tax.py)."""
    return max(pe_object_art689, 0.0) * rate


def net_income(taxable_ep: float, kpn: float, pe_tax: float = 0.0, nonresident_pe: bool = False) -> float:
    """НК ст. 801: чистый доход = налогооблагаемый доход (ст. 802) минус КПН по контракту (ст. 805); для нерезидента через постоянное учреждение дополнительно минус расчётная
    сумма налога на чистый доход (ст. 806)."""
    return taxable_ep - kpn - (pe_tax if nonresident_pe else 0.0)


def taxable_object(net: float, deds: float) -> float:
    """НК ст. 800: объект - часть чистого дохода, превышающая 25% вычетов."""
    return max(net - OBJECT_THRESHOLD * deds, 0.0)


def distribute(net: float, deds: float) -> list:
    """НК ст. 807 п. 2: предельные суммы уровней 1-6 = процент уровня (графа 3: 25, 5, 10, 10, 10, 10) x вычеты; уровень 7: чистый доход минус 70% вычетов, если положительно, иначе 0;
    фактический чистый доход распределяется по уровням последовательно: уровень не больше предельной суммы, остаток переходит на следующий; итог равен чистому доходу.
    Возвращает список из 7 частей.
    Чистый доход меньше предела уровня 1 (в том числе отрицательный): часть уровня 1 равна чистому доходу, следующие уровни не распределяются
    (ст. 807 п. 2 пп. 3), sources/nk/st_0807.txt:13); общая сумма частей равна чистому доходу (строка 18). Пример: -10 при вычетах 100: [-10, 0, 0, 0, 0, 0, 0]."""
    if net < 0:
        return [net] + [0.0] * 6
    limits = [p / 100.0 * deds for p, _ in LEVELS]
    limits.append(max(net - TOP_THRESHOLD * deds, 0.0))
    parts, rest = [], net
    for lim in limits:
        if rest <= 0:
            parts.append(0.0)
            continue
        x = min(rest, lim)
        parts.append(x)
        rest -= x
    if rest > 1e-9:    # когда вычеты нулевые или чистый доход выше пределов уровней 1-6 и 7: остаток уровня 7 уже включён
        parts[-1] += rest
    return parts


def tax(net: float, deds: float, contract_art755_stable: bool = False, solid_only: bool = False, underground_structures: bool = False) -> dict:
    """НК ст. 807, 808: налог на сверхприбыль = сумма (часть чистого дохода уровня x ставка уровня): уровень 1 без ставки (до 25% вычетов), 2: 10%, 3: 20%, 4: 30%, 5: 40%, 6: 50%,
    7 (свыше 70% вычетов): 60%. Пример: вычеты 100, чистый доход 200: части 25, 5, 10, 10, 10, 10, 130; налог 0,5 + 2 + 3 + 4 + 5 + 78 = 92,5 (объект обложения 175).
    Контракты ст. 799 п. 2 (contract_art755_stable: п. 1 ст. 755; solid_only: только ТПИ, ОПИ, подземные воды, лечебные грязи; underground_structures:
    подземные сооружения, sources/nk/st_0799.txt:3-6): плательщика нет, налог 0 (проверка через is_payer)."""
    if not is_payer(contract_art755_stable, solid_only, underground_structures):
        return {'parts': [0.0] * 7, 'tax': 0.0, 'object': 0.0}
    if net <= 0:
        return {'parts': [0.0] * 7, 'tax': 0.0, 'object': 0.0}
    parts = distribute(net, deds)
    rates = [0.0] + [r for _, r in LEVELS[1:]] + [TOP_RATE]
    t = sum(p * r for p, r in zip(parts, rates))
    return {'parts': parts, 'tax': t, 'object': taxable_object(net, deds)}


def tax_period(contract_start: date, contract_end: Optional[date], year: int, contract_concluded: Optional[date] = None, reading_161: str = 'B') -> tuple:
    """НК ст. 809: календарный год; контракт заключён в течение года - с дня вступления в силу до 31 декабря; истёк до конца года - с 1 января до дня завершения; оба -
    с дня вступления до дня завершения. Возвращает (начало, конец) периода в данном году или None. contract_start: дата вступления контракта в силу.
    Развилка Р3.9-161 (А4-53 п. 3, ст. 809 п. 2: условие «был заключен в течение календарного года», начало «со дня вступления контракта ... в силу»).
    reading_161='B' (по умолчанию, прежнее поведение): условие и начало связаны, первый период в году вступления в силу, дата заключения не нужна.
    reading_161='A': условие по дате заключения contract_concluded: в году заключения период с дня вступления в силу до 31 декабря этого года (вступление в
    следующем году: период обращён назад, None); в следующих годах полный календарный год. Даты в одном году или дата заключения не задана: ветви совпадают.
    Пример: заключён 20.12.2026, в силу 15.01.2027: Б за 2027 год с 15.01.2027 по 31.12.2027; А за 2027 год с 01.01.2027 по 31.12.2027; за 2026 год None в обеих."""
    if reading_161 not in ('A', 'B'):
        raise ValueError(reading_161)
    a, b = date(year, 1, 1), date(year, 12, 31)
    if reading_161 == 'A' and contract_concluded is not None and contract_concluded.year != contract_start.year:
        if year < contract_concluded.year or year < contract_start.year:
            # ст. 809 п. 2 (sources/nk/st_0809.txt:3): период начинается «со дня вступления контракта ... в силу»; до года вступления в силу периода нет
            return None
        s = contract_start if year == contract_concluded.year else a
        e = min(contract_end, b) if contract_end else b
        return (s, e) if s <= e else None
    s = max(contract_start, a)
    e = min(contract_end, b) if contract_end else b
    return (s, e) if s <= e else None


def return_due(year: int, reading_64: str = 'B') -> date:
    """НК ст. 811: декларация за налоговый период (год) не позднее 31 марта следующего года.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 1, 3, 31), reading_64)


def payment_due(year: int, reading_a139: str = 'A', reading_2421: str = 'B', liquidation_report_date: Optional[date] = None) -> date:
    """НК ст. 810: не позднее десяти календарных дней после срока сдачи декларации (ст. 811: 31 марта следующего года): 10 апреля следующего года
    (sources/nk/st_0810.txt:2); последний день, пришедшийся на нерабочий, переносится на ближайший следующий рабочий (ст. 64 п. 2 ч. 2,
    sources/nk/st_0064.txt:7; nk/core/calendar.py::next_workday). Пример: за 2026 год 10.04.2027 суббота: 12.04.2027.
    Развилка Р3.9-A139 (та же конструкция, что у nk/subsoil/ant.py::payment_due по ст. 816): 'A' (по умолчанию) десять дней от номинальной даты 31 марта;
    'B' от срока декларации после переноса по ст. 64 п. 2. Пример: 2028 год: 31.03.2029 суббота, А 10.04.2029, Б 02.04.2029 + 10 = 12.04.2029.
    Развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос по ст. 64 п. 2 ч. 2; 'A' без переноса (прежнее поведение: 10 апреля).
    liquidation_report_date: дата представления ликвидационной налоговой отчётности; налог уплачивается не позднее десяти календарных дней со дня её
    представления (ст. 74 п. 3, sources/nk/st_0074.txt:13), с переносом по ст. 64 п. 2. Пример: отчётность 15.01.2026: 25.01.2026 воскресенье, срок 26.01.2026."""
    from datetime import timedelta
    from nk.core.calendar import next_workday
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421: допустимо 'A' или 'B' (развилка Р2-4-21), получено {reading_2421!r}")
    if reading_a139 not in ('A', 'B'):
        raise ValueError(f"reading_a139: допустимо 'A' или 'B' (развилка Р3.9-A139), получено {reading_a139!r}")
    move = next_workday if reading_2421 == 'B' else (lambda d: d)
    if liquidation_report_date is not None:
        return move(liquidation_report_date + timedelta(days=10))
    decl = date(year + 1, 3, 31)
    if reading_a139 == 'B':
        decl = move(decl)
    return move(decl + timedelta(days=10))
