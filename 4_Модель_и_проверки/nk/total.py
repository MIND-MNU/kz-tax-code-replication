"""Сквозной расчёт годовой нагрузки субъекта по модулям: налоги и платежи с разбивкой и ссылкой на норму.
Все суммы за год, тенге. Типы субъектов: worker, self_employed, ip_simplified, ip_general, too_general."""
from dataclasses import replace
from nk.ipn.params import Params
from nk.ipn.worker import withhold_year, social_deduction
from nk.ipn.other import ipn_ip_general, ipn_dividends
from nk.social.contrib import employer_cost, ip_self_contrib, opvr, social_tax
from nk.social.rules import OPVR_SELF_READING, OPVR_SELF_READINGS
from nk.regimes.core import self_employed_month, simplified_year, SIMPL_LIMIT_MRP, SIMPL_RATE
from nk.kpn.core import kpn_year, LossBook
from nk.nds.core import vat_period, must_register, RATE_STD

P = Params()


def _add(res, name, amount, ref):
    res['taxes'][name] = res['taxes'].get(name, 0.0) + amount
    res['refs'][name] = ref


def _close(res, gross_income, opv_in_burden: bool = True):
    """Итог и доля нагрузки. rate = сумма платежей / gross_income; знаменатель выбирает сборщик (таблица в docstring модуля и
    docs/v5/yadro/w1c_total.md): у worker начисленная зарплата, у self_employed и ip_simplified доход, у ip_general year_income или прибыль,
    у too_general прибыль до налога. При gross_income <= 0 доля не определена (деление на ноль или на убыток): rate None, total считается.
    opv_in_burden=False: ОПВ работника и ОПВ за себя не входят в долю нагрузки (накопления самого лица, Соцкодекс ст. 248 п. 12); total не меняется."""
    res['total'] = sum(res['taxes'].values())
    num = res['total'] if opv_in_burden else res['total'] - res['taxes'].get('ОПВ', 0.0) - res['taxes'].get('ОПВ за себя', 0.0)
    res['rate'] = num / gross_income if gross_income > 0 else None   # НК ст. 556 п. 4 пп. 2): платежи при доходе 0 есть, доли нет
    return res


OTHER_READING = 'veteran'   # Р3.2-9 (Б3-63): как читать disability_group = 'other' (вычет 882 МРП, НК ст. 404 п. 1 пп. 2), 3)): 'veteran' (А, по умолчанию, прежний расчёт: ветеран или труженик тыла),
#                              'inv3' (Б: лицо с инвалидностью 3 группы или ребёнок с инвалидностью), 'parent' (В: родитель ребёнка с инвалидностью)


OTHER_READINGS = ('veteran', 'inv3', 'parent')
DISABILITY_GROUPS = (None, 'inv12', 'inv3', 'other')
# Основание вычета 882 МРП внутри группы 'other' (НК ст. 404 п. 1 пп. 2), 3)): у кого есть льготы ст. 563 п. 3 пп. 5), 6) и ст. 597 п. 2 пп. 2).
OTHER_BASES = {'veteran': True, 'inv3': True, 'child_disabled': True, 'parent': False, 'adopter': False, 'guardian': False, 'foster': False}
# Закон об ОСМС ст. 26 п. 1 (sources/osms/st_0026.txt строки 4-19): подпункты, по которым взносы за лицо платит государство (освобождение ст. 28 п. 7 пп. 1)).
OSMS_26_GROUNDS = ('1', '3', '4', '5', '6', '6-1', '7', '8', '9', '10', '11', '12', '13', '15')
# Закон об ОСМС ст. 27 п. 3 пп. 1) (sources/osms/st_0027.txt строка 18): работодатель освобождён от отчислений только за лиц пп. 1), 5), 7), 11), 12), 13) ст. 26 п. 1.
OSMS_27_EMPLOYER_GROUNDS = ('1', '5', '7', '11', '12', '13')
# Соцкодекс ст. 248 п. 3 (sources/social/st_0248.txt строки 10-13): освобождение от ОПВ (пп. 2) бессрочная инвалидность задаётся disability12_indefinite).
IP_OPV_EXEMPT = (None, 'pension_age', 'military', 'service_pension')


def _reading(reading):
    r = OTHER_READING if reading is None else reading
    if r not in OTHER_READINGS:
        raise ValueError(f'other_reading: {r!r} вне {OTHER_READINGS}')
    return r


def _check_disability(disability):
    if disability not in DISABILITY_GROUPS:
        raise ValueError(f'disability: {disability!r} вне {DISABILITY_GROUPS}')


def other_has_benefits(reading: str | None = None, basis: str | None = None) -> bool:
    """Льготы НК ст. 563 п. 3 пп. 5), 6) (транспорт) и ст. 597 п. 2 пп. 2) (имущество): есть у ветерана и труженика тыла (А) и у лица с инвалидностью (Б); у родителя (В) нет.
    reading (Р3.2-9): None берёт константу модуля OTHER_READING (прежнее поведение), иначе 'veteran' | 'inv3' | 'parent'.
    basis: точное основание вычета 882 МРП, если оно известно (тогда reading не нужен): 'veteran' (ветеран боевых действий, участник ВОВ, ст. 563 п. 3 пп. 5),
    ст. 597 п. 2 пп. 2)), 'inv3' и 'child_disabled' (лица с инвалидностью, ст. 563 п. 3 пп. 6), ст. 597 п. 2 пп. 2)): True; 'parent', 'adopter', 'guardian', 'foster'
    (родитель, усыновитель, опекун, приёмный родитель, ст. 404 п. 1 пп. 3)): в ст. 563 п. 3 и ст. 597 п. 2 пп. 2) их нет, False (у родителя есть только земля
    по ст. 597 п. 2 пп. 4), эта функция её не описывает). Вне перечня: ValueError."""
    if basis is not None:
        if basis not in OTHER_BASES:
            raise ValueError(f'basis: {basis!r} вне {tuple(OTHER_BASES)}')
        return OTHER_BASES[basis]
    return _reading(reading) in ('veteran', 'inv3')


def osms_disability_exempt(disability: str | None, reading: str | None = None, ground: str | None = None) -> bool:
    """В3-17 п. 9, Б3-63: Закон об ОСМС ст. 26 п. 1 пп. 12) (лица с инвалидностью): взносы за них платит государство, сами освобождены (ст. 28 п. 7 пп. 1)),
    работодатель освобождён от отчислений (ст. 27 п. 3 пп. 1)). Группы inv12 и inv3 это инвалидность. Группа 'other' (социальный вычет 882 МРП, ст. 404 п. 1 пп. 2), 3))
    объединяет лиц с разными правами; читается по reading (Р3.2-9; None: константа модуля OTHER_READING): 'veteran' (по умолчанию) и 'parent': ОСМС платится;
    'inv3': освобождение как у 3 группы (пп. 12), ребёнок с инвалидностью пп. 1)).
    ground: иное основание ст. 26 п. 1, номер подпункта строкой из OSMS_26_GROUNDS (например '1' ребёнок, '7' получатель пенсионных выплат, в том числе
    ветеран ВОВ, '11' многодетная мать с подвеской): лицо освобождено от взносов по ст. 28 п. 7 пп. 1) независимо от группы. По умолчанию None (основания нет).
    disability вне (None, 'inv12', 'inv3', 'other') и ground вне перечня: ValueError (защита перечня; все вызывающие в nk передают None или эти три значения)."""
    _check_disability(disability)
    if ground is not None and ground not in OSMS_26_GROUNDS:
        raise ValueError(f'ground: {ground!r} вне {OSMS_26_GROUNDS}')
    return disability in ('inv12', 'inv3') or (disability == 'other' and _reading(reading) == 'inv3') or ground is not None


WORKER_CATEGORIES = (None, 'pension_age', 'military', 'service_pension', 'judge_retired', 'born_before_1975', 'foreign_temp')
EMPLOYER_REGIMES = ('general', 'simplified', 'farm')


def worker(gross_month: float, months: int = 12, p: Params = P, disability: str | None = None, disability12_indefinite: bool = False, osms_exempt_disabled: bool = True, osms_exempt_other: bool = False,
           category: str | None = None, opv_by_application: bool = False, foreign_opv_reading: str = 'A', other_count: int = 1, other_reading: str | None = None,
           osms_ground: str | None = None, year: int = 2026, zero_reading: str = 'A', hire_or_dismissal_months: int = 0, sn_min_object: str = 'B',
           agri: bool = False, employer_regime: str = 'general') -> dict:
    """Работник по найму: нагрузка на работника и работодателя вместе. osms_exempt_other (Р3.2-8, Б3-62): ВОСМС и ООСМС не платятся по основанию ст. 26 п. 1 пп. 13) (обучающийся очно).
    disability (В3-7): None | 'inv12' | 'inv3' | 'other': социальный вычет НК ст. 404 п. 1 (inv12 пп. 1) 5000 МРП; inv3 и other пп. 2) 882 МРП).
    disability12_indefinite: инвалидность 1 и 2 группы установлена бессрочно: ОПВ не платится (Соцкодекс ст. 248 п. 3 пп. 2)), ОПВР не платится (ст. 248 п. 6), социальные отчисления
    считаются от дохода без ОПВ. Допущение: в популяции срока нет, по умолчанию False (платят), сравнение с True отдельно. opv_by_application=True: ОПВ по заявлению
    лица платятся (ст. 248 п. 3 пп. 2) ч. 2), ОПВР всё равно нет (п. 6 пп. 2)).
    Знаменатель rate: начисленная зарплата gross_month x months (до удержаний); платежи работодателя сверх зарплаты в знаменатель не входят.
    category (Соцкодекс ст. 248, 243; Закон об ОСМС ст. 27, 28; по умолчанию None, обычный работник; вне перечня ValueError):
    'pension_age' ОПВ нет (ст. 248 п. 3 пп. 1)), ОПВР нет (п. 6 пп. 1)), СО нет (ст. 243 ч. 2); 'military' (военнослужащие, сотрудники спецгосорганов,
    правоохранительных органов, гражданской защиты) ОПВ нет (п. 3 пп. 3)), ОПВР нет (п. 6 пп. 3)), ВОСМС нет (ОСМС ст. 28 п. 7 пп. 2)-5)), ООСМС нет (ст. 27 п. 3 пп. 2)-5));
    'service_pension' ОПВ нет (п. 3 пп. 4)), ОПВР нет (п. 6 пп. 4)), ВОСМС и ООСМС нет (закон об ОСМС ст. 26 п. 1 пп. 7) «получатели пенсионных выплат»,
    ст. 28 п. 7 пп. 1), ст. 27 п. 3 пп. 1); I11a, было: платились); 'judge_retired' ОПВР нет (п. 6 пп. 5)); 'born_before_1975' ОПВР нет (п. 6 пп. 6));
    'foreign_temp' иностранец без постоянного проживания: СО нет (ст. 243 ч. 3), ОПВ по развилке Р3.6-4 foreign_opv_reading 'A' (платит) | 'B' (нет).
    other_count: число лиц, за которых положен вычет 882 МРП (ст. 404 п. 1 пп. 3) «за каждого такого ребенка», развилка Р3.6-2); 0: права нет (опекун в силу
    трудовых отношений); действует при disability 'other'. other_reading: вариант Р3.2-9. osms_ground: подпункт ст. 26 п. 1 (osms_disability_exempt): ВОСМС нет
    (ст. 28 п. 7 пп. 1)), ООСМС нет только по пп. 1), 5), 7), 11), 12), 13) (ст. 27 п. 3 пп. 1)). year: ставка ОПВР по году (ст. 251 п. 1). zero_reading: Р-36
    (employer_cost). hire_or_dismissal_months: сколько месяцев периода это месяцы найма или увольнения (СН без минимума 14 МРП, НК ст. 556 п. 3 ч. 2).
    sn_min_object: Р-19 (social_tax). agri: работодатель сельхозпроизводитель, СН 1,8 % (НК ст. 557 п. 2). employer_regime: 'general' | 'simplified' | 'farm':
    на упрощёнке и спецрежиме КФХ работодатель не плательщик СН (НК ст. 555 п. 2 пп. 1)). Ключи выхода прежние.
    osms_exempt_disabled=False: расчёт «как без освобождения по инвалидности» (для анализа и сверки, не норма): для любой группы (inv12, inv3, other по
    other_reading) ВОСМС и ООСМС исчисляются, освобождения ОСМС ст. 28 п. 7 пп. 1), ст. 27 п. 3 пп. 1) по ст. 26 п. 1 пп. 12) не применяются (I11a: было у inv12
    ВОСМС 0 через withhold_year(vosms_exempt='auto'), ООСМС платился; у inv3 оба платились). По норме (True, по умолчанию) у лица с инвалидностью ВОСМС и ООСМС 0."""
    _check_disability(disability)
    if category not in WORKER_CATEGORIES:
        raise ValueError(f'category: {category!r} вне {WORKER_CATEGORIES}')
    if employer_regime not in EMPLOYER_REGIMES:
        raise ValueError(f'employer_regime: {employer_regime!r} вне {EMPLOYER_REGIMES}')
    if foreign_opv_reading not in ('A', 'B'):
        raise ValueError(f'foreign_opv_reading: {foreign_opv_reading!r}')
    if other_count < 0 or not 0 <= hire_or_dismissal_months <= months:
        raise ValueError('other_count, hire_or_dismissal_months')
    res = {'taxes': {}, 'refs': {}}
    group = {'inv12': 'inv12', 'inv3': 'other', 'other': 'other'}.get(disability)
    if disability == 'other':   # НК ст. 404 п. 1 пп. 3): 882 МРП за каждого такого ребёнка
        group = 'other' if other_count > 0 else None
        p = replace(p, social_deduction_other_mrp=p.social_deduction_other_mrp * max(other_count, 1))
    exempt = disability == 'inv12' and disability12_indefinite    # ОПВР нет (ст. 248 п. 6 пп. 2))
    opv_free = (exempt and not opv_by_application) or category in ('pension_age', 'military', 'service_pension') or \
        (category == 'foreign_temp' and foreign_opv_reading == 'B')   # Соцкодекс ст. 248 п. 3 пп. 1)-4) (sources/social/st_0248.txt строки 10-13)
    opvr_free = exempt or category in ('pension_age', 'military', 'service_pension', 'judge_retired', 'born_before_1975')   # ст. 248 п. 6 пп. 1)-6) (строки 27-32)
    so_free = category in ('pension_age', 'foreign_temp')         # Соцкодекс ст. 243 ч. 2, 3 (sources/social/st_0243.txt строки 11, 12)
    if opv_free:
        p = replace(p, opv_rate=0.0)
    if osms_ground is None and category == 'service_pension':
        osms_ground = '7'   # I11a: получатель пенсии за выслугу лет: закон об ОСМС ст. 26 п. 1 пп. 7) «получатели пенсионных выплат» (sources/osms/st_0026.txt:12)
    ground_free = osms_ground is not None and osms_disability_exempt(None, ground=osms_ground)
    osms_free = (osms_exempt_disabled and osms_disability_exempt(disability, other_reading)) or osms_exempt_other or category == 'military' or ground_free
    oosms_free = (osms_exempt_disabled and osms_disability_exempt(disability, other_reading)) or osms_exempt_other or category == 'military' or \
        (ground_free and osms_ground in OSMS_27_EMPLOYER_GROUNDS)     # Закон об ОСМС ст. 27 п. 3 пп. 1)-5)
    if osms_free:
        p = replace(p, vosms_rate=0.0)
    # I11a: при osms_exempt_disabled=False освобождение по инвалидности не применяется ни к одной группе (withhold_year 'auto' освобождал inv12)
    rows = withhold_year([gross_month] * months, p, social_group=group, vosms_exempt='auto' if osms_exempt_disabled else None)
    _add(res, 'ИПН', sum(r.ipn_withheld for r in rows), 'НК ст. 363 пп. 1), ст. 441')
    _add(res, 'ОПВ', sum(r.opv for r in rows), 'Соцкодекс ст. 249 п. 1 пп. 1)')
    _add(res, 'ВОСМС', sum(r.vosms for r in rows), 'Закон об ОСМС ст. 28 п. 1')
    e = employer_cost(gross_month, p, zero_reading=zero_reading)
    e_opvr = e.opvr if year == 2026 or e.opvr == 0 else opvr(gross_month, p, year)   # ставка ОПВР по году (ст. 251 п. 1)
    _add(res, 'ОПВР', 0.0 if opvr_free else e_opvr * months, 'Соцкодекс ст. 251; ст. 248 п. 6')
    _add(res, 'СО', 0.0 if so_free else e.so * months, 'Соцкодекс ст. 244, 245; ст. 243')
    _add(res, 'ООСМС', 0.0 if oosms_free else e.osms * months, 'Закон об ОСМС ст. 27; освобождение: ст. 27 п. 3, ст. 26 п. 1')
    if employer_regime != 'general':   # НК ст. 555 п. 2 пп. 1) (sources/nk/st_0555.txt строки 9-12)
        sn = 0.0
    else:
        sn = social_tax(gross_month, p, False, sn_min_object) * (months - hire_or_dismissal_months) + \
            social_tax(gross_month, p, True, sn_min_object) * hire_or_dismissal_months
        if agri:
            sn *= 0.018 / 0.06   # НК ст. 557 п. 2 (sources/nk/st_0557.txt строка 25): 1,8 % вместо 6 % ст. 557 п. 1
    _add(res, 'СН', sn, 'НК ст. 556, 557')
    res['net_to_person'] = sum(r.net for r in rows)
    return _close(res, gross_month * months)


SE_CATEGORIES = (None, 'pension_age', 'military', 'service_pension', 'born_before_1975')


def self_employed(income_month: float, months: int = 12, p: Params = P, disability: str | None = None, osms_exempt_disabled: bool = True, osms_exempt_other: bool = False,
                  category: str | None = None, disability12_indefinite: bool = False, opvr_self_reading: str = OPVR_SELF_READING, other_reading: str | None = None,
                  via_platform: bool = False, person_eligible: bool = True, activity_allowed: bool = True, has_employees: bool = False,
                  osms_ground: str | None = None) -> dict:
    """Самозанятый: ОПВ, ОПВР, СО, ВОСМС (НК ст. 720 п. 1 ч. 2). В3-26 п. 1: лицо с инвалидностью (disability: inv12, inv3; 'other' по OTHER_READING, Р3.2-9, osms_disability_exempt) ВОСМС не платит
    (Закон об ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12), как в ip_simplified и ip_general). Знаменатель rate: доход самозанятого за период.
    Условия режима НК ст. 718 п. 2 (sources/nk/st_0718.txt строки 3-7): гражданин РК или кандас, не ИП (person_eligible), вид деятельности из перечня (activity_allowed, пп. 1)),
    без работников (has_employees, пп. 2)), доход месяца не выше 300 МРП (пп. 3)); не выполнено: ValueError.
    via_platform=True: весь доход через интернет-платформу, ИПН и соцплатежи исчисляет и удерживает Оператор (НК ст. 720 п. 2; Соцкодекс ст. 101-1 п. 2, ст. 102-1):
    собственных платежей самозанятого нет, все суммы 0 (удержанное Оператором здесь не считается).
    category (Соцкодекс ст. 248 п. 3, ст. 243 ч. 2; Закон об ОСМС ст. 28 п. 7 пп. 2)-5); по умолчанию None): 'pension_age' ОПВ и СО нет; 'military' ОПВ и ВОСМС нет;
    'service_pension' ОПВ нет, ВОСМС нет (закон об ОСМС ст. 26 п. 1 пп. 7), ст. 28 п. 7 пп. 1); I11a); osms_ground (I11a, как у worker):
    подпункт ст. 26 п. 1 из OSMS_26_GROUNDS: ВОСМС нет (ст. 28 п. 7 пп. 1)); disability12_indefinite с 'inv12': ОПВ нет (п. 3 пп. 2)). ОПВР (ст. 248 п. 6 ч. 3) по opvr_self_reading (развилка Р-38; умолчание
    nk.social.rules.OPVR_SELF_READING = 'B', I11a, было 'A'): 'B': самозанятый сам агент (ст. 1 пп. 119)), при 'pension_age', 'military', 'service_pension',
    'born_before_1975' и бессрочной инвалидности 1, 2 группы ОПВР 0; 'A': освобождение агента «за лиц» только о работниках ч. 1, самозанятый платит ОПВР. other_reading: вариант Р3.2-9. Вне перечней: ValueError."""
    _check_disability(disability)
    if category not in SE_CATEGORIES:
        raise ValueError(f'category: {category!r} вне {SE_CATEGORIES}')
    if opvr_self_reading not in OPVR_SELF_READINGS:
        raise ValueError(f'opvr_self_reading: {opvr_self_reading!r}')
    if not person_eligible or not activity_allowed or has_employees:
        raise ValueError('самозанятый: не выполнены условия НК ст. 718 п. 2 (гражданство, не ИП; вид деятельности пп. 1); без работников пп. 2))')
    res = {'taxes': {}, 'refs': {}}
    m = self_employed_month(income_month, p)
    if (osms_exempt_disabled and osms_disability_exempt(disability, other_reading)) or osms_exempt_other or category in ('military', 'service_pension') or \
            (osms_ground is not None and osms_disability_exempt(None, ground=osms_ground)):
        m = dict(m, osms=0.0)              # 'service_pension' (I11a): закон об ОСМС ст. 26 п. 1 пп. 7), ст. 28 п. 7 пп. 1) (sources/osms/st_0026.txt:12)
    if not m['eligible']:
        raise ValueError('самозанятый: доход месяца выше 300 МРП (НК ст. 718 п. 2 пп. 3))')
    indef = disability == 'inv12' and disability12_indefinite
    if category in ('pension_age', 'military', 'service_pension') or indef:
        m = dict(m, opv=0.0)                       # Соцкодекс ст. 248 п. 3 пп. 1)-4) (sources/social/st_0248.txt строки 10-13)
    if opvr_self_reading == 'B' and (category is not None or indef):
        m = dict(m, opvr=0.0)                      # ст. 248 п. 6 ч. 3 пп. 1)-4), 6) (строки 26-32), вариант B
    if category == 'pension_age':
        m = dict(m, so=0.0)                        # Соцкодекс ст. 243 ч. 2 (sources/social/st_0243.txt строка 11)
    if via_platform:
        m = dict(m, opv=0.0, opvr=0.0, so=0.0, osms=0.0)   # НК ст. 720 п. 2: платежи удерживает Оператор платформы
    for k, name in (('opv', 'ОПВ'), ('opvr', 'ОПВР'), ('so', 'СО'), ('osms', 'ВОСМС')):
        _add(res, name, m[k] * months, 'Соцкодекс ст. 101-1; НК ст. 720; ОСМС ст. 28 п. 3 ч. 2')
    _add(res, 'ИПН', 0.0, 'НК ст. 720 п. 1')
    res['net_to_person'] = income_month * months - sum(res['taxes'].values())
    return _close(res, income_month * months)


def ip_simplified(monthly_income: list, monthly_wages: list = None, p: Params = P, ip_base: str = 'full', disability: str | None = None, osms_exempt_disabled: bool = True, osms_exempt_other: bool = False,
                  over_limit: str = 'month', rate: float = SIMPL_RATE, wage_reading: str = 'A', regime_allowed: bool = True, opv_min_mzp: bool = True,
                  opv_exempt: str | None = None, disability12_indefinite: bool = False, suspended: bool = False, other_reading: str | None = None,
                  employer_contrib: bool = False, import_value: float = 0.0, general_expenses: float = 0.0, employees: int = 0) -> dict:
    """ИП на упрощёнке: 4% полугодиями, соцплатежи за себя; налоги по работникам по умолчанию не включены (используйте worker).
    В3-18 п. 2: лицо с инвалидностью (disability: inv12, inv3; 'other' по OTHER_READING, Р3.2-9, osms_disability_exempt) не платит ВОСМС за себя (ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12), как в ip_general).
    Знаменатель rate: доход года (сумма monthly_income) без уменьшения на оплату труда.
    Предел ст. 723 п. 1 пп. 1) (600 000 МРП за год, 2 595 000 000): месяцы до превышения на упрощёнке, с месяца превышения общеустановленный порядок
    (ст. 716 п. 11): ключи 'ИПН (общеустановленный порядок)' и 'СН' появляются только тогда. over_limit (допущение о дате внутри месяца, нормой не задана):
    'month' (по умолчанию): доход месяца превышения целиком по общеустановленному порядку (сделка сверх предела, ст. 716 п. 11 ч. 3); 'limit': часть этого
    месяца до предела получена отдельно и остаётся на упрощёнке. Пример: 250 000 000 в месяц: 'month' 4 % x 2 500 000 000 = 100 000 000, 'limit' 103 800 000.
    general_expenses: расходы общеустановленного периода кроме оплаты труда (по умолчанию 0); employees: число работников для СН ст. 557 п. 3 в этот период.
    rate: ставка ст. 726 (маслихат меняет не более чем на 50 %, вне 2-6 % ValueError). wage_reading (Р3.3-3): 'A' оплата труда, 'B' плюс ОПВР, СО, ООСМС.
    regime_allowed=False (ст. 723 п. 1 пп. 2), п. 2): ValueError. opv_min_mzp: право ОПВ с 1 МЗП (Соцкодекс ст. 249 п. 1 пп. 2), А-122).
    opv_exempt (Соцкодекс ст. 248 п. 3): 'pension_age' пп. 1), 'military' пп. 3), 'service_pension' пп. 4); disability12_indefinite с 'inv12' пп. 2): ОПВ за себя 0.
    suspended: отчётность приостановлена, ВОСМС 5 % от 1 МЗП (Закон об ОСМС ст. 28 п. 4, 6). other_reading: вариант Р3.2-9 для группы 'other'.
    employer_contrib=True: ОПВР, СО, ООСМС за работников с monthly_wages (НК ст. 722 п. 1 ч. 2). import_value: стоимость импорта, НДС 16 % (ст. 722 п. 4 пп. 2))."""
    _check_disability(disability)
    if over_limit not in ('month', 'limit'):
        raise ValueError(f'over_limit: {over_limit!r}')
    if wage_reading not in ('A', 'B'):
        raise ValueError(f'wage_reading: {wage_reading!r}')
    if not (SIMPL_RATE * 0.5 <= rate <= SIMPL_RATE * 1.5):   # НК ст. 726 ч. 2: маслихат меняет ставку «не более чем на 50 процентов»
        raise ValueError(f'rate: {rate} вне 2-6 % (НК ст. 726 ч. 2)')
    if opv_exempt not in IP_OPV_EXEMPT:
        raise ValueError(f'opv_exempt: {opv_exempt!r} вне {IP_OPV_EXEMPT}')
    if not regime_allowed:   # НК ст. 723 п. 1 пп. 2), п. 2: запрещённый вид деятельности или лицо из п. 2: режим применять нельзя, налога упрощёнки нет
        raise ValueError('упрощённая декларация недоступна (НК ст. 723 п. 1 пп. 2), п. 2)')
    wages = list(monthly_wages or [0.0] * len(monthly_income))
    res = {'taxes': {}, 'refs': {}}
    # НК ст. 723 п. 1 пп. 1) (sources/nk/st_0723.txt строка 3): предельный доход за год 600 000 МРП; ст. 716 п. 11 (sources/nk/st_0716.txt строки 33-37):
    # общеустановленный порядок с даты, в которой возникли условия, по сделке сверх предела уведомление до получения дохода по ней.
    # Предел считается здесь, а не в simplified_year: упрощёнке передаются только месяцы до превышения.
    limit, cum, k = SIMPL_LIMIT_MRP * p.mrp, 0.0, None
    for i, v in enumerate(monthly_income):
        if cum + v > limit:
            k = i
            break
        cum += v
    n = len(monthly_income)
    if k is None:
        s_inc, s_wag, g_inc, g_wag, n_gen = list(monthly_income), wages, 0.0, 0.0, 0
    elif over_limit == 'month':   # доход месяца превышения целиком по общеустановленному порядку (сделка сверх предела, ст. 716 п. 11 ч. 3)
        s_inc, s_wag = list(monthly_income[:k]), wages[:k]
        g_inc, g_wag, n_gen = sum(monthly_income[k:]), sum(wages[k:n]), n - k
    else:                         # 'limit': часть дохода месяца превышения до предела получена отдельно и остаётся на упрощёнке
        part = limit - cum
        share = part / monthly_income[k] if monthly_income[k] else 0.0
        s_inc, s_wag = list(monthly_income[:k]) + [part], wages[:k] + [wages[k] * share]
        g_inc, g_wag, n_gen = sum(monthly_income[k:]) - part, sum(wages[k:n]) - wages[k] * share, n - k
    if wage_reading == 'B':       # Р3.3-3 вариант Б: «расходы ... по доходам его работников» включают взносы и отчисления работодателя (ст. 724 п. 1 ч. 2)
        s_wag = [w + (employer_cost(w, p).total - employer_cost(w, p).sn if w > 0 else 0.0) for w in s_wag]   # СН нет: ст. 722 п. 4 пп. 1)
    s = simplified_year(s_inc, s_wag, p, rate) if s_inc else {'tax': 0.0}
    # simplified_year сама отделяет доход с месяца превышения в 'general_income'; месяцы здесь уже до превышения, ключ должен быть 0.
    # Если он не 0 (другое правило предела в simplified_year), этот доход не теряется, а идёт в общеустановленный порядок.
    if s.get('general_income'):
        g_inc += s['general_income']
        n_gen = max(n_gen, 1)
        k = len(s_inc) if k is None else k
    _add(res, 'ИПН (упрощёнка)', s['tax'], 'НК ст. 726' + ('; до превышения предела ст. 723 п. 1 пп. 1), ст. 716 п. 11' if k is not None else ''))
    year_inc = sum(monthly_income)
    # Соцкодекс ст. 245 п. 2, ст. 249 п. 1 пп. 2): база взносов не более дохода для целей налогообложения (объект ст. 724 п. 1 после уменьшения на оплату
    # труда, по полугодиям не меньше 0; плюс доход общеустановленного порядка за вычетом оплаты труда и расходов); вариант А развилки Р-26 (месячный)
    tax_obj = (s['tax'] / rate if rate else 0.0) + max(g_inc - g_wag - general_expenses, 0.0)
    c = ip_self_contrib(year_inc / 12, p, ip_base, tax_income_month=tax_obj / 12, opv_min_mzp=opv_min_mzp)
    if (osms_exempt_disabled and osms_disability_exempt(disability, other_reading)) or osms_exempt_other:
        c = dict(c, osms=0.0)
    elif suspended:               # Закон об ОСМС ст. 28 п. 4, п. 6 (sources/osms/st_0028.txt строки 15, 25): приостановивший отчётность ИП платит как
        c = dict(c, osms=0.05 * p.mzp)   # самостоятельный плательщик, 5 % от 1 МЗП
    if opv_exempt is not None or (disability == 'inv12' and disability12_indefinite):
        c = dict(c, opv=0.0)      # Соцкодекс ст. 248 п. 3 пп. 1)-4) (sources/social/st_0248.txt строки 10-13)
    for kk, name in (('opv', 'ОПВ за себя'), ('so', 'СО за себя'), ('osms', 'ВОСМС за себя')):
        _add(res, name, c[kk] * 12, 'Соцкодекс ст. 249, 244, 245; ОСМС ст. 28 п. 3')
    if k is not None:
        # Общеустановленный порядок с месяца превышения: ИПН ст. 363 пп. 4) с дохода за вычетом расходов (оплата труда и general_expenses), ОПВ и ВОСМС
        # за себя (ст. 401 п. 1 пп. 2), ст. 402) и базового вычета 30 МРП за каждый месяц (ст. 403); СН за себя 2 МРП и 1 МРП за работника (ст. 557 п. 3).
        taxable = g_inc - g_wag - general_expenses - (c['opv'] + c['osms']) * n_gen - p.base_deduction_month_mrp * p.mrp * n_gen
        _add(res, 'ИПН (общеустановленный порядок)', ipn_ip_general(max(taxable, 0.0), p), 'НК ст. 716 п. 11, ст. 363 пп. 4), ст. 411 п. 2')
        _add(res, 'СН', (2 + employees) * p.mrp * n_gen, 'НК ст. 557 п. 3 (месяцы общеустановленного порядка)')
    if employer_contrib:          # НК ст. 722 п. 1 ч. 2: прочие платежи в общеустановленном порядке; ОПВР, СО, ООСМС за работников (СН нет: ст. 722 п. 4 пп. 1))
        ec = [employer_cost(w, p) for w in wages if w > 0]
        _add(res, 'ОПВР за работников', sum(e.opvr for e in ec), 'Соцкодекс ст. 251 п. 1')
        _add(res, 'СО за работников', sum(e.so for e in ec), 'Соцкодекс ст. 244, 245 п. 1')
        _add(res, 'ООСМС за работников', sum(e.osms for e in ec), 'Закон об ОСМС ст. 27 п. 1')
    if import_value > 0:          # НК ст. 722 п. 4 пп. 2): НДС на импортируемые товары упрощёнка не снимает; ставка ст. 503 п. 1
        _add(res, 'НДС на импорт', import_value * RATE_STD, 'НК ст. 722 п. 4 пп. 2), ст. 503 п. 1')
    return _close(res, year_inc)


# Развилка Р-39 (решение владельца 10.12.2026: умолчание 'before', 'after' считается альтернативой): доход ИП на общеустановленном порядке для ОПВ и СО за себя
#   «не более дохода, определяемого для целей налогообложения» (Соцкодекс ст. 249 п. 1 пп. 2), sources/social/st_0249.txt:6; ст. 245 п. 2, st_0245.txt:13).
#   'before' (по умолчанию, прежнее поведение): предел это налогооблагаемый доход года по НК ст. 393 п. 2 до переноса убытка прошлых лет;
#   'after': облагаемый доход ст. 393 п. 1 (sources/nk/st_0393.txt:2-7) после вычета убытков, «переносимых в порядке ... статьями 339 – 342».
#   Параметр contrib_loss функций ip_general и nk.run.subject_burden: None берёт эту константу.
IP_CONTRIB_LOSS = 'before'
IP_CONTRIB_LOSS_MODES = ('before', 'after')


def ip_general(profit: float, year_income: float = None, employees: int = 0, p: Params = P, ip_base: str = 'full', so_deductible: bool = False, disability: str | None = None, osms_exempt_disabled: bool = True, osms_exempt_other: bool = False,
               employees_paid: int | None = None, suspended: bool = False, reductions: float = 0.0, base_deduction_used: float = 0.0, months: int = 12,
               other_reading: str | None = None, loss_prior: float = 0.0, extra_deductions: float = 0.0, contrib_loss: str | None = None) -> dict:
    """ИП на общем режиме: облагаемый доход (прибыль) подаётся готовым числом; НДС не включён.
    НК ст. 411 п. 2: облагаемая сумма = доход - уменьшения - вычеты ст. 401 п. 1 (ОПВ и взносы ОСМС ст. 402, базовый вычет ст. 403).
    Развилка Р3.4-1 (В3-1): so_deductible=False (А, по умолчанию): СО за себя не вычитается (ст. 402 пп. 3) только СО по ГПХ); True (Б): СО за себя вычитается из
    дохода как расход по ст. 393 п. 2 -> ст. 258 п. 6 пп. 1) (отчисления в ГФСС), до расчёта базы ст. 411 п. 2.
    Знаменатель rate: year_income, если задан, иначе profit (облагаемый доход до вычетов).
    СН (НК ст. 556 п. 4, sources/nk/st_0556.txt строки 16-22; ст. 557 п. 3): объекты сам ИП (2 МРП в месяц) и работники (1 МРП). Не объект: пп. 1) сам ИП в период
    приостановления отчётности (suspended=True), пп. 2) сам ИП без дохода за период (доход year_income, а без него profit, равен 0), пп. 3) работники без
    начисленного дохода (employees_paid: число работников, которым доход начислялся; None: все employees).
    reductions: уменьшения ст. 400 п. 1 (ст. 411 п. 2); base_deduction_used: базовый вычет, уже применённый у налогового агента (ст. 409 п. 2), вычитается из
    вычета ст. 403; months: месяцев регистрации в году, вычет 30 МРП «за каждый календарный месяц» (ст. 403). disability вне перечня: ValueError.
    contrib_loss (развилка Р-39, константа IP_CONTRIB_LOSS, решение владельца 10.12.2026): 'before' (по умолчанию) взносы за себя от дохода до переноса убытка
    loss_prior; 'after': заявленный доход ограничен облагаемым доходом после убытка (ip_self_contrib, tax_income_month = max(profit - loss_prior, 0) / 12; ниже
    1 МЗП база поднимается до 1 МЗП по ст. 245 п. 2 ч. 3 и праву ст. 249 п. 1 пп. 2) ч. 4). Пример: прибыль 10 000 000, убыток 4 000 000: ОПВ за себя 'before'
    1 000 000, 'after' 600 000. Иное значение: ValueError."""
    _check_disability(disability)
    cl = IP_CONTRIB_LOSS if contrib_loss is None else contrib_loss
    if cl not in IP_CONTRIB_LOSS_MODES:
        raise ValueError(f'contrib_loss: {cl!r}, допустимо {IP_CONTRIB_LOSS_MODES}')
    if not 0 <= months <= 12:
        raise ValueError(f'months: {months}')
    if employees_paid is not None and not 0 <= employees_paid <= employees:
        raise ValueError(f'employees_paid: {employees_paid} вне 0..{employees}')
    res = {'taxes': {}, 'refs': {}}
    tax_month = max(profit - max(loss_prior, 0.0), 0.0) / 12 if cl == 'after' else None   # Р-39: Соцкодекс ст. 249 п. 1 пп. 2), ст. 245 п. 2, НК ст. 393 п. 1
    c = ip_self_contrib(max(profit, 0.0) / 12, p, ip_base, tax_income_month=tax_month)
    if (osms_exempt_disabled and osms_disability_exempt(disability, other_reading)) or osms_exempt_other:
        c = dict(c, osms=0.0)  # ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12)
    elif suspended:            # I11a, как ip_simplified: закон об ОСМС ст. 28 п. 5 ч. 2 (sources/osms/st_0028.txt:18) объект 1,4 МЗП «за исключением
        c = dict(c, osms=0.05 * p.mzp)   # приостановивших»; п. 6 (строка 25): объект 1 МЗП, п. 4 (строка 15): 5 % (было 5 % от 1,4 МЗП)
    soc = (c['opv'] + c['osms']) * 12
    base = max(min(p.base_deduction_month_mrp * p.mrp * months, p.base_deduction_year_mrp * p.mrp) - base_deduction_used, 0.0)   # НК ст. 403, ст. 409 п. 2
    so_ded = c['so'] * 12 if so_deductible else 0.0
    # НК ст. 411 п. 2 абзац последний: вычеты ст. 401 п. 1, в том числе пп. 3) социальные (ст. 404 п. 1: inv12 5000 МРП, иначе 882 МРП)
    soc_ded = social_deduction({'inv12': 'inv12', 'inv3': 'other', 'other': 'other'}.get(disability), p)
    # W1-B: extra_deductions: вычеты ст. 393 п. 2 сверх прибыли (платежи работодателя и СН при nk.run.PROFIT_BASIS='before', ст. 258 п. 6, ст. 272 п. 1);
    # loss_prior: убыток прошлых лет, ст. 393 п. 1 (sources/nk/st_0393.txt:7) через ст. 339 п. 1; итоговый max(..., 0) ограничивает зачёт доходом года. Взносы за себя от extra_deductions не зависят, от loss_prior только при contrib_loss='after' (Р-39)
    taxable = max(profit - reductions - so_ded - max(extra_deductions, 0.0) - max(loss_prior, 0.0) - soc - base - soc_ded, 0.0)   # НК ст. 411 п. 2: доход - уменьшения ст. 400 п. 1 - вычеты ст. 401 п. 1
    _add(res, 'ИПН', ipn_ip_general(taxable, p), 'НК ст. 363 пп. 4), ст. 411 п. 2, ст. 404 п. 1' + ('; ст. 393 п. 2, ст. 258 п. 6 пп. 1) (СО за себя, вариант Б Р3.4-1)' if so_deductible else ''))
    for k, name in (('opv', 'ОПВ за себя'), ('so', 'СО за себя'), ('osms', 'ВОСМС за себя')):
        _add(res, name, c[k] * 12, 'Соцкодекс ст. 249, 244, 245; ОСМС ст. 28 п. 3')
    income = year_income if year_income is not None else profit
    self_obj = 0 if (suspended or income <= 0) else 2   # НК ст. 556 п. 4 пп. 1), 2): сам ИП не объект (было: 2 МРП и при доходе 0)
    staff = employees if employees_paid is None else employees_paid   # пп. 3): работники без начисленного дохода не объект
    _add(res, 'СН', (self_obj + staff) * p.mrp * 12, 'НК ст. 557 п. 3, ст. 556 п. 4')
    return _close(res, income)


SHAREHOLDERS = ('individual', 'legal_resident', 'nonresident_lt25')
# Вариант расчёта (не развилка нормы; решение владельца 10.12.2026: оставить «до зачёта», переключатель сохранить; docs/v5/yadro/i4b.md раздел 2):
#   из какой прибыли ТОО выплачивает дивиденды при distribute_dividends=True. 'before' (по умолчанию, W1-B): прибыль года до зачёта убытка прошлых лет
#   минус КПН (убыток уменьшает базу КПН по НК ст. 339 п. 1, а не прибыль к выплате); 'after': налогооблагаемый доход после зачёта убытка минус КПН.
#   Сколько прибыли распределено, решают участники, нормой не задаётся. Параметр dividend_base функции too_general: None берёт эту константу.
DIVIDEND_BASE = 'before'
DIVIDEND_BASE_MODES = ('before', 'after')


def too_general(cgd: float, deductions: float, distribute_dividends: bool = True, p: Params = P, activity: str = 'other', loss_prior: float = 0.0,
                year: int = 2026, coop_has_land: bool = True, coop_beekeeping: bool = False, nonprofit: bool = False, social_share: float | None = None,
                social_reading: str = 'B', excise_income: bool = False, bank_business_loan_share: float = 0.0, shareholder: str = 'individual',
                dividend_base: str | None = None) -> dict:
    """ТОО на общем режиме: КПН 20% и при выплате всей чистой прибыли дивидендов ИПН 5% (НК ст. 357, ст. 363 пп. 3)).
    Знаменатель rate: прибыль до налога (cgd - deductions, не меньше 0), а не выручка; у ИП и самозанятых знаменатель доход, поэтому ставки форм не сравнимы напрямую.
    year: налоговый период для ставок ст. 357 п. 2 (пп. 3) социальная сфера 5 % в 2026, 10 % с 2027); coop_has_land, coop_beekeeping: условия ст. 16 п. 2 для 'agri_coop'
    (без земли и пчеловодства 20 %). Социальная сфера (activity 'social'): ст. 15 п. 1 доля социальных доходов social_share не менее 90 % (None: весь доход социальный,
    прежнее), меньше или excise_income=True (ст. 15 п. 4, подакцизные товары): ставка пп. 5) 20 %; развилка Р3.2-11 social_reading: 'B' (по умолчанию, прежнее)
    5 % со всего дохода, 'A' 5 % с социальной доли и 20 % с прочего; nonprofit=True: некоммерческая организация социальной сферы уменьшает КПН на 100 % (ст. 330).
    bank_business_loan_share (activity 'bank'): доля налогооблагаемого дохода от кредитования субъектов предпринимательства, облагается по пп. 5) 20 %, а не 25 %
    (ст. 357 п. 2 пп. 4)). shareholder (получатель дивидендов): 'individual' (по умолчанию) ИПН 5 % (ст. 363 пп. 3)); 'legal_resident' ИПН нет (ст. 363 о доходах
    физических лиц); 'nonresident_lt25' нерезидент с долей менее 25 %: налог у источника 15 % (ст. 682 п. 1 пп. 5)), ключ 'Налог у источника с дивидендов нерезиденту'.
    dividend_base (вариант расчёта, константа DIVIDEND_BASE, решение владельца 10.12.2026): 'before' (по умолчанию) дивиденды из прибыли года до зачёта убытка
    минус КПН, 'after' из налогооблагаемого дохода после зачёта убытка минус КПН. Пример: прибыль 667 118 007, убыток 481 278 316, КПН 37 167 938,2: ИПН с
    дивидендов 'before' 0,05 x 629 950 068,8 = 31 497 503,44, 'after' 0,05 x 148 671 752,8 = 7 433 587,64. Без убытка варианты совпадают.
    Вне перечней: ValueError."""
    from nk.kpn.core import rate as kpn_rate
    db = DIVIDEND_BASE if dividend_base is None else dividend_base
    if db not in DIVIDEND_BASE_MODES:
        raise ValueError(f'dividend_base: {db!r} вне {DIVIDEND_BASE_MODES}')
    if shareholder not in SHAREHOLDERS:
        raise ValueError(f'shareholder: {shareholder!r} вне {SHAREHOLDERS}')
    if social_reading not in ('A', 'B'):
        raise ValueError(f'social_reading: {social_reading!r}')
    if social_share is not None and not 0.0 <= social_share <= 1.0 or not 0.0 <= bank_business_loan_share <= 1.0:
        raise ValueError('social_share, bank_business_loan_share: доля от 0 до 1')
    res = {'taxes': {}, 'refs': {}}
    book = LossBook()
    if loss_prior > 0:
        book.add(2025, loss_prior)   # В3-17 п. 11: убыток прошлых лет, НК ст. 339 п. 1 (перенос на 10 лет); W1-B: nk.run.subject_burden передаёт loss_prior_periods
    act = activity
    if act == 'social' and (excise_income or (social_share is not None and social_share < 0.9)):
        act = 'other'                # НК ст. 15 п. 1 (не менее 90 %), п. 4 (подакцизные товары): не организация социальной сферы, ставка пп. 5)
    r = kpn_year(cgd, deductions, 0.0, book, year, activity=act, coop_has_land=coop_has_land, coop_beekeeping=coop_beekeeping)   # activity: НК ст. 357 п. 2 (В3-17 п. 10)
    kpn = r.kpn
    if act == 'social' and social_reading == 'A' and social_share is not None:   # Р3.2-11 вариант А
        kpn = r.taxable * (social_share * kpn_rate('social', year) + (1 - social_share) * kpn_rate('other', year))
    if act == 'bank' and bank_business_loan_share > 0:   # ст. 357 п. 2 пп. 4): «за исключением ... от деятельности по кредитованию субъектов предпринимательства»
        kpn = r.taxable * (bank_business_loan_share * kpn_rate('other', year) + (1 - bank_business_loan_share) * kpn_rate('bank', year))
    if act == 'social' and nonprofit:
        kpn = 0.0                    # НК ст. 330 (sources/nk/st_0330.txt строка 2): уменьшение исчисленного КПН на 100 процентов
    _add(res, 'КПН', kpn, 'НК ст. 357 п. 2 пп. 5), ст. 345')
    # W1-B: чистая прибыль = прибыль года (до зачёта убытка) минус КПН: убыток прошлых лет уменьшает базу КПН (ст. 339 п. 1), а не прибыль к выплате;
    # без убытка taxable_before_losses = taxable, результат прежний
    # dividend_base 'after': из налогооблагаемого дохода после зачёта убытка (r.taxable) минус КПН
    div_profit = r.taxable_before_losses if db == 'before' else r.taxable
    if distribute_dividends and div_profit > 0:
        if shareholder == 'individual':
            _add(res, 'ИПН с дивидендов', ipn_dividends(div_profit - kpn, p), 'НК ст. 363 пп. 3)')
        elif shareholder == 'nonresident_lt25':
            _add(res, 'Налог у источника с дивидендов нерезиденту', 0.15 * (div_profit - kpn), 'НК ст. 682 п. 1 пп. 5)')
    return _close(res, max(cgd - deductions, 0.0))
