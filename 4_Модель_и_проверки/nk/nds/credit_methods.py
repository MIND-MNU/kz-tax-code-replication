"""НДС: корректировка по сомнительным обязательствам, методы и расчёт разрешённого к зачёту (НК ст. 485-490)."""
from datetime import date

AGRI_ADDITIONAL_SHARE = 0.80      # ст. 490 п. 4
DOUBTFUL_YEARS = 3                # ст. 485 п. 1


# --- ст. 485 ---
def doubtful_reduction(vat_credited: float, doubtful_share: float, based_on_480_7_1_or_2: bool = False) -> float:
    """НК ст. 485 п. 1: уменьшение зачёта на НДС, ранее признанный в зачёт, в размере сомнительной части обязательства (доля 0-1), кроме
    зачёта по ст. 480 п. 7 пп. 1), 2) (импорт, услуги нерезидента)."""
    return 0.0 if based_on_480_7_1_or_2 else vat_credited * doubtful_share


def doubtful_adjustment_date(due_date: date | None = None, delivery_date: date | None = None) -> date:
    """НК ст. 485 п. 1 ч. 2: корректировка в периоде, в котором истёк трёхлетний срок со дня, следующего за днём окончания срока
    исполнения (пп. 1)), либо со дня передачи товара, работ, услуг при неопределённом сроке (пп. 2)). Возвращает дату истечения."""
    from datetime import timedelta
    if due_date is not None:
        start = due_date + timedelta(days=1)
    elif delivery_date is not None:
        start = delivery_date
    else:
        raise ValueError('нужен срок исполнения или дата передачи')
    try:
        return start.replace(year=start.year + DOUBTFUL_YEARS)
    except ValueError:
        return start.replace(year=start.year + DOUBTFUL_YEARS, day=28)


def payment_increase(vat_reduced: float, payment: float, obligation: float) -> float:
    """НК ст. 485 п. 2: после уменьшения оплата возвращает зачёт в размере, соответствующем сумме оплаты (в периоде оплаты)."""
    if obligation <= 0:
        return 0.0
    return min(vat_reduced, vat_reduced * payment / obligation)


def write_off_reduction(vat_in_obligation: float, already_reduced: float = 0.0) -> float:
    """НК ст. 485 п. 3-4: при списании обязательства (ст. 242 п. 1) и при непогашении обязательства перед исключаемым банкротом-поставщиком
    уменьшение на НДС в составе обязательства, если не уменьшено по п. 1."""
    return max(vat_in_obligation - already_reduced, 0.0)


# --- ст. 486 ---
def credit_with_adjustment(credit_480: float, decreases: float = 0.0, increases: float = 0.0) -> float:
    """НК ст. 486: НДС в зачёт с корректировкой = ст. 480 минус уменьшения (ст. 483, 484, 485) плюс увеличения (ст. 484 п. 3, 485 п. 2); может быть < 0."""
    return credit_480 - decreases + increases


# --- ст. 487 ---
METHODS = {'proportional', 'separate'}
SEPARATE_BY_PERSON = {2: 'bank_subsidiary_doubtful_assets', 3: 'lessor', 4: 'islamic_no_resale', 5: 'vat_payer_trade_financing_resale', 6: 'tour_operator',
                      7: 'bank_portfolio_quality_company', 1: 'bank_microfinance_collateral'}      # п. 2: нумерация по подпунктам
SEPARATE_SUNSET = {2: 2028, 7: 2029}       # пп. 2) до 01.01.2028 (ст. 848 п. 2 пп. 2)), пп. 7) до 01.01.2029 (пп. 3)); пп. 1) бессрочный


def method_allowed(method: str, builder_for_sale: bool = False, for_construction_object: bool = False) -> bool:
    """НК ст. 487 п. 1, 3: метод пропорциональный или раздельный учёт; лицо, строящее объекты для реализации, по каждому объекту
    обязано вести раздельный учёт, по прочему обороту вправе применять пропорциональный."""
    if method not in METHODS:
        raise ValueError(method)
    if builder_for_sale and for_construction_object:
        return method == 'separate'
    return True


def separate_for_turnover_allowed(person: int, year: int = 2026, uses_proportional: bool = True) -> bool:
    """НК ст. 487 п. 2 пп. 1)-7): лица, применяющие пропорциональный метод, вправе вести раздельный учёт по своим видам оборотов;
    пп. 2) (дочерняя организация банка) до 01.01.2028, пп. 7) до 01.01.2029; пп. 1) (банки и МФО) без срока."""
    if person not in SEPARATE_BY_PERSON:
        raise ValueError(person)
    if person in SEPARATE_SUNSET and year >= SEPARATE_SUNSET[person]:
        return False
    return uses_proportional


# --- ст. 488 ---
def proportional_credit(credit: float, taxable_turnover: float, total_turnover: float, separate_taxable: float = 0.0,
                        separate_total: float = 0.0, separate_person: int | None = None, year: int = 2026) -> tuple[float, float]:
    """НК ст. 488 п. 1-2: НДСрз = НДСзач x Облагаемый / Общий (без оборота: весь зачёт); НДСнз = НДСзач - НДСрз. Знак не ограничен.
    Лица ст. 487 п. 2 при определении Ообл и Ооб не учитывают обороты, по которым ведут раздельный учёт по ст. 489: передайте их в
    separate_taxable (облагаемые) и separate_total (все такие обороты), они вычитаются из Ообл и Ооб.
    separate_person (ст. 488 п. 1 ч. 2 «лица, указанные в пункте 2 статьи 487», sources/nk/st_0488.txt строка 7): номер подпункта ст. 487 п. 2
    (1-7, SEPARATE_BY_PERSON) или 0 (иное лицо, вне перечня). None: лицо не проверяется, переданные обороты вычитаются (прежнее поведение).
    0: права на раздельный учёт отдельных оборотов нет, separate_taxable и separate_total не вычитаются. 1-7: вычитаются, если право есть в году
    year (separate_for_turnover_allowed: пп. 2) до 01.01.2028, пп. 7) до 01.01.2029, ст. 848 п. 2 пп. 2), 3)). Иные значения: ValueError.
    Пример: НДСзач 1000, Ообл 60, Ооб 100, раздельные 20 из 30: банк по залоговому имуществу (1) 1000 x 40/70 = 571,43; иное лицо (0) 600."""
    if separate_person is not None and separate_person != 0:
        excluded = separate_for_turnover_allowed(separate_person, year)      # ValueError вне перечня ст. 487 п. 2
    else:
        excluded = separate_person is None
    if excluded:
        taxable_turnover -= separate_taxable
        total_turnover -= separate_total
    if total_turnover == 0:
        return credit, 0.0
    allowed = credit * (taxable_turnover / total_turnover)    # доля считается первой: на денормализованных числах произведение сначала даёт ошибку округления
    return allowed, credit - allowed


def lessor_finance_lease_credit(vat_credited: float, for_finance_lease: bool) -> tuple[float, bool]:
    """НК ст. 487 п. 2 пп. 3) второе предложение: затраты лизингодателя на приобретение имущества для передачи в финансовый лизинг
    рассматриваются как затраты для целей облагаемого оборота: НДС по ним разрешён к зачёту полностью. Возвращает (разрешено, для облагаемого оборота)."""
    return (vat_credited, True) if for_finance_lease else (0.0, False)


# --- ст. 489 ---
def separate_accounting_credit(credit_taxable_use: float, credit_exempt_use: float, credit_mixed: float,
                               taxable_turnover: float, total_turnover: float) -> tuple[float, float]:
    """НК ст. 489 п. 2: разрешено: НДС по облагаемому обороту (пп. 1)) + доля по смешанному (пп. 3): x Облагаемый / Общий);
    не разрешено: НДС по необлагаемому обороту (пп. 2)) + остаток смешанного. Возвращает (разрешено, не разрешено).
    Для лиц ст. 487 п. 2 (банки, МФО и др.) по пп. 3) части оборота, указанной в абзаце об Ообл, это раздельно учитываемые обороты, как в ст. 488 п. 1 ч. 3."""
    mixed_allowed, mixed_not = proportional_credit(credit_mixed, taxable_turnover, total_turnover)
    return credit_taxable_use + mixed_allowed, credit_exempt_use + mixed_not


def unfinished_construction_credit(credit_at_purchase_rate: float, part_of_mixed: bool = False,
                                   vat_separately: float = 0.0, area_part: float = 0.0, area_total: float = 1.0) -> float:
    """НК ст. 489 п. 3: реализация объекта незавершённого строительства, ранее предназначенного для освобождаемой реализации:
    пп. 1) весь зачёт по ставке на дату приобретения; пп. 2) часть объекта смешанного назначения: НДСрзнс = НДСуо x Sчнс / Sнс."""
    return vat_separately * area_part / area_total if part_of_mixed else credit_at_purchase_rate


def residential_building_credit(credit_total: float, credit_unfinished_part: float, area_nonresidential: float,
                                area_total: float) -> tuple[float, float]:
    """НК ст. 489 п. 4: НДСрз = (НДСзач - НДСрзнс) x Sнп / Sжз; НДСнз = НДСзач - НДСрзнс - НДСрз. Возвращает (рз, нз)."""
    rz = (credit_total - credit_unfinished_part) * area_nonresidential / area_total
    return rz, credit_total - credit_unfinished_part - rz


# --- ст. 490 ---
ADDITIONAL_CREDIT_PERSONS = {'agri_producer', 'processor_legal_entity', 'agri_cooperative'}      # п. 1 пп. 1)-3)


BEEKEEPING_READINGS = ('A', 'B')      # развилка Р3.9-6 (docs/razvilki.md), НК ст. 16 п. 2 ч. 2
from nk.kpn.core import COOP_READING  # noqa: E402  единое умолчание Р3.9-6 (I9: и для этой функции; было своё 'A')


def additional_credit_eligible(person: str, excise_goods: bool = False, separate_accounting: bool = True,
                               nonresident_pe_or_foreigner: bool = False, coop_has_land: bool = True, coop_beekeeping: bool = False,
                               qualifying_turnover: bool = True, processing_activity: str | None = None, catering: bool = False,
                               chocolate_agreement: bool = False, coop_beekeeping_full: bool = True, beekeeping_reading: str = COOP_READING) -> bool:
    """НК ст. 490 п. 1-3: право у производителей АПК и КФХ, юрлиц-переработчиков, сельхозкооперативов, кроме подакцизных, при раздельном учёте
    (п. 2); пп. 1) и 3) не вправе иностранец и нерезидент через постоянное учреждение (п. 3).
    qualifying_turnover (п. 1 пп. 1), 3), sources/nk/st_0490.txt строки 3, 19-22): оборот относится к видам подпункта: у производителя пп. 1) товар
    собственного производства (или переработка своей продукции); у кооператива пп. 3) продукция своя или членов кооператива (переработка: своя,
    приобретённая у отечественного производителя или членов), работы и услуги по перечню уполномоченного органа в области АПК и только членам
    кооператива (перечня в sources нет, факт передаёт вызывающий). False: права нет (перепродажа купленной продукции).
    processing_activity (п. 1 пп. 2), строки 4-18): вид переработки юрлица из PROCESSING_ACTIVITIES (проверяет processing_activity_eligible,
    в том числе соглашение chocolate_agreement для шоколада и кондитерских изделий), 'other': вид вне перечня, права нет; None: не проверяется.
    catering (пп. 2) «за исключением деятельности в сфере общественного питания»): у переработчика права нет.
    Развилка Р3.9-6 (НК ст. 16 п. 2 ч. 2, sources/nk/st_0016.txt строка 10): кооператив пчеловодства без земли; coop_beekeeping_full: ведёт и
    производство продуктов пчеловодства, и переработку с реализацией; beekeeping_reading 'B' (по умолчанию, константа nk.kpn.core.COOP_READING, общая с kpn_year и kpn_by_activity; решение владельца 10.12.2026,
    было 'A'): любая часть; 'A': нужны обе.
    При coop_beekeeping_full=True варианты совпадают (прежнее поведение). Другие значения beekeeping_reading: ValueError."""
    if person not in ADDITIONAL_CREDIT_PERSONS:
        raise ValueError(person)
    if beekeeping_reading not in BEEKEEPING_READINGS:
        raise ValueError(f"beekeeping_reading: {beekeeping_reading!r}, допустимо 'A' или 'B'")
    if excise_goods or not separate_accounting:
        return False
    if not qualifying_turnover:      # НК ст. 490 п. 1 пп. 1), 3): оборот не того вида (не своего производства, не членов кооператива, услуги вне перечня)
        return False
    if person == 'processor_legal_entity':      # НК ст. 490 п. 1 пп. 2)
        if catering or processing_activity == 'other':
            return False
        if processing_activity is not None and not processing_activity_eligible(processing_activity, catering, chocolate_agreement):
            return False
    if person == 'agri_cooperative':      # НК ст. 16 п. 2: нужны земельные участки (кроме пчеловодства)
        from nk.kpn.status import agri_coop_provisions_apply
        beekeeping = coop_beekeeping and (coop_beekeeping_full or beekeeping_reading == 'B')      # Р3.9-6
        if not agri_coop_provisions_apply(coop_has_land, beekeeping):
            return False
    if nonresident_pe_or_foreigner and person in ('agri_producer', 'agri_cooperative'):
        return False
    return True


def additional_credit_mixed_split(credit_mixed: float, taxable_turnover: float, total_turnover: float,
                                  other_taxable_turnover: float | None = None) -> tuple[float, float]:
    """НК ст. 490 п. 2: НДС по товарам для общего использования в деятельности п. 1 и иной: НДСрз 1 = НДСзач x Ообл / Ооб, НДСрз 2 = НДСзач - НДСрз 1.
    Возвращает (НДСрз 1, НДСрз 2); значения могут быть отрицательными.
    При нулевом общем обороте весь НДС отдаётся в НДСрз 1: правила на этот случай в норме нет (допущение кода).
    Ч. 3 п. 2: «При наличии необлагаемых оборотов сумма разрешенного к отнесению в зачет НДС по иной деятельности определяется с учетом статей 488 и 489»:
    если задан облагаемый оборот иной деятельности other_taxable_turnover, НДСрз 2 = НДСзач x Ообл иной / Ооб (пропорция ст. 488; остаток на необлагаемый оборот
    в зачёт не идёт; чтение кода). Пример: НДС 1 000 000, оборот п. 1 6 000 000 из 10 000 000, иной 4 000 000, из них необлагаемый 1 000 000: НДСрз 2 = 300 000 (без учёта необлагаемого 400 000)."""
    rz1 = credit_mixed * taxable_turnover / total_turnover if total_turnover else credit_mixed
    if other_taxable_turnover is not None and total_turnover:
        return rz1, credit_mixed * other_taxable_turnover / total_turnover
    return rz1, credit_mixed - rz1


def additional_credit(vat_accrued: float, credit_allowed: float, excess_carried: float = 0.0, person: str | None = None,
                      excise_goods: bool = False, separate_accounting: bool = True, nonresident_pe_or_foreigner: bool = False,
                      processing_activity: str | None = None, catering: bool = False, chocolate_agreement: bool = False) -> float:
    """НК ст. 490 п. 4: НДСдз = (НДСобл - НДСрз - НДСпр) x 80%; нулевое и отрицательное значение не учитывается.
    Право на дополнительный зачёт (п. 1-3) проверяет additional_credit_eligible: без права НДСдз = 0. person (вид лица п. 1 пп. 1)-3)) не задан:
    право не проверяется (прежнее поведение, его проверяет вызывающий), кроме условий, не зависящих от вида лица: подакцизные товары
    (п. 1 ч. 2, sources/nk/st_0490.txt строка 23) и раздельный учёт (п. 2, строка 25). Условия, зависящие от вида лица (п. 3 иностранец и
    нерезидент через постоянное учреждение; п. 1 пп. 2) вид переработки, общественное питание, соглашение для шоколада), без person: ValueError.
    Пример: НДСобл 1 000 000, НДСрз 300 000: (1 000 000 - 300 000) x 80% = 560 000; переработчик в сфере общественного питания: 0."""
    if person is not None:
        if not additional_credit_eligible(person, excise_goods, separate_accounting, nonresident_pe_or_foreigner,
                                          processing_activity=processing_activity, catering=catering, chocolate_agreement=chocolate_agreement):
            return 0.0
    else:
        if nonresident_pe_or_foreigner or catering or chocolate_agreement or processing_activity is not None:
            raise ValueError('условие зависит от вида лица ст. 490 п. 1: задайте person')
        if excise_goods or not separate_accounting:      # НК ст. 490 п. 1 ч. 2, п. 2
            return 0.0
    return max((vat_accrued - credit_allowed - excess_carried) * AGRI_ADDITIONAL_SHARE, 0.0)


PROCESSING_ACTIVITIES = {'meat', 'fish_seafood', 'fruit_vegetables', 'oils_fats', 'dairy_cheese', 'flour_cereals', 'starch', 'bread_bakery',
                         'sugar', 'chocolate_confectionery', 'baby_diet_food', 'yeast', 'animal_feed', 'leather_fur_textile_fibre'}      # ст. 490 п. 1 пп. 2)


def processing_activity_eligible(activity: str, catering: bool = False, chocolate_agreement: bool = False) -> bool:
    """НК ст. 490 п. 1 пп. 2): переработка по перечню (ОКЭД), кроме общественного питания; шоколад, сахаристые кондитерские изделия, печенье и
    мучные кондитерские изделия длительного хранения при соглашении с уполномоченным органом АПК."""
    if activity not in PROCESSING_ACTIVITIES:
        raise ValueError(activity)
    if catering:
        return False
    if activity == 'chocolate_confectionery':
        return chocolate_agreement
    return True


# --- М-1 часть 33 (исполнитель 5): варианты «неизвестно» ---
_TB = (True, False)


def doubtful_reduction_3vl(vat_credited: float, doubtful_share: float, based_on_480_7_1_or_2=None):
    """НК ст. 485 п. 1 (М-1 часть 33): сумма уменьшения зачёта или UNKNOWN. Основание зачёта (ст. 480 п. 7 пп. 1), 2): импорт, услуги нерезидента) не подставляется
    (doubtful_reduction подставляет «нет»): None или UNKNOWN значит не задан; при нулевой сумме или доле результат 0 при любом основании."""
    from nk.core.tri import by_cases3
    return by_cases3(doubtful_reduction, {'based_on_480_7_1_or_2': _TB}, vat_credited=vat_credited, doubtful_share=doubtful_share, based_on_480_7_1_or_2=based_on_480_7_1_or_2)


def unfinished_construction_credit_3vl(credit_at_purchase_rate: float, part_of_mixed=None, vat_separately: float = 0.0, area_part: float = 0.0, area_total: float = 1.0):
    """НК ст. 489 п. 3 (М-1 часть 33): сумма зачёта или UNKNOWN. Признак «часть объекта смешанного назначения» (пп. 2)) не подставляется
    (unfinished_construction_credit подставляет «нет»): None или UNKNOWN значит не задан; исход известен, если пп. 1) и пп. 2) дают одну сумму."""
    from nk.core.tri import by_cases3
    return by_cases3(unfinished_construction_credit, {'part_of_mixed': _TB}, credit_at_purchase_rate=credit_at_purchase_rate, part_of_mixed=part_of_mixed,
                     vat_separately=vat_separately, area_part=area_part, area_total=area_total)


def additional_credit_eligible_3vl(person: str, excise_goods=None, separate_accounting=None, nonresident_pe_or_foreigner=None, coop_has_land=None, coop_beekeeping=None):
    """НК ст. 490 п. 1-3, ст. 16 п. 2 (М-1 часть 33): True, False или UNKNOWN. Факты, которые additional_credit_eligible подставляет по умолчанию (товар не подакцизный,
    раздельный учёт ведётся, не иностранец и не нерезидент через постоянное учреждение, у кооператива есть земля, не пчеловодство), не подставляются. Факт, не
    относящийся к лицу (земля и пчеловодство вне кооператива, нерезидент у переработчика), на ответ не влияет."""
    from nk.core.tri import by_cases3
    names = ('excise_goods', 'separate_accounting', 'nonresident_pe_or_foreigner', 'coop_has_land', 'coop_beekeeping')
    vals = (excise_goods, separate_accounting, nonresident_pe_or_foreigner, coop_has_land, coop_beekeeping)
    return by_cases3(additional_credit_eligible, {n: _TB for n in names}, person=person, **dict(zip(names, vals)))


def processing_activity_eligible_3vl(activity: str, catering=None, chocolate_agreement=None):
    """НК ст. 490 п. 1 пп. 2) (М-1 часть 33): True, False или UNKNOWN. Общественное питание и соглашение с уполномоченным органом (для шоколада и кондитерских
    изделий) не подставляются (processing_activity_eligible подставляет «нет» и «нет»); соглашение влияет только на 'chocolate_confectionery'."""
    from nk.core.tri import by_cases3
    return by_cases3(processing_activity_eligible, {'catering': _TB, 'chocolate_agreement': _TB}, activity=activity, catering=catering, chocolate_agreement=chocolate_agreement)


# --- М-1 часть 90 (исполнитель 5): № 70 обязательного списка ---
def additional_credit_mixed_split_3vl(credit_mixed: float, taxable_turnover: float, total_turnover: float, has_nontaxable_turnover=None, other_taxable_turnover=None):
    """НК ст. 490 п. 2 ч. 3 (М-1 часть 90): (НДСрз 1, НДСрз 2), где НДСрз 2 может быть UNKNOWN. Факт «у иной деятельности есть необлагаемые обороты»
    (has_nontaxable_turnover) не подставляется: additional_credit_mixed_split при other_taxable_turnover=None молча считает, что их нет, и отдаёт в НДСрз 2 весь остаток.
    has_nontaxable_turnover=False: остаток (как исходная функция без other_taxable_turnover). True: нужен облагаемый оборот иной деятельности other_taxable_turnover
    (пропорция ст. 488); он не задан (None или UNKNOWN): НДСрз 2 неизвестен. None или UNKNOWN: НДСрз 2 известен, только если оба ответа дают одну сумму
    (в том числе НДСзач = 0 или Ооб = 0, когда исходная функция оборот иной деятельности не использует). НДСрз 1 от этого факта не зависит и известен всегда."""
    from nk.core.tri import UNKNOWN
    rz1, rest = additional_credit_mixed_split(credit_mixed, taxable_turnover, total_turnover)
    other_known = other_taxable_turnover is not None and other_taxable_turnover is not UNKNOWN
    if has_nontaxable_turnover is False or not total_turnover or credit_mixed == 0:
        return rz1, rest                      # необлагаемых оборотов нет, либо исходная функция оборот иной деятельности не использует (Ооб = 0), либо делить нечего
    if not other_known:
        return rz1, UNKNOWN                   # есть или могут быть необлагаемые обороты, а облагаемая часть иной деятельности не задана
    with_488 = additional_credit_mixed_split(credit_mixed, taxable_turnover, total_turnover, other_taxable_turnover)[1]
    if has_nontaxable_turnover is True:
        return rz1, with_488
    return rz1, (with_488 if with_488 == rest else UNKNOWN)

