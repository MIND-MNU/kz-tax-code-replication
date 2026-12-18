"""Прогон популяции: нагрузка по каждому домохозяйству (взрослые члены) и субъекту, эффективные ставки, разбивка по налогам."""
import pathlib
from datetime import date, timedelta
import numpy as np
import pandas as pd
from nk import total
from nk.social.contrib import ip_self_contrib, employer_cost
from nk.total import P
from nk.regimes.core import simplified_year, SIMPL_RATE
from nk.transition import real_estate_gain_taxable
from nk.ipn.property import real_estate_gain, vehicle_gain
from nk.ipn.worker import ipn_scale
from nk.ipn.other import ipn_dividends
from nk.ipn.personal import Person, ipn_due
from nk.ipn.params import Params
from nk.population.generator import households, subjects
from nk.social.rules import oppv

ROOT = pathlib.Path(__file__).resolve().parents[1]


SELF_EMPLOYED_LIMIT_MONTH = 300 * 4325   # НК ст. 718 п. 2 пп. 3): доход за календарный месяц не выше 300 МРП (МРП 2026 года 4325)


PERSON_STATUSES = ('worker', 'self_employed', 'ip_simplified', 'ip_general', 'inactive')   # статусы популяции домохозяйств (nk.population.generator)


def person_regime(status: str, income_month: float, mrp: float | None = None, person_eligible: bool = True, activity_allowed: bool = True,
                  has_employees: bool = False, app_used: bool = True) -> str:
    """Допущение В3-8: самозанятый член домохозяйства с доходом месяца выше 300 МРП (НК ст. 718 п. 2 пп. 3)) режима не имеет; считается ИП на упрощёнке
    (занятие продолжается, доход прежний). Раньше доход обрезался до 300 МРП и налог занижался (36 из 271 самозанятых членов, awkward_households).
    w_run: mrp: МРП «на 1 января соответствующего финансового года» (ст. 718 п. 2 пп. 3), sources/nk/st_0718.txt:7); None: МРП 2026 года (Params().mrp, 4 325).
    Остальные условия режима, не выполнены: самозанятым лицо не признаётся и по тому же допущению В3-8 считается ИП на упрощёнке:
    person_eligible (гражданин РК или кандас, не ИП, ст. 718 п. 2 абзац первый, строка 3), activity_allowed (вид деятельности из перечня Правительства,
    пп. 1), строки 4-5; перечня в sources нет, факт передаёт вызывающий), has_employees (пп. 2), строка 6), app_used (порядок применения режима, п. 1
    строка 2 и ст. 719 п. 4: специальное мобильное приложение или самостоятельный расчёт вне сети). По умолчанию условия выполнены (прежнее поведение).
    status вне PERSON_STATUSES: ValueError (раньше значение возвращалось как есть и person_burden молча давал нулевую нагрузку)."""
    if status not in PERSON_STATUSES:
        raise ValueError(f'status: {status!r} вне {PERSON_STATUSES}')
    if status == 'self_employed':
        limit = SELF_EMPLOYED_LIMIT_MONTH if mrp is None else 300 * mrp
        if income_month > limit or not (person_eligible and activity_allowed and app_used) or has_employees:
            return 'ip_simplified'
    return status


IPN_R6 = 'B'    # развилка Р-6 (docs/razvilki.md): счёт абзацев НК ст. 411 п. 1; 'B' по умолчанию, 'A' для сверки (Е3-31)


SALE_DATE_2026 = date(2026, 7, 1)    # допущение Г3-9: продажа жилья в 2026 году, середина года; регистрация = продажа минус срок владения


PROPERTY_KINDS = ('housing', 'land', 'transport', 'other')


def _years_before(d: date, years: float) -> date:
    """Дата начала срока years, истекающего в день d (дата регистрации при сроке владения years на дату продажи). I11a: календарный счёт по закону о правовых
    актах ст. 14 п. 2 (sources/v4/o_pravovyh_aktah_rus.txt:199-200): срок годами (месяцами) истекает в соответствующие месяц и число последнего года (день
    последнего месяца); было: d - round(365,25 x years) дней (02.07.2026 вместо 01.07.2026 для 01.07.2028 и 2 лет). Целые годы и месяцы календарно, остаток
    меньше месяца днями (30,4375 дня в месяце: допущение для дробных сроков). Если в году начала нет того же числа (29 февраля): берётся последний день
    месяца (28 февраля): срок от него истекает 28 февраля, не позже d, а от 1 марта истёк бы позже d; ст. 14 п. 2 ч. 1 второе предложение говорит о последнем
    дне месяца окончания срока, начало с 28 февраля ему не противоречит (ближайшая дата, при которой на d срок истёк)."""
    import calendar
    months_total = years * 12
    whole = int(months_total + 1e-9)
    rest_days = round((months_total - whole) * 30.4375)
    y, m = divmod(d.year * 12 + d.month - 1 - whole, 12)
    m += 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day) - timedelta(days=rest_days)


def property_gain_taxable(held_years: float, sale_date: date = SALE_DATE_2026, kind: str = 'housing', in_kz: bool = True,
                          ddu_contract_years: float | None = None, purpose_ok: bool = True, joint_years: float | None = None) -> bool:
    """НК ст. 382 п. 5 пп. 1), ст. 841 пп. 1), ст. 842: доход от продажи жилья в 2026 году облагается, если срок владения менее двух лет (регистрация с 01.01.2026),
    но менее одного года при регистрации до 01.01.2026 (приостановка действует до 01.01.2028; реализовано в nk.transition.real_estate_gain_taxable).
    w_run (умолчания = прежнее поведение): sale_date: дата продажи (с 01.01.2028 действует основная редакция ст. 382 п. 5, два года);
    kind: 'housing' (жильё и пп. 1) ст. 382 п. 5), 'land' (пп. 4), purpose_ok: целевое назначение сохранялось), 'transport' (пп. 3): год с регистрации
    в РК, nk.ipn.property.vehicle_gain), 'other' (прочее недвижимое, ст. 383 п. 1 пп. 3): облагается независимо от срока); вне перечня ValueError.
    in_kz=False: имущество за пределами РК (ст. 383 п. 1 пп. 4)) или транспорт на иностранном учёте: облагается при любом сроке.
    ddu_contract_years: лет от договора ДДУ (уступки) до продажи (ст. 841 пп. 1) в редакции пп. 2) ст. 382 п. 5, sources/nk/st_0841.txt:12-14).
    joint_years: лет от регистрации общей совместной собственности супругов (ст. 383 п. 1 ч. 3, sources/nk/st_0383.txt:8-10: дарение при расторжении
    брака, наследование прав одним из супругов); срок считается от неё."""
    if kind not in PROPERTY_KINDS:
        raise ValueError(f'kind: {kind!r} вне {PROPERTY_KINDS}')
    reg = _years_before(sale_date, held_years)
    if kind == 'other':
        return True                       # НК ст. 383 п. 1 пп. 3), пп. 4) (sources/nk/st_0383.txt:5-6): независимо от срока
    if kind == 'transport':
        return vehicle_gain(1.0, 0.0, reg, sale_date, registered_in_kz=in_kz) > 0    # ст. 382 п. 5 пп. 3), ст. 384 п. 1
    return real_estate_gain_taxable(reg, sale_date, kind=kind, in_kz=in_kz, purpose_ok=purpose_ok,
                                    contract_or_assignment=None if ddu_contract_years is None else _years_before(sale_date, ddu_contract_years),
                                    spouses_joint_reg=None if joint_years is None else _years_before(sale_date, joint_years))


SCHOLAR_FULL_TIME = False   # Р3.2-8 (Б3-62): носитель стипендии обучается очно (ОСМС ст. 26 п. 1 пп. 13)): ВОСМС и ООСМС не платятся (А); False: форма обучения неизвестна, платятся (Б, прежнее поведение)


OTHER_SELF_INCOME = ('derivatives_result_year', 'digital_gain_year', 'fx_gain_year')   # столбцы популяции: доходы, облагаемые самостоятельно (ст. 382 п. 3 пп. 6), 7), ст. 397)
EMPLOYER_SN_CASES = (None, 'disabled_org', 'kfh_agri')
DIVIDEND_HOLDERS = ('resident', 'nonresident', 'nonresident_25', 'tax_haven')   # как nk.compare.SHAREHOLDERS (_div_tax)


def _nonresident_dividends(amount: float, holder: str) -> float:
    from nk.compare import _div_tax     # НК ст. 682 п. 1 пп. 5), 6), п. 2; импорт здесь: nk.compare импортирует nk.run
    return _div_tax(amount, holder)


def person_burden(row, category: str | None = None, disability12_indefinite: bool = False, osms_ground: str | None = None,
                  scholar_full_time: bool | None = None, zero_reading: str = 'A', foreign_opv_reading: str = 'A', sn_min_object: str = 'B',
                  employer_regime: str = 'general', agri: bool = False, employer_sn_case: str | None = None, harmful_work: bool = False,
                  so_reading: str = 'A', age_207_other: bool = False, ip_base: str = 'full', simpl_rate: float = SIMPL_RATE,
                  ipn_r6: str | None = None, dividend_holder: str = 'resident') -> dict:
    """Нагрузка члена домохозяйства за год. w_run: умолчания параметров = прежнее поведение (обычный работник у работодателя общего режима, резидент).
    Решение владельца: возраст и статус работников в популяцию не вводятся, сбор нагрузки по популяции новых параметров не передаёт.
    Читается из строки (по норме, «расхождение» карточки): pension_year > 0 (получатель пенсионных выплат, закон об ОСМС ст. 26 п. 1 пп. 7)): ВОСМС нет
    (ст. 28 п. 7 пп. 1)), ООСМС нет (ст. 27 п. 3 пп. 1)); in_kind_year у работника (натуральный доход, НК ст. 372 п. 2 пп. 2), п. 3 пп. 2); Соцкодекс ст. 248 п. 8;
    закон об ОСМС ст. 29 п. 1; НК ст. 556 п. 1) прибавляется к доходу месяца равными долями; derivatives_result_year, digital_gain_year, fx_gain_year
    (НК ст. 382 п. 3 пп. 6), 7), ст. 397, облагаются самостоятельно по ст. 363 пп. 1)): положительный результат идёт в декларацию (ключ 'ИПН прочие доходы'),
    отрицательный дохода не даёт (перенос и зачёт убытков между видами не моделируется).
    Параметры работника (status 'worker', передаются в total.worker): category (total.WORKER_CATEGORIES: 'pension_age', 'born_before_1975', 'foreign_temp' и др.),
    disability12_indefinite, osms_ground (подпункт ст. 26 п. 1 закона об ОСМС; у самозанятого и ИП снимает ВОСМС за себя), zero_reading (Р-36),
    foreign_opv_reading (Р3.6-4), sn_min_object (Р-19), employer_regime ('general' | 'simplified' | 'farm', НК ст. 555 п. 2 пп. 1)), agri (ст. 557 п. 2);
    employer_sn_case: None | 'disabled_org' (специализированная организация лиц с инвалидностью, ст. 555 п. 2 пп. 2): СН 0) | 'kfh_agri' (КФХ по
    сельхоздеятельности, ст. 557 п. 4: 0,3 МРП за работника в месяц); harmful_work: ОППВ 5 % (Соцкодекс ст. 248 п. 5, ст. 250, nk.social.rules.oppv;
    при category 'pension_age', 'military', 'service_pension' 0); so_reading и age_207_other (Р-28, Соцкодекс ст. 243 ч. 2: возраст по ст. 207 п. 2 или 3,
    но не п. 1): при 'B' СО 0. scholar_full_time: None берёт SCHOLAR_FULL_TIME (Р3.2-8). ИП: ip_base (Р-7), simpl_rate (НК ст. 726 ч. 2).
    ipn_r6: None берёт IPN_R6 (Р-6). dividend_holder: 'resident' (ИПН ст. 363 пп. 3)) или нерезидент по ст. 682 (nk.compare._div_tax). Вне перечней: ValueError."""
    if employer_sn_case not in EMPLOYER_SN_CASES:
        raise ValueError(f'employer_sn_case: {employer_sn_case!r} вне {EMPLOYER_SN_CASES}')
    if dividend_holder not in DIVIDEND_HOLDERS:
        raise ValueError(f'dividend_holder: {dividend_holder!r} вне {DIVIDEND_HOLDERS}')
    if so_reading not in ('A', 'B'):
        raise ValueError(f'so_reading: {so_reading!r}')
    r6 = IPN_R6 if ipn_r6 is None else ipn_r6
    if r6 not in ('A', 'B'):
        raise ValueError(f'ipn_r6: {r6!r}')
    full_time = SCHOLAR_FULL_TIME if scholar_full_time is None else scholar_full_time
    osms_other = bool(full_time and float(getattr(row, 'scholarship_year', 0) or 0) > 0)
    ground = osms_ground
    if ground is None and float(getattr(row, 'pension_year', 0) or 0) > 0:
        ground = '7'          # закон об ОСМС ст. 26 п. 1 пп. 7) (sources/osms/st_0026.txt:11) «получатели пенсионных выплат»
    if ground is not None:
        total.osms_disability_exempt(None, ground=ground)     # проверка перечня OSMS_26_GROUNDS
    st, inc = person_regime(row.status, row.income_month), row.income_month
    dis = getattr(row, 'disability_group', None)
    dis = dis if isinstance(dis, str) and dis else None
    taxes = {}
    gross = inc * 12
    if st == 'worker':
        # Е4-23: инвалидность работника передаётся в расчёт, как у самозанятых и ИП ниже. НК ст. 404 п. 1 пп. 1): «5000-кратный размер месячного расчетного показателя ... на основании
        # того, что такое лицо на дату применения настоящего подпункта является лицом с инвалидностью первой, второй группы»; пп. 2): «882-кратный размер ... лицом с инвалидностью третьей группы»;
        # Закон об ОСМС ст. 26 п. 1 пп. 12) «лица с инвалидностью», ст. 27 п. 3 пп. 1) «От уплаты отчислений освобождаются работодатели за: 1) лиц, указанных в подпунктах 1), 5), 7), 11), 12) и 13) пункта 1 статьи 26»,
        # ст. 28 п. 7 пп. 1). Группа 'other' читается по total.OTHER_READING (Р3.2-9). Срок инвалидности в популяции не задан: disability12_indefinite=False (допущение, data/population/README.md)
        # w_run: натуральный доход работника (НК ст. 372 п. 2 пп. 2) «независимо от формы», sources/nk/st_0372.txt) входит в доход месяца для ИПН, ОПВ, ОПВР, ВОСМС, ООСМС, СО, СН
        inc = inc + float(getattr(row, 'in_kind_year', 0) or 0) / 12
        gross = inc * 12
        r = total.worker(inc, disability=dis, osms_exempt_other=osms_other, category=category, disability12_indefinite=disability12_indefinite,
                         osms_ground=ground, zero_reading=zero_reading, foreign_opv_reading=foreign_opv_reading, sn_min_object=sn_min_object,
                         employer_regime=employer_regime, agri=agri)
        r = {'taxes': dict(r['taxes'])}
        if employer_sn_case == 'disabled_org':
            r['taxes']['СН'] = 0.0                       # НК ст. 555 п. 2 пп. 2) (sources/nk/st_0555.txt:13)
        elif employer_sn_case == 'kfh_agri' and employer_regime == 'general':
            r['taxes']['СН'] = 0.3 * P.mrp * 12          # НК ст. 557 п. 4 (sources/nk/st_0557.txt:9-11): 0,3 МРП за каждого работника
        if age_207_other and so_reading == 'B':
            r['taxes']['СО'] = 0.0                       # Р-28 вариант Б: Соцкодекс ст. 243 ч. 2 отсылает ко всей ст. 207 (п. 2, 3)
        if harmful_work:                                 # Соцкодекс ст. 250 п. 1 (5 %), ст. 248 п. 5 пп. 1), 3), 4): освобождение
            r['taxes']['ОППВ'] = oppv(inc, True, age_exempt=category in ('pension_age', 'military', 'service_pension')) * 12
    else:
        free = osms_other or ground is not None          # ВОСМС за себя: закон об ОСМС ст. 28 п. 7 пп. 1)
        if st == 'self_employed':
            r = total.self_employed(inc, disability=dis, osms_exempt_other=free)   # ОСМС ст. 28 п. 7 пп. 1)
        elif st == 'ip_simplified':
            r = total.ip_simplified([inc] * 12, disability=dis, osms_exempt_other=free, ip_base=ip_base, rate=simpl_rate)   # ОСМС ст. 28 п. 7 пп. 1)
        elif st == 'ip_general':
            r = total.ip_general(inc * 12, disability=dis, osms_exempt_other=free, ip_base=ip_base)   # НК ст. 411 п. 2, ст. 404
        else:
            r = {'taxes': {}, 'total': 0.0}
    taxes.update(r['taxes'])
    g = 0.0
    if row.property_gain > 0:
        g = row.property_gain if property_gain_taxable(row.property_held_years) else 0.0
        gross += row.property_gain
    other = sum(max(float(getattr(row, c, 0) or 0), 0.0) for c in OTHER_SELF_INCOME)
    gross += other

    def _due(gain, oth):
        if st == 'worker':
            # Е3-31: у работника доход от продажи жилья идёт в совокупный годовой доход (НК ст. 411 п. 1, ст. 412 п. 3, ст. 363 пп. 1)): шкала к сумме, минус налог, удержанный агентом
            # Г3-18 п. 1: вариант А Р-6 ниже порога 8 500 МРП: доходы у агента в облагаемую сумму не входят, поэтому удержанный агентом налог и вычеты,
            # применённые агентом (ОПВ, ВОСМС, 12 месяцев базового вычета), в декларации не используются (ст. 412 п. 3 абз. последний, ст. 401 п. 2 пп. 2))
            over = inc * 12 + gain + oth > Params().scale_threshold
            at_agent = over or r6 != 'A'
            # Е4-23: социальный вычет ст. 404 п. 1, применённый агентом, остаётся и в декларации (ст. 411 п. 1, ст. 401 п. 1 пп. 3)): иначе декларация возвращала бы его обратно
            x = Person(property_gain=gain, self_income=oth, agent_income=inc * 12, agent_tax_withheld=taxes.get('ИПН', 0.0) if at_agent else 0.0,
                       social_payments=(taxes.get('ОПВ', 0.0) + taxes.get('ВОСМС', 0.0)) if at_agent else 0.0, base_months=12 if at_agent else 0,
                       social_group={'inv12': 'inv12', 'inv3': 'other', 'other': 'other'}.get(dis) if at_agent else None)
            return max(ipn_due(x, abz=r6), 0.0)
        return ipn_scale(gain + oth)

    if row.property_gain > 0:
        taxes['ИПН имущ. доход'] = _due(g, 0.0) if (st == 'worker' and g > 0) else ipn_scale(g)
    if other > 0:      # w_run: НК ст. 382 п. 3 пп. 6), 7), ст. 397: прирост к налогу с имущественного дохода, та же декларация
        taxes['ИПН прочие доходы'] = _due(g, other) - _due(g, 0.0)
    if row.dividends_year > 0:
        taxes['ИПН дивиденды'] = ipn_dividends(row.dividends_year) if dividend_holder == 'resident' else _nonresident_dividends(row.dividends_year, dividend_holder)   # НК ст. 682 п. 1 пп. 5), 6), п. 2
        gross += row.dividends_year
    tot = sum(taxes.values())
    return {'gross_year': gross, 'total': tot, 'rate': tot / gross if gross else 0.0, **{f'tax:{k}': v for k, v in taxes.items()}}


EMPLOYER_SUFFIX = ' (работодатель)'


def employer_payments(kind: str, wage_bill: float, employees: int, p: Params = P) -> dict:
    """Платежи работодателя с фонда оплаты труда субъекта за год, по среднему работнику: доход в месяц g = wage_bill / employees / 12,
    платежи за месяц по nk.social.contrib.employer_cost(g) (пределы баз по норме), умноженные на 12 и на число работников. Один расчёт на всё ядро:
    его берут subject_burden (отсюда nk.analysis.nagruzka.subject_row) и перебор форм nk.analysis.poisk.
    - ОПВР 3,5 % от дохода не менее 1 МЗП и не более 50 МЗП: Соцкодекс ст. 251 п. 1, п. 2 (sources/social/st_0251.txt:5, 9); платит агент за работников
      (ст. 248 п. 6, sources/social/st_0248.txt:24): ТОО, ИП, КФХ на любом режиме;
    - СО 5 % от (доход - ОПВ), не менее 1 МЗП и не более 7 МЗП: Соцкодекс ст. 244 п. 1, ст. 245 п. 1 (sources/social/st_0244.txt:2, st_0245.txt:2-10);
    - ООСМС 3 % от дохода не более 40 МЗП: закон об ОСМС ст. 27 п. 1, п. 2-2 (sources/osms/st_0027.txt:6, 16); п. 2-1 (строка 15) прямо называет работодателей на
      специальных налоговых режимах;
    - СН 6 % от (доход - ОПВ - ВОСМС), не менее 14 МРП: НК ст. 556 п. 1-3, ст. 557 п. 1 (sources/nk/st_0557.txt:2) только у ТОО общего режима (kind 'too_general*',
      ст. 555 п. 1 пп. 3)). Не платят: ТОО и ИП на упрощённой декларации, КФХ на специальном режиме, самозанятый (ст. 555 п. 2 пп. 1), sources/nk/st_0555.txt:9-12);
      ИП общего режима платит СН по ст. 557 п. 3 (2 МРП за себя и 1 МРП за работника; ст. 556 п. 1 ч. 2 исключает ИП из объекта п. 1): он в total.ip_general.
    Допущение (решение владельца): возраст и статус работников в популяции не заданы, ОПВР начисляется за всех работников; освобождения агента за пенсионеров
    и лиц, родившихся до 1 января 1975 года (Соцкодекс ст. 248 п. 6 ч. 3 пп. 1), 6)), и за инвалидов (ст. 248 п. 6 ч. 3 пп. 2), закон об ОСМС ст. 27 п. 3) не применяются.
    Нет работников или фонда: пустой словарь (средний работник не определён). Ключи: 'ОПВР (работодатель)', 'СО (работодатель)', 'ООСМС (работодатель)',
    'СН (работодатель)'. Пример: 2 работника по 100 000 в месяц, ТОО общего режима: ОПВР 84 000, СО 108 000, ООСМС 72 000, СН 126 720 за год."""
    n = int(employees)
    if n <= 0 or wage_bill <= 0:
        return {}
    e = employer_cost(wage_bill / n / 12, p)
    out = {'ОПВР' + EMPLOYER_SUFFIX: e.opvr * 12 * n, 'СО' + EMPLOYER_SUFFIX: e.so * 12 * n, 'ООСМС' + EMPLOYER_SUFFIX: e.osms * 12 * n}
    if kind.startswith('too_general'):
        out['СН' + EMPLOYER_SUFFIX] = e.sn * 12 * n
    return out


SIMPL_LIMIT = 600000 * P.mrp     # НК ст. 723 п. 1 пп. 1) (sources/nk/st_0723.txt:3): предельный доход упрощённой декларации 600 000 МРП на 1 января 2026 года

PROFIT_BASIS = 'after'   # база подоходного налога и платежи работодателя (прибыль популяции profit_before_tax задана маржой от оборота, неизвестно, до или после
#   платежей работодателя она взята; решение владельца: считать оба варианта): 'after' (по умолчанию, прежнее поведение): прибыль уже после платежей работодателя,
#   база КПН (ИПН) не уменьшается; 'before': прибыль до платежей, ОПВР, СО, ООСМС (НК ст. 258 п. 6 пп. 1)-3), sources/nk/st_0258.txt:26-29) и СН (ст. 272 п. 1,
#   sources/nk/st_0272.txt:2; не входит в исключения п. 2) вычитаются из базы КПН; у ИП общего режима так же по ст. 393 п. 2 (вычеты в порядке ст. 257-287),
#   вычитается и его СН по ст. 557 п. 3. Взносы ИП за себя от варианта не зависят (база 'full' или 'min' по Р-7).
INCOME_TAX_KEYS = ('КПН', 'ИПН с дивидендов', 'ИПН')   # подоходные налоги от прибыли, зависящие от PROFIT_BASIS (ТОО и ИП общего режима)


def _income_tax_variants(row, ip_base: str = 'full', contrib_loss: str | None = None) -> dict:
    """Налоги ТОО или ИП общего режима при обоих вариантах PROFIT_BASIS: {'after': taxes, 'before': taxes}. Убыток прошлых лет (loss_prior_periods)
    уменьшает базу в обоих: НК ст. 339 п. 1 (sources/nk/st_0339.txt:2) для ТОО, ст. 393 п. 1 (sources/nk/st_0393.txt:7: «минус убытки, определенные и
    переносимые в порядке, аналогичном ... статьями 339 – 342») для ИП; решение владельца: десятилетний срок переноса считать соблюдённым.
    contrib_loss: взносы ИП за себя до или после убытка (развилка Р-39, None: nk.total.IP_CONTRIB_LOSS, 'before'), передаётся в total.ip_general."""
    loss = float(getattr(row, 'loss_prior_periods', 0.0) or 0.0)
    loss = loss if loss > 0 else 0.0
    emp = sum(employer_payments(row.type, row.wage_bill, row.employees).values())
    out = {}
    for basis in ('after', 'before'):
        if row.type == 'ip_general':
            ded = emp + out['after'].get('СН', 0.0) if basis == 'before' else 0.0     # СН ИП по НК ст. 557 п. 3, ст. 556 п. 4 из total.ip_general
            out[basis] = total.ip_general(max(row.profit_before_tax, 0.0), year_income=row.turnover, employees=row.employees, ip_base=ip_base,
                                          loss_prior=loss, extra_deductions=ded, contrib_loss=contrib_loss)['taxes']
        else:
            ded = emp if basis == 'before' else 0.0
            out[basis] = total.too_general(row.turnover, row.turnover - row.profit_before_tax + ded, loss_prior=loss)['taxes']
    return out


SUBJECT_TYPES = ('self_employed', 'ip_simplified', 'ip_general', 'farm', 'too_general_small', 'too_general_medium', 'too_general_large', 'too_simplified')
VAT_THRESHOLD = 10_000 * P.mrp   # НК ст. 99 п. 4 пп. 2) (sources/nk/st_0099.txt:15), ст. 101 п. 1 (st_0101.txt:2): обязательная постановка по НДС выше 10 000 МРП


def subject_burden(row, ip_base: str = 'full', profit_basis: str | None = None, opv_min_mzp: bool = True, simpl_rate: float = SIMPL_RATE,
                   monthly_turnover: list | None = None, vat: bool = False, vat_credit: float = 0.0, contrib_loss: str | None = None,
                   vat_export: str | None = None, vat_excess: str | None = None) -> dict:
    """Нагрузка хозяйствующего субъекта за год: налоги режима, взносы за себя, платежи работодателя с фонда оплаты труда (employer_payments).
    profit_basis: None (берётся PROFIT_BASIS), 'after' или 'before'. Кроме ключей 'tax:*' и 'total' (по выбранному варианту) выход содержит
    'income_tax_after', 'income_tax_before' (КПН и ИПН с дивидендов у ТОО общего режима, ИПН у ИП общего режима по каждому варианту) и 'total_before'
    (итог при 'before'); в 'total' и 'tax:*' второй вариант не входит. У форм без налога от прибыли оба числа равны нулю.
    НК ст. 723 п. 1 пп. 1): оборот выше 600 000 МРП не даёт права на упрощённую декларацию: ValueError (subject_row переводит такие субъекты
    на общеустановленный порядок в nk.analysis.nagruzka.normalise_subject до вызова).
    w_run (умолчания = прежнее поведение): ip_base (развилка Р-7) доходит до веток ip_simplified и ip_general (раньше только farm).
    row.type вне SUBJECT_TYPES: ValueError (раньше неизвестный вид молча шёл в ветку упрощёнки ТОО). Самозанятый с работниками (employees > 0):
    ValueError (НК ст. 718 п. 2 пп. 2), «не использующие труд работников»; total.self_employed has_employees).
    opv_min_mzp: право ИП и главы КФХ платить ОПВ с 1 МЗП при меньшем доходе (Соцкодекс ст. 249 п. 1 пп. 2) ч. 4 «вправе»): True пользуется (прежнее), False нет.
    simpl_rate: ставка упрощёнки по решению маслихата (НК ст. 726 ч. 2: 4 % +- не более 50 %, вне 2-6 % ValueError в total.ip_simplified и simplified_year).
    monthly_turnover: оборот по 12 месяцам (сумма = row.turnover) для ip_simplified и too_simplified: месяц превышения 24 000 МРП по ст. 724 п. 1 ч. 2
    (вычет оплаты труда); None: оборот равными долями (прежнее). vat=True: НДС к уплате у ИП и ТОО общего режима, если они на учёте по НДС (vat_registered)
    или оборот выше 10 000 МРП (ст. 101 п. 1): 16 % оборота (ст. 503 п. 1, оборот без НДС) минус входящий НДС vat_credit, не меньше 0 (превышение зачёта
    здесь не учитывается); ключ 'tax:НДС к уплате'. I11a: НДС считает nk.vat_pop.subject_vat (один счёт на ядро): экспорт export_turnover по нулевой ставке
    (ст. 503 п. 4) по vat_export, превышение зачёта по vat_excess (None: VAT_EXPORT, VAT_EXCESS): 'carry' переносится (ст. 510 п. 1), 'refund' возврат
    (ключ 'tax:НДС возврат превышения' со знаком минус); было: 16 % всего оборота, экспорт не выделялся. По умолчанию False: косвенный налог в нагрузку не входит (прежнее, НДС считает nk.analysis.nagruzka).
    contrib_loss (развилка Р-39, решение владельца 10.12.2026): доход ИП общего режима для ОПВ и СО за себя до ('before') или после ('after') переноса убытка
    прошлых лет loss_prior_periods (Соцкодекс ст. 249 п. 1 пп. 2), ст. 245 п. 2, НК ст. 393 п. 1); None: константа nk.total.IP_CONTRIB_LOSS ('before')."""
    basis = PROFIT_BASIS if profit_basis is None else profit_basis
    if basis not in ('after', 'before'):
        raise ValueError(f'profit_basis: {basis!r}, ожидается after или before')
    t = row.type
    if t not in SUBJECT_TYPES:
        raise ValueError(f'type: {t!r} вне {SUBJECT_TYPES}')
    if t == 'self_employed' and int(getattr(row, 'employees', 0) or 0) > 0:
        raise ValueError('self_employed: самозанятый не использует труд работников (НК ст. 718 п. 2 пп. 2)), employees > 0')
    if monthly_turnover is None:
        months = [row.turnover / 12] * 12
    else:
        months = [float(x) for x in monthly_turnover]
        if len(months) != 12 or abs(sum(months) - row.turnover) > 0.01:
            raise ValueError('monthly_turnover: нужно 12 месяцев с суммой row.turnover')
    variants = None
    if t in ('ip_simplified', 'too_simplified') and row.turnover > SIMPL_LIMIT:
        raise ValueError(f'{t}: оборот {row.turnover:.0f} выше предела 600 000 МРП = {SIMPL_LIMIT} (НК ст. 723 п. 1 пп. 1)): упрощённая декларация недоступна')
    if t == 'self_employed':
        r = total.self_employed(row.turnover / 12)
        base = row.turnover
    elif t == 'ip_simplified':
        r = total.ip_simplified(months, [row.wage_bill / 12] * 12, ip_base=ip_base, opv_min_mzp=opv_min_mzp, rate=simpl_rate)
        base = row.turnover
    elif t == 'ip_general':
        variants = _income_tax_variants(row, ip_base, contrib_loss)
        r = {'taxes': variants[basis]}
        base = row.turnover
    elif t == 'farm':
        r = {'taxes': {'ИПН КФХ 0,5%': row.turnover * 0.005}}
        # Е3-22: глава КФХ это ИП (Соцкодекс ст. 248 п. 4 пп. 1) «индивидуальными предпринимателями, в том числе главами крестьянских или фермерских хозяйств, их членами»),
        # платит ОПВ, СО, ВОСМС за себя (ст. 249 п. 1 пп. 2), 244, 245 п. 2; ОСМС ст. 28 п. 3) как ИП; база по Р-7: ip_base 'full' (Б) весь оборот в пределах потолков
        # (как у ИП на упрощёнке, где база дохода = оборот) или 'min' (А) 1 МЗП. Члены КФХ допущением не считаются (в популяции субъект один). СН: освобождение по НК ст. 731 п. 1 пп. 4), режим для КФХ его не платит.
        c = ip_self_contrib(row.turnover / 12, P, ip_base, opv_min_mzp=opv_min_mzp)
        for k, name in (('opv', 'ОПВ за себя'), ('so', 'СО за себя'), ('osms', 'ВОСМС за себя')):
            r['taxes'][name] = c[k] * 12
        base = row.turnover
    else:
        if t.startswith('too_general'):
            variants = _income_tax_variants(row)      # НК ст. 339 п. 1: убыток прошлых лет (loss_prior_periods) уменьшает базу КПН
            r = {'taxes': variants[basis]}
        else:
            r = {'taxes': {'КПН упрощёнка 4%': simplified_year(months, [row.wage_bill / 12] * 12, P, simpl_rate)['tax']}}  # НК ст. 724 п. 1 ч. 2: вычет расходов на оплату труда после 24 000 МРП (11.13)
        base = row.turnover
    taxes = dict(r['taxes'])
    # ОПВР, СО, ООСМС за работников, у ТОО общего режима и СН 6 %; строка без фонда и работников (например SimpleNamespace в poisk.v_farm): платежей нет
    taxes.update(employer_payments(t, getattr(row, 'wage_bill', 0.0), getattr(row, 'employees', 0)))
    if vat and (t == 'ip_general' or t.startswith('too_general')) and (bool(getattr(row, 'vat_registered', False)) or row.turnover > VAT_THRESHOLD):
        from nk.vat_pop import subject_vat
        v = subject_vat(float(row.turnover), float(getattr(row, 'export_turnover', 0.0) or 0.0), vat_credit,
                        export_mode=vat_export, excess_mode=vat_excess)                       # НК ст. 503 п. 1, 4, ст. 101 п. 1, ст. 510 п. 1
        taxes['НДС к уплате'] = max(v['payable'], 0.0)
        if v['refund'] > 0:
            taxes['НДС возврат превышения'] = -v['refund']
    tot = sum(taxes.values())
    inc = {k: sum(v.get(x, 0.0) for x in INCOME_TAX_KEYS) for k, v in variants.items()} if variants else {'after': 0.0, 'before': 0.0}
    tot_before = tot - inc[basis] + inc['before']
    return {'turnover': base, 'total': tot, 'rate': tot / base if base else 0.0, **{f'tax:{k}': v for k, v in taxes.items()},
            'income_tax_after': inc['after'], 'income_tax_before': inc['before'], 'total_before': tot_before}


def run(out=ROOT / 'data/results'):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    h = households(); s = subjects()
    hb = pd.DataFrame([person_burden(r) for r in h.itertuples()]).fillna(0.0)
    hh = pd.concat([h.reset_index(drop=True), hb], axis=1)
    sb = pd.DataFrame([subject_burden(r) for r in s.itertuples()]).fillna(0.0)
    ss = pd.concat([s.reset_index(drop=True), sb.drop(columns=['turnover'])], axis=1)
    hh.to_csv(out / 'households_burden.csv', index=False)
    ss.to_csv(out / 'subjects_burden.csv', index=False)
    summ_h = hh[hh.gross_year > 0].groupby('status').agg(n=('rate', 'size'), gross=('gross_year', 'sum'), tax=('total', 'sum'),
                                                           rate_median=('rate', 'median'))
    summ_h['rate_weighted'] = summ_h.tax / summ_h.gross
    summ_s = ss.groupby('type').agg(n=('rate', 'size'), turnover=('turnover', 'sum'), tax=('total', 'sum'), rate_median=('rate', 'median'))
    summ_s['rate_weighted'] = summ_s.tax / summ_s.turnover
    summ_h.to_csv(out / 'summary_households.csv'); summ_s.to_csv(out / 'summary_subjects.csv')
    return hh, ss, summ_h, summ_s


def plots(hh, ss, out=ROOT / 'reports/img'):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    w = hh[(hh.status == 'worker')]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.scatter(w.income_month / 1e3, w.rate * 100, s=6, alpha=.5)
    ax.set_xscale('log'); ax.set_xlabel('Зарплата в месяц, тыс. тг'); ax.set_ylabel('Нагрузка, % от зарплаты')
    ax.set_title('Работник: полная нагрузка (работник и работодатель)')
    fig.tight_layout(); fig.savefig(out / 'worker_rate.png', dpi=130); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 4))
    for t, g in ss.groupby('type'):
        ax.scatter(g.turnover / 1e6, g.rate * 100, s=6, alpha=.5, label=t)
    ax.set_xscale('log'); ax.set_xlabel('Оборот за год, млн тг'); ax.set_ylabel('Нагрузка, % оборота'); ax.legend(fontsize=6)
    ax.set_title('Субъекты: нагрузка по формам')
    fig.tight_layout(); fig.savefig(out / 'subjects_rate.png', dpi=130); plt.close(fig)


if __name__ == '__main__':
    hh, ss, a, b = run(); plots(hh, ss)
    print(a.round(3)); print(b.round(3))
