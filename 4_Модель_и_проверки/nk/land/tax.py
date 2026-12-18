"""Земельный налог (НК ст. 570-587, главы 62-65). Ставки: nk/land/tables.json (разбор sources/nk/st_0576, 0577, 0578 скриптом
tools/make_land_tables.py). Деньги: тенге. Агро и промышленность вне населённых пунктов: ставка за 1 га; населённые пункты: за 1 кв. м."""
import json
from dataclasses import dataclass, field
from pathlib import Path

T = json.loads((Path(__file__).with_name('tables.json')).read_text(encoding='utf-8'))
M2_IN_HA = 10_000
UNUSED_CONSTRUCTION_MULT = 10        # НК ст. 581 п. 4
UNUSED_AGRI_MULT = 40                # НК ст. 581 п. 5
AZS_CASINO_MULT = 10                 # НК ст. 581 п. 1, 2
LOCAL_ADJ_MAX = 0.50                 # НК ст. 582 п. 1
INDUSTRY_CUT_MAX = 0.30              # НК ст. 579 п. 2
NOT_TAXED = ('protected', 'forest', 'water', 'reserve', 'nuclear_safety')   # НК ст. 570 п. 3 пп. 1)-5)
PROTECTED_USES = ('', 'agri', 'other')   # НК ст. 580 п. 1 (сельскохозяйственные цели), п. 2 (иные цели); '' не предоставлены
CATEGORIES = ('defense', 'defense_agri_use', 'defense_other_use', 'rail_forest_belt', 'agri', 'settlement', 'industry_outside', 'industry_inside', 'industry_airfield', 'industry_airport',
              'protected', 'forest', 'water', 'reserve', 'nuclear_safety')


@dataclass
class Parcel:
    category: str
    area: float                       # га для agri и industry_outside/airfield, кв. м для settlement/industry_inside/airport
    bonitet: float | None = None      # балл бонитета (agri, industry_outside)
    zone: str = 'steppe'              # 'steppe' (степная, сухостепная) | 'desert' (полупустынная, пустынная, предгорно-пустынная)
    row: int | None = None            # строка таблицы ст. 577 (1-20, 22, 23, 25, 26, 29, 30; 27, 28 через centre_rate)
    housing: bool = False             # земли, занятые жилищным фондом (графа 4)
    centre_rate: float | None = None  # ставка областного центра для строк 27, 28 (графа 3 или 4)
    use: str = ''                     # '' | 'azs' | 'casino' | 'parking'
    unused_construction: bool = False  # ст. 581 п. 4 (с даты вручения предписания)
    unused_agri: bool = False         # ст. 581 п. 5
    distressed_assets_org: bool = False   # ст. 581 п. 4, 5: организация по улучшению кредитных портфелей БВУ (единственный акционер Правительство) и её дочерние компании
    protected_use: str = ''           # для protected/forest/water: 'agri' | 'other' | '' (не предоставлены)
    nearby_row: int | None = None     # строка ст. 577 близлежащего населённого пункта (определяет местный представительный орган), для АЗС, казино, паркингов на землях других категорий (ст. 581 п. 1-3, ч. 2)
    granted_permanent: bool = False   # ст. 570 п. 3 ч. 2: передача в постоянное или первичное безвозмездное временное пользование


# НК ст. 576 п. 2 называет степную и сухостепную зоны, п. 3 полупустынную, пустынную и предгорно-пустынную. Ставок для других
# почвенно-климатических зон (лесостепная, лесная, горные) в статье нет (А3-96 п. 1, пробел, ст. 27). Прежний код молча считал любую
# другую зону по таблице п. 3 (при балле 50: 96,5 тг/га вместо 193 тг/га п. 2). Теперь незнакомая зона по умолчанию ошибка;
# переключатель UNLISTED_ZONE_AS: 'error' (по умолчанию), 'steppe' (таблица п. 2) или 'desert' (таблица п. 3, прежнее поведение).
UNLISTED_ZONE_AS = 'error'
ZONE_TABLE = {'steppe': 'steppe', 'dry_steppe': 'steppe', 'desert': 'desert', 'semi_desert': 'desert', 'foothill_desert': 'desert'}


def bonitet_rate(zone: str, ball: float) -> float:
    """НК ст. 576 п. 2, 3: ставка за 1 га по баллу бонитета; свыше 100 - отдельная строка. Зона вне п. 2 и 3: см. UNLISTED_ZONE_AS."""
    key = ZONE_TABLE.get(zone)
    if key is None:
        if UNLISTED_ZONE_AS not in ('steppe', 'desert'):
            raise ValueError(f'НК ст. 576: ставки для зоны {zone!r} не установлены (п. 2: степная, сухостепная; п. 3: полупустынная, пустынная, предгорно-пустынная)')
        key = UNLISTED_ZONE_AS
    tab = T[key]
    return tab['over100'] if ball > 100 else tab[str(int(ball))]


def industry_rate(ball: float | None, adjacent: list[float] | None = None, policy: str = 'mean') -> float:
    """НК ст. 578 п. 1: ставка за 1 га по баллам бонитета 0-100 и свыше 100.
    ball=None (балл определить невозможно, ст. 583 п. 7): балл смежных земель adjacent через bonitet_when_unknown(adjacent, policy), Р2-5:
    'mean' (по умолчанию), 'min', 'max'. Пример (Н3.6-12): аэродром, смежные баллы 0 и 100: 'mean' 50: 2 582,34; 'min' 0: 48,25.
    ball=None без adjacent: ValueError (ставка не определена)."""
    if ball is None:
        ball = bonitet_when_unknown(adjacent or [], policy)
    tab = T['industry']
    return tab['over100'] if ball > 100 else tab[str(int(ball))]


def settlement_rate(row: int, housing: bool = False, centre_rate: float | None = None, centre_row: int | None = None) -> float:
    """НК ст. 577: ставка за 1 кв. м. Строки 27, 28: 85 и 75 процентов от ставки областного центра (centre_rate), графа 4 для жилья: 0,39 и 0,19.
    Р2-5 (docs/v2/razvilki.md:28): какой город считать «областным центром», норма не называет (для Абайской, Жетысуской, Улытауской областей
    центр новый или прежний). Выбор делает вызывающий: centre_rate (ставка) или centre_row (строка таблицы ст. 577 с городом-центром, 4-20;
    ставка графы 3 берётся из таблицы). Пример: город областного значения Абайской области: А центр Семей (строка 17, 8,68): 7,378;
    Б прежний центр Усть-Каменогорск (строка 14, 9,65): 8,2025. Для строк 27, 28 графы 3 без центра или с обоими входами: ValueError."""
    if centre_row is not None:
        if centre_rate is not None:
            raise ValueError('задайте centre_rate или centre_row, не оба (НК ст. 577 строки 27, 28)')
        if not 4 <= centre_row <= 20:
            raise ValueError(f'centre_row {centre_row}: областные центры в таблице ст. 577 строки 4-20')
        centre_rate = T['settlements'][str(centre_row)]['non_housing']
    if row in (27, 28) and not housing and centre_rate is None:
        raise ValueError('НК ст. 577 строки 27, 28: нужна ставка областного центра (centre_rate или centre_row, Р2-5)')
    if row == 27:
        return 0.39 if housing else round(0.85 * centre_rate, 4)
    if row == 28:
        return 0.19 if housing else round(0.75 * centre_rate, 4)
    r = T['settlements'][str(row)]
    return r['housing'] if housing else r['non_housing']


def taxable_category(p: Parcel) -> bool:
    """НК ст. 570 п. 3: не облагаются ООПТ, лесной фонд, водный фонд, земли запаса, зона ядерной безопасности. Часть 2: ООПТ, лесной и
    водный фонд, переданные в постоянное или первичное безвозмездное временное пользование, облагаются по ст. 580; земли запаса и
    зоны ядерной безопасности и после передачи не облагаются. Категория вне CATEGORIES: ValueError (опечатка в категории ООПТ не даёт налог)."""
    if p.category not in CATEGORIES:
        raise ValueError(f'категория земель {p.category!r} вне перечня {CATEGORIES} (НК ст. 570)')
    if p.category in ('reserve', 'nuclear_safety'):
        return False
    if p.category in ('protected', 'forest', 'water'):
        return p.granted_permanent
    return True


# А3-96 п. 2 (строка 934 opredelennost_model_razbor.csv): земли обороны, временно используемые другими землепользователями НЕ для сельского хозяйства.
# НК ст. 578 п. 2 исключает «земли, временно используемые другими землепользователями» из ставок п. 1, п. 3 даёт ставку только при предоставлении
# «для сельскохозяйственных целей»: ставка для несельхозного временного пользования (склад, полигон, аренда под промышленность) в норме не названа
# (пробел, ст. 27). Переключатель DEFENSE_OTHER_USE_AS: 'error' (по умолчанию), 'industry' (ставки п. 1 по баллу бонитета, чтение: исключение п. 2
# не отменяет категорию «земли обороны вне населённых пунктов» и ставку п. 1) или 'zero' (налог не начисляется, чтение: ставки нет, значит нет обязательства).
# Масштаб (Б2-58): плательщик по НК ст. 571 п. 1 только собственник, постоянный и первичный безвозмездный временный землепользователь, поэтому временный
# пользователь оборонной земли плательщиком не становится, налог остаётся у держателя; государственные учреждения не плательщики (ст. 571 п. 3 пп. 2)).
# Пробел ставки ст. 578 п. 2, 3 влияет на сумму только у держателей оборонной земли, не являющихся госучреждениями (госпредприятия и прочие).
# Пример: 10 га, балл 30: 'industry' 15 922,5 тг (1 592,25 тг/га), 'zero' 0, 'error' расчёт невозможен.
DEFENSE_OTHER_USE_AS = 'error'


def base_rate(p: Parcel, reading: str = 'A', text: str = 'rus', x40_scope: str = 'A', local_581_mult: float | None = None,
              prescription_served: bool = True) -> float:
    """Базовая ставка за единицу площади (га или кв. м) с учётом категории (ст. 576-581), без местной корректировки и коэффициентов.
    Развилка Р2-А2-2 (наложение множителей ст. 581 п. 1 и п. 4 для АЗС и казино на неиспользуемом под строительство участке): 'A' (по умолчанию) произведение x100;
    'B' п. 4 действует на базовую ставку ст. 577, итог x10 (множитель п. 1 не накладывается второй раз). Пример: АЗС в Астане, 1 000 кв. м, 19,30: A 1 930 000, B 193 000.
    Развилка Р-32 (ст. 581 п. 5, В3-110): x40 «по земельным участкам сельскохозяйственного назначения»: 'A' (по умолчанию) только категория земель 'agri', у земель обороны, полос отвода, ООПТ, лесного и водного фонда
    в сельхозпользовании (ст. 578 п. 3, 4, ст. 580 п. 1) x40 нет; 'B' по назначению использования: x40 и у них. Пример: 10 га леса в сельхозпользовании, балл 40: A 1 206, B 48 240 тг.
    reading и x40_scope вне ('A', 'B'): ValueError.
    local_581_mult: решение местного представительного органа по ст. 581 (sources/nk/st_0581.txt:4, 8, 11): АЗС и казино: множитель к ставке
    ст. 577 от 1 до 10 вместо 10 (п. 1 ч. 3, п. 2 ч. 4: «могут быть уменьшены, но не менее установленных статьей 577»); паркинги: от 1 до 10
    вместо 1 (п. 3 ч. 3: «могут быть увеличены, но не более чем в десять раз»). None: решения нет (АЗС, казино 10, паркинг 1).
    Пример: АЗС в Астане (строка 3): 193 / при множителе 1: 19,30; паркинг: 19,30 / при множителе 10: 193.
    prescription_served=False: предписание ст. 581 п. 4, 5 ещё не вручено (надбавки x10 и x40 действуют «с даты вручения»): ставка без надбавки;
    часть года до и после вручения задаёт вызывающий (annual_tax(increased_months=...)).
    АЗС, казино, паркинги на землях других категорий без nearby_row: ValueError (ст. 581 п. 1-3 ч. 2: ставка только по близлежащему пункту)."""
    # Р3.4-6 (Н3.4-18): text='kaz': земли промышленности в черте населённого пункта, занятые аэропортами, по ставкам ст. 578 (казахский текст ст. 579 п. 3 ч. 2), а не ст. 577 (русский текст)
    c = p.category
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    if reading not in ('A', 'B'):
        raise ValueError(f"reading вне ('A', 'B'): {reading!r} (Р2-А2-2)")
    if x40_scope not in ('A', 'B'):
        raise ValueError(f"x40_scope вне ('A', 'B'): {x40_scope!r} (Р-32)")
    if local_581_mult is not None:
        if p.use not in ('azs', 'casino', 'parking'):
            raise ValueError('local_581_mult только для АЗС, казино, паркингов (НК ст. 581 п. 1-3)')
        if p.use == 'parking':
            parking_local_multiplier(local_581_mult)
        else:
            azs_local_factor(local_581_mult)
    m581 = (local_581_mult if local_581_mult is not None else AZS_CASINO_MULT) if p.use in ('azs', 'casino') else (local_581_mult or 1)
    if p.use in ('azs', 'casino', 'parking') and c not in ('settlement', 'industry_inside', 'industry_airport') and not p.nearby_row:
        raise ValueError('НК ст. 581 п. 1-3 ч. 2: для земель других категорий нужна строка ст. 577 близлежащего населённого пункта (nearby_row)')
    if not prescription_served:                          # ст. 581 п. 4, 5: надбавки с даты вручения предписания
        from dataclasses import replace
        p = replace(p, unused_agri=False, unused_construction=False)
    if text == 'kaz' and c == 'industry_airport':
        c = 'industry_outside'
    if p.distressed_assets_org:                          # ст. 581 п. 4, 5: надбавки не применяются
        from dataclasses import replace
        p = replace(p, unused_agri=False, unused_construction=False)
    if p.use in ('azs', 'casino', 'parking') and c not in ('settlement', 'industry_inside', 'industry_airport') and p.nearby_row:
        # ст. 581 п. 1-3 часть вторая: земли других категорий: ставка графы 3 ст. 577 близлежащего населённого пункта (АЗС и казино x10); площадь здесь в га
        r = settlement_rate(p.nearby_row, False, p.centre_rate) * m581 * M2_IN_HA
        if p.unused_construction and p.nearby_row not in (27, 28, 29, 30) and not (reading == 'B' and p.use in ('azs', 'casino')):
            r *= UNUSED_CONSTRUCTION_MULT
        return r
    if c == 'defense_other_use':                        # ст. 578 п. 2, 3: ставка не названа (А3-96 п. 2)
        if DEFENSE_OTHER_USE_AS == 'industry':
            return industry_rate(p.bonitet)
        if DEFENSE_OTHER_USE_AS == 'zero':
            return 0.0
        raise ValueError("НК ст. 578 п. 2, 3: ставка для оборонных земель во временном несельскохозяйственном использовании другими землепользователями не установлена (А3-96 п. 2), задайте tax.DEFENSE_OTHER_USE_AS")
    if c in ('agri', 'defense_agri_use', 'rail_forest_belt'):   # ст. 578 п. 3, 4: ставки ст. 576 с учётом ст. 582 п. 1
        r = bonitet_rate(p.zone, p.bonitet)
        return r * (UNUSED_AGRI_MULT if p.unused_agri and (c == 'agri' or x40_scope == 'B') else 1)
    if c in ('protected', 'forest', 'water'):          # ст. 580
        if p.protected_use == 'agri':
            return bonitet_rate(p.zone, p.bonitet) * (UNUSED_AGRI_MULT if p.unused_agri and x40_scope == 'B' else 1)
        # ст. 580 п. 2: «по ставкам, установленным статьей 578»; ст. 581 п. 4 увеличивает ставки ст. 578 в десять раз
        return industry_rate(p.bonitet) * (UNUSED_CONSTRUCTION_MULT if p.unused_construction else 1)
    if c in ('industry_outside', 'industry_airfield', 'defense'):  # ст. 578 п. 1; аэродромы в черте: ст. 579 п. 3 ч. 1
        r = industry_rate(p.bonitet)
        return r * (UNUSED_CONSTRUCTION_MULT if p.unused_construction else 1)
    if c in ('settlement', 'industry_inside', 'industry_airport'):
        r = settlement_rate(p.row, p.housing, p.centre_rate)
        if p.use in ('azs', 'casino'):                 # ст. 581 п. 1, 2: графа 3 (не жильё) ×10 (по решению местного органа от x1)
            r = settlement_rate(p.row, False, p.centre_rate) * m581
        elif p.use == 'parking':                       # ст. 581 п. 3: графа 3 (по решению местного органа до x10)
            r = settlement_rate(p.row, False, p.centre_rate) * m581
        if p.unused_construction and p.row not in (27, 28, 29, 30):   # ст. 581 п. 4: кроме строк 27-30
            if not (reading == 'B' and p.use in ('azs', 'casino')):    # вариант Б: x10 по п. 1 и п. 4 не перемножаются
                r *= UNUSED_CONSTRUCTION_MULT
        return r
    raise ValueError(c)


def local_factor(adj: float, category: str, use: str = '', unused: bool = False, reading_576: str = 'A', protected_use: str = '',
                 individual: bool = False, published: bool = True, zoning_based: bool = True,
                 decision_date=None, tax_year: int | None = None, late_reading: str = 'A') -> float:
    """НК ст. 582 п. 1: местный орган вправе понизить или повысить ставки ст. 577 и 578 не более чем на 50 процентов (adj от -0,5 до +0,5) (и ставки ст. 576 там, где норма
    отсылает к ст. 582 п. 1: ст. 578 п. 3, 4, ст. 580 п. 1); к категории 'agri' (ставки ст. 576 прямо) не применяется (Б2-7 п. 1: 100 га, балл 30, +50%: 4 825, а не 7 237,5);
    не распространяется на участки ст. 581 (АЗС, казино, парковки; неиспользуемые по п. 4, 5: unused=True, Б2-7 п. 2). Для земель промышленности (включая шахты, карьеры)
    общее снижение не более 30 процентов (ст. 579 п. 2), кроме земель аэродромов в черте населённого пункта и аэропортов (п. 3: предел не применяется, Б2-7 п. 3).
    Развилка Р2-11 (Н2-Б2-7, А2-30 п. 4): для земель, где ст. 578 п. 3, 4 и ст. 580 п. 1 отсылают к ставкам ст. 576 «с учётом условий пункта 1 статьи 582», а сама ст. 582 п. 1 разрешает
    корректировку только ставок ст. 577 и 578: А (reading_576='A', по умолчанию): корректировка допустима (неравенство с сельхозземлями: 4 825 против 7 237,5 при +50%, 100 га, балл 30);
    Б ('B'): отсылка пустая, корректировки нет (множитель 1; неравенства нет). protected_use='agri': земли ст. 580 по ставкам ст. 576.
    Условия ст. 582 п. 1 (sources/nk/st_0582.txt:2-5), при невыполнении которых решение не действует и ставка базовая (множитель 1):
    individual=True: понижение или повышение индивидуально для отдельного налогоплательщика (ч. 2: запрещено); published=False: решение
    не опубликовано (ч. 4: «подлежит официальному опубликованию»); zoning_based=False: решение принято не на основании проектов (схем)
    зонирования земель (ч. 1); decision_date (дата решения) и tax_year (год налога): решение действует с 1 января года, следующего за
    принятием, если принято не позднее 1 декабря (ч. 3), иначе по local_decision_effective(reading=late_reading): Р2-6, 'A' (по умолчанию)
    с 1 января через год, 'B' не действует. Пример: +20 %, решение 15.12.2026, налог за 2028 год: А 1,2, Б 1,0; за 2027 год: 1,0.
    category вне CATEGORIES, reading_576 и late_reading вне ('A', 'B'), protected_use вне ('', 'agri', 'other'): ValueError."""
    if category not in CATEGORIES:
        raise ValueError(f'категория земель {category!r} вне перечня {CATEGORIES} (НК ст. 570, 576-580)')
    if reading_576 not in ('A', 'B'):
        raise ValueError(f"reading_576 вне ('A', 'B'): {reading_576!r} (Р2-11)")
    if late_reading not in ('A', 'B'):
        raise ValueError(f"late_reading вне ('A', 'B'): {late_reading!r} (Р2-6)")
    if protected_use not in PROTECTED_USES:
        raise ValueError(f'protected_use вне перечня {PROTECTED_USES}: {protected_use!r} (НК ст. 580 п. 1, 2)')
    if abs(adj) > LOCAL_ADJ_MAX + 1e-12:
        raise ValueError('корректировка более 50 процентов базовой ставки (НК ст. 582 п. 1)')
    if individual or not published or not zoning_based:     # НК ст. 582 п. 1 ч. 1, 2, 4: решение без силы
        return 1.0
    if decision_date is not None:                             # НК ст. 582 п. 1 ч. 3
        if tax_year is None:
            raise ValueError('decision_date задана без tax_year (НК ст. 582 п. 1 ч. 3)')
        eff, _ = local_decision_effective(decision_date.year, decision_date.month, decision_date.day, late_reading)
        if eff is None or tax_year < eff.year:
            return 1.0
    if use in ('azs', 'casino', 'parking') or unused:
        return 1.0
    if category == 'agri':
        return 1.0
    if reading_576 == 'B' and (category in ('defense_agri_use', 'rail_forest_belt') or (category in ('protected', 'forest', 'water') and protected_use == 'agri')):
        return 1.0
    if category == 'industry_inside' and adj < -INDUSTRY_CUT_MAX - 1e-12:      # Б2-11: ст. 579 в черте населённых пунктов; вне пунктов общий предел 50% (ст. 582 п. 1)
        raise ValueError('снижение ставки на земли промышленности более 30 процентов (НК ст. 579 п. 2)')
    return 1.0 + adj


def coefficient(kind: str, rented_or_commercial: bool = False, income_to_budget: bool = False) -> float:
    """НК ст. 582 п. 2, 3: коэффициент 0 для специализированных организаций лиц с инвалидностью, СЭЗ, приоритетных инвестпроектов,
    инвестсоглашений, управляющих компаний СЭЗ и индустриальных зон; коэффициент 0,1 для детских оздоровительных учреждений, лесхозов,
    рыбоводных государственных предприятий, лечебно-производственных предприятий при психоневрологических и туберкулёзных учреждениях,
    технопарков (с условиями п. 3 пп. 5), НКО (кроме АО, учреждений, потребкооперативов, религиозных объединений), организаций социальной сферы.
    Пункт 4: пп. 1) п. 2 (организации инвалидов) и пп. 4) п. 3 (лечебно-производственные предприятия) не применяются при сдаче в аренду,
    передаче в пользование и коммерческом использовании, кроме случая зачисления дохода в государственный бюджет.
    kind: 'disabled_org', 'sez', 'priority_investment', 'investment_agreement', 'sez_management', 'children_health', 'forestry_sp',
    'fish_sp', 'medical_production', 'tech_park', 'nko', 'social_sphere', ''."""
    zero = ('disabled_org', 'sez', 'priority_investment', 'investment_agreement', 'sez_management')
    tenth = ('children_health', 'forestry_sp', 'fish_sp', 'medical_production', 'tech_park', 'nko', 'social_sphere')
    if rented_or_commercial and not income_to_budget and kind in ('disabled_org', 'medical_production'):
        return 1.0
    return 0.0 if kind in zero else (0.1 if kind in tenth else 1.0)


def tech_park_eligible(created_under_entrepreneurial_code: bool, national_institute_share: float) -> bool:
    """НК ст. 582 п. 3 пп. 5): технопарк создан по Предпринимательскому кодексу и 50 и более процентов принадлежит национальному
    институту развития в области технологического развития."""
    return created_under_entrepreneurial_code and national_institute_share >= 0.5


def nko_eligible(legal_form: str) -> bool:
    """НК ст. 582 п. 3 пп. 6): НКО, кроме акционерных обществ, учреждений, потребительских кооперативов, религиозных объединений."""
    return legal_form not in ('ao', 'institution', 'consumer_coop', 'religious')


NOT_PAYER_KINDS = ('kfh_regime', 'state_institution', 'prison_enterprise', 'religious', '')   # НК ст. 571 п. 3 пп. 1)-4); '' прочие лица


def not_payer(kind: str, leases_out: bool = False, used_in_regime: bool = True) -> bool:
    """НК ст. 571 п. 3, 4: не плательщики: КФХ-спецрежим по участкам спецрежима, госучреждения и госучебные заведения среднего образования,
    госпредприятия исправительных учреждений, религиозные объединения. Госпредприятия исправительных учреждений и религиозные объединения
    платят по участкам, переданным в пользование, доверительное управление или аренду (п. 4).
    kind: 'kfh_regime', 'state_institution', 'prison_enterprise', 'religious', ''.
    Пп. 1) п. 3: КФХ на спецрежиме не плательщик только по участкам, используемым в деятельности, на которую распространяется режим (used_in_regime=False: участок вне
    режима облагается; Б2-5 п. 2). kind вне перечня NOT_PAYER_KINDS: ValueError (опечатка 'religous' не должна давать «плательщик»)."""
    if kind not in NOT_PAYER_KINDS:
        raise ValueError(f'kind вне перечня {NOT_PAYER_KINDS}: {kind!r} (НК ст. 571 п. 3)')
    if kind == 'kfh_regime' and not used_in_regime:
        return False
    if kind in ('prison_enterprise', 'religious') and leases_out:
        return False
    return kind in ('kfh_regime', 'state_institution', 'prison_enterprise', 'religious')


PAYER_RIGHTS = ('ownership', 'permanent_use', 'primary_free_temporary_use')       # НК ст. 571 п. 1 пп. 1)-3)


def is_payer_by_right(right: str) -> bool:
    """НК ст. 571 п. 1: плательщик земельного налога тот, у кого объект обложения на праве собственности, постоянного землепользования или первичного безвозмездного
    временного землепользования. Арендатор, вторичный землепользователь и иные пользователи не плательщики (Б2-5 п. 1). Пример: арендатор участка: False."""
    return right in PAYER_RIGHTS


def is_object(public_use_settlement_land=False, state_road_land=False, conserved=False, rental_house_land=False, special_590_3_6=False,
              conserved_by_government: bool = True, org_574: str = '') -> bool:
    """НК ст. 573 п. 2: не объекты: земли общего пользования населённых пунктов, земли сети государственных автомобильных дорог общего
    пользования, земли под объектами на консервации по решению Правительства, участки, приобретённые для арендных домов, участки под
    зданиями и сооружениями ст. 590 п. 3 пп. 6).
    conserved_by_government=False: объект законсервирован не по решению Правительства (например, собственника): пп. 3) не применяется
    (sources/nk/st_0573.txt:8 «на консервации по решению Правительства Республики Казахстан»), участок объект.
    org_574: организация ст. 574 (sources/nk/st_0574.txt:2-5), на балансе которой линии и трубопроводы: 'rail', 'energy', 'oil_gas', 'telecom';
    для неё объект все предоставленные участки, включая занятые опорами ЛЭП, линиями связи, трубопроводами, поэтому исключение земель общего
    пользования (пп. 1), где названы линии электропередачи и инженерные системы) к её участку не применяется. '' (по умолчанию): нет."""
    if org_574 not in ('', 'rail', 'energy', 'oil_gas', 'telecom'):
        raise ValueError(f"org_574 вне ('', 'rail', 'energy', 'oil_gas', 'telecom'): {org_574!r} (НК ст. 574)")
    public = public_use_settlement_land and not org_574
    conserved_gov = conserved and conserved_by_government
    return not (public or state_road_land or conserved_gov or rental_house_land or special_590_3_6)


def payer_shares(n_owners: int, shares: list[float] | None = None) -> list[float]:
    """НК ст. 572 п. 1, ст. 583 п. 8: общая собственность: налог пропорционально доле; без указания долей поровну (допущение: ст. 572 п. 1 отсылает к документам и соглашению)."""
    if shares:
        s = sum(shares)
        return [x / s for x in shares]
    return [1.0 / n_owners] * n_owners


def months_from_grant(grant_month: int) -> int:
    """НК ст. 583 п. 2: при предоставлении государством права налог исчисляется начиная с месяца, следующего за месяцем предоставления."""
    return max(0, 12 - grant_month)


def months_transfer(acquired_month: int | None, transferred_month: int | None) -> int:
    """НК ст. 584 п. 2: передающий платит с 1 января до начала месяца передачи, получивший: с начала месяца возникновения права.
    ст. 583 п. 3: прекращение права: за фактический период пользования (допущение: тот же порядок по месяцам)."""
    start = (acquired_month - 1) if acquired_month else 0
    end = (transferred_month - 1) if transferred_month else 12
    return max(0, end - start)


def condo_split(total_land_area_m2: float, share_housing_physical: float, share_housing_other: float, share_nonres: float, text: str = 'rus',
                share_housing_acquired_by_legal: float = 0.0) -> dict:
    """НК ст. 583 п. 9: участок под объектом кондоминиума облагается пропорционально долям собственников помещений; доля физлица-собственника
    жилья в общем имуществе не облагается; доля собственника жилища (не физлица) по графе 4 ст. 577; доля собственника нежилого помещения по графе 3.
    share_housing_acquired_by_legal: часть share_housing_other, принадлежащая юрлицам, приобретшим жильё (ст. 585 п. 3, sources/nk/st_0585.txt:4:
    «В случае приобретения юридическим лицом недвижимого имущества, находящегося в составе жилищного фонда, земельный налог подлежит исчислению по
    базовым ставкам ... за исключением земель, занятых жилищным фондом»): идёт по графе 3, а не 4. Вне 0..share_housing_other: ValueError.
    Пример: 1 000 кв. м, доли 0,5 / 0,2 / 0,3, юрлицо приобрело свои 0,2: графа 4: 200 -> 0, графа 3: 300 -> 500."""
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    acq = share_housing_acquired_by_legal
    if not 0 <= acq <= share_housing_other + 1e-12:
        raise ValueError('share_housing_acquired_by_legal вне 0..share_housing_other (НК ст. 585 п. 3)')
    if text == 'kaz':   # Р3.4-6 (Н3.4-18): казахский текст пп. 2): доля собственника нежилого помещения тоже по 4-й графе (ставка жилищного фонда)
        return {'physical_housing_untaxed_m2': total_land_area_m2 * share_housing_physical,
                'housing_col4_m2': total_land_area_m2 * (share_housing_other - acq + share_nonres),
                'nonresidential_col3_m2': total_land_area_m2 * acq}
    return {'physical_housing_untaxed_m2': total_land_area_m2 * share_housing_physical,
            'housing_col4_m2': total_land_area_m2 * (share_housing_other - acq),
            'nonresidential_col3_m2': total_land_area_m2 * (share_nonres + acq)}


def housing_acquired_by_legal(p: Parcel, buyer_is_legal: bool) -> Parcel:
    """НК ст. 585 п. 3: юридическое лицо, приобретшее недвижимость жилищного фонда: ставки графы 3 ст. 577 (не графы 4)."""
    if buyer_is_legal and p.housing:
        from dataclasses import replace
        return replace(p, housing=False)
    return p


def share_by_area(part_area: float, total_area: float) -> float:
    """НК ст. 582 п. 4 (ч. 2 п. 2), ст. 585 п. 1, 2: пропорционально площади."""
    return part_area / total_area


def annual_tax(p: Parcel, adj: float = 0.0, coef: float = 1.0, share: float = 1.0, months: int = 12, reading: str = 'A', text: str = 'rus', x40_scope: str = 'A',
               reading_576: str = 'A', local_581_mult: float | None = None, increased_months: int | None = None,
               individual: bool = False, published: bool = True, zoning_based: bool = True,
               decision_date=None, tax_year: int | None = None, late_reading: str = 'A') -> float:
    """Налог по одному участку: ставка * площадь * местная корректировка * коэффициент (ст. 582 п. 2, 3) * доля * месяцы / 12 (ст. 583 п. 1).
    months от 0 до 12 (ст. 586: налоговый период календарный год), иначе ValueError.
    reading_576: Р2-11 для local_factor (земли ст. 578 п. 3, 4, ст. 580 п. 1 по ставкам ст. 576: 'A' корректировка ст. 582 п. 1 допустима,
    'B' нет); protected_use участка передаётся в local_factor. individual, published, zoning_based, decision_date, tax_year, late_reading:
    условия решения ст. 582 п. 1 (см. local_factor; Р2-6: late_reading). local_581_mult: решение местного органа по ст. 581 п. 1-3 (см. base_rate):
    паркинг +50 % = 1,5; АЗС -50 % = 5. increased_months: из months число месяцев с даты вручения предписания ст. 581 п. 4, 5 (остальные
    по ставке без надбавки); None: надбавка за все months, как раньше."""
    if not 0 <= months <= 12:
        raise ValueError(f'months {months}: налоговый период календарный год, не более 12 месяцев (НК ст. 586)')
    if increased_months is not None and not 0 <= increased_months <= months:
        raise ValueError(f'increased_months {increased_months} вне 0..months')
    if not taxable_category(p):
        return 0.0
    unused = (p.unused_construction or (p.unused_agri and (p.category == 'agri' or x40_scope == 'B'))) and not p.distressed_assets_org
    lf = local_factor(adj, p.category, p.use, unused, reading_576, p.protected_use, individual=individual, published=published,
                      zoning_based=zoning_based, decision_date=decision_date, tax_year=tax_year, late_reading=late_reading)
    area = p.area / M2_IN_HA if (text == 'kaz' and p.category == 'industry_airport') else p.area   # kaz: ставки ст. 578 за га, площадь аэропорта задана в кв. м
    rate = base_rate(p, reading, text, x40_scope, local_581_mult) * lf
    if increased_months is None:
        return round(rate * area * coef * share * months / 12, 2)
    # ст. 581 п. 4, 5: надбавка «с даты вручения» предписания, до вручения ставка без надбавки
    rate0 = base_rate(p, reading, text, x40_scope, local_581_mult, prescription_served=False) * lf
    return round((rate * increased_months + rate0 * (months - increased_months)) * area * coef * share / 12, 2)


def rate_for_changed_category(old_row: int, new_row: int, housing=False) -> float:
    """НК ст. 583 п. 5, 6: при переводе населённого пункта в другую категорию, а также при изменении границ административно-территориальной
    единицы налог за год перехода по ставкам прежней категории (поэтому применяется old_row)."""
    return settlement_rate(old_row, housing)


def transferor_payment_deadline(registration_date):
    """НК ст. 584 п. 2 ч. 2: налог за фактический период владения у передающего права вносится в бюджет до или в момент государственной регистрации прав (а не 10 апреля
    следующего года); исчисляется с 1 января текущего года до начала месяца передачи. Возвращает срок = дата регистрации (Б2-8)."""
    return registration_date


def transferor_months(transfer_month: int) -> int:
    """НК ст. 584 п. 2 ч. 2: месяцев начисления у передающего: с 1 января до начала месяца передачи (месяц передачи не считается). transfer_month 1..12."""
    return transfer_month - 1


def due(year: int, is_legal_or_ip: bool, business_or_practice_parcel: bool = False, payer_kind: str | None = None,
        payment_from: str = 'statutory', transfer_registration_date=None):
    """НК ст. 584 п. 3, ст. 587 п. 1, ст. 586: налоговый период календарный год; декларация не позднее 31 марта года, следующего за отчётным;
    уплата юрлицами и ИП не позднее 10 календарных дней после срока декларации (10 апреля).
    Б2-50, НК ст. 587 п. 1 пп. 3): физлицо (в том числе занимающееся частной практикой) подаёт декларацию по участкам, используемым в предпринимательской
    деятельности или частной практике (business_or_practice_parcel=True): оно тоже «налогоплательщик» ст. 584 п. 3, уплата 10 апреля.
    К-3.20: физлицо по участку вне предпринимательской деятельности и частной практики декларацию не подаёт (в ст. 587 п. 1 пп. 3) названы только такие
    участки): срок декларации None, как и срок уплаты (раньше для него возвращалось 31 марта).
    payer_kind (None: по is_legal_or_ip, как раньше): 'legal' (ст. 587 п. 1 пп. 1)), 'ip' (пп. 2): только по участкам, используемым в
    предпринимательской деятельности, business_or_practice_parcel; участок ИП вне предпринимательства: None), 'individual' (пп. 3)).
    НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): последний день срока на нерабочем дне переносится на ближайший рабочий
    (nk.core.calendar.next_workday): за 2026 год уплата 10.04.2027 (суббота) -> 12.04.2027; за 2028 год декларация 31.03.2029 (суббота) -> 02.04.2029.
    payment_from: от какого срока декларации считать 10 дней ст. 584 п. 3, если 31 марта нерабочий (норма не решает, тот же вопрос Р3.9-170):
    'statutory' (по умолчанию) от 31 марта (за 2028 год 10.04.2029), 'shifted' от перенесённого срока (12.04.2029).
    transfer_registration_date: передача прав в течение года (ст. 584 п. 2 ч. 2, sources/nk/st_0584.txt:4): налог передающего вносится
    «до или в момент государственной регистрации прав»: срок уплаты = дата регистрации."""
    from datetime import date, timedelta
    from nk.core.calendar import next_workday
    if payment_from not in ('statutory', 'shifted'):
        raise ValueError(f"payment_from вне ('statutory', 'shifted'): {payment_from!r}")
    if payer_kind is not None:
        if payer_kind not in ('legal', 'ip', 'individual'):
            raise ValueError(f"payer_kind вне ('legal', 'ip', 'individual'): {payer_kind!r} (НК ст. 587 п. 1)")
        if is_legal_or_ip != (payer_kind in ('legal', 'ip')):
            raise ValueError('is_legal_or_ip противоречит payer_kind')
        obliged = payer_kind == 'legal' or business_or_practice_parcel        # ст. 587 п. 1 пп. 1)-3)
    else:
        # физлицо по участкам вне предпринимательской деятельности: налог на имущество физических лиц (глава 67), а не земельный налог
        obliged = is_legal_or_ip or business_or_practice_parcel
    if not obliged:
        return {'declaration': None, 'payment': None}
    decl_stat = date(year + 1, 3, 31)
    decl = next_workday(decl_stat)                                              # ст. 64 п. 2 ч. 2
    pay = next_workday((decl_stat if payment_from == 'statutory' else decl) + timedelta(days=10))   # ст. 584 п. 3, ст. 64 п. 2
    if transfer_registration_date is not None:                                  # ст. 584 п. 2 ч. 2
        pay = transferor_payment_deadline(transfer_registration_date)
    return {'declaration': decl, 'payment': pay}


# --- дополнения: плательщики и случаи (ст. 572, 574, 581, 582, 583, 584) ---

def payer_in_special_case(kind: str, contract_other_payer: bool = False, electric_grid_exception: bool = False, by_documents: bool = False,
                          basis: str | None = None, with_real_estate: bool = True, management_started: bool = True, right: str = 'ownership',
                          person_kind: str = '', person_leases_out: bool = False, person_used_in_regime: bool = True) -> str | None:
    """НК ст. 572: п. 1 общая собственность: каждый из собственников (кроме участка в активах ПИФ), ПИФ: управляющая компания; п. 2 без идентификационных
    документов: фактический владелец и пользователь на основании актов госорганов (из госсобственности) или сделок; п. 3 финансовый лизинг участка
    с объектом недвижимости: лизингополучатель. kind: 'common', 'pif', 'no_documents', 'financial_lease', 'trust_state' (п. 5: участки, переданные государственными учреждениями в доверительное управление: плательщик по ст. 67).
    Ж2-13 п. 1, НК ст. 67 п. 1: доверительный управляющий исполняет обязательства, если иное не установлено договором или актом об учреждении доверительного управления (contract_other_payer: плательщик по общим правилам,
    'by_general_rules'); исключение: электрические сети на праве хозяйственного ведения или оперативного управления государственных юрлиц, переданные в доверительное управление или безвозмездное пользование
    энергопередающим организациям (electric_grid_exception=True): плательщик по общим правилам.
    Условия норм (параметры по умолчанию дают прежний ответ):
    by_documents=True (common): документы на право или соглашение сторон назначили плательщика иначе (ст. 572 п. 1 «если иное не предусмотрено
    в документах ... или соглашением сторон»): 'by_documents_or_agreement'.
    right (common): вид права на участок; плательщики только при праве из PAYER_RIGHTS (ст. 571 п. 1 пп. 1)-3)): иначе (например, 'lease') None.
    basis (no_documents): основание фактического владения ст. 572 п. 2: 'state_act' (пп. 1)), 'transaction' (пп. 2)), 'none' (основания нет,
    самовольное занятие): None; None (по умолчанию): основание не проверяется, 'actual_user'.
    with_real_estate=False (financial_lease): участок в лизинге без объекта недвижимости, п. 3 не применяется: 'by_general_rules' (ст. 571).
    management_started=False (trust_state): период до регистрации права доверительного управления (или до договора, если регистрация не нужна),
    ст. 67 п. 2: управляющий обязательство не исполняет: 'by_general_rules'.
    person_kind, person_leases_out, person_used_in_regime: вид лица, о котором спрашивают (сособственник, фактический пользователь,
    лизингополучатель), для not_payer (ст. 571 п. 3, 4): если лицо не плательщик (КФХ на спецрежиме, госучреждение, предприятие
    исправительного учреждения, религиозное объединение), None. kind вне перечня: ValueError."""
    kinds = ('common', 'pif', 'no_documents', 'financial_lease', 'trust_state')
    if kind not in kinds:
        raise ValueError(f'kind вне перечня {kinds}: {kind!r} (НК ст. 572)')
    if basis not in (None, 'state_act', 'transaction', 'none'):
        raise ValueError(f"basis вне (None, 'state_act', 'transaction', 'none'): {basis!r} (НК ст. 572 п. 2)")
    if kind == 'trust_state':
        if not management_started:                                       # НК ст. 67 п. 2
            return 'by_general_rules'
        return 'by_general_rules' if (contract_other_payer or electric_grid_exception) else 'manager'
    if kind == 'pif':
        return 'management_company'
    if not_payer(person_kind, person_leases_out, person_used_in_regime):  # НК ст. 571 п. 3, 4
        return None
    if kind == 'common':
        if right not in PAYER_RIGHTS:                                     # НК ст. 571 п. 1
            return None
        return 'by_documents_or_agreement' if by_documents else 'each_owner_by_share'   # НК ст. 572 п. 1
    if kind == 'no_documents':
        return None if basis == 'none' else 'actual_user'                 # НК ст. 572 п. 2 пп. 1), 2)
    return 'lessee' if with_real_estate else 'by_general_rules'           # НК ст. 572 п. 3


def special_object(org: str, provided_area: float, occupied_area: float) -> float:
    """НК ст. 574 п. 1-4: для железнодорожного транспорта, энергетики (ЛЭП), добычи и транспортировки нефти и газа, связи объектом являются все
    предоставленные участки, включая занятые путями, опорами, подстанциями, трубопроводами (занятые входят в предоставленные)."""
    if org not in ('rail', 'energy', 'oil_gas', 'telecom'):
        raise ValueError(org)
    return max(provided_area, occupied_area)


def azs_local_factor(m: float) -> float:
    """НК ст. 581 п. 1 ч. 3 и п. 2: решением местного органа ставки на АЗС и казино уменьшаются не ниже базовых ст. 577: множитель от 1 до 10."""
    if not 1.0 <= m <= AZS_CASINO_MULT:
        raise ValueError('множитель от 1 до 10')
    return m / AZS_CASINO_MULT


def parking_local_multiplier(m: float) -> float:
    """НК ст. 581 п. 3 ч. 3: решением местного органа базовые ставки на парковки увеличиваются не более чем в десять раз (множитель от 1 до 10)."""
    if not 1.0 <= m <= 10.0:
        raise ValueError('множитель от 1 до 10')
    return m


def local_decision_effective(decision_year: int, decision_month: int, decision_day: int, reading: str = 'A'):
    """НК ст. 582 п. 1 ч. 3: решение о понижении или повышении ставок принимается не позднее 1 декабря года, предшествующего году введения,
    вводится с 1 января следующего за принятием года. Возвращает (дата вступления, срок соблюдён); поздно принятое решение в модели начинает действовать
    с 1 января через год, то есть с 1 января decision_year + 2 (вариант А, Р2-6; норма о последствиях просрочки молчит); вариант Б (reading='B'): решение не действует (дата None).
    Пример: решение 15.12.2026: А 01.01.2028, Б не действует; решение 01.12.2026: 01.01.2027."""
    from datetime import date
    on_time = (decision_month, decision_day) <= (12, 1) or (decision_month, decision_day) == (12, 1)
    if on_time:
        return date(decision_year + 1, 1, 1), True
    return (date(decision_year + 2, 1, 1) if reading == 'A' else None), False


def bonitet_when_unknown(adjacent: list[float], policy: str = 'mean', own: float | None = None) -> float:
    """НК ст. 583 п. 7: при невозможности определить балл бонитета берётся балл смежных земель. Если смежных несколько: развилка Р2-5
    (среднее арифметическое по умолчанию, 'min', 'max').
    own: собственный балл участка, если его можно определить (sources/nk/st_0583.txt:8 «При невозможности определить балл бонитета ...»):
    тогда смежные баллы не применяются и возвращается own. policy вне ('mean', 'min', 'max') или пустой adjacent без own: ValueError."""
    if policy not in ('mean', 'min', 'max'):
        raise ValueError(f"policy вне ('mean', 'min', 'max'): {policy!r} (Р2-5)")
    if own is not None:
        return own
    if not adjacent:
        raise ValueError('НК ст. 583 п. 7: балл не определён и смежных земель с баллом нет')
    return {'mean': sum(adjacent) / len(adjacent), 'min': min(adjacent), 'max': max(adjacent)}[policy]


def rate_after_boundary_change_agri(ball: float, zone: str, used_in_agri: bool, settlement_row: int | None = None) -> float:
    """НК ст. 584 п. 4: при изменении границ единицы участки населённых пунктов, ранее бывшие сельхозземлями, облагаются по ст. 576 (за гектар),
    если используются в сельскохозяйственных целях."""
    return bonitet_rate(zone, ball) if used_in_agri else settlement_rate(settlement_row)
