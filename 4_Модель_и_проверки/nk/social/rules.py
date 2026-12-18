"""Обязательные социальные платежи: категории плательщиков, освобождения, самозанятые, ОПВ ИП, ОСМС (Социальный кодекс
ст. 101-1, 207, 243-251, закон об ОСМС ст. 14, 27-29). Размеры платежей работника и работодателя: nk/social/contrib.py."""
from datetime import date, timedelta
from nk.ipn.params import Params

P = Params()
SELF_EMPLOYED_RATE = 0.01               # Соцкодекс ст. 101-1 п. 3, 4, 5; ОСМС ст. 28 п. 3 ч. 2
SO_RATE = 0.05                           # ст. 244 п. 1 с 1 января 2025
SO_RATE_UNIFIED = 0.045                  # ст. 244 п. 3 с 1 января 2025 (в составе единого платежа, к объекту)
OPVR_RATE_BY_YEAR = {2024: 0.015, 2025: 0.025, 2026: 0.035, 2027: 0.045, 2028: 0.05}   # ст. 251 п. 1
OPPV_RATE = 0.05                         # ст. 250 п. 1
BORN_BEFORE_NO_OPVR = date(1975, 1, 1)   # ст. 248 п. 6 пп. 6)
FEMALE_AGE = {2023: 61.0, 2024: 61.0, 2025: 61.0, 2026: 61.0, 2027: 61.0, 2028: 61.5, 2029: 62.0, 2030: 62.5, 2031: 63.0}


def pension_age(sex: str, year: int) -> float:
    """Соцкодекс ст. 207 п. 1: мужчины 63 года; женщины 61 год в 2023-2027, 61,5 с 2028, 62 с 2029, 62,5 с 2030, 63 с 2031."""
    if sex == 'm':
        return 63.0
    return FEMALE_AGE[min(max(year, 2023), 2031)]


def so_subject(category: str, age: float, sex: str, year: int = 2026, foreigner: bool = False,
               permanent_resident: bool = True, kandas: bool = False, kfh_member: bool = False,
               reading: str = 'A', radiation_zone: bool = False, children5: bool = False, gph_with_tax_agent: bool = True,
               income_activity_in_kz: bool = True) -> bool:
    """Развилка Р-28 (Соцкодекс ст. 243 ч. 2 «возраста, предусмотренного статьей 207»): 'A' (по умолчанию) только п. 1 ст. 207 (pension_age);
    'B' и п. 2 (радиационный риск, radiation_zone: мужчины 50, женщины 45) и п. 3 (женщина, родившая и воспитавшая 5 и более детей, children5: 53 года).
    Пример: женщина 55 лет с 5 детьми, доход 400 000: A подлежит (СО 5% x (400 000 - 40 000) = 18 000), B нет (0).
    Соцкодекс ст. 243 ч. 1 пп. 2): члены КФХ (kfh_member) подлежат страхованию только с 18 лет (глава КФХ и обычный ИП без этого условия).
    Соцкодекс ст. 243: категории (работник, ИП, КФХ, частная практика, ГПХ, индивидуальный помощник, самозанятый, платформа);
    лица, достигшие возраста по ст. 207, обязательному социальному страхованию не подлежат. Ст. 243 ч. 3: действие распространяется на
    кандасов и постоянно проживающих в РК иностранцев и лиц без гражданства, ведущих доходную деятельность в РК, наравне с гражданами;
    иностранец без постоянного проживания (foreigner=True, permanent_resident=False, kandas=False) не подлежит.
    Ст. 243 ч. 3 говорит о постоянно проживающих иностранцах, «осуществляющих деятельность, приносящую доход на территории Республики Казахстан»:
    income_activity_in_kz=False (доход от деятельности вне РК) у иностранца (не кандаса): не подлежит.
    Ст. 243 ч. 1 пп. 4): ГПХ только «с налоговыми агентами»: gph_with_tax_agent=False (договор с физлицом, не налоговым агентом): не подлежит.
    Ст. 262 п. 7 пп. 2) (sources/social/st_0262.txt:14, 19): действие пп. 4) ст. 243 приостановлено до 1 января 2025 года: ГПХ при year < 2025
    не подлежит."""
    if category not in ('worker', 'ip', 'private_practice', 'gph', 'helper', 'self_employed', 'platform'):
        raise ValueError(category)
    if foreigner and not kandas and not permanent_resident:
        return False
    if foreigner and not kandas and not income_activity_in_kz:
        return False                                               # ст. 243 ч. 3
    if category == 'gph' and (not gph_with_tax_agent or year < 2025):
        return False                                               # Соцкодекс ст. 243 ч. 1 пп. 4); ст. 262 п. 7 пп. 2)
    if kfh_member and age < 18:
        return False
    limit = pension_age(sex, year)
    if reading == 'B':
        if radiation_zone:
            limit = min(limit, 50.0 if sex == 'm' else 45.0)       # ст. 207 п. 2
        if children5 and sex != 'm':
            limit = min(limit, 53.0)                               # ст. 207 п. 3
    elif reading != 'A':
        raise ValueError(reading)
    return age < limit


def _special_status(military: bool, conscript: bool) -> bool:
    """Военнослужащие, сотрудники специальных государственных и правоохранительных органов, органов гражданской защиты, государственной
    фельдъегерской службы и лица, чьё право на звания и форму упразднено с 1 января 2012 года (military=True), кроме военнослужащих срочной службы."""
    return military and not conscript


def opv_exempt(age: float, sex: str, year: int = 2026, disability12_indefinite: bool = False, military: bool = False,
               service_pension: bool = False, conscript: bool = False, disabled_opts_in: bool = False) -> bool:
    """Соцкодекс ст. 248 п. 3: от ОПВ освобождены достигшие пенсионного возраста (пп. 1)), лица с инвалидностью 1 и 2 группы, если она установлена
    бессрочно (пп. 2); но ОПВ платится по их заявлению: disabled_opts_in), военнослужащие кроме срочной службы и приравненные (пп. 3)),
    получатели пенсий за выслугу лет (пп. 4))."""
    disabled = disability12_indefinite and not disabled_opts_in
    return age >= pension_age(sex, year) or disabled or _special_status(military, conscript) or service_pension


def opvr_exempt(age: float, sex: str, birth: date, year: int = 2026, disability12_indefinite: bool = False,
                military: bool = False, service_pension: bool = False, conscript: bool = False,
                judge_pension: bool = False) -> bool:
    """Соцкодекс ст. 248 п. 6 пп. 1)-6): ОПВР не платится за достигших пенсионного возраста, лиц с инвалидностью 1 и 2 группы (бессрочно), военных
    кроме срочной службы и приравненных, получателей пенсий за выслугу лет, судей Конституционного Суда с прекращёнными полномочиями на
    пожизненном содержании и судей в отставке на денежном содержании (judge_pension), родившихся до 1 января 1975 года.
    Заявительного порядка для инвалидов в п. 6 нет."""
    return (age >= pension_age(sex, year) or disability12_indefinite or _special_status(military, conscript)
            or service_pension or judge_pension or birth < BORN_BEFORE_NO_OPVR)


def oppv_exempt(age: float, sex: str, year: int = 2026, military: bool = False, service_pension: bool = False,
                conscript: bool = False) -> bool:
    """Соцкодекс ст. 248 п. 5: профессиональные взносы не платятся за достигших пенсионного возраста, военных кроме срочной службы и приравненных,
    получателей пенсий за выслугу лет. Лица с инвалидностью в п. 5 не названы (в отличие от п. 3 и 6): ОППВ за них платится."""
    return age >= pension_age(sex, year) or _special_status(military, conscript) or service_pension


def oppv(income: float, harmful_work: bool, age_exempt: bool = False, p: Params = P, limits: str = 'A',
         in_profession_list: bool = True, self_employed: bool = False) -> float:
    """Соцкодекс ст. 250 п. 1-2: профессиональные взносы 5% «от ежемесячного дохода работника, принимаемого для исчисления» ОППВ за работников на
    вредных условиях труда, за счёт агента. Освобождены лица по ст. 248 п. 5 (пенсионный возраст, военные, получатели пенсий за выслугу).
    Развилка Р-15: в ст. 250 нет ни минимума 1 МЗП, ни предела 50 МЗП (они даны для ОПВ в ст. 249 п. 1 и для ОПВР в ст. 251 п. 2, со ссылкой на
    ст. 249). limits='A' (принят): без пределов, как в тексте ст. 250; 'B': пределы ст. 249 п. 1 / ст. 251 п. 2 (от 1 до 50 МЗП).
    Пример: 5 000 000 тг в месяц: A 250 000, B 212 500; 40 000 тг: A 2 000, B 4 250.
    Ст. 250 п. 2 (sources/social/st_0250.txt:3): ОППВ за работников на вредных условиях, «профессии которых предусмотрены перечнем ...,
    утвержденным уполномоченным государственным органом» (перечня в sources нет): in_profession_list=False: 0.
    Ст. 251 п. 2 ч. 2 (sources/social/st_0251.txt:9): пределы (не менее МЗП и не более 50 МЗП) «за исключением дохода лиц, указанных в статьях
    101-1 и 102-1»: в варианте B при self_employed=True пределы не применяются (40 000: 2 000).
    Срок уплаты (ст. 248 п. 9) функция суммы не возвращает: его считает payment_deadline."""
    if limits not in ('A', 'B'):
        raise ValueError(limits)
    if not harmful_work or not in_profession_list or age_exempt:
        return 0.0
    if limits == 'A' or self_employed:
        return OPPV_RATE * income
    return OPPV_RATE * min(max(income, p.mzp), 50 * p.mzp)


OPVR_PAYERS = ('agent', 'self_employed', 'platform')
# Развилка Р-38 (docs/razvilki.md): освобождение агента от ОПВР по Соцкодексу ст. 248 п. 6 ч. 3 (sources/social/st_0248.txt:26-32) у самозанятого.
# Одна константа на всё ядро (I11a; образец nk/kpn/core.py::COOP_READING): nk/social/rules.py::self_employed_contrib(opvr_exempt_reading),
# nk/social/contrib.py::opvr и ::employer_cost(opvr_self_reading), nk/total.py::self_employed(opvr_self_reading).
# Умолчание 'B' по тексту: Соцкодекс ст. 1 пп. 119) (sources/social/st_0001.txt:138) относит к агенту по уплате ОПВР «физическое лицо, применяющее
# специальный налоговый режим для самозанятых», а ст. 248 п. 6 ч. 3 освобождает «агента за» лиц пп. 1)-6) без оговорки о работниках ч. 1.
# Было: self_employed_contrib и total.self_employed по умолчанию 'A', contrib.opvr и employer_cost без переключателя по 'B'.
OPVR_SELF_READINGS = ('A', 'B')
OPVR_SELF_READING = 'B'


def opvr_rate(year: int, payer: str = 'agent', agent_exempt: bool = False) -> float:
    """Соцкодекс ст. 251 п. 1: 3,5% в 2026, 4,5% в 2027, 5% с 2028 («если иное не предусмотрено настоящим Кодексом»).
    payer: 'agent' (по умолчанию, работодатель за работника, ст. 251 п. 1); 'self_employed': самозанятый за себя, ст. 101-1 п. 5
    (sources/social/st_101_1.txt:10) «в размере одного процента»; 'platform': Оператор за исполнителей, ст. 102-1 п. 4
    (sources/social/st_102_1.txt:22) «в размере одного процента». Другое значение: ValueError.
    agent_exempt: агент освобождён от ОПВР за это лицо по ст. 248 п. 6 ч. 3 пп. 1)-6) (sources/social/st_0248.txt:26-32; факт считает
    opvr_exempt): ставка 0. Применяется ли освобождение агента к самозанятому, платящему за себя, текст не говорит: это решает
    вызывающий (переключатель opvr_exempt_reading в self_employed_contrib).
    Пример 2026: агент 0,035; самозанятый 0,01; агент за пенсионера 0.
    Годы после 2028: ст. 251 п. 1 (sources/social/st_0251.txt строка 7) «с 1 января 2028 года – в размере 5 процентов»: ставка без срока окончания,
    действует и после 2028 года (2029: 0,05). Год до 2024: ставку на него ст. 251 п. 1 не задаёт, ValueError."""
    if payer not in OPVR_PAYERS:
        raise ValueError(f'payer {payer!r}: допустимо {OPVR_PAYERS}')
    if agent_exempt:
        return 0.0
    if payer in ('self_employed', 'platform'):
        return SELF_EMPLOYED_RATE
    if year < min(OPVR_RATE_BY_YEAR):
        raise ValueError(f'год {year}: Соцкодекс ст. 251 п. 1 задаёт ставки ОПВР с 1 января 2024 года')
    return OPVR_RATE_BY_YEAR[min(year, max(OPVR_RATE_BY_YEAR))]      # ст. 251 п. 1: 5% с 1 января 2028 года и далее


def self_employed_contrib(income_month: float, threshold_mrp: int = 300, p: Params = P, above_threshold: str = 'error',
                          citizen_or_kandas: bool = True, uses_employees: bool = False, platform_income: float = 0.0,
                          month_paid: date | None = None, age: float | None = None, sex: str = 'm', year: int = 2026,
                          disability12_indefinite: bool = False, disabled_opts_in: bool = False, military: bool = False,
                          service_pension: bool = False, judge_pension: bool = False, birth: date | None = None,
                          opvr_exempt_reading: str = OPVR_SELF_READING, other_income: float = 0.0, osms_paid_certificate: bool = False,
                          osms_cap_reading: str = 'A', osms_category: str | None = None,
                          art26_subpoint: int | str | None = None, reading_social_due: str = 'B') -> dict:
    """Соцкодекс ст. 101-1 п. 3-5, ОСМС ст. 28 п. 3 ч. 2, ст. 29 п. 2-2: самозанятый платит по 1%: ОПВ и ОПВР от дохода месяца (потолок
    порог режима 300 МРП), СО от дохода (потолок 7 МЗП), ОСМС 1% от дохода месяца. К-1.18, ОСМС ст. 28 п. 5-2: «Ежемесячный доход, принимаемый для
    исчисления взносов, ... не должен превышать 20-кратный минимальный размер заработной платы»; исключение одно, самостоятельные плательщики
    (ст. 14 п. 2 пп. 9)), самозанятые это пп. 3-1): доход для взноса ОСМС не более 20 МЗП.
    Новые параметры (значения по умолчанию дают прежний результат при доходе не выше порога):
    - Кто самозанятый, НК ст. 718 п. 2 (sources/nk/st_0718.txt:3-7): гражданин РК или кандас (citizen_or_kandas), «не использующие труд
      работников» (uses_employees), «доход которых за календарный месяц не превышает 300-кратный» МРП. Не выполнено: ValueError (взносов по
      ст. 101-1 нет, функция к лицу не применяется). Доход выше порога: above_threshold='error' (по умолчанию) ValueError; 'cap': считать по
      пределам ст. 101-1 п. 3-5 (база не выше порога), если вызывающий считает месяц ещё месяцем режима (норма этого не решает).
    - СО, ст. 101-1 п. 3 ч. 3 (sources/social/st_101_1.txt:6): база не выше 7 МЗП «и порог» режима (было только 7 МЗП).
    - platform_income: часть дохода через интернет-платформу; платежи с неё удерживает Оператор (Соцкодекс ст. 102-1, ОСМС ст. 14 п. 4-3),
      объект самозанятого уменьшается на неё (НК ст. 720 п. 2 ч. 3, sources/nk/st_0720.txt:6).
    - ОПВ: освобождения ст. 248 п. 3 (opv_exempt: age, sex, year, disability12_indefinite, disabled_opts_in, military, service_pension; без age
      основание пп. 1) не проверяется).
    - ОПВР: ст. 248 п. 6 ч. 3 освобождает «агента»; самозанятый платит за себя (ст. 101-1 п. 5). opvr_exempt_reading (развилка Р-38, умолчание константа
      OPVR_SELF_READING = 'B', I11a, было 'A'): 'B' освобождение применяется к категории лиц (opvr_exempt, также judge_pension и birth), самозанятый сам
      агент (ст. 1 пп. 119)); 'A': освобождение агента к самозанятому не применяется.
    - ОСМС, ст. 28 п. 5-2: доход «по сумме всех видов начисленных доходов» (other_income: прочие доходы месяца, с которых исчислены взносы);
      при справке об уплате взносов с этой суммы (osms_paid_certificate=True) «уплата взносов с других доходов ... не требуется»: 0.
      osms_cap_reading='A' (по умолчанию): п. 5-2 применяется; 'B': самозанятый считается самостоятельным плательщиком (ст. 14 п. 2 пп. 9)
      пп. 3-1) не исключает) и требования п. 5-2 на него «не распространяются» (ч. 4): без предела и без other_income.
      Освобождения ст. 28 п. 7: osms_category, art26_subpoint (osms_exempt, сторона взноса, лицо работающее).
    - month_paid: месяц выплаты дохода; если задан, ключ 'deadline' (ст. 248 п. 9 пп. 6-1): 25 число следующего месяца, payment_deadline);
      reading_social_due: перенос с нерабочего дня, как в payment_deadline ('B' по умолчанию, решение владельца 10.12.2026; 'A' без переноса)."""
    if above_threshold not in ('error', 'cap'):
        raise ValueError(f'above_threshold {above_threshold!r}: допустимо error, cap')
    if opvr_exempt_reading not in OPVR_SELF_READINGS or osms_cap_reading not in ('A', 'B'):
        raise ValueError(f'opvr_exempt_reading/osms_cap_reading: допустимо A, B')
    if not citizen_or_kandas or uses_employees:
        raise ValueError('не самозанятый (НК ст. 718 п. 2): только граждане РК и кандасы, без труда работников')
    cap_regime = threshold_mrp * p.mrp
    if income_month > cap_regime and above_threshold == 'error':
        raise ValueError(f'доход {income_month} выше порога режима {cap_regime} (НК ст. 718 п. 2 пп. 3)): лицо не самозанятый')
    if not 0 <= platform_income <= income_month:
        raise ValueError('platform_income вне 0..income_month')
    obj = income_month - platform_income                      # НК ст. 720 п. 2 ч. 3
    base_regime = min(obj, cap_regime)                        # ст. 101-1 п. 4 ч. 3, п. 5 ч. 3
    ex_opv = opv_exempt(age if age is not None else 0.0, sex, year, disability12_indefinite, military, service_pension,
                        disabled_opts_in=disabled_opts_in)
    ex_opvr = opvr_exempt_reading == 'B' and opvr_exempt(age if age is not None else 0.0, sex, birth or date.max, year,
                                                         disability12_indefinite, military, service_pension, judge_pension=judge_pension)
    if osms_category is not None and osms_exempt(osms_category, 'employee', art26_subpoint, working=True):
        osms = 0.0                                            # ОСМС ст. 28 п. 7
    elif osms_cap_reading == 'B':
        osms = SELF_EMPLOYED_RATE * obj
    elif osms_paid_certificate:
        osms = 0.0                                            # ст. 28 п. 5-2 ч. 2-3
    else:
        osms = SELF_EMPLOYED_RATE * min(obj, max(20 * p.mzp - other_income, 0.0))   # ст. 28 п. 5-2 ч. 1
    out = {
        'opv': 0.0 if ex_opv else SELF_EMPLOYED_RATE * base_regime,
        'opvr': opvr_rate(year, 'self_employed', agent_exempt=ex_opvr) * base_regime,
        'so': SELF_EMPLOYED_RATE * min(obj, 7 * p.mzp, cap_regime),   # ст. 101-1 п. 3 ч. 3: 7 МЗП и порог режима
        'osms': osms,
    }
    if month_paid is not None:
        out['deadline'] = payment_deadline(month_paid, reading_social_due)   # Соцкодекс ст. 248 п. 9 пп. 6-1)
    return out


def so_gph(income: float, opv_amount: float, reductions: float = 0.0, p: Params = P) -> float:
    """Соцкодекс ст. 245 п. 3, ст. 244 п. 1: физлицо по ГПХ: объект = доход - ОПВ - уменьшения (ст. 400 п. 1 НК), не более 7 МЗП в месяц;
    ставка 5%. Удерживается из дохода и перечисляется агентом."""
    base = max(income - opv_amount - reductions, 0.0)
    return SO_RATE * min(base, 7 * p.mzp)


def osms_ip(p: Params = P, suspended: bool = False, self_employed_income: float | None = None, private_practice: bool = False,
            emigrated: bool = False, emigrated_reading: str = 'A', exempt_category: str | None = None,
            art26_subpoint: int | str | None = None, reserve_training_order: bool = False, foreigner: bool = False,
            permanent_resident: bool = True, kandas: bool = False) -> float:
    """ОСМС ст. 28 п. 3, 5: взносы ИП и лиц частной практики 5% от 1,4 МЗП; ст. 28 п. 6: приостановившие отчётность платят от 1 МЗП (самостоятельный плательщик).
    Бездействующие ИП (оговорка ОСМС ст. 14 п. 2 пп. 9) к пп. 3); пп. 3-1) это режим самозанятых; ст. 28 п. 5 ч. 2) идут по suspended=True;
    у лиц частной практики (пп. 4)) оговорка пп. 9) только о приостановивших отчётность, о бездействующих её нет.
    self_employed_income (доход месяца самозанятого, ст. 14 п. 2 пп. 3-1)): ст. 28 п. 3 ч. 2 «в размере одного процента», п. 5 ч. 3 объект его доход
    за месяц: считает self_employed_contrib(...)['osms'].
    Освобождения ст. 28 п. 7 пп. 1)-5) (exempt_category, art26_subpoint, reserve_training_order; ИП и лицо частной практики работающие) и
    ст. 14 п. 2 последняя часть (иностранец без постоянного проживания, не кандас): через osms_exempt, взнос 0.
    Ст. 14 п. 2 пп. 9) (sources/osms/st_0014.txt:18) для пп. 4): «кроме приостановивших ..., а также граждан Республики Казахстан, выехавших на
    постоянное место жительства за пределы ...». emigrated_reading='A' (по умолчанию): эти граждане входят в оговорку «кроме», лицо частной
    практики (private_practice=True), выехавшее на ПМЖ (emigrated=True), остаётся самостоятельным плательщиком, объект 1 МЗП (п. 6);
    'B': это отдельное исключение из самостоятельных плательщиков, объект прежний 1,4 МЗП. Для ИП (пп. 3)) оговорки о выехавших нет."""
    if emigrated_reading not in ('A', 'B'):
        raise ValueError(f'emigrated_reading {emigrated_reading!r}: допустимо A, B')
    if osms_exempt(exempt_category or 'worker', 'employee', art26_subpoint, reserve_training_order, working=True,
                   foreigner=foreigner, permanent_resident=permanent_resident, kandas=kandas):
        return 0.0                                     # ОСМС ст. 28 п. 7; ст. 14 п. 2 последняя часть
    if self_employed_income is not None:
        return self_employed_contrib(self_employed_income, p=p)['osms']    # ст. 28 п. 3 ч. 2, п. 5 ч. 3
    if private_practice and emigrated and emigrated_reading == 'A':
        suspended = True                               # ст. 14 п. 2 пп. 9), ст. 28 п. 6: объект 1 МЗП
    return 0.05 * (1.0 if suspended else 1.4) * p.mzp


def osms_self_payer(p: Params = P, ip_status: str | None = None, exempt_category: str | None = None,
                    art26_subpoint: int | str | None = None, reserve_training_order: bool = False, working: bool = True) -> float:
    """ОСМС ст. 28 п. 4, 6: самостоятельные плательщики 5% от 1 МЗП.
    ip_status: None (по умолчанию: самостоятельный плательщик не из ИП и лиц частной практики), 'suspended' (ИП или лицо частной практики,
    приостановившее отчётность, ИП бездействующий: тоже 1 МЗП, п. 6), 'active' (действующий ИП или лицо частной практики самостоятельным
    плательщиком не является, ст. 14 п. 2 пп. 9): взнос по ст. 28 п. 3, п. 5 ч. 2 от 1,4 МЗП, osms_ip). Иное: ValueError.
    Освобождения ст. 28 п. 7 пп. 1)-5) (sources/osms/st_0028.txt:26-31): exempt_category, art26_subpoint, reserve_training_order, working
    передаются в osms_exempt (сторона взноса); освобождён: 0. Пример: МЗП 85 000: 4 250; действующий ИП 5 950; лицо с инвалидностью 0."""
    if ip_status not in (None, 'suspended', 'active'):
        raise ValueError(f'ip_status {ip_status!r}: допустимо None, suspended, active')
    if exempt_category is not None and osms_exempt(exempt_category, 'employee', art26_subpoint, reserve_training_order, working=working):
        return 0.0                                     # ОСМС ст. 28 п. 7
    if ip_status == 'active':
        return osms_ip(p)
    return 0.05 * p.mzp


def osms_restore_fee(months: float, p: Params = P) -> float:
    """ОСМС ст. 5 п. 3 ч. 1, п. 3-2 пп. 1), 2): взносы за восстановление права на медицинскую помощь: 5% от МЗП за каждый месяц,
    не более двенадцати месяцев (п. 3 и п. 3-2 пп. 2): неуплаченный период, предшествующий дате оплаты; п. 3-2 пп. 1): двенадцать месяцев вперёд).
    Пример: МЗП 85 000, 12 месяцев: 4 250 x 12 = 51 000 тг."""
    return 0.05 * p.mzp * min(max(months, 0), 12)


def osms_self_payer_unpaid(months: float, reading: str = 'A', p: Params = P) -> float:
    """ОСМС ст. 14 п. 2 пп. 9), ст. 28 п. 4, 6, ст. 5 п. 2 ч. 1 и п. 3-2, ст. 31 п. 1: расчёт самостоятельного плательщика за months
    неуплаченных месяцев. Развилка Р-30. Вариант А (по умолчанию): обязанность платить 5% МЗП в месяц сохраняется (ст. 5 п. 2 ч. 1: право
    «не освобождает от обязанности уплаты взносов за неуплаченный период»), недоимка взыскивается за все месяцы без потолка 12 (пеня ОСМС ст. 31 п. 1
    не считается: базовой ставки Нацбанка в sources нет). Вариант Б: ст. 5 п. 3-2 единственное последствие, платится только
    osms_restore_fee (не более 12 месяцев). Пример: 60 месяцев, МЗП 85 000: А 255 000, Б 51 000, разница 204 000 тг."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    return osms_self_payer(p) * max(months, 0) if reading == 'A' else osms_restore_fee(months, p)


OSMS_EXEMPT = {'military', 'special_services', 'law_enforcement', 'civil_protection', 'state_paid_category'}
# ОСМС ст. 27 п. 3 пп. 1): работодатель освобождён только за лиц ст. 26 п. 1 пп. 1), 5), 7), 11), 12), 13)
EMPLOYER_EXEMPT_ART26 = {1, 5, 7, 11, 12, 13}


# ОСМС ст. 26 п. 1 (sources/osms/st_0026.txt:36-51): действующие подпункты; 2) и 14) исключены
ART26_VALID = (1, 3, 4, 5, 6, '6-1', 7, 8, 9, 10, 11, 12, 13, 15)
# подпункты, где названы только «неработающие» (ст. 26 п. 1 последняя часть, строка 52: «не осуществляющие предпринимательскую или
# трудовую деятельность и не имеющие дохода»); пп. 9) вторая группа (домашний арест) идёт отдельно (house_arrest)
ART26_NONWORKING = (3, 4, 6, '6-1', 10, 15)
OSMS_NO_CATEGORY = ('worker', 'other')   # лицо без освобождённой категории


def osms_exempt(category: str, side: str = 'employee', art26_subpoint: int | str | None = None,
                reserve_training_order: bool = False, working: bool = True, min_security_institution: bool = False,
                house_arrest: bool = False, art26_1_subpoint: int | None = None, subsidized_job: bool = False,
                foreigner: bool = False, permanent_resident: bool = True, kandas: bool = False) -> bool:
    """ОСМС ст. 28 п. 7 (взносы работника): освобождены лица ст. 26 п. 1 и ст. 26-1 (все подпункты), военнослужащие, сотрудники специальных
    и правоохранительных органов. ОСМС ст. 27 п. 3 (отчисления работодателя): уже: за лиц ст. 26 п. 1 только пп. 1), 5), 7), 11), 12), 13)
    (art26_subpoint), за военнослужащих, сотрудников специальных и правоохранительных органов и органов гражданской защиты.
    Военнослужащий в резерве, которому издан приказ о прибытии на занятия по боевой подготовке, не освобождён (ст. 27 п. 3 пп. 2), ст. 28 п. 7 пп. 2)).
    Сотрудники органов гражданской защиты освобождены с обеих сторон (ст. 28 п. 7 пп. 5); ст. 14 п. 2 пп. 2). Пример: доход 400 000 тг, взнос 0.
    category: 'military', 'special_services', 'law_enforcement', 'civil_protection', 'state_paid_category' или 'worker'/'other'
    (нет освобождённой категории); иное: ValueError. art26_subpoint: действующий подпункт ст. 26 п. 1 (ART26_VALID, '6-1' строкой) или None;
    исключённые 2), 14) и несуществующие: ValueError.
    Взносы (side='employee'), ст. 26 п. 1 последняя часть (sources/osms/st_0026.txt:52): пп. 3), 4), 6), 6-1), 10), 15) и вторая группа пп. 9)
    (домашний арест, house_arrest=True) только «неработающие»; working=True (по умолчанию: лицо с трудовым или предпринимательским доходом,
    с которого считается взнос) такого основания не даёт. Пп. 8) (строка 44): кроме учреждений минимальной безопасности
    (min_security_institution=True: не освобождён).
    Ст. 26-1 п. 1 (sources/osms/st_26_1.txt, строки 73-75) при art26_subpoint=None: art26_1_subpoint=1 (безработный; трудоустроенный на
    субсидируемое место или обучаемый у работодателя, subsidized_job=True, не освобождён), 2 (только неработающие); None: прежнее
    «лицо ст. 26-1» без оговорки.
    Ст. 14 п. 2 последняя часть: иностранец без постоянного проживания, не кандас, плательщиком взносов не является: взноса нет (True)."""
    if side not in ('employee', 'employer'):
        raise ValueError(side)
    if category not in OSMS_EXEMPT and category not in OSMS_NO_CATEGORY:
        raise ValueError(f'category {category!r}: допустимо {sorted(OSMS_EXEMPT) + list(OSMS_NO_CATEGORY)}')
    if art26_subpoint is not None and art26_subpoint not in ART26_VALID:
        raise ValueError(f'art26_subpoint {art26_subpoint!r}: ст. 26 п. 1 пп. 2) и 14) исключены, допустимо {ART26_VALID}')
    if art26_1_subpoint not in (None, 1, 2):
        raise ValueError(f'art26_1_subpoint {art26_1_subpoint!r}: допустимо None, 1, 2')
    if side == 'employee' and foreigner and not osms_payer_foreigner(permanent_resident, kandas):
        return True                                  # ОСМС ст. 14 п. 2 последняя часть: не плательщик взносов
    if category == 'military':
        return not reserve_training_order
    if category in ('special_services', 'law_enforcement'):
        return True
    if category == 'civil_protection':
        return True  # ст. 28 п. 7 пп. 5) (работник) и ст. 27 п. 3 (работодатель)
    if category == 'state_paid_category':
        if side == 'employer':
            return art26_subpoint in EMPLOYER_EXEMPT_ART26
        if art26_subpoint in ART26_NONWORKING or (art26_subpoint == 9 and house_arrest):
            return not working                       # ст. 26 п. 1 последняя часть: только неработающие
        if art26_subpoint == 8:
            return not min_security_institution      # ст. 26 п. 1 пп. 8): за исключением учреждений минимальной безопасности
        if art26_subpoint is None and art26_1_subpoint == 1:
            return not subsidized_job                # ст. 26-1 п. 1 пп. 1)
        if art26_subpoint is None and art26_1_subpoint == 2:
            return not working                       # ст. 26-1 п. 1 пп. 2), ч. 2: неработающие
        return True
    return False


def osms_payer_foreigner(permanent_resident: bool, kandas: bool = False) -> bool:
    """ОСМС ст. 14 п. 2 (последняя часть): иностранцы и лица без гражданства плательщиками взносов не являются, кроме постоянно проживающих
    в РК и кандасов (оговорка о международных договорах не моделируется). Пример: кандас без постоянного проживания, доход 400 000 тг:
    плательщик (взнос 2% = 8 000 тг)."""
    return permanent_resident or kandas


def payment_deadline(month_end: date, reading_social_due: str = 'B') -> date:
    """Соцкодекс ст. 246 п. 1 (sources/social/st_0246.txt:2), ст. 248 п. 9: не позднее 25 числа месяца, следующего за отчётным (для СО, ОПВ, ОПВР, ОСМС).
    Перенос с нерабочего дня (развилка Р3.9-К22, решение владельца 10.12.2026): своей нормы о нерабочем дне в Соцкодексе и законе об ОСМС нет, НК ст. 64 п. 2
    к взносам не применяется; закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): «Если последний день срока приходится на
    нерабочий день, днем окончания срока считается ближайший следующий за ним рабочий день». reading_social_due 'B' (по умолчанию) перенос
    (nk/core/calendar.py::next_workday), 'A' без переноса (прежнее поведение); иное: ValueError (образец nk/social/sn.py::payment_deadline, reading_64).
    Пример: март 2026 года: 'A' 25.04.2026 (суббота), 'B' 27.04.2026."""
    if reading_social_due not in ('A', 'B'):
        raise ValueError(f"reading_social_due {reading_social_due!r}: допустимы ('A', 'B')")
    y, m = month_end.year + (month_end.month == 12), month_end.month % 12 + 1
    due = date(y, m, 25)
    if reading_social_due == 'B':
        from nk.core.calendar import next_workday   # закон «О правовых актах» ст. 14 п. 3 ч. 2
        return next_workday(due)
    return due


OSMS_WORKER_RATE = 0.02                  # ОСМС ст. 28 п. 1: с 1 января 2021 года 2% от объекта


def osms_helper(paid: float) -> float:
    """ОСМС ст. 29 п. 2-1: доходы индивидуального помощника это выплачиваемые ему доходы; ст. 28 п. 1, 5: взнос 2% от них
    (удерживает и перечисляет местный исполнительный орган или иное юридическое лицо, ст. 14 п. 4-2)."""
    return OSMS_WORKER_RATE * max(paid, 0.0)


def osms_payment_base(amount: float, not_income_for_tax: bool, category: str = 'worker') -> float:
    """ОСМС ст. 29 п. 4: взносы не удерживаются с выплат, не рассматриваемых в целях налогообложения как доход физлица.
    Часть вторая п. 4: это не распространяется на доходы работников, за которых платят единый платёж (НК ст. 820),
    лиц по ст. 14 п. 2 пп. 3-1) (самозанятые) и индивидуальных помощников: для них объект берётся целиком.
    category: 'worker', 'unified_payment' (НК ст. 820), 'self_employed', 'helper'."""
    if category not in ('worker', 'unified_payment', 'self_employed', 'helper'):
        raise ValueError(category)
    if not_income_for_tax and category == 'worker':
        return 0.0
    return amount


def diplomat_income_base(accrued_in_kz_tenge: float, abroad_extra: float = 0.0) -> float:
    """ОСМС ст. 29 п. 1 ч. 2: доходы персонала дипломатической службы за период пребывания за границей это доходы, начисленные
    работодателем на территории РК в национальной валюте, за исключением доходов, не рассматриваемых как доход (п. 4).
    Начисленное за границей (abroad_extra) в объект не входит."""
    return max(accrued_in_kz_tenge, 0.0)


def so_payment_base(amount: float, not_income_for_tax: bool, category: str = 'worker',
                    helper_for_disabled_group1: bool = False) -> float:
    """Соцкодекс ст. 245 п. 7: социальные отчисления не уплачиваются с доходов, не рассматриваемых в целях налогообложения как доход физлица,
    за исключением дохода индивидуального помощника, оказывающего социальные услуги лицу с инвалидностью 1 группы, имеющему затруднение
    в передвижении (такой доход в объект входит). Часть вторая: не распространяется на работников с единым платежом (НК гл. 94) и лиц
    ст. 101-1, 102-1 (для них объект берётся целиком). category: 'worker', 'unified_payment', 'self_employed', 'helper'. 'self_employed' покрывает и лиц ст. 101-1 (самозанятые), и лиц ст. 102-1 (платформенная занятость):
    для обеих категорий часть вторая п. 7 одинакова, различать их здесь не нужно (В-7б п. 5)."""
    if category not in ('worker', 'unified_payment', 'self_employed', 'helper'):
        raise ValueError(category)
    if not not_income_for_tax or category in ('unified_payment', 'self_employed'):
        return amount
    if category == 'helper' and helper_for_disabled_group1:
        return amount
    return 0.0


def so_helper(paid: float, p: Params = P) -> float:
    """Соцкодекс ст. 245 п. 6, ст. 244 п. 1: объект социальных отчислений индивидуального помощника это выплачиваемый ему доход
    (ОПВ в п. 6 не вычитается, в отличие от п. 1 и 3); предел 7 МЗП и минимум 1 МЗП из п. 1 ч. 3-4 для него в п. 6 не названы."""
    return SO_RATE * max(paid, 0.0)


GFSS_OPV_RATE = 0.10    # СК ст. 76 п. 1, ст. 117 п. 1, ст. 174 п. 3: «в размере 10 процентов»


def opv_withheld_from_gfss_payment(payment: float, kind: str = 'care') -> float:
    """СК ст. 76 п. 1 (потеря дохода при беременности и родах, усыновлении, выплата по уходу), ст. 117 п. 1 (потеря работы), ст. 174 п. 3 (утрата трудоспособности):
    из социальной выплаты удерживается ОПВ 10 процентов. kind: 'care' | 'job_loss' | 'disability' | 'maternity' (ставка одна). Пример: выплата 200 000 -> 20 000.
    Выплат ГФСС в популяции нет (статусы worker, inactive, ip_*), в нагрузку население не входит; функция задаёт правило и проверяется тестом."""
    if kind not in ('care', 'job_loss', 'disability', 'maternity'):
        raise ValueError(kind)
    return max(payment, 0.0) * GFSS_OPV_RATE


def care_opv_subsidy_allowed(opv_withheld: float, avg_monthly_income_so: float) -> bool:
    """СК ст. 87 п. 1, 3: ОПВ получателей выплаты по уходу субсидируются из бюджета (порядок задаёт уполномоченный орган), но если удержанные ОПВ превышают
    10 процентов среднемесячного дохода, учтённого как объект исчисления социальных отчислений, субсидии не производятся. Пример: доход 300 000, удержано 30 000:
    субсидия возможна; удержано 30 001: нет."""
    return opv_withheld <= GFSS_OPV_RATE * avg_monthly_income_so


# --- Е4-16 п. 9 (М-1): варианты с «неизвестно» (nk/core/tri.py) ---
def so_subject_3vl(category: str, age: float, sex: str, year: int = 2026, foreigner=None, permanent_resident=None, kandas=None, kfh_member=None,
                   reading: str = 'A', radiation_zone=None, children5=None):
    """Вариант so_subject с «неизвестно»: Соцкодекс ст. 243 ч. 1-3, ст. 207. В основной функции по умолчанию: не иностранец, постоянно проживает, не кандас,
    не член КФХ, не из зоны радиационного риска, не мать пяти и более детей. Здесь эти факты не подставляются: исход известен, только если он одинаков
    при всех значениях незаданных фактов (например, возраст не ниже пенсионного по ст. 207 п. 1: не подлежит при любом ответе)."""
    from nk.core.tri import by_cases3
    tf = (True, False)
    return by_cases3(so_subject, {'foreigner': tf, 'permanent_resident': tf, 'kandas': tf, 'kfh_member': tf, 'radiation_zone': tf, 'children5': tf},
                     category=category, age=age, sex=sex, year=year, foreigner=foreigner, permanent_resident=permanent_resident, kandas=kandas,
                     kfh_member=kfh_member, reading=reading, radiation_zone=radiation_zone, children5=children5)


def opv_exempt_3vl(age: float, sex: str, year: int = 2026, disability12_indefinite=None, military=None, service_pension=None, conscript=None,
                   disabled_opts_in=None):
    """Вариант opv_exempt с «неизвестно»: Соцкодекс ст. 248 п. 3 пп. 1)-4). В основной функции по умолчанию ни одного основания освобождения нет.
    Здесь основания не подставляются: установленное основание (например, пенсия за выслугу лет) или пенсионный возраст: True при любом остальном;
    все основания установлены как отсутствующие: False; иначе UNKNOWN."""
    from nk.core.tri import by_cases3
    tf = (True, False)
    return by_cases3(opv_exempt, {'disability12_indefinite': tf, 'military': tf, 'service_pension': tf, 'conscript': tf, 'disabled_opts_in': tf},
                     age=age, sex=sex, year=year, disability12_indefinite=disability12_indefinite, military=military, service_pension=service_pension,
                     conscript=conscript, disabled_opts_in=disabled_opts_in)


def opvr_exempt_3vl(age: float, sex: str, birth: date, year: int = 2026, disability12_indefinite=None, military=None, service_pension=None,
                    conscript=None, judge_pension=None):
    """Вариант opvr_exempt с «неизвестно»: Соцкодекс ст. 248 п. 6 пп. 1)-6). В основной функции по умолчанию оснований пп. 2)-5) нет. Здесь они не
    подставляются: родившийся до 1 января 1975 года или достигший пенсионного возраста: True при любом остальном; установленное основание: True;
    все основания установлены как отсутствующие: False; иначе UNKNOWN."""
    from nk.core.tri import by_cases3
    tf = (True, False)
    return by_cases3(opvr_exempt, {'disability12_indefinite': tf, 'military': tf, 'service_pension': tf, 'conscript': tf, 'judge_pension': tf},
                     age=age, sex=sex, birth=birth, year=year, disability12_indefinite=disability12_indefinite, military=military,
                     service_pension=service_pension, conscript=conscript, judge_pension=judge_pension)



def _f3(x):
    """Факт для М-1: None или UNKNOWN дают UNKNOWN, иначе как есть."""
    from nk.core.tri import UNKNOWN
    return UNKNOWN if x is None or x is UNKNOWN else x


def oppv_exempt_3vl(age: float, sex: str, year: int = 2026, military=None, service_pension=None, conscript=None):
    """Вариант oppv_exempt с «неизвестно» (М-1 часть 32): Соцкодекс ст. 248 п. 5: ОППВ не платятся за достигших пенсионного возраста (ст. 207 п. 1),
    военнослужащих (кроме срочной службы) и приравненных, получателей пенсий за выслугу лет. Статус военного, срочная служба и пенсия за выслугу
    по умолчанию больше не «нет»: True, False, None или UNKNOWN. Пенсионный возраст достигнут: True при любых остальных фактах.
    Пример: мужчина 45 лет, факты не заданы: UNKNOWN; мужчина 63 лет: True."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: oppv_exempt(age, sex, year, **kw), {n: (True, False) for n in ('military', 'service_pension', 'conscript')},
                     military=_f3(military), service_pension=_f3(service_pension), conscript=_f3(conscript))


def oppv_3vl(income: float, harmful_work=None, age_exempt=None, p: Params = P, limits: str = 'A'):
    """Вариант oppv с «неизвестно» (М-1 часть 32): Соцкодекс ст. 250 п. 1-2, ст. 248 п. 5: 5% дохода за работника на вредных условиях труда,
    освобождённые по ст. 248 п. 5 не платят. Вредные условия и освобождение по умолчанию больше не подставляются: True, False, None или UNKNOWN
    (limits остаётся переключателем развилки Р-15). Установлено «не вредные условия» или «освобождён»: 0 при любом другом факте; нулевой доход
    в варианте A: 0. Пример: доход 1 000 000, вредные условия, освобождение не задано: UNKNOWN (50 000 или 0)."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: oppv(income, p=p, limits=limits, **kw), {'harmful_work': (True, False), 'age_exempt': (True, False)},
                     harmful_work=_f3(harmful_work), age_exempt=_f3(age_exempt))


def osms_ip_3vl(p: Params = P, suspended=None):
    """Вариант osms_ip с «неизвестно» (М-1 часть 32): закон об ОСМС ст. 28 п. 3, 5 (взносы ИП 5% от 1,4 МЗП) и п. 6 (приостановивший представление
    отчётности платит от 1 МЗП). Приостановление по умолчанию больше не «нет»: True, False, None или UNKNOWN. Не задано: UNKNOWN (5 950 или 4 250 тг
    при МЗП 85 000)."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: osms_ip(p, **kw), {'suspended': (True, False)}, suspended=_f3(suspended))


def osms_payer_foreigner_3vl(permanent_resident=None, kandas=None):
    """Вариант osms_payer_foreigner с «неизвестно» (М-1 часть 32): закон об ОСМС ст. 14 п. 2, последняя часть: иностранец или лицо без гражданства
    плательщик взносов, только если постоянно проживает в РК или является кандасом. Оба факта True, False, None или UNKNOWN; статус кандаса по умолчанию
    больше не «нет». Один из фактов «да»: True при любом другом. Пример: не проживает постоянно, статус кандаса не задан: UNKNOWN."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: osms_payer_foreigner(**kw), {'permanent_resident': (True, False), 'kandas': (True, False)},
                     permanent_resident=_f3(permanent_resident), kandas=_f3(kandas))


from nk.core.tri import UNKNOWN as _UNKNOWN  # noqa: E402

ART26_SUBPOINTS = ART26_VALID   # закон об ОСМС ст. 26 п. 1: действующие подпункты (2) и 14) исключены, 6-1) есть)


def osms_exempt_3vl(category: str, side: str = 'employee', art26_subpoint=_UNKNOWN, reserve_training_order=None):
    """Вариант osms_exempt с «неизвестно» (М-1 часть 80): закон об ОСМС ст. 28 п. 7 (взносы работника) и ст. 27 п. 3 (отчисления работодателя).
    reserve_training_order (военнослужащему в резерве издан приказ о прибытии на занятия): True, False, None или UNKNOWN, по умолчанию не «нет».
    art26_subpoint: номер подпункта ст. 26 п. 1; None по-прежнему значит «подпункта ст. 26 п. 1 нет» (например, лицо ст. 26-1), а «подпункт
    не установлен» это UNKNOWN (по умолчанию): тогда перебираются None и действующие подпункты (ART26_VALID).
    Работник категории, за которую платит государство (работающий, прочие факты по умолчанию osms_exempt), освобождён при всех подпунктах, кроме
    пп. 3), 4), 6), 6-1), 10), 15) (только неработающие); работодатель только по пп. 1), 5), 7), 11), 12), 13).
    Пример: military, приказ не задан: UNKNOWN; state_paid_category, employer, подпункт не установлен: UNKNOWN; тот же работник (employee): тоже UNKNOWN (пп. 3) и др. только для неработающих)."""
    subs = (None,) + ART26_SUBPOINTS if art26_subpoint is _UNKNOWN else (art26_subpoint,)
    orders = (True, False) if reserve_training_order is None or reserve_training_order is _UNKNOWN else (bool(reserve_training_order),)
    outs = {osms_exempt(category, side, s, o) for s in subs for o in orders}
    return outs.pop() if len(outs) == 1 else _UNKNOWN


def so_payment_base_3vl(amount: float, not_income_for_tax=None, category=None, helper_for_disabled_group1=None):
    """Вариант so_payment_base с «неизвестно» (М-1 часть 80, Соцкодекс ст. 245 п. 7): категория получателя по умолчанию больше не 'worker', а признак
    помощника лица с инвалидностью первой группы не «нет»: каждый из трёх фактов (не доход для налогообложения, категория, признак помощника)
    задаётся значением, None или UNKNOWN. Исход известен, когда все доопределения дают одну сумму: доход для налогообложения есть (amount при любой
    категории); категория 'unified_payment' или 'self_employed' (amount); нулевая сумма.
    Пример: 1 000 000 тг, не доход для налогообложения, категория не задана: UNKNOWN (0 или 1 000 000)."""
    from nk.core.tri import by_cases3
    return by_cases3(lambda **kw: so_payment_base(amount, **kw),
                     {'not_income_for_tax': (True, False), 'category': ('worker', 'unified_payment', 'self_employed', 'helper'),
                      'helper_for_disabled_group1': (True, False)},
                     not_income_for_tax=_f3(not_income_for_tax), category=_f3(category), helper_for_disabled_group1=_f3(helper_for_disabled_group1))
