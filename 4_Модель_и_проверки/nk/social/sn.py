"""Социальный налог (НК ст. 555-562)."""
from datetime import date, timedelta
from nk.ipn.params import Params

P = Params()
RATE = 0.06            # НК ст. 557 п. 1
RATE_AGRI = 0.018      # НК ст. 557 п. 2
MIN_OBJECT_MRP = 14    # НК ст. 556 п. 3
IP_SELF_MRP = 2        # НК ст. 557 п. 3
IP_WORKER_MRP = 1
FARM_SELF_MRP = 0.6    # НК ст. 557 п. 4
FARM_WORKER_MRP = 0.3

PAYERS = {'ip', 'private_practice', 'legal_resident', 'nonresident_pe', 'nonresident_branch'}      # п. 1
NOT_PAYERS = {'self_employed_regime', 'simplified_regime', 'farm_regime', 'disabled_specialized_org'}   # п. 2


def _next_quarter_start(d: date) -> date:
    q = (d.month - 1) // 3
    return date(d.year + 1, 1, 1) if q == 3 else date(d.year, 3 * q + 4, 1)


def is_payer(kind: str, reading: str = 'A', activity_in_regime: bool = True, activity_regime: str = 'general',
             unit_decision_date: date | None = None, unit_pays_sn_own: bool = False, unit_ipn_agent: bool = False,
             on_date: date | None = None, unit_created: date | None = None, new_unit_from_creation: bool = False,
             unit_revocation_date: date | None = None) -> bool:
    """НК ст. 555 п. 1-2: плательщики (ИП, ЧП, ЮЛ-резиденты, нерезиденты через постоянное учреждение или структурное
    подразделение); не плательщики: специальные режимы самозанятых, упрощённой декларации, КФХ, специализированные организации
    лиц с инвалидностью. ИП на спецрежиме (kind заканчивается на _regime) плательщиком не является.
    Развилка Р-24 (КФХ на режиме): 'A' (по умолчанию) ст. 555 п. 2 пп. 1): не плательщик целиком; 'B' ст. 731 п. 1 пп. 4): не плательщик только по деятельности, на которую
    распространяется режим (activity_in_regime=False: деятельность вне режима, СН в общем порядке).
    НК ст. 728 п. 6: по деятельности вне режима КФХ применяет упрощённую декларацию (activity_regime='simplified') или общеустановленный порядок ('general'); при
    упрощёнке плательщиком СН не является (ст. 555 п. 2 пп. 1)), СН в варианте Б только при 'general'. Пример: КФХ, 2 работника, прочая деятельность в общем порядке:
    СН 17 300 тг в месяц; на упрощёнке 0. Значения reading вне ('A', 'B') и activity_regime вне ('general', 'simplified'): ValueError.
    НК ст. 555 п. 3: kind='structural_unit' (структурное подразделение юрлица-резидента) плательщик, если решение юрлица принято
    (unit_decision_date) и подразделение одновременно исчисляет и уплачивает СН по своим расходам (unit_pays_sn_own) и является
    агентом по ИПН у источника (unit_ipn_agent). Решение и его отмена (unit_revocation_date) действуют с начала квартала,
    следующего за кварталом решения; для вновь созданного подразделения (unit_created) со дня создания (new_unit_from_creation=True)
    или с начала квартала, следующего за кварталом создания. on_date: дата, на которую проверяется (None: срок не проверяется).
    Пример: решение 15.02.2026: на 31.03.2026 не плательщик, с 01.04.2026 плательщик."""
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: допустимо 'A' или 'B' (развилка Р-24), получено {reading!r}")
    if activity_regime not in ('general', 'simplified'):   # НК ст. 728 п. 6 пп. 1), 2)
        raise ValueError(f"activity_regime: допустимо 'general' или 'simplified' (НК ст. 728 п. 6), получено {activity_regime!r}")
    if kind == 'structural_unit':                          # НК ст. 555 п. 3
        if unit_decision_date is None or not (unit_pays_sn_own and unit_ipn_agent):
            return False
        if on_date is None:
            return unit_revocation_date is None
        if unit_created is not None:                       # ч. 3: вновь созданное подразделение
            start = unit_created if new_unit_from_creation else _next_quarter_start(unit_created)
        else:                                              # ч. 2: с начала квартала, следующего за кварталом решения
            start = _next_quarter_start(unit_decision_date)
        if unit_revocation_date is not None and on_date >= _next_quarter_start(unit_revocation_date):
            return False
        return on_date >= start
    if reading == 'B' and kind == 'farm_regime' and not activity_in_regime:
        return activity_regime == 'general'
    if kind in NOT_PAYERS:
        return False
    if kind in PAYERS:
        return True
    raise ValueError(kind)


def object_employer(gross: float, opv: float, vosms: float, exempt_429: float = 0.0, exempt_681_12: float = 0.0,
                    hire_or_dismiss_month: bool = False, p: Params = P, min_object: str = 'B',
                    ip_or_private_practice: bool = False, nonresident_679_sub: int | None = None,
                    exempt_429_sub: int | None = None, employee_citizen_rk: bool = False, year: int = 2026,
                    application_429_4: bool = True, contract_429_8: bool = True) -> float:
    """НК ст. 556: объект = расходы работодателя по доходам работника (ст. 426) минус ОПВ (п. 2 пп. 1)), взносы ОСМС (пп. 2)),
    доходы по ст. 429 (пп. 3), за вычетом исключений: пп. 2) и пп. 3) для граждан РК возвращаются в объект: передавайте
    только уменьшение exempt_429), доходы по ст. 681 пп. 12) (пп. 4)). Объект от 1 тг до 14 МРП считается от 14 МРП (п. 3),
    кроме месяца найма и увольнения. Развилка Р-19 (min_object): 'B' (по умолчанию): с 14 МРП сравнивается объект после вычета
    ОПВ, ВОСМС и исключений; 'A': объект п. 1 до исключений п. 2 (gross); другое значение: ValueError.
    ИП и ЧП (ip_or_private_practice=True): п. 1 к ним не применяется (п. 1 абзац последний), объект 0 (СН считает sn_ip по п. 4).
    Доход нерезидента (nonresident_679_sub, подпункт ст. 679 п. 1): в объекте только пп. 23), 25), 26), 27) (п. 1 пп. 1));
    пп. 24) (трудовой иммигрант) не назван: объект 0. None: работник-резидент (ст. 426).
    exempt_429_sub: подпункт ст. 429, к которому относится exempt_429 (None: вызывающий уже отобрал уменьшение, прежнее поведение):
    2) из объекта не исключается (ст. 556 п. 2 пп. 3) абз. 2); 3) «Астана Хаб» исключается только у работников не граждан РК
    (абз. 3) и только до 2029 года (ст. 848 п. 2 пп. 3)); 4) только при заявлении и копиях документов (application_429_4);
    8) только если расходы предусмотрены договором или актом работодателя (contract_429_8) и в пределах 12 МРП (51 900 тг).
    Пример: 400 000 - 40 000 - 8 000 - 100 000 по пп. 8): 300 100 (уменьшение 51 900); по пп. 2): 352 000."""
    if min_object not in ('A', 'B'):
        raise ValueError(f"min_object: допустимо 'A' или 'B' (развилка Р-19), получено {min_object!r}")
    if nonresident_679_sub not in (None, 23, 24, 25, 26, 27):
        raise ValueError(f'nonresident_679_sub: допустимо None, 23, 24, 25, 26, 27, получено {nonresident_679_sub!r}')
    if ip_or_private_practice:              # НК ст. 556 п. 1 абз. последний: положения п. 1 не распространяются на ЧП и ИП
        return 0.0
    if nonresident_679_sub == 24:          # НК ст. 556 п. 1 пп. 1): в объекте только ст. 679 п. 1 пп. 23), 25)-27); пп. 24) не назван
        return 0.0
    exempt_429 = _exempt_429(exempt_429, exempt_429_sub, employee_citizen_rk, year, application_429_4, contract_429_8, p)
    base = gross - opv - vosms - exempt_429 - exempt_681_12
    compared = gross if min_object == 'A' else base
    if 0 < compared <= MIN_OBJECT_MRP * p.mrp and not hire_or_dismiss_month:
        base = MIN_OBJECT_MRP * p.mrp
    return max(base, 0.0)


def _exempt_429(amount: float, sub, citizen_rk: bool, year: int, application_429_4: bool, contract_429_8: bool,
                p: Params) -> float:
    """Уменьшение объекта СН на доход по ст. 429 (НК ст. 556 п. 2 пп. 3)) по подпункту sub ст. 429."""
    if sub is None:
        return amount
    if sub not in range(1, 10):
        raise ValueError(f'exempt_429_sub: подпункт ст. 429 от 1 до 9 или None, получено {sub!r}')
    if sub == 2:                           # НК ст. 556 п. 2 пп. 3) абз. 2: кроме доходов по пп. 2) ст. 429
        return 0.0
    if sub == 3:                           # абз. 3: кроме доходов граждан РК; ст. 429 пп. 3) действует до 01.01.2029 (ст. 848 п. 2 пп. 3))
        from nk.core.sunset import sunset_active
        return 0.0 if citizen_rk or not sunset_active('429/3', year) else amount
    if sub == 4:                           # НК ст. 429 пп. 4) ч. 2: при заявлении и копиях подтверждающих документов
        return amount if application_429_4 else 0.0
    if sub == 8:                           # НК ст. 429 пп. 8): в пределах 12 МРП на 1 января; ч. 2: при условии договора или акта
        return min(amount, 12 * p.mrp) if contract_429_8 else 0.0
    return amount


def sn_employer(base: float, agri: bool = False, payer: str = 'legal', employees_with_income: int = 0,
                self_has_income: bool = True, p: Params = P) -> float:
    """НК ст. 557 п. 1-2, ст. 558 п. 1: 6% (1,8% по сельхозпродукции собственного производства и её переработке).
    payer: 'legal' (по умолчанию: юрлицо, ставка к базе по ст. 558 п. 1); 'ip', 'private_practice' или 'kfh' (крестьянское или фермерское
    хозяйство): ст. 558 п. 2, объект по ст. 556 п. 4 (сам плательщик и численность работников), ставки ст. 557 п. 3 (2 МРП и 1 МРП);
    ставки п. 4 (0,6 и 0,3 МРП) только у КФХ по сельхоздеятельности п. 2 (payer='kfh' и agri=True): ст. 558 п. 2 пп. 1) (sources/nk/st_0558.txt:7)
    «плательщики социального налога, являющиеся крестьянскими или фермерскими хозяйствами, по деятельности, указанной в пункте 2 статьи 557»,
    пп. 2) (строка 8) «прочие индивидуальные предприниматели или лица, занимающиеся частной практикой» по п. 3. У 'ip' и 'private_practice'
    признак agri ставку не меняет (I11a; было: agri включал 0,6 МРП у любого payer). База base тогда не применяется, расчёт в sn_ip.
    Пример: ИП с одним работником, база 264 000: 3 МРП = 12 975, а не 6 % (15 840); ЧП с agri=True 2 МРП = 8 650 (было 2 595)."""
    if payer in ('ip', 'private_practice', 'kfh'):   # НК ст. 558 п. 2
        return sn_ip(employees_with_income, self_has_income, farm_agri=agri and payer == 'kfh', p=p)
    if payer != 'legal':
        raise ValueError(f"payer: допустимо 'legal', 'ip', 'private_practice', 'kfh', получено {payer!r}")
    return base * (RATE_AGRI if agri else RATE)


def sn_ip(employees_with_income: int = 0, self_has_income: bool = True, farm_agri: bool = False,
          suspended: bool = False, p: Params = P, kind: str = 'ip', employees_other_activity: int = 0,
          farm_self_other: bool = False) -> float:
    """НК ст. 556 п. 4, ст. 557 п. 3-4, ст. 558 п. 2: СН ИП и ЧП за месяц: за себя 2 МРП и за каждого работника 1 МРП
    (КФХ по сельхоздеятельности 0,6 и 0,3 МРП). Не объект: сам плательщик при приостановлении отчётности или без дохода в периоде;
    работники, которым не начислялся доход.
    kind: вид плательщика по is_payer ('ip', 'private_practice' или специальный режим 'simplified_regime', 'self_employed_regime',
    'farm_regime'); на специальном режиме плательщиком СН не является (ст. 555 п. 2 пп. 1)): 0.
    КФХ с прочей деятельностью (farm_agri=True): ставки ст. 557 п. 4 только по объектам, связанным с деятельностью п. 2;
    работники прочей деятельности (employees_other_activity) по п. 3 (ст. 558 п. 2 пп. 2)): 1 МРП. За себя по прочей деятельности
    норма отдельно не говорит: farm_self_other=False (по умолчанию) только 0,6 МРП, True: ещё 2 МРП по п. 3.
    Пример: КФХ, 1 работник в сельхоздеятельности, 1 в торговле: 0,6 + 0,3 + 1 = 1,9 МРП = 8 217,5."""
    if kind not in ('ip', 'private_practice') and kind not in NOT_PAYERS - {'disabled_specialized_org'}:
        raise ValueError(f"kind: допустимо 'ip', 'private_practice', 'simplified_regime', 'self_employed_regime', 'farm_regime', получено {kind!r}")
    if not is_payer(kind):                           # НК ст. 555 п. 2 пп. 1)
        return 0.0
    self_mrp, w_mrp = (FARM_SELF_MRP, FARM_WORKER_MRP) if farm_agri else (IP_SELF_MRP, IP_WORKER_MRP)
    total = 0.0
    if self_has_income and not suspended:
        total += self_mrp * p.mrp
        if farm_agri and farm_self_other:            # допущение: за себя и по прочей деятельности (ст. 557 п. 3)
            total += IP_SELF_MRP * p.mrp
    total += employees_with_income * w_mrp * p.mrp
    total += employees_other_activity * IP_WORKER_MRP * p.mrp   # НК ст. 558 п. 2 пп. 2), ст. 557 п. 3
    return total


def sn_state_institution(computed: float, sick_pay_paid: float, carry_in: float = 0.0) -> tuple[float, float]:
    """НК ст. 559 п. 2-3: СН госучреждений уменьшается на выплаченное пособие по временной нетрудоспособности; превышение
    переносится на следующий период. Возвращает (к уплате, перенос)."""
    avail = sick_pay_paid + carry_in
    pay = max(computed - avail, 0.0)
    return pay, max(avail - computed, 0.0)


def _shift_64(d: date, reading_64: str) -> date:
    """НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): «если последний день срока приходится на нерабочий день, то днем окончания установленного срока исполнения
    налогового обязательства считается ближайший следующий за таким днем рабочий день». reading_64 'B' перенос (nk/core/calendar.py::next_workday), 'A' без переноса
    (прежнее поведение); иное: ValueError (образец nk/property/legal.py::payment_dates, reading_2421)."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B') (НК ст. 64 п. 2)")
    if reading_64 == 'B':
        from nk.core.calendar import next_workday
        return next_workday(d)
    return d


def payment_deadline(period_end: date, reading_64: str = 'B') -> date:
    """НК ст. 560 п. 1: не позднее 25 числа месяца, следующего за налоговым периодом (календарный месяц, ст. 561 п. 1). Срок исполнения налогового обязательства
    по уплате: последний день нерабочий, срок в ближайший рабочий день (ст. 64 п. 2 ч. 2, reading_64='B' по умолчанию); 'A' без переноса.
    Пример: март 2026 года: 25.04.2026 суббота -> 27.04.2026."""
    y, m = (period_end.year + (period_end.month == 12), period_end.month % 12 + 1)
    return _shift_64(date(y, m, 25), reading_64)


def return_deadline(quarter_end: date, reading_64: str = 'B') -> date:
    """НК ст. 562 п. 1: декларация ежеквартально не позднее 15 числа второго месяца, следующего за отчётным периодом. Представление отчётности тоже налоговое
    обязательство (ст. 64 п. 4): перенос с нерабочего дня по ст. 64 п. 2 ч. 2 (reading_64='B' по умолчанию); 'A' без переноса.
    Пример: III квартал 2026 года: 15.11.2026 воскресенье -> 16.11.2026."""
    y, m = quarter_end.year, quarter_end.month + 2
    if m > 12:
        y, m = y + 1, m - 12
    return _shift_64(date(y, m, 15), reading_64)



def _f3(x):
    """Факт для М-1: None или UNKNOWN дают UNKNOWN, иначе как есть."""
    from nk.core.tri import UNKNOWN
    return UNKNOWN if x is None or x is UNKNOWN else x


def is_payer_3vl(kind: str, reading: str = 'A', activity_in_regime=None, activity_regime=None):
    """Вариант is_payer с «неизвестно» (М-1 часть 32): НК ст. 555 п. 1-2, развилка Р-24 (ст. 731 п. 1 пп. 4), ст. 728 п. 6). Распространяется ли режим
    КФХ на деятельность (activity_in_regime) и какой порядок применён по деятельности вне режима (activity_regime: 'general' или 'simplified') по
    умолчанию больше не подставляются: значение, None или UNKNOWN. Факты нужны только в варианте Б для kind='farm_regime'; иначе исход известен.
    Пример: КФХ на режиме, вариант Б, факты не заданы: UNKNOWN; вариант А: False."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: is_payer(kind, reading, **kw), {'activity_in_regime': (True, False), 'activity_regime': ('general', 'simplified')},
                     activity_in_regime=_f3(activity_in_regime), activity_regime=_f3(activity_regime))


def object_employer_3vl(gross: float, opv: float, vosms: float, exempt_429: float = 0.0, exempt_681_12: float = 0.0,
                        hire_or_dismiss_month=None, p: Params = P, min_object: str = 'B'):
    """Вариант object_employer с «неизвестно» (М-1 часть 32): НК ст. 556 п. 3: объект от 1 тенге до 14 МРП считается от 14 МРП, кроме месяца найма
    или увольнения. Признак такого месяца по умолчанию больше не «нет»: True, False, None или UNKNOWN. Признак нужен только когда сравниваемая сумма
    от 1 тенге до 14 МРП (60 550 тг); иначе объект известен. Пример: доход 30 000, ОПВ 3 000, ВОСМС 600, признак не задан: UNKNOWN (60 550 или 26 400);
    доход 400 000: известен при любом признаке."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: object_employer(gross, opv, vosms, exempt_429, exempt_681_12, p=p, min_object=min_object, **kw),
                     {'hire_or_dismiss_month': (True, False)}, hire_or_dismiss_month=_f3(hire_or_dismiss_month))


def sn_employer_3vl(base: float, agri=None):
    """Вариант sn_employer с «неизвестно» (М-1 часть 32): НК ст. 557 п. 1-2, ст. 558 п. 1: ставка 6% или 1,8% (сельхозпродукция собственного
    производства и её переработка). Признак сельхозпроизводителя по умолчанию больше не «нет»: True, False, None или UNKNOWN. Не задан и база не
    нулевая: UNKNOWN. Пример: база 1 000 000, признак не задан: UNKNOWN (60 000 или 18 000); база 0: 0."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: sn_employer(base, **kw), {'agri': (True, False)}, agri=_f3(agri))


def sn_ip_3vl(employees_with_income: int = 0, self_has_income=None, farm_agri=None, suspended=None, p: Params = P):
    """Вариант sn_ip с «неизвестно» (М-1 часть 32): НК ст. 556 п. 4, ст. 557 п. 3-4, ст. 558 п. 2: СН ИП за себя 2 МРП и за работника 1 МРП (КФХ по
    сельхоздеятельности 0,6 и 0,3 МРП); за себя не платится при приостановлении отчётности или без дохода в периоде. Наличие дохода, сельхоздеятельность
    КФХ и приостановление по умолчанию больше не подставляются: True, False, None или UNKNOWN. Пример: работников нет, приостановление установлено:
    0 при любых остальных фактах; работников нет, факты не заданы: UNKNOWN."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: sn_ip(employees_with_income, p=p, **kw), {n: (True, False) for n in ('self_has_income', 'farm_agri', 'suspended')},
                     self_has_income=_f3(self_has_income), farm_agri=_f3(farm_agri), suspended=_f3(suspended))
