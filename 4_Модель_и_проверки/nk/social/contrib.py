"""Соцплатежи за работника и ИП на 2026 год: ОПВ, ОПВР, социальные отчисления (Соцкодекс), взносы и отчисления ОСМС,
социальный налог (НК раздел 9). МЗП 85 000, МРП 4325 (закон о бюджете, ст. 7)."""
from dataclasses import dataclass
from datetime import date
from nk.ipn.params import Params
from nk.core.tri import UNKNOWN
from nk.ipn.worker import opv, vosms

P = Params()


def clamp(x, lo, hi):
    return max(lo, min(x, hi))


OPVR_PAYEE_KINDS = ('worker', 'self_employed', 'platform', 'gph')


def opvr(gross: float, p: Params = P, year: int = 2026, payee_kind: str = 'worker', age: float | None = None, sex: str = 'm',
         birth: date | None = None, disability12_indefinite: bool = False, military: bool = False, service_pension: bool = False,
         judge_pension: bool = False, agent_exempt: bool = False, opvr_self_reading: str | None = None) -> float:
    """ОПВ работодателя. Соцкодекс ст. 251 п. 1, п. 2: ставка по году (3,5% в 2026, 4,5% в 2027, 5% с 2028; opvr_rate), доход не менее 1 МЗП
    и не более 50 МЗП.
    payee_kind: 'worker' (по умолчанию: работник, лицо на иной оплачиваемой работе); 'self_employed' (ст. 101-1 п. 5) и 'platform' (ст. 102-1 п. 4): 1 % от дохода
    месяца без минимума (ст. 251 п. 2 не применяется), не более порога режима 300 МРП (НК ст. 718 п. 2 пп. 3)); 'gph': ОПВР нет (ст. 248 п. 6 ч. 1 называет только
    работников и лиц на иной оплачиваемой работе). Освобождение агента (ст. 248 п. 6 ч. 3 пп. 1)-6), nk/social/rules.py::opvr_exempt): age и sex (пенсионный возраст),
    birth (до 01.01.1975), disability12_indefinite, military, service_pension, judge_pension; age=None и birth=None: не заданы, освобождения по ним нет.
    agent_exempt (по умолчанию False, прежний результат): факт освобождения агента по ст. 248 п. 6 ч. 3 (sources/social/st_0248.txt строки 26-32), известный
    вызывающему помимо названных признаков; передаётся в nk/social/rules.py::opvr_rate (ставка 0) вместе с результатом opvr_exempt.
    opvr_self_reading (развилка Р-38, I11a; было без переключателя, по варианту Б): применяется ли освобождение ст. 248 п. 6 ч. 3 к самозанятому
    (payee_kind='self_employed'), платящему за себя; None: константа nk.social.rules.OPVR_SELF_READING ('B': применяется, самозанятый агент по
    ст. 1 пп. 119)); 'A': не применяется, ставка 1 % всегда. К 'platform' (Оператор платит за исполнителей) не относится.
    Пример: 500 000: 17 500; работник 1970 года рождения 0; самозанятый с дохода 50 000: 500; самозанятый 1970 года 0 (Б) или 500 (А); agent_exempt=True: 0."""
    from nk.social.rules import opvr_rate, opvr_exempt, OPVR_SELF_READING, OPVR_SELF_READINGS
    if payee_kind not in OPVR_PAYEE_KINDS:
        raise ValueError(f'payee_kind={payee_kind!r}: допустимо {OPVR_PAYEE_KINDS}')
    reading = OPVR_SELF_READING if opvr_self_reading is None else opvr_self_reading
    if reading not in OPVR_SELF_READINGS:
        raise ValueError(f'opvr_self_reading={opvr_self_reading!r}: допустимо {OPVR_SELF_READINGS} (Р-38)')
    if payee_kind == 'gph':
        return 0.0
    exempt = agent_exempt or opvr_exempt(-1.0 if age is None else age, sex, date.max if birth is None else birth, year, disability12_indefinite,
                                         military, service_pension, False, judge_pension)      # Соцкодекс ст. 248 п. 6 ч. 3: ставка 0 в opvr_rate
    if payee_kind == 'self_employed' and reading == 'A':
        exempt = False                                   # Р-38 вариант А: освобождение агента к самозанятому не применяется
    if payee_kind in ('self_employed', 'platform'):
        return opvr_rate(year, payee_kind, exempt) * min(max(gross, 0.0), 300 * p.mrp)
    return opvr_rate(year, 'agent', exempt) * clamp(gross, p.mzp, 50 * p.mzp)


def social_contrib(gross: float, p: Params = P, payer_kind: str = 'worker', zero_reading: str = 'A', reductions_400_other: float = 0.0,
                   reductions_429: dict | None = None, year: int = 2026, age: float | None = None, sex: str = 'm', not_income: float = 0.0) -> float:
    """Социальные отчисления за работника. Соцкодекс ст. 244 п. 1 (5%), ст. 245 п. 1: объект = доход - ОПВ (при отсутствии
    исключений ст. 400), не менее 1 МЗП и не более 7 МЗП в месяц.
    payer_kind: 'worker' (по умолчанию); 'self_employed' (Соцкодекс ст. 243 пп. 7), ст. 101-1 п. 3) и 'platform' (пп. 8), ст. 102-1 п. 2): 1 % от дохода месяца, не более 7 МЗП
    и порога режима 300 МРП, минимума нет (ст. 245 п. 1 ч. 5). zero_reading (развилка Р-36, как у employer_cost): 'A' минимум 1 МЗП и при нуле, 'B' нет начисленного
    дохода: объекта нет, 0. reductions_400_other, reductions_429: уменьшения ст. 400 п. 1 НК, кроме ст. 429 пп. 1), 2), 3), 7) (so_object_worker); not_income: выплаты,
    не являющиеся доходом физического лица (Соцкодекс ст. 245 п. 7), из объекта. year: ставка 3,5 % до 2025 года, 5 % с 01.01.2025 (ст. 244 п. 1). age, sex: достигший
    возраста ст. 207 соцстрахованию не подлежит (ст. 243 ч. 2, rules.so_subject), 0; age=None: не задан.
    Пример: 400 000: 5 % x 360 000 = 18 000; страховая премия ст. 429 пп. 9) 20 000: 17 000; платформа 4 000; 2024 год 12 600."""
    from nk.social.rules import so_subject, SELF_EMPLOYED_RATE
    if payer_kind not in ('worker', 'self_employed', 'platform'):
        raise ValueError(f"payer_kind={payer_kind!r}: допустимо 'worker', 'self_employed', 'platform'")
    if zero_reading not in ('A', 'B'):
        raise ValueError(f"zero_reading={zero_reading!r}: допустимо 'A', 'B' (развилка Р-36)")
    if age is not None and not so_subject(payer_kind, age, sex, year):          # Соцкодекс ст. 243 ч. 2
        return 0.0
    if payer_kind != 'worker':                                                  # ст. 101-1 п. 3, ст. 102-1 п. 2, ст. 245 п. 1 ч. 5
        return SELF_EMPLOYED_RATE * min(max(gross, 0.0), 7 * p.mzp, 300 * p.mrp)
    if zero_reading == 'B' and gross <= 0:
        return 0.0
    rate = 0.035 if year < 2025 else 0.05                                       # ст. 244 п. 1
    return rate * so_object_worker(gross, reductions_400_other + not_income, reductions_429, p, year)


OSMS_EMPLOYER_RATE = ((2022, 0.03), (2020, 0.02), (2018, 0.015), (2017, 0.01))   # закон об ОСМС ст. 27 п. 1 (с 01.07.2017 1 %)


def osms_employer(gross: float, p: Params = P, year: int = 2026, already_accrued: float = 0.0, unified: bool = False, unified_variant: str | None = None,
                  reductions_400_other: float = 0.0, reductions_429: dict | None = None, not_income: float = 0.0, category: str | None = None,
                  art26_subpoint: int | None = None, reserve_training_order: bool = False, month: int | None = None) -> float:
    """Отчисления работодателя на ОСМС. Закон об ОСМС ст. 27 п. 1 (3% с 01.01.2022), п. 2-2: доход не более 40 МЗП.
    year: ставка по ст. 27 п. 1 (1 % с 01.07.2017, 1,5 % с 2018, 2 % с 2020, 3 % с 2022). already_accrued: объект, уже начисленный тому же работнику
    в этом месяце (п. 2-2: «по сумме всех видов начисленных доходов работника»): предел 40 МЗП на сумму. unified: работодатель на едином платеже
    (п. 1-1: доля 12,1 % ставки ЕП 24,8 % в 2026), считается nk/regimes/core.py::unified_payment, потолок внутри ЕП по развилке Р-11 / Р3.3-1
    (unified_variant: 'A' без потолков, 'B' и 'C' потолок 40 МЗП). reductions_400_other, reductions_429, not_income: объект по ст. 29 п. 1 и п. 4 (ст. 27 п. 2;
    osms_object_worker): доход минус уменьшения ст. 400 п. 1 (кроме ст. 429 пп. 2), 4)) и выплаты, не являющиеся доходом. category, art26_subpoint,
    reserve_training_order: освобождение работодателя (ст. 27 п. 3, nk/social/rules.py::osms_exempt): 'military', 'special_services', 'law_enforcement',
    'civil_protection', 'state_paid_category' (лица ст. 26 п. 1 пп. 1), 5), 7), 11), 12), 13)); None: не освобождён.
    month (I11a): месяц начисления; нужен только для 2017 года: ст. 27 п. 1 (sources/osms/st_0027.txt:3) «с 1 июля 2017 года – 1 процента»: за январь-июнь
    2017 ставки нет, 0; 2017 год без month: ValueError (было 1 % за любой месяц 2017 года). Другие годы month не меняет.
    Пример: 500 000: 15 000; 2021 год 10 000; два начисления по 3 500 000 за месяц: 102 000 на сумму; ЕП 4 000 000: 120 032."""
    from nk.social.rules import osms_exempt, OSMS_EXEMPT
    if category is not None:
        if category not in OSMS_EXEMPT:
            raise ValueError(f'category={category!r}: допустимо None или {sorted(OSMS_EXEMPT)}')
        if osms_exempt(category, 'employer', art26_subpoint, reserve_training_order):     # ст. 27 п. 3
            return 0.0
    if unified:                                                                            # ст. 27 п. 1-1
        from nk.regimes.core import unified_payment
        return unified_payment(gross, year, variant=unified_variant, mzp=p.mzp)['parts']['oosms']
    if year == 2017:                                                                       # ст. 27 п. 1: «с 1 июля 2017 года»
        if month is None or not 1 <= month <= 12:
            raise ValueError('year=2017: укажите month (1-12): ставка 1 % действует с 01.07.2017 (закон об ОСМС ст. 27 п. 1)')
        if month < 7:
            return 0.0
    rate = next((r for y, r in OSMS_EMPLOYER_RATE if year >= y), None)
    if rate is None:
        raise ValueError(f'year={year}: отчисления ОСМС с 01.07.2017 (ст. 27 п. 1)')
    obj = osms_object_worker(gross, reductions_400_other + not_income, reductions_429, year)        # ст. 27 п. 2, ст. 29 п. 1, 4
    cap = 40 * p.mzp
    return rate * (min(already_accrued + obj, cap) - min(already_accrued, cap))                      # ст. 27 п. 2-2


SN_EMPLOYER_KINDS = ('legal_resident', 'nonresident_pe', 'nonresident_branch', 'ip', 'private_practice', 'farm',
                     'self_employed_regime', 'simplified_regime', 'farm_regime', 'disabled_specialized_org')


def social_tax(gross: float, p: Params = P, new_or_dismissed_month: bool = False, min_object: str = 'B', foreign_personnel: bool = False,
               no_opv: bool = False, no_vosms: bool = False, reductions_429: dict | None = None, citizen: bool = True, year: int = 2026,
               exempt_681_12: float = 0.0, employer_kind: str = 'legal_resident', agri: bool = False) -> float:
    """Социальный налог. НК ст. 556 п. 1-3, ст. 557 п. 1: 6% от (доход - ОПВ - ВОСМС), при объекте от 1 тг до 14 МРП
    считается от 14 МРП (кроме месяца найма и увольнения). Развилка Р-19 (min_object): 'B' (по умолчанию, прежнее поведение): с 14 МРП
    сравнивается объект после вычета ОПВ и ВОСМС; 'A': объект п. 1 до исключений п. 2 (доход gross), база после исключений; другое значение: ValueError.
    Признаки (по умолчанию прежнее поведение):
    foreign_personnel: иностранный персонал ст. 226 п. 2 пп. 2) (ст. 556 п. 1 пп. 2)): ОПВ и ВОСМС агент не удерживает, исключать нечего, объект весь доход;
    no_opv, no_vosms: работник освобождён от ОПВ (Соцкодекс ст. 248 п. 3) или от взносов ОСМС (закон об ОСМС ст. 28 п. 7): исключения п. 2 пп. 1), 2) нет;
    reductions_429 {подпункт ст. 429: сумма}: исключение ст. 556 п. 2 пп. 3), кроме пп. 2) и пп. 3) у граждан РК (citizen; абзац третий до 01.01.2029, ст. 848 п. 2 пп. 3));
    exempt_681_12: доходы ст. 681 пп. 12) (п. 2 пп. 4));
    employer_kind: вид плательщика (НК ст. 555): не плательщики п. 2 ('self_employed_regime', 'simplified_regime', 'farm_regime', 'disabled_specialized_org'): 0;
    ИП и ЧП ('ip', 'private_practice'; п. 1 ч. 2 ст. 556 объект п. 1 к ним не применяется, п. 4: объект численность работников): 1 МРП за работника (ст. 557 п. 3),
    работник без начисленного дохода (gross 0) не объект (ст. 556 п. 4 пп. 3)); 'farm' (КФХ на общем режиме): при agri 0,3 МРП (ст. 557 п. 4), иначе 1 МРП;
    agri: деятельность ст. 557 п. 2 (производство и переработка сельхозпродукции собственного производства): ставка 1,8 %.
    Пример: 300 000: 6 % x (300 000 - 30 000 - 6 000) = 15 840; иностранный персонал 18 000; работодатель-ИП 4 325; сельхоз 4 752."""
    from nk.social import sn as S
    if min_object not in ('A', 'B'):
        raise ValueError(f"min_object={min_object!r}: допустимо 'A', 'B' (развилка Р-19)")
    if employer_kind not in SN_EMPLOYER_KINDS:
        raise ValueError(f'employer_kind={employer_kind!r}: допустимо {SN_EMPLOYER_KINDS}')
    if employer_kind != 'farm' and not S.is_payer(employer_kind):            # НК ст. 555 п. 2
        return 0.0
    if employer_kind in ('ip', 'private_practice', 'farm'):                   # НК ст. 556 п. 1 ч. 2, п. 4; ст. 557 п. 3, 4
        return S.sn_ip(employees_with_income=1 if gross > 0 else 0, self_has_income=False, farm_agri=(employer_kind == 'farm' and agri), p=p)
    opv_amt = 0.0 if (foreign_personnel or no_opv) else opv(gross, p)
    vosms_amt = 0.0 if (foreign_personnel or no_vosms) else vosms(gross, p)
    not_reduced = SN_429_NOT_REDUCED if citizen else SN_429_NOT_REDUCED - {3}
    base = S.object_employer(gross, opv_amt, vosms_amt, _reduction_429(reductions_429, not_reduced, year), exempt_681_12,
                             new_or_dismissed_month, p, min_object)
    return S.sn_employer(base, agri)


def social_tax_3vl(gross: float, new_or_dismissed_month=UNKNOWN, p: Params = P, min_object: str = 'B'):
    """Вариант social_tax с «неизвестно» (М-1, НК ст. 557 п. 1): признак месяца найма или увольнения важен только когда объект от 1 тг до 14 МРП
    (тогда при «да» база фактическая, при «нет» 14 МРП); вне этого диапазона результат известен при любом значении признака.
    Пример: доход 200 000 (объект после ОПВ и ВОСМС выше 14 МРП = 60 550): признак не нужен; доход 50 000: признак не задан, результат UNKNOWN."""
    base = gross - opv(gross, p) - vosms(gross, p)
    compared = gross if min_object == 'A' else base
    if not (0 < compared <= 14 * p.mrp):
        return 0.06 * max(base, 0.0)
    if new_or_dismissed_month is UNKNOWN or new_or_dismissed_month is None:
        return UNKNOWN
    return social_tax(gross, p, bool(new_or_dismissed_month), min_object)


def ip_self_contrib_3vl(income_declared: float, p: Params = P, base_mode: str = 'full', tax_income_month: float | None = None, opv_min_mzp=UNKNOWN,
                        opv_cap_text: str = 'rus') -> dict:
    """Вариант ip_self_contrib с «неизвестно» (М-1, Соцкодекс ст. 249 п. 1 пп. 2) ч. 4): право платить ОПВ с 1 МЗП, когда база ниже 1 МЗП, не задано:
    'opv' получает UNKNOWN только при базе ниже 1 МЗП (выше минимума право ничего не меняет); СО, ОСМС и соцналог не зависят от этого признака.
    Пример: доход 50 000, право не задано: ОПВ UNKNOWN (8 500 или 5 000), СО 4 250; доход 200 000: ОПВ 20 000."""
    if opv_min_mzp is UNKNOWN or opv_min_mzp is None:
        r = ip_self_contrib(income_declared, p, base_mode, tax_income_month, True, opv_cap_text)
        low = ip_self_contrib(income_declared, p, base_mode, tax_income_month, False, opv_cap_text)
        if r['opv'] != low['opv']:
            r['opv'] = UNKNOWN
        return r
    return ip_self_contrib(income_declared, p, base_mode, tax_income_month, bool(opv_min_mzp), opv_cap_text)


@dataclass
class EmployerCost:
    gross: float
    opvr: float
    so: float
    osms: float
    sn: float

    @property
    def total(self):
        return self.opvr + self.so + self.osms + self.sn

    @property
    def rate(self):
        return self.total / self.gross if self.gross else 0.0


def employer_cost(gross: float, p: Params = P, new_or_dismissed_month: bool = False, zero_reading: str = 'A', year: int = 2026,
                  payee_kind: str = 'worker', age: float | None = None, sex: str = 'm', birth: date | None = None,
                  disability12_indefinite: bool = False, disabled_opts_in: bool = False, military: bool = False, service_pension: bool = False,
                  judge_pension: bool = False, osms_category: str | None = None, art26_subpoint: int | None = None,
                  reserve_training_order: bool = False, reductions_400_other: float = 0.0, reductions_429: dict | None = None,
                  not_income: float = 0.0, citizen: bool = True, exempt_681_12: float = 0.0, employer_kind: str = 'legal_resident',
                  agri: bool = False, min_object: str = 'B', opvr_self_reading: str | None = None) -> EmployerCost:
    """Платежи работодателя за работника за месяц: ОПВР (Соцкодекс ст. 251), СО (ст. 244, 245 п. 1), ООСМС (Закон об ОСМС ст. 27), СН (НК ст. 556, 557).
    Развилка Р-36 (месяц без начисленного дохода, gross = 0; сверка с независимым расчётом зарплатных налогов, 10.12.2026). Соцкодекс ст. 245 п. 1 ч. 4
    (sources/social/st_0245.txt строка 10): «В случае если объект исчисления социальных отчислений от одного плательщика за календарный месяц составляет менее минимального
    размера заработной платы, ... то социальные отчисления исчисляются, уплачиваются исходя из минимального размера заработной платы.»; ст. 251 п. 2 ч. 2
    (sources/social/st_0251.txt строка 9): «ежемесячный доход, принимаемый для исчисления обязательных пенсионных взносов работодателя, должен быть не менее минимального
    размера заработной платы». zero_reading='A' (по умолчанию, прежнее поведение): минимум 1 МЗП применяется и к нулю: ОПВР 2 975, СО 4 250 в месяц без начислений.
    zero_reading='B': нет начисленного дохода: нет расходов работодателя в виде дохода работника, объекта нет, ОПВР и СО 0. ООСМС и СН при нуле равны 0 в обоих вариантах
    (НК ст. 556 п. 3: минимум 14 МРП только при объекте «от одного теңге»).
    Признаки (пачка p36; по умолчанию прежнее поведение) передаются в opvr, social_contrib, osms_employer, social_tax:
    year: ставка ОПВР (Соцкодекс ст. 251 п. 1), СО и ООСМС по году. payee_kind: 'worker'; 'self_employed' (ст. 101-1) и 'platform' (ст. 102-1): ОПВР и СО 1 % без
    минимума (ст. 251 п. 2, ст. 245 п. 1 ч. 5 не применяются); ООСМС и СН 0 (отчисления ОСМС ст. 27 и СН ст. 556 п. 1 считаются только с доходов работника).
    age, sex, birth, disability12_indefinite, disabled_opts_in, military, service_pension, judge_pension: освобождения от ОПВР (ст. 248 п. 6), от ОПВ работника
    (ст. 248 п. 3: тогда в СН нечего исключать по ст. 556 п. 2 пп. 1)), СО по возрасту ст. 207 (ст. 243 ч. 2). osms_category, art26_subpoint, reserve_training_order:
    освобождение работодателя от ООСМС (ОСМС ст. 27 п. 3) и работника от ВОСМС (ст. 28 п. 7; тогда в СН нечего исключать по ст. 556 п. 2 пп. 2)).
    reductions_400_other, reductions_429, not_income: объекты СО (ст. 245 п. 1, 7) и ООСМС (ст. 29 п. 1, 4); reductions_429, citizen, exempt_681_12 также в СН
    (НК ст. 556 п. 2 пп. 3), 4)). employer_kind, agri, min_object: вид плательщика СН, ставка 1,8 %, развилка Р-19 (social_tax).
    opvr_self_reading: развилка Р-38 для payee_kind='self_employed' (передаётся в opvr; None: константа nk.social.rules.OPVR_SELF_READING, I11a)."""
    if zero_reading not in ('A', 'B'):
        raise ValueError(zero_reading)
    if payee_kind not in ('worker', 'self_employed', 'platform'):
        raise ValueError(f"payee_kind={payee_kind!r}: допустимо 'worker', 'self_employed', 'platform'")
    from nk.social.rules import opv_exempt, osms_exempt
    a = -1.0 if age is None else age
    no_opv = opv_exempt(a, sex, year, disability12_indefinite, military, service_pension, False, disabled_opts_in)
    no_vosms = osms_category is not None and osms_exempt(osms_category, 'employee', art26_subpoint, reserve_training_order)
    if payee_kind != 'worker':
        osms_c, sn_c = 0.0, 0.0
    else:
        osms_c = osms_employer(gross, p, year, reductions_400_other=reductions_400_other, reductions_429=reductions_429, not_income=not_income,
                               category=osms_category, art26_subpoint=art26_subpoint, reserve_training_order=reserve_training_order)
        sn_c = social_tax(gross, p, new_or_dismissed_month, min_object, no_opv=no_opv, no_vosms=no_vosms, reductions_429=reductions_429,
                          citizen=citizen, year=year, exempt_681_12=exempt_681_12, employer_kind=employer_kind, agri=agri)
    if zero_reading == 'B' and gross <= 0:
        return EmployerCost(gross, 0.0, 0.0, osms_c, sn_c)
    return EmployerCost(gross,
                        opvr(gross, p, year, payee_kind, age, sex, birth, disability12_indefinite, military, service_pension, judge_pension,
                             opvr_self_reading=opvr_self_reading),
                        social_contrib(gross, p, payee_kind, 'A', reductions_400_other, reductions_429, year, age, sex, not_income),
                        osms_c, sn_c)


def ip_self_contrib(income_declared: float, p: Params = P, base_mode: str = 'full', tax_income_month: float | None = None, opv_min_mzp: bool = True, opv_cap_text: str = 'rus',
                    so_zero_reading: str = 'A', received_month: float | None = None, opv_excluded_income: float = 0.0, so_excluded_income: float = 0.0,
                    age: float | None = None, sex: str = 'm', year: int = 2026, disability12_indefinite: bool = False, disabled_opts_in: bool = False,
                    military: bool = False, service_pension: bool = False, osms_payer: str = 'ip', employees_with_income: int = 0,
                    farm_agri: bool = False, suspended: bool = False, sn_payer: bool = True) -> dict:
    """Взносы ИП за себя за месяц на общем режиме. ОПВ: 10% дохода от 1 до 50 МЗП (Соцкодекс ст. 249 п. 1 пп. 2));
    социальные отчисления: 5% дохода от 1 до 7 МЗП (ст. 244, 245 п. 2); взносы ОСМС: 5% от 1,4 МЗП (ОСМС ст. 28 п. 3, объект);
    социальный налог за себя 2 МРП (НК ст. 557 п. 3).
    Развилка Р-7 (база определяется самим ИП): base_mode='full' (прежнее поведение): весь доход в пределах
    потолков; base_mode='min': ИП заявляет минимум 1 МЗП (ст. 249 п. 1 пп. 2) абз. 3, ст. 245 п. 2).
    tax_income_month (В-9, развилка Р-26): доход для целей налогообложения в месячном выражении (годовой / 12; вариант А): заявленная база не больше него (но не меньше 1 МЗП).
    Пример: ИП на упрощёнке, доход для налогообложения 3 600 000 в год (300 000 в месяц), заявил 1 000 000: ОПВ 30 000, СО 15 000 (в коде без потолка: 100 000 и 29 750).
    opv_min_mzp (А-122, Соцкодекс ст. 249 п. 1 пп. 2) ч. 4): при доходе меньше 1 МЗП ИП «вправе уплачивать» ОПВ с 1 МЗП, то есть минимум для ОПВ право, не обязанность.
    True (по умолчанию, прежнее поведение): ИП этим правом пользуется, база ОПВ не меньше 1 МЗП; False: ОПВ с фактического дохода без минимума.
    opv_cap_text (Р3.4-5, Н3.4-17): 'rus' (по умолчанию) предел 50 МЗП для ОПВ по русскому тексту ст. 249 п. 1 пп. 2); 'kaz': в казахском тексте пп. 2) предела нет (он есть в пп. 1), 3)), ОПВ с дохода без верхней границы.
    Пример: доход 10 000 000 в месяц: 'rus' ОПВ 425 000 (50 x 85 000 = 4 250 000), 'kaz' 1 000 000.
    Для СО минимум обязателен всегда (ст. 245 п. 2 ч. 3 «уплачивают»). Пример: доход 50 000: ОПВ 8 500 (True) или 5 000 (False), СО 4 250 в обоих случаях.
    so_zero_reading (развилка Р-37, К-5.2; Соцкодекс ст. 245 п. 2): СО при нулевой базе. 'A' (по умолчанию, прежнее поведение): ноль это «менее минимального размера
    заработной платы», СО 5 % от 1 МЗП = 4 250 в месяц. 'B' (широкое прочтение Б, «нулевая база»): объект это «сумма получаемого дохода», база после ограничения
    «не более дохода, определяемого для целей налогообложения» равна нулю: объекта нет, СО 0. 'B_month' (узкое прочтение Б, «не было дохода в месяце»): СО 0 только
    если дохода в месяце не было (received_month, по умолчанию income_declared, не больше нуля); есть доход, а база обнулена ограничением: СО 4 250, как в А.
    ОПВ, ОСМС и соцналог переключатель не меняет. Пример: доход 300 000, доход для налогообложения 0 (убыток): 'A' и 'B_month' СО 4 250, 'B' 0; доход 0: 'B' и 'B_month' 0.
    Признаки (пачка p36; по умолчанию прежнее поведение, кроме соцналога ИП без дохода в месяце):
    opv_excluded_income, so_excluded_income: доходы, с которых ОПВ (Соцкодекс ст. 249 п. 1 пп. 2) ч. 2) или СО (ст. 245 п. 2 ч. 1) не уплачиваются: вычитаются из базы.
    age, sex, year, disability12_indefinite, disabled_opts_in, military, service_pension: освобождение от ОПВ (ст. 248 п. 3 пп. 1)-4), nk/social/rules.py::opv_exempt);
    достигший возраста ст. 207 не подлежит соцстрахованию (ст. 243 ч. 2, rules.so_subject): СО 0. age=None: возраст не задан, освобождения по возрасту нет.
    osms_payer (закон об ОСМС ст. 28): 'ip' (п. 3 ч. 1, п. 5 ч. 2: 5 % от 1,4 МЗП), 'suspended' (приостановивший или бездействующий ИП, самостоятельный плательщик:
    п. 4, п. 6: 5 % от 1 МЗП), 'self_employed' (ст. 14 п. 2 пп. 3-1), п. 3 ч. 2, п. 5 ч. 3: 1 % от дохода месяца, не более 20 МЗП по п. 5-2).
    Соцналог (НК ст. 556 п. 4, ст. 557 п. 3-4, nk/social/sn.py::sn_ip): за себя 2 МРП и 1 МРП за каждого работника с доходом (employees_with_income), КФХ по
    сельхоздеятельности (farm_agri) 0,6 и 0,3 МРП; сам ИП не объект при приостановлении отчётности (suspended) и если не получал доход в месяце
    (received_month, по умолчанию income_declared, не больше нуля; налоговый период месяц, ст. 561 п. 1); sn_payer=False: спецрежим (ст. 555 п. 2 пп. 1)), СН 0."""
    if base_mode not in ('full', 'min'):
        raise ValueError(base_mode)
    inc = p.mzp if base_mode == 'min' else income_declared
    if tax_income_month is not None:                     # Соцкодекс ст. 245 п. 2, ст. 249 п. 1 пп. 2): «но не более дохода, определяемого для целей налогообложения»
        inc = min(inc, tax_income_month)                  # (ниже 1 МЗП база всё равно поднимается до 1 МЗП: ст. 245 п. 2 ч. 3)
    if opv_cap_text not in ('rus', 'kaz'):
        raise ValueError(opv_cap_text)
    if so_zero_reading not in ('A', 'B', 'B_month'):
        raise ValueError(so_zero_reading)
    if osms_payer not in ('ip', 'suspended', 'self_employed'):
        raise ValueError(f"osms_payer={osms_payer!r}: допустимо 'ip', 'suspended', 'self_employed'")
    from nk.social import rules as R, sn as S
    inc_opv = inc - opv_excluded_income                  # Соцкодекс ст. 249 п. 1 пп. 2) ч. 2: «за исключением доходов, с которых не уплачиваются» ОПВ
    inc_so = inc - so_excluded_income                    # ст. 245 п. 2 ч. 1: «за исключением доходов, с которых не уплачиваются социальные отчисления»
    d = clamp(inc_opv, p.mzp if opv_min_mzp else 0.0, 50 * p.mzp) if opv_cap_text == 'rus' else max(inc_opv, p.mzp if opv_min_mzp else 0.0)
    received = income_declared if received_month is None else received_month
    no_so = (so_zero_reading == 'B' and inc <= 0) or \
        (so_zero_reading == 'B_month' and received <= 0)   # Р-37: вариант Б, широкое и узкое прочтение
    a = -1.0 if age is None else age
    if R.opv_exempt(a, sex, year, disability12_indefinite, military, service_pension, False, disabled_opts_in):   # ст. 248 п. 3
        d = 0.0
    if not R.so_subject('ip', a, sex, year):            # ст. 243 ч. 2
        no_so = True
    if osms_payer == 'self_employed':
        osms_c = R.SELF_EMPLOYED_RATE * min(max(income_declared, 0.0), 20 * p.mzp)   # ОСМС ст. 28 п. 3 ч. 2, п. 5 ч. 3, п. 5-2
    else:
        osms_c = R.osms_ip(p, suspended=(osms_payer == 'suspended'))              # ОСМС ст. 28 п. 3, 4, 5, 6
    sn_c = S.sn_ip(employees_with_income, received > 0, farm_agri, suspended, p) if sn_payer else 0.0   # НК ст. 555 п. 2, ст. 556 п. 4, ст. 557 п. 3-4
    return {
        'opv': 0.10 * d,
        'so': 0.0 if no_so else 0.05 * clamp(inc_so, p.mzp, 7 * p.mzp),
        'osms': osms_c,
        'sn': sn_c,
    }


# --- объект исчисления для работника: перечни исключений ст. 429 (А-58) ---
# Подпункты ст. 429 НК, доходы по которым НЕ уменьшают объект (остаются в объекте):
OSMS_429_NOT_REDUCED = frozenset({2, 4})          # Закон об ОСМС ст. 29 п. 1
SO_429_NOT_REDUCED = frozenset({1, 2, 3, 7})      # Соцкодекс ст. 245 п. 1
SN_429_NOT_REDUCED = frozenset({2, 3})            # НК ст. 556 п. 2 пп. 3) (пп. 3) в части доходов работников, являющихся гражданами РК, ст. 556 п. 2 пп. 3) абз. 3; до 01.01.2029)


def _reduction_429(reductions_429: dict | None, not_reduced: frozenset, year: int = 2026) -> float:
    """Уменьшения по ст. 429 НК. Пп. 3) (работники участников «Астана Хаб») действует до 01.01.2029 (ст. 848 п. 2 пп. 3), ключ '429/3'): с 2029 года не уменьшает."""
    from nk.core.sunset import sunset_active
    return sum(v for k, v in (reductions_429 or {}).items() if k not in not_reduced and not (k == 3 and not sunset_active('429/3', year)))


def osms_object_worker(gross: float, reductions_400_other: float = 0.0, reductions_429: dict | None = None, year: int = 2026) -> float:
    """Закон об ОСМС ст. 29 п. 1: объект работника = доход, подлежащий налогообложению у источника выплаты, минус уменьшения ст. 400 п. 1 (в том числе
    доходы ст. 429, пп. 17) ст. 400 п. 1), кроме доходов ст. 429 пп. 2) и 4). reductions_429: {номер подпункта ст. 429: сумма}.
    Пример: работник участника «Астана Хаб» (ст. 429 пп. 3)), 1 000 000 тг в месяц: объект 0, отчисления и взносы 0."""
    return max(gross - reductions_400_other - _reduction_429(reductions_429, OSMS_429_NOT_REDUCED, year), 0.0)


def so_object_worker(gross: float, reductions_400_other: float = 0.0, reductions_429: dict | None = None, p: Params = P, year: int = 2026) -> float:
    """Соцкодекс ст. 245 п. 1: объект = доход минус ОПВ минус уменьшения ст. 400 п. 1, кроме доходов ст. 429 пп. 1), 2), 3), 7); не менее 1 МЗП и не более
    7 МЗП в месяц. Часть вторая: денежное содержание военнослужащих и сотрудников спецорганов включается в расходы работодателя (пп. 1) ст. 429
    в уменьшение не идёт). Пример: «Астана Хаб», 1 000 000 тг: 1 000 000 - ОПВ 100 000 = 900 000, предел 595 000, СО 5% = 29 750."""
    base = gross - opv(gross, p) - reductions_400_other - _reduction_429(reductions_429, SO_429_NOT_REDUCED, year)
    return clamp(base, p.mzp, 7 * p.mzp)


def osms_employer_worker(gross: float, reductions_400_other: float = 0.0, reductions_429: dict | None = None, p: Params = P, year: int = 2026) -> float:
    """Отчисления работодателя на ОСМС (3%) с объекта по ст. 29 п. 1, не более 40 МЗП (ст. 27 п. 2-2)."""
    return 0.03 * min(osms_object_worker(gross, reductions_400_other, reductions_429, year), 40 * p.mzp)


def vosms_worker(gross: float, reductions_400_other: float = 0.0, reductions_429: dict | None = None, p: Params = P, year: int = 2026) -> float:
    """Взносы работника на ОСМС (2%) с объекта по ст. 29 п. 1, не более 20 МЗП (ст. 28 п. 5-2)."""
    return p.vosms_rate * min(osms_object_worker(gross, reductions_400_other, reductions_429, year), p.vosms_cap_mzp * p.mzp)


def so_contrib_worker(gross: float, reductions_400_other: float = 0.0, reductions_429: dict | None = None, p: Params = P, year: int = 2026) -> float:
    """Социальные отчисления 5% с объекта по Соцкодексу ст. 245 п. 1."""
    return 0.05 * so_object_worker(gross, reductions_400_other, reductions_429, p, year)


def exclusions_429_table(year: int = 2026, citizen: bool = True, not_qualifying: frozenset = frozenset()) -> dict:
    """Сводка перечней ст. 429, не уменьшающих объект: ОСМС {2, 4}, СО {1, 2, 3, 7}, СН {2, 3 для граждан РК}. См. находку Н-31.
    citizen=False: работник не гражданин РК: пп. 3) уменьшает объект СН (НК ст. 556 п. 2 пп. 3) абз. 3), из перечня 'sn' выпадает.
    year: пп. 3) ст. 429 и абз. 3 пп. 3) п. 2 ст. 556 действуют до 01.01.2029 (ст. 848 п. 2 пп. 3)): с 2029 года подпункта 3) в перечнях нет.
    not_qualifying: подпункты, условия которых не выполнены, и выплата под них не подпадает и остаётся в объекте всех трёх платежей: например {1}
    для сотрудника таможенных органов (ст. 429 пп. 1) «за исключением сотрудника таможенных органов»), {4} без заявления и копий документов или сверх
    пределов законов (пп. 4) ч. 2), {8} сверх 12 МРП или без условия в договоре или акте работодателя (пп. 8) ч. 2)."""
    from nk.core.sunset import sunset_active
    extra = frozenset(not_qualifying)
    if not extra <= frozenset(range(1, 10)):
        raise ValueError(f'not_qualifying={sorted(extra)}: номера подпунктов ст. 429 (1-9)')
    drop = frozenset() if sunset_active('429/3', year) else {3}
    sn = (SN_429_NOT_REDUCED if citizen else SN_429_NOT_REDUCED - {3})
    return {k: sorted((s | extra) - drop) for k, s in (('osms', OSMS_429_NOT_REDUCED), ('so', SO_429_NOT_REDUCED), ('sn', sn))}


def ip_base_cap_annual(declared_by_month: list, tax_income_year: float, p: Params = P) -> list:
    """Соцкодекс ст. 245 п. 2, ст. 249 п. 1 пп. 2): «не более дохода, определяемого для целей налогообложения». Развилка Р-26, вариант Б: предел годовой:
    сумма баз за год не больше дохода для целей налогообложения за год, распределение по месяцам за ИП (здесь: баз каждого месяца урезается по порядку, пока остаток годового
    предела не кончится; не меньше 1 МЗП в месяц по ст. 245 п. 2 ч. 3). Вариант А (месячный предел tax_income_year / 12): `ip_self_contrib(..., tax_income_month=)`.
    Пример: заявлено 12 x 1 000 000, годовой доход для налогообложения 3 600 000: базы 1 000 000, 1 000 000, 1 000 000, 600 000... вплоть до минимума 85 000 в остальные месяцы."""
    left = tax_income_year
    out = []
    for d in declared_by_month:
        b = max(min(d, left), p.mzp)
        out.append(b)
        left = max(left - b, 0.0)
    return out


def so_ip_annual(declared_by_month: list, tax_income_year: float, p: Params = P) -> dict:
    """Соцкодекс ст. 245 п. 2: СО ИП за год при годовом пределе (Р-26, вариант Б) с пределом 7 МЗП на базу каждого месяца (ч. 2) и минимумом 1 МЗП (ч. 3).
    Заявленная база сначала урезается до 7 МЗП, затем по порядку расходуется годовой предел `tax_income_year`.
    Пример: 12 x 1 000 000, доход для налогообложения 3 600 000: базы 595 000 x 6, 85 000 x 6 (месяц 7: остаток 30 000, поднят до минимума); сумма баз 4 080 000, СО 204 000
    (число 153 000 в прежнем тексте Р-26 было арифметической ошибкой)."""
    cap = 7 * p.mzp
    bases = ip_base_cap_annual([min(d, cap) for d in declared_by_month], tax_income_year, p)
    return {'bases': bases, 'so': 0.05 * sum(bases)}


def ip_opv_base_annual(declared_by_month: list, tax_income_year: float, p: Params = P, opv_min_mzp: bool = False) -> list:
    """Базы ОПВ ИП по месяцам при годовом пределе (Р-26, вариант Б). В отличие от `ip_base_cap_annual` (база СО, минимум 1 МЗП обязателен)
    минимум 1 МЗП для ОПВ необязателен (Соцкодекс ст. 249 п. 1 пп. 2) ч. 4, А-122): при opv_min_mzp=False после исчерпания годового предела база 0.
    Пример: 12 x 1 000 000 заявлено, доход для налогообложения 3 600 000: базы 1 000 000 x 3, 600 000, далее 0; ОПВ 360 000 (а не 428 000)."""
    left = tax_income_year
    out = []
    for d in declared_by_month:
        b = min(d, left)
        if opv_min_mzp:
            b = max(b, p.mzp)
        out.append(b)
        left = max(left - b, 0.0)
    return out


def platform_executor_contrib(month_income: float, p: Params = P, over_threshold: str = 'lose', citizen_or_kandas: bool = True, is_ip: bool = False,
                              activity_in_list: bool = True, has_employees: bool = False, age: float | None = None, sex: str = 'm', year: int = 2026,
                              birth: date | None = None, disability12_indefinite: bool = False, disabled_opts_in: bool = False, military: bool = False,
                              service_pension: bool = False, osms_category: str | None = None, art26_subpoint: int | None = None) -> dict:
    """Соцкодекс ст. 102-1 п. 2-4: исполнитель на интернет-платформе, применяющий режим самозанятых: ОПВ 1% (п. 3), ОПВР 1% (п. 4), СО 1% (п. 2) с дохода за месяц от платформенной
    деятельности; предел базы ОПВ и ОПВР: порог режима самозанятых (300 МРП в месяц, НК ст. 718 п. 2 пп. 3)), предел базы СО: 7 МЗП и тот же порог. Удерживает и перечисляет Оператор (п. 1).
    ОСМС в ст. 102-1 п. 2-4 не названы (взносы ОСМС: закон об ОСМС ст. 28 п. 3 ч. 2, в этой функции не считаются).
    Пример: доход 1 000 000 в месяц: ОПВ 10 000, ОПВР 10 000, СО 1% x 595 000 = 5 950.
    Пачка p36 (по умолчанию прежние суммы; добавлен ключ 'osms'):
    условия режима самозанятых (НК ст. 718 п. 2): гражданин РК или кандас, не ИП (citizen_or_kandas, is_ip), вид деятельности в перечне Правительства
    (activity_in_list; перечень утверждается Правительством, ст. 718 п. 2 пп. 1), акта в sources нет: факт передаёт вызывающий), без работников (has_employees):
    при невыполнении ставки 1 % ст. 102-1 неприменимы, ValueError. over_threshold: доход месяца выше 300 МРП (ст. 718 п. 2 пп. 3), sources/nk/st_0718.txt строка 7:
    самозанятыми признаются лица, «доход которых за календарный месяц не превышает 300-кратный размер» МРП): 'lose' (по умолчанию, как rules.self_employed_contrib
    above_threshold='error', regimes/core.py::self_employed_month и total.py::self_employed) лицо самозанятым не признаётся, ставки ст. 102-1 неприменимы, ValueError;
    'cap' (прежнее умолчание) порог как предел базы (Соцкодекс ст. 102-1 п. 2-4), если вызывающий считает месяц ещё месяцем режима.
    Освобождения: ОПВ (Соцкодекс ст. 248 п. 3, rules.opv_exempt: age, sex, disability12_indefinite, disabled_opts_in, military, service_pension), ОПВР (ст. 248 п. 6,
    через opvr: ещё birth), СО по возрасту ст. 207 (ст. 243 ч. 2, через social_contrib; Р-28 вариант А). 'osms': взносы ОСМС самозанятого 1 % от дохода месяца
    (закон об ОСМС ст. 14 п. 2 пп. 3-1), ст. 28 п. 3 ч. 2, п. 5 ч. 3), не более 20 МЗП (п. 5-2), удерживает Оператор (Соцкодекс ст. 102-1 п. 1); освобождение
    по ст. 28 п. 7 (osms_category, art26_subpoint, rules.osms_exempt): 0. Пример: 500 000: ОПВ, ОПВР, СО, ОСМС по 5 000."""
    if over_threshold not in ('cap', 'lose'):
        raise ValueError(f"over_threshold={over_threshold!r}: допустимо 'cap', 'lose'")
    thr = 300 * p.mrp
    if not citizen_or_kandas or is_ip or not activity_in_list or has_employees:
        raise ValueError('НК ст. 718 п. 2: лицо не признаётся самозанятым, ставки Соцкодекса ст. 102-1 неприменимы')
    if over_threshold == 'lose' and month_income > thr:
        raise ValueError('НК ст. 718 п. 2 пп. 3): доход месяца выше 300 МРП, лицо не признаётся самозанятым')
    from nk.social.rules import opv_exempt, osms_exempt, SELF_EMPLOYED_RATE
    no_opv = opv_exempt(-1.0 if age is None else age, sex, year, disability12_indefinite, military, service_pension, False, disabled_opts_in)
    no_osms = osms_category is not None and osms_exempt(osms_category, 'employee', art26_subpoint)
    return {'opv': 0.0 if no_opv else SELF_EMPLOYED_RATE * min(month_income, thr),
            'opvr': opvr(month_income, p, year, 'platform', age, sex, birth, disability12_indefinite, military, service_pension),
            'so': social_contrib(month_income, p, 'platform', year=year, age=age, sex=sex),
            'osms': 0.0 if no_osms else SELF_EMPLOYED_RATE * min(max(month_income, 0.0), 20 * p.mzp)}


def platform_executor_net(month_income: float, platform_burden: str = 'A', p: Params = P) -> dict:
    """СК ст. 102-1 п. 1-4, Р3.8-6 (Н3.8-13): кто несёт ОПВР и СО за исполнителя платформы.
    'A' (по умолчанию, как в модели): ОПВ, ОПВР, СО удерживаются с исполнителя (п. 1: «удержание ... удержанных сумм»).
    'B': ОПВ удержан, ОПВР и СО несёт Оператор (п. 2-4: «подлежащих уплате Оператором за исполнителей»).
    Пример: доход 1 000 000: A: исполнитель 974 050, Оператор 0; B: исполнитель 990 000, Оператор 15 950."""
    c = platform_executor_contrib(month_income, p)
    if platform_burden == 'A':
        return {'executor_net': month_income - c['opv'] - c['opvr'] - c['so'], 'operator_cost': 0.0}
    if platform_burden == 'B':
        return {'executor_net': month_income - c['opv'], 'operator_cost': c['opvr'] + c['so']}
    raise ValueError(platform_burden)


@dataclass
class EmployerCost3(EmployerCost):
    """EmployerCost, где соцналог (sn) может быть UNKNOWN (М-1 часть 80): тогда total и rate тоже UNKNOWN."""

    @property
    def total(self):
        return UNKNOWN if self.sn is UNKNOWN else self.opvr + self.so + self.osms + self.sn

    @property
    def rate(self):
        t = self.total
        if t is UNKNOWN:
            return UNKNOWN
        return t / self.gross if self.gross else 0.0


def employer_cost_3vl(gross: float, p: Params = P, new_or_dismissed_month=UNKNOWN) -> EmployerCost3:
    """Вариант employer_cost с «неизвестно» (М-1 часть 80, НК ст. 556 п. 3, ст. 557 п. 1): признак месяца приёма или увольнения по умолчанию
    больше не «нет»: True, False, None или UNKNOWN. ОПВР, СО и отчисления ОСМС от признака не зависят и считаются всегда; соцналог (sn) берётся
    из social_tax_3vl: UNKNOWN только когда объект от 1 тг до 14 МРП (при «да» база фактическая, при «нет» 14 МРП), тогда total и rate тоже UNKNOWN.
    Пример: оклад 30 000, признак не задан: sn UNKNOWN (3 633 или 1 584); оклад 200 000: sn известен при любом признаке."""
    return EmployerCost3(gross, opvr(gross, p), social_contrib(gross, p), osms_employer(gross, p), social_tax_3vl(gross, new_or_dismissed_month, p))


def ip_opv_base_annual_3vl(declared_by_month: list, tax_income_year: float, p: Params = P, opv_min_mzp=UNKNOWN) -> list:
    """Вариант ip_opv_base_annual с «неизвестно» (М-1 часть 80, Соцкодекс ст. 249 п. 1 пп. 2) ч. 4): пользуется ли ИП правом платить ОПВ с 1 МЗП,
    по умолчанию больше не «нет»: True, False, None или UNKNOWN. Не задано: база месяца UNKNOWN там, где два доопределения дают разные базы
    (заявлено или осталось в годовом пределе меньше 1 МЗП), остальные месяцы известны.
    Пример: 12 x 1 000 000 заявлено, доход для налогообложения 3 600 000, право не задано: 1 000 000 x 3, 600 000, далее UNKNOWN (0 или 85 000)."""
    if opv_min_mzp is UNKNOWN or opv_min_mzp is None:
        yes = ip_opv_base_annual(declared_by_month, tax_income_year, p, True)
        no = ip_opv_base_annual(declared_by_month, tax_income_year, p, False)
        return [a if a == b else UNKNOWN for a, b in zip(yes, no)]
    return ip_opv_base_annual(declared_by_month, tax_income_year, p, bool(opv_min_mzp))
