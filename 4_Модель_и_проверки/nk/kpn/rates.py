"""КПН: ставки по объектам и видам деятельности, налоговый период, декларация (НК ст. 357-359)."""
from datetime import date
from typing import Optional
from nk.kpn.core import rate as activity_rate, COOP_READING, COOP_READINGS

RATE_AT_SOURCE = 0.15          # ст. 357 п. 1 пп. 2)
RATE_NONRESIDENT_PE = 0.15     # пп. 4)
RATE_CFC = 0.20                # пп. 5)
RATE_BANK_AND_CASINO = 0.25    # п. 2 пп. 4)
RATE_OTHER = 0.20              # п. 2 пп. 5)


def object_rate(obj: str) -> float:
    """НК ст. 357 п. 1: ставка по объекту обложения: доход у источника выплаты 15% (кроме доходов нерезидентов, ст. 682), чистый доход нерезидента через постоянное
    учреждение 15%, облагаемый доход КИК 20%; налогооблагаемый доход по видам деятельности (п. 2): nk.kpn.core.rate (импортирован здесь как activity_rate), kpn_by_activity."""
    return {'source': RATE_AT_SOURCE, 'nonresident_pe': RATE_NONRESIDENT_PE, 'cfc': RATE_CFC}[obj]


def kpn_by_activity(taxable: float, activity: str, year: int = 2026, coop_has_land: bool = True, coop_beekeeping: bool = False, *,
                    own_production: bool = True, coop_pp1_income: bool = False, coop_bee_production: bool = True, coop_bee_processing: bool = True,
                    reading_r39_6: str = COOP_READING, nonprofit_330: bool = False, social_org: Optional[dict] = None, sme_lending_part: float = 0.0,
                    second_tier_bank: bool = True, reduction_337: float = 0.0, losses_carried: float = 0.0) -> float:
    """НК ст. 357 п. 2: 3% сельхозпроизводители, 6% сельхозкооперативы, 5% (2026) и 10% (с 2027) социальная сфера, 25% банки и казино, 20% иное.
    Пачка p20 (новые параметры только по имени, по умолчанию прежнее поведение; sources/nk/st_0357.txt:8-17):
    year до 2026: ValueError (НК ст. 848 п. 1: кодекс вводится в действие с 1 января 2026 года, ставок за прежние годы в нём нет).
    База (НК ст. 345 п. 2): taxable минус уменьшение по ст. 337 (reduction_337) минус переносимые убытки (losses_carried, ст. 339-344), не ниже 0.
    'agri': own_production=False (переработка не собственной продукции): пп. 1) не применяется, ставка пп. 5).
    'agri_coop': coop_pp1_income=True (доход, соответствующий пп. 1), пп. 2) «кроме соответствующих подпункту 1)»): 3 %. Ст. 16 п. 2 ч. 2, развилка Р3.9-6:
    кооператив пчеловодства (coop_beekeeping) освобождается от требования о земле при производстве продуктов пчеловодства (coop_bee_production) и
    переработке и реализации продукции собственного производства (coop_bee_processing): reading_r39_6='B' (по умолчанию, константа nk.kpn.core.COOP_READING, общая с kpn_year; решение владельца 10.12.2026) любая часть, 'A' обе части.
    'social': nonprofit_330=True (НКО, применяющая ст. 330): ставка пп. 3) не применяется, исчисленный налог по пп. 5) (уменьшение на 100 % по ст. 330
    делает social_org_kpn); social_org: аргументы social_org_kpn (social_part, reading Р3.2-11, gross_income, social_gross, art15_p3_income,
    excise_income): признание по ст. 15 и вариант развилки; без него, как раньше, вся база по ставке пп. 3) (вариант Б).
    'bank': sme_lending_part (доход от кредитования субъектов предпринимательства, пп. 5) 20 %, через bank_kpn); second_tier_bank=False: не банк
    второго уровня, ставка пп. 5)."""
    if year < 2026:
        raise ValueError(f'НК ст. 848 п. 1: ставки ст. 357 действуют с 2026 года, передан {year}')
    if reading_r39_6 not in COOP_READINGS:
        raise ValueError(f"reading_r39_6 {reading_r39_6!r}: допустимы 'A', 'B'")
    base = max(taxable - reduction_337 - losses_carried, 0.0)       # НК ст. 345 п. 2
    if activity == 'agri' and not own_production:                  # НК ст. 357 п. 2 пп. 1): переработка продукции собственного производства
        activity = 'other'
    if activity == 'agri_coop':    # ст. 16 п. 2: без земли (не пчеловодство) положения для кооперативов не применяются: ставка пп. 5)
        from nk.kpn.status import agri_coop_provisions_apply
        bee_parts = (coop_bee_production and coop_bee_processing) if reading_r39_6 == 'A' else (coop_bee_production or coop_bee_processing)
        if not agri_coop_provisions_apply(coop_has_land, coop_beekeeping and bee_parts):
            activity = 'other'
        elif coop_pp1_income:      # НК ст. 357 п. 2 пп. 2) «кроме соответствующих подпункту 1)»
            activity = 'agri'
    if activity == 'social':
        if nonprofit_330:          # НК ст. 357 п. 2 пп. 3) «кроме применяющих статью 330»
            activity = 'other'
        elif social_org is not None:
            return social_org_kpn(base, year=year, **social_org)
    if activity == 'bank':
        if not second_tier_bank:   # НК ст. 357 п. 2 пп. 4): только банки второго уровня
            activity = 'other'
        elif sme_lending_part:
            return bank_kpn(base, sme_lending_part)
    return base * activity_rate(activity, year)


def social_org_kpn(taxable: float, social_part: float, year: int = 2026, reading: str = 'A', gross_income: float | None = None, social_gross: float | None = None,
                   art15_p3_income: float = 0.0, excise_income: float = 0.0, *, nonprofit_330: bool = False, other_activity: str = 'other') -> float:
    """НК ст. 15 п. 1, ст. 357 п. 2 пп. 3): организация социальной сферы (доходы от видов деятельности не менее 90% совокупного годового дохода).
    Р3.2-11 (Б3-87): пп. 3) говорит «налогооблагаемый доход ... от деятельности организаций, осуществляющих деятельность в социальной сфере».
    Вариант A (в карте обрывов): 5% (2026) или 10% (с 2027) только с доли социальных видов, остальное 20% (пп. 5)).
    Вариант B (как nk.kpn.core.rate('social') и compare.too_social): организация признана социальной, ставка пп. 3) со всего
    налогооблагаемого дохода. Доля ниже 90%: общая ставка 20% со всего дохода. Пример R = 60 млн, ровно 90%, 2026: A 3 900 000, B 3 000 000.
    Б3-91 п. 4: НК ст. 15 п. 1 считает 90% от СОВОКУПНОГО ГОДОВОГО ДОХОДА, а не от налогооблагаемого. По умолчанию (gross_income не задан) доля берётся от налогооблагаемого
    дохода: верно только при отсутствии затрат. Заданы gross_income (СГД) и social_gross (СГД от социальных видов): доля считается по ним. Пример: СГД 100 млн, соцдоход 90 млн
    с затратами 80 млн, иной 10 млн без затрат: по СГД 90% (социальная организация), по налогооблагаемому 10 / 20 = 50% (общая ставка).
    Б3-93 п. 1: при заданном СГД доля считается как в nk.kpn.status.social_sphere_org: к доходу видов деятельности добавляются доходы НК ст. 15 п. 3 (art15_p3_income:
    безвозмездное имущество, взносы, вознаграждения по депозитам, курсовая разница), а доход от подакцизных товаров (excise_income > 0, п. 4) исключает признание.
    Пример: СГД 100 млн, соцдоход 85 млн, депозиты 6 млн (91%), налогооблагаемый 20 млн, из них социальный 10 млн: A 2 500 000, B 1 000 000; с подакцизным доходом 1 тг: 4 000 000.
    К-1.2: доход от подакцизных товаров (excise_income > 0) исключает признание и тогда, когда СГД не задан (ст. 15 п. 4 от способа расчёта доли не зависит):
    раньше без gross_income он не учитывался. Пример: налогооблагаемый доход 20 млн, весь социальный, подакцизный доход 1 тг, СГД не задан: 4 000 000 (было 1 000 000).
    Пачка p20: СГД не задан: СГД принимается равным налогооблагаемому доходу (затрат нет, это подстановка) и признание проверяется nk.kpn.status.social_sphere_org
    с доходами НК ст. 15 п. 3 (art15_p3_income; раньше в этой ветке они отбрасывались). Пример: налогооблагаемый 20 млн, социальный 17 млн, депозиты 1 млн:
    90 %, вариант А 1 450 000 (было 4 000 000).
    nonprofit_330 (НК ст. 357 п. 2 пп. 3) «кроме применяющих статью 330», ст. 330, sources/nk/st_0330.txt:2): некоммерческая организация, признанная
    организацией социальной сферы, уменьшает исчисленный КПН на 100 %: к уплате 0.
    other_activity: вид деятельности несоциальной части дохода (ключ nk.kpn.core.RATES: 'other' по умолчанию, 'agri', 'agri_coop', 'bank', 'casino'):
    ставка пп. 1), 2), 4) или 5) вместо всегда 20 %; иначе ValueError. Пример: несоциальные 2 млн от производства сельхозпродукции: 60 000 вместо 400 000."""
    from nk.kpn.core import RATES
    t = max(taxable, 0.0)
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if other_activity not in RATES:
        raise ValueError(f'other_activity {other_activity!r}: допустимы {tuple(RATES)}')
    other_rate = activity_rate(other_activity, year)

    def not_social() -> float:          # общий порядок: социальная часть по пп. 5), остальная по своему виду деятельности
        sp = min(max(social_part, 0.0), t)
        return sp * activity_rate('other', year) + (t - sp) * other_rate
    if excise_income > 0:      # НК ст. 15 п. 4: организация, получающая доходы от производства и реализации подакцизных товаров, к социальной сфере не относится
        return not_social()
    from nk.kpn.status import social_sphere_org
    if gross_income is not None:
        sg = social_gross if social_gross is not None else social_part
        share = 1.0 if social_sphere_org(gross_income, sg, art15_p3_income, excise_income) else 0.0
    else:                      # НК ст. 15 п. 1, 3: СГД не задан: принимается равным налогооблагаемому доходу
        share = 1.0 if t and social_sphere_org(t, social_part, art15_p3_income, excise_income) else 0.0
    if share < 0.9:
        return not_social()
    if nonprofit_330:          # НК ст. 330: уменьшение исчисленного КПН на 100 %
        return 0.0
    if reading == 'B':
        return t * activity_rate('social', year)
    return social_part * activity_rate('social', year) + (t - social_part) * other_rate


def bank_kpn(taxable_total: float, sme_lending_part: float) -> float:
    """НК ст. 357 п. 2 пп. 4): банки второго уровня 25%, кроме налогооблагаемого дохода от кредитования субъектов предпринимательства, он облагается по ставке пп. 5) (20%)."""
    sme = min(max(sme_lending_part, 0.0), max(taxable_total, 0.0))
    return (max(taxable_total, 0.0) - sme) * RATE_BANK_AND_CASINO + sme * RATE_OTHER


def agri_with_subsidies(taxable_agri: float, subsidy_part: float, activity: str = 'agri', year: int = 2026,
                        coop_has_land: bool = True, coop_beekeeping: bool = False) -> float:
    """НК ст. 357 п. 3: бюджетные субсидии производителям сельхозпродукции относятся к доходам от деятельности по пп. 1), 2) п. 2: субсидии входят в базу по ставке
    вида деятельности: activity 'agri' (пп. 1): 3%) или 'agri_coop' (пп. 2): 6%). taxable_agri: доход без субсидий, subsidy_part: субсидии.
    Пример: субсидии сельхозкооперативу 1 000 000 тг: КПН 60 000."""
    if activity not in ('agri', 'agri_coop'):
        raise ValueError(activity)
    if activity == 'agri_coop':    # ст. 16 п. 2: кооператив без земли (не пчеловодство) под пп. 2) не подпадает: общая ставка пп. 5)
        from nk.kpn.status import agri_coop_provisions_apply
        if not agri_coop_provisions_apply(coop_has_land, coop_beekeeping):
            return (taxable_agri + subsidy_part) * activity_rate('other', year)
    return (taxable_agri + subsidy_part) * activity_rate(activity, year)


def tax_period(created: Optional[date] = None, liquidated: Optional[date] = None, simplified_months: int = 0, year: int = 2026, *,
               terminated: bool = True, simplified_exclusive: bool = True) -> tuple:
    """НК ст. 358 п. 1-5: календарный год; созданное позже: от дня создания; ликвидированное или реорганизованное: до дня завершения; период исключительно на упрощёнке
    в налоговый период не включается. Возвращает (начало, конец, месяцев исключено).
    Пачка p20 (sources/nk/st_0358.txt:2-7): создано после 31 декабря года year или ликвидировано до 1 января: налогового периода в этом году нет, ValueError
    (раньше начало периода выходило позже конца). terminated=False: дата liquidated относится к реорганизации, при которой лицо не прекращается
    (присоединение к нему, выделение из него): период не кончается этой датой. simplified_months больше месяцев периода: ValueError (п. 5: исключить
    можно только время внутри периода). simplified_exclusive=False: в эти месяцы были и доходы вне режима упрощённой декларации («исключительно» в п. 5
    не выполнено): ничего не исключается."""
    if created and created > date(year, 12, 31):
        raise ValueError(f'НК ст. 358 п. 2: лицо создано {created}, налогового периода в {year} году нет')
    if liquidated and terminated and liquidated < date(year, 1, 1):
        raise ValueError(f'НК ст. 358 п. 3: лицо ликвидировано {liquidated}, налогового периода в {year} году нет')
    a = created if created and created > date(year, 1, 1) else date(year, 1, 1)
    b = liquidated if terminated and liquidated and liquidated < date(year, 12, 31) else date(year, 12, 31)
    if b < a:
        raise ValueError(f'НК ст. 358 п. 4: день завершения {b} раньше дня создания {a}')
    months = (b.year - a.year) * 12 + b.month - a.month + 1       # календарные месяцы, которых касается период
    if not 0 <= simplified_months <= months:
        raise ValueError(f'НК ст. 358 п. 5: simplified_months {simplified_months} вне 0..{months} (месяцев в периоде)')
    return a, b, (simplified_months if simplified_exclusive else 0)


def declaration_required(special_simplified_only: bool, payer: bool = True) -> bool:
    """НК ст. 359 п. 1, 3: декларацию по КПН представляют плательщики КПН; применяющее упрощёнку не представляет по доходам режима."""
    return payer and not special_simplified_only


# --- М-1 часть 41 (обязательный список аудитора 5, № 59-61): варианты с «неизвестно» (nk/core/tri.py) ---
from nk.core.tri import UNKNOWN, by_cases3


def _unk_r(x) -> bool:
    return x is None or x is UNKNOWN


def kpn_by_activity_3vl(taxable, activity: str, year: int = 2026, coop_has_land=UNKNOWN, coop_beekeeping=UNKNOWN):
    """Вариант kpn_by_activity с «неизвестно» (М-1): НК ст. 357 п. 2 пп. 2), 5), ст. 16 п. 2: положения для сельскохозяйственных кооперативов «применяются при
    наличии земельных участков на правах частной собственности и (или) землепользования», требование «не распространяется» на кооперативы пчеловодства.
    В основной функции земля по умолчанию есть (ставка 6%). Здесь оба факта: True, False, None или UNKNOWN. Для activity, отличной от 'agri_coop', факты
    результата не меняют. Кооператив: установлена земля или пчеловодство: 6%; оба «нет»: 20%; иначе UNKNOWN (кроме неположительного дохода: 0).
    Пример: кооператив, налогооблагаемый доход 1 000 000, земля не задана, пчеловодство «нет»: UNKNOWN (60 000 или 200 000)."""
    if _unk_r(taxable):
        return UNKNOWN
    return by_cases3(kpn_by_activity, {'coop_has_land': (True, False), 'coop_beekeeping': (True, False)}, taxable=taxable, activity=activity, year=year,
                     coop_has_land=coop_has_land, coop_beekeeping=coop_beekeeping)


def agri_with_subsidies_3vl(taxable_agri, subsidy_part, activity: str = 'agri', year: int = 2026, coop_has_land=UNKNOWN, coop_beekeeping=UNKNOWN):
    """Вариант agri_with_subsidies с «неизвестно» (М-1): НК ст. 357 п. 3, п. 2 пп. 1), 2), 5), ст. 16 п. 2. Наличие земли у кооператива (в основной функции по
    умолчанию «да») и пчеловодство не подставляются; для activity='agri' факты результата не меняют. Сумма дохода или субсидий не задана: UNKNOWN.
    Пример: субсидии кооперативу 1 000 000, земля и пчеловодство не заданы: UNKNOWN (60 000 или 200 000); земля есть: 60 000."""
    if _unk_r(taxable_agri) or _unk_r(subsidy_part):
        return UNKNOWN
    return by_cases3(agri_with_subsidies, {'coop_has_land': (True, False), 'coop_beekeeping': (True, False)}, taxable_agri=taxable_agri,
                     subsidy_part=subsidy_part, activity=activity, year=year, coop_has_land=coop_has_land, coop_beekeeping=coop_beekeeping)


def social_org_kpn_3vl(taxable, social_part, year: int = 2026, reading: str = 'A', gross_income=UNKNOWN, social_gross=UNKNOWN,
                       art15_p3_income: float = 0.0, excise_income: float = 0.0):
    """Вариант social_org_kpn с «неизвестно» (М-1): НК ст. 15 п. 1 (доходы от видов деятельности п. 2 с учётом доходов п. 3 «составляют не менее 90 процентов
    совокупного годового дохода»), п. 4 (подакцизные товары), ст. 357 п. 2 пп. 3), 5). В основной функции без СГД доля считается от налогооблагаемого дохода,
    это подстановка. Здесь gross_income (СГД) и social_gross (доход от видов деятельности п. 2 в СГД): число, None или UNKNOWN; reading: переключатель Р3.2-11.
    Не задан СГД: перебираются наименьший возможный СГД (доход п. 2 плюс доходы п. 3) и заведомо больший; не задан доход п. 2: перебираются 0 и весь СГД;
    не заданы оба: перебираются признание и непризнание организацией социальной сферы. Доход от подакцизных товаров (п. 4) или нулевая сумма доходов п. 2 и п. 3
    исключают признание при любом СГД. Исход известен, если все доопределения дают одну сумму (например, налогооблагаемый доход 0), иначе UNKNOWN.
    Пример: налогооблагаемый доход 20 000 000, из них социальный 10 000 000, СГД не задан, вариант А, 2026 год: UNKNOWN (2 500 000 или 4 000 000)."""
    if _unk_r(taxable) or _unk_r(social_part):
        return UNKNOWN
    from nk.kpn.status import SHARE_MIN           # НК ст. 15 п. 1: не менее 90 процентов совокупного годового дохода
    g_unk, s_unk = _unk_r(gross_income), _unk_r(social_gross)
    p3 = art15_p3_income
    if g_unk and s_unk:       # (СГД, доход п. 2): сначала сочетание с признанием, затем без признания
        cases = ((1.0 + p3, 1.0), (p3 / SHARE_MIN * 2.0 + 1.0, 0.0))
    elif g_unk:               # СГД не меньше суммы доходов п. 2 и п. 3
        low = social_gross + p3
        cases = ((low, social_gross), (low / SHARE_MIN * 2.0 + 1.0, social_gross))
    elif s_unk:               # доход п. 2 от 0 до СГД за вычетом доходов п. 3
        cases = ((gross_income, 0.0), (gross_income, max(gross_income - p3, 0.0)))
    else:
        cases = ((gross_income, social_gross),)
    outs = {social_org_kpn(taxable, social_part, year, reading, g, s, p3, excise_income) for g, s in cases}
    return outs.pop() if len(outs) == 1 else UNKNOWN
