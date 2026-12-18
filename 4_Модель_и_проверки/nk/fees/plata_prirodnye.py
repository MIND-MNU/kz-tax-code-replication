"""Плата за пользование природными ресурсами (НК ст. 625-635, параграф 2 главы 70): вода, животный мир, лес и растения, садки.
Таблицы ст. 629 и 630 разобраны из sources/nk инструментом tools/make_tables_prirodnye.py (nk/fees/tables_prirodnye.json), сверка с текстом в тесте.
Ставки воды, лесных пользований кроме древесины на корню, растений вне лесфонда, садков: НК ст. 628 п. 1, 2, ст. 630 п. 1, ст. 631 п. 7 отсылают к решениям маслихатов
и правилам закрепления участков: числа в параметрах (в sources их нет, NEED_SOURCES.md)."""
import json
from datetime import date
from pathlib import Path
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP_2026 = 4325
TABLES = json.loads((Path(__file__).with_name('tables_prirodnye.json')).read_text(encoding='utf-8'))
WATER_EXCESS_MULT = 5          # НК ст. 628 п. 1 часть вторая
FOREIGN_HUNT_MULT = 10         # НК ст. 632 п. 1 часть вторая
FISH_INSTALLMENT_MRP = 350     # НК ст. 632 п. 2
FISH_SHARES = ((date(2026, 12, 25), 0, 0.20), (date(2027, 3, 25), 1, 0.40), (date(2027, 6, 25), 1, 0.40))  # ст. 632 п. 2: (срок, +лет к году квоты, доля)
SLASH_SHARE = 0.20             # ст. 630 п. 4
CUT_COEF = {'intermediate': 0.6, 'selective_main': 0.8, 'none': 1.0}   # ст. 630 п. 3 пп. 2), 3)
SLOPE_COEF = 0.7               # ст. 630 п. 3 пп. 4): склон круче 20 градусов
RELIEF = {'plain': 1.1, 'hilly': 1.25, 'swamp': 1.25, 'mountain': 1.5}  # ст. 630 п. 3 пп. 1) части вторая
DIST_BANDS = ((10, 1.30), (25, 1.20), (40, 1.00), (60, 0.75), (80, 0.55), (100, 0.40), (float('inf'), 0.30))  # пп. 1) таблица, верхние границы
WOOD_CLASSES = ('large', 'medium', 'small', 'firewood')   # крупная, средняя, мелкая деловая; дровяная в коре
WATER_EXEMPT_VOLUMES = ('reservoir_accumulated', 'canal_losses', 'ecological_or_sanitary_release', 'forced_irrigation_intake')  # ст. 627 п. 1 пп. 1), абзацы 1-4


def _row(table: str, rid: str, red_book: bool = False) -> dict:
    """Строка таблицы ст. 629, 630 по номеру. Пачка p10: red_book=True (вид занесён в Красную книгу РК) для строки со знаком «*» (гуси 2.6, утки 2.7 таблицы
    ст. 629 п. 2): примечание «* Кроме видов, занесенных в Красную книгу Республики Казахстан» (sources/nk/st_0629.txt:189): ставка строки не применяется, ValueError."""
    for r in TABLES[table]:
        if r['id'] == rid and r['vals']:
            if red_book and '*' in r['name']:
                raise ValueError(f'НК ст. 629 п. 2, примечание «*»: строка {rid} не относится к видам из Красной книги РК')
            return r
    raise KeyError((table, rid))


# ---- ст. 625-627: плательщики, объекты ----
def is_payer(kind: str, private_forest_afforestation: bool = False, fire_cut_over_100ha: bool = False) -> bool:
    """НК ст. 626 п. 1: kind: 'water' (право специального водопользования), 'fauna' (специальное пользование животным миром), 'state_forest_owner', 'forest_user' (по Лесному кодексу),
    'rare_plants' (решение Правительства), 'wild_plants' (заготовка дикорастущих), 'cage_fish' (юрлицо, садки). Ст. 626 п. 2: не плательщики: лесовладельцы частного лесфонда
    при лесоразведении; государственные лесовладельцы и лесопользователи, осуществляющие рубки промежуточного пользования и прочие рубки на участках, пройденных пожарами
    площадью свыше 100 га (по этим рубкам; в остальном остаются)."""
    if kind not in ('water', 'fauna', 'state_forest_owner', 'forest_user', 'rare_plants', 'wild_plants', 'cage_fish'):
        raise ValueError(kind)
    if kind in ('state_forest_owner', 'forest_user') and fire_cut_over_100ha:
        return False
    if kind in ('state_forest_owner', 'forest_user') and private_forest_afforestation:
        return False
    return True


def cage_fish_payer_valid(is_legal_entity: bool) -> bool:
    """НК ст. 626 п. 1 пп. 6): плательщиками садковой деятельности являются только юридические лица."""
    return is_legal_entity


def subdivision_decision_effective(decision_year: int, newly_created: bool = False, creation_date: date | None = None) -> date:
    """НК ст. 626 п. 3: структурное подразделение самостоятельным плательщиком платы за воду: с 1 января года, следующего за годом решения (и отмены);
    для вновь созданного подразделения: со дня создания либо с 1 января следующего за созданием года (выбор юрлица: здесь со дня создания, если дата дана)."""
    if newly_created and creation_date:
        return creation_date
    return date(decision_year + 1, 1, 1)


def fauna_fee_exempt(case: str) -> bool:
    """НК ст. 625 п. 3 часть четвёртая: плата не взимается при: 'marking' (мечение, кольцевание, переселение, разведение с выпуском), 'captive_bred' (разведены искусственным
    путём, собственность, в неволе), 'control_catch' (контрольный лов уполномоченным органом), 'regulated_species' (регулирование численности)."""
    return case in ('marking', 'captive_bred', 'control_catch', 'regulated_species')


def object_not_charged(item: str) -> bool:
    """НК ст. 627 п. 2: плата не взимается за: сплав древесины без судовой тяги, рекреацию, применение землеройной техники, осушение болот."""
    return item in ('log_floating_no_tow', 'recreation', 'earthmoving', 'swamp_drainage')


def water_taxable_volume(taken: float, exempt: dict | None = None) -> float:
    """НК ст. 627 п. 1 пп. 1): объём забранной воды без: аккумулируемого плотинами и подпорными сооружениями, потерь на фильтрацию и испарение в каналах межбассейновой переброски
    и внерусловых водохранилищах (подтверждены уполномоченным органом), природоохранного и санитарного попуска, вынужденного водозабора в оросительные системы
    (против наводнений; подтверждён). exempt: словарь по ключам WATER_EXEMPT_VOLUMES."""
    ex = sum((exempt or {}).get(k, 0.0) for k in WATER_EXEMPT_VOLUMES)
    return max(0.0, taken - ex)


def timber_exempt(kind: str) -> bool:
    """НК ст. 627 п. 1 пп. 5) исключения из объекта: 'care_cut' (рубки ухода, регулирование полноты в молодняках, реконструкция малоценных насаждений, ландшафты) и 'research' (научные работы)."""
    return kind in ('care_cut', 'research')


# ---- вода ----
def water_fee(volume: float, rate: float, limit: float | None = None, has_permit: bool = True, special_use: bool = True, surface: bool = True,
              monthly: list | None = None, exempt: dict | None = None, exempt_first: str = 'within') -> float:
    """НК ст. 631 п. 1, ст. 628 п. 1: объём × ставка (ставка маслихата за единицу объёма). Превышение фактического объёма над установленным бассейновой инспекцией: ставка ×5 на
    объём превышения. Забор без разрешения (ст. 625 п. 2 часть вторая) = забор с превышением: limit = 0, весь объём по ставке ×5. limit None: лимит не задан, превышения нет.
    Пачка p10: special_use=False (общее водопользование: плата только за специальное, ст. 625 п. 2 ч. 1, sources/nk/st_0625.txt:7) и surface=False (подземные
    воды: объект только поверхностные водные объекты, ст. 625 п. 1 пп. 1)): плата 0. monthly: список пар (забор месяца, объём месяца, установленный бассейновой
    инспекцией): объёмы устанавливаются помесячно (ст. 631 п. 3 «на основании ежемесячных объемов», sources/nk/st_0631.txt:4), превышение считается по каждому
    месяцу и складывается; сумма заборов должна равняться volume, limit тогда не используется. Пример: (600, 500) и (700, 900), всего 1 300 при 1 400 за два месяца,
    ставка 50: 1 200 x 50 + 100 x 50 x 5 = 85 000 (по итогу 65 000). exempt: словарь объёмов, не входящих в объект (ст. 627 п. 1 пп. 1), WATER_EXEMPT_VOLUMES,
    water_taxable_volume): облагается забор за их вычетом, превышение считается от фактического забора (ст. 628 п. 1 ч. 2 «фактических объемов забора»).
    Из какой части (в пределах установленного объёма или превышения) вычитаются исключённые объёмы, норма не говорит: exempt_first='within' (по умолчанию: из части
    в пределах объёма) или 'excess' (сначала из превышения). Пример: забрано 1 000, 200 аккумулировано плотиной, ставка 50: 800 x 50 = 40 000."""
    if exempt_first not in ('within', 'excess'):
        raise ValueError(f'exempt_first {exempt_first!r}: допустимо within или excess')
    if not special_use or not surface:
        return 0.0
    if monthly is not None:
        total = sum(v for v, _ in monthly)
        if abs(total - volume) > 1e-6:
            raise ValueError(f'сумма заборов по месяцам {total} не равна volume {volume}')
        excess = total if not has_permit else sum(max(0.0, v - l) for v, l in monthly)
    else:
        lim = 0.0 if not has_permit else limit
        excess = 0.0 if lim is None else max(0.0, volume - lim)
    taxable = water_taxable_volume(volume, exempt)
    if exempt_first == 'within':
        excess_t = min(excess, taxable)
    else:
        excess_t = max(0.0, excess - (volume - taxable))
    base = taxable - excess_t
    return round(base * rate + excess_t * rate * WATER_EXCESS_MULT, 2)


def water_transport_fee(tonne_km: float, rate: float) -> float:
    """НК ст. 631 п. 2: объём перевозок водным транспортом в объектах с подпорными гидротехническими и водорегулирующими сооружениями: плата за тонно-километр."""
    return round(tonne_km * rate, 2)


def heat_power_water_rate(returnable: bool, utility_rate: float, industrial_rate: float) -> float:
    """НК ст. 631 п. 6: теплоэнергетика: вода на теплоэнергию для ЖКХ и технологическое охлаждение (возвратное водопотребление) в пределах объёма: ставка организаций ЖКХ;
    безвозвратное: ставка промышленных предприятий."""
    return utility_rate if returnable else industrial_rate


def water_deadline(year: int, quarter: int, kfh_regime: bool = False, reading_64: str = 'B') -> date | str:
    """НК ст. 631 п. 3, 5: не позднее 25 числа второго месяца после отчётного квартала; КФХ-спецрежим: в сроки ст. 732 (строка-пометка, срок вне этого модуля).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if kfh_regime:
        return 'ст. 732'
    m = quarter * 3 + 2
    y = year + (m - 1) // 12
    return shift_64(date(y, (m - 1) % 12 + 1, 25), reading_64)


def water_declaration_deadline(year: int, quarter: int, reading_64: str = 'B') -> date:
    """НК ст. 635 п. 2: декларация ежеквартально не позднее 15 числа второго месяца после квартала (КФХ: приложение к декларации, п. 3). Срок уплаты на 10 дней позже.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = quarter * 3 + 2
    return shift_64(date(year + (m - 1) // 12, (m - 1) % 12 + 1, 15), reading_64)


def declaration_required(kind: str, kfh_regime: bool = False) -> str:
    """НК ст. 635 п. 1, 3: декларацию по плате представляют только плательщики платы за воду по месту водопользования; КФХ: приложение; для фауны, леса, растений и садков декларации по ст. 635 нет."""
    if kind != 'water':
        return 'none'
    return 'appendix_kfh' if kfh_regime else 'declaration'


def tax_period(year: int | None = None, created: date | None = None, liquidated: date | None = None, simplified_months: int = 0,
               terminated: bool = True) -> str | tuple:
    """НК ст. 634: налоговый период по ст. 358 (календарный год, квартал по ст. 358: кварталы для платы за воду).
    Пачка p10 (sources/nk/st_0634.txt:2, sources/nk/st_0358.txt:2-7): без аргументов прежняя отсылка 'ст. 358'; с годом или датами период считает
    nk/kpn/rates.py::tax_period: (начало, конец, месяцев исключено): п. 1 календарный год; п. 2 со дня создания (госрегистрации); п. 3 до дня завершения
    ликвидации, реорганизации (terminated=False: реорганизация без прекращения лица); п. 4 оба; п. 5 simplified_months (месяцы исключительно на упрощённой
    декларации) исключаются. year None при датах: 2026 (как в nk/kpn/rates.py)."""
    if year is None and created is None and liquidated is None and simplified_months == 0 and terminated:
        return 'ст. 358'
    from nk.kpn.rates import tax_period as kpn_tax_period
    return kpn_tax_period(created, liquidated, simplified_months, 2026 if year is None else year, terminated=terminated)


# ---- животный мир ----
HUNT_KINDS = ('trade', 'amateur', 'sport')      # ст. 629 п. 2 таблица: промысловая; любительская (спортивная): одна колонка


def hunting_rate(rid: str, kind: str = 'amateur', single_column: str = 'amateur', red_book: bool = False, excluded_subspecies: bool = False) -> float:
    """НК ст. 629 п. 2 таблица: ставка за особь (МРП): kind 'trade' (промысловая) или 'amateur' (любительская и спортивная). «-» в таблице: такой охоты по виду нет (ValueError).
    Строка 1.10 (косуля, самец, северная часть ареала) содержит одно число 4 без указания колонки: Р2-2-1 (reading A: промысловая охота, как у сайгака, соболя; B: любительская).
    Пачка p10: kind вне ('trade', 'amateur', 'sport'; 'sport' = колонка любительской и спортивной охоты) и single_column вне ('trade', 'amateur'): ValueError.
    red_book=True (вид из Красной книги РК): ставки таблицы нет (строки 2.6, 2.7: примечание «*», sources/nk/st_0629.txt:189; остальные строки: плата за редкие
    и находящиеся под угрозой исчезновения виды устанавливается Правительством в каждом отдельном случае, ст. 625 п. 3 ч. 2, sources/nk/st_0625.txt:10): ValueError.
    excluded_subspecies=True: особь того подвида, который строка исключает словами «кроме ...» (1.21 тянь-шаньский бурый медведь, 1.22 среднеазиатская выдра,
    1.24 сурок Мензбира, 1.29 туркестанская рысь): ставки нет, ValueError; для строки без такого исключения параметр не применим (ValueError)."""
    if kind not in HUNT_KINDS:
        raise ValueError(f'kind {kind!r}: допустимо {HUNT_KINDS}')
    if single_column not in ('trade', 'amateur'):
        raise ValueError(f'single_column {single_column!r}: допустимо trade или amateur (Р2-2-1)')
    col = 'trade' if kind == 'trade' else 'amateur'
    r = _row('hunting', rid, red_book)
    if red_book:
        raise ValueError(f'НК ст. 625 п. 3 ч. 2: вид из Красной книги (строка {rid}): плату устанавливает Правительство в каждом отдельном случае')
    if excluded_subspecies:
        if 'кроме' not in r['name']:
            raise ValueError(f'строка {rid} подвидов не исключает')
        raise ValueError(f'НК ст. 629 п. 2: строка {rid} «{r["name"]}»: исключённый подвид, ставки в таблице нет')
    v = r['vals']
    if len(v) == 1:                      # только строка 1.10: колонка не указана; single_column: 'trade' (вариант А) или 'amateur' (вариант Б)
        if col != single_column:
            raise ValueError(f'строка {rid}: ставка 4 МРП отнесена к колонке {single_column} (Р2-2-1), для {kind} ставки в тексте нет')
        return v[0]
    val = v[0] if col == 'trade' else v[1]
    if val is None:
        raise ValueError(f'охота {kind} по виду {rid} в таблице не предусмотрена («-»)')
    return val


def hunting_fee(rid: str, count: float, kind: str = 'amateur', foreigner: bool = False, mrp: float = MRP_2026, single_column: str = 'amateur',
                red_book: bool = False, excluded_subspecies: bool = False, stateless: bool = False) -> float:
    """НК ст. 629 п. 1, 2; ст. 632 п. 1: ставка × число особей × МРП (на дату уплаты); иностранным гражданам при охоте ×10.
    Пачка p10: red_book, excluded_subspecies, проверка kind: см. hunting_rate. stateless=True: охотник лицо без гражданства: ст. 632 п. 1 ч. 2
    (sources/nk/st_0632.txt:3) называет только «иностранных граждан», коэффициент 10 не применяется, даже если foreigner=True."""
    k = FOREIGN_HUNT_MULT if foreigner and not stateless else 1
    return round(hunting_rate(rid, kind, single_column, red_book, excluded_subspecies) * count * mrp * k, 2)


def fishing_rate(rid: str) -> float:
    """НК ст. 629 п. 3 таблица: ставка (МРП). Таблица имеет две колонки «за одну особь» и «за один килограмм», в тексте источника значение одно без колонки: единицу
    (особь или кг) задаёт вызывающий (Н2-2-1)."""
    return _row('fishing', rid)['vals'][0]


def fishing_fee(rid: str, quantity: float, mrp: float = MRP_2026) -> float:
    """НК ст. 629 п. 1, 3, ст. 632 п. 1: ставка × количество (особей или кг, по смыслу строки) × МРП."""
    return round(fishing_rate(rid) * quantity * mrp, 2)


def other_animals_rate(rid: str, per: str = 'piece') -> float:
    """НК ст. 629 п. 4 таблица: per 'piece' (за особь) или 'kg'; «-» в колонке: единица не применяется (ValueError)."""
    v = _row('other_animals', rid)['vals']
    val = v[0] if per == 'piece' else v[1]
    if val is None:
        raise ValueError(f'для строки {rid} колонка {per} не применяется')
    return val


def other_animals_fee(rid: str, quantity: float, per: str = 'piece', mrp: float = MRP_2026) -> float:
    return round(other_animals_rate(rid, per) * quantity * mrp, 2)


def fish_installments(total_mrp_fee_mrp: float, quota_year: int, mrp: float = MRP_2026, reading: str = 'A', mrp_by_year: dict | None = None) -> list[tuple[date, float]]:
    """НК ст. 632 п. 2: промысловое рыболовство: сумма платы по квотам текущего года больше 350 МРП: 20% до 25 декабря года квоты, 40% до 25 марта и 40% до 25 июня следующего года
    (доли «от общей квоты, выданной в текущем году»: считаем долями суммы платы). Не более 350 МРП: платёж до получения разрешения (возвращает пустой список)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if total_mrp_fee_mrp <= FISH_INSTALLMENT_MRP:
        return []
    total = total_mrp_fee_mrp * mrp
    if reading == 'B':
        # Р2-2-3 вариант Б (Б2-21): доли квоты в натуре, платёж каждого этапа = доля x плата в МРП x МРП года платежа (mrp_by_year; нет года: mrp)
        by = mrp_by_year or {}
        return [(date(quota_year + add, d.month, d.day), round(total_mrp_fee_mrp * sh * by.get(quota_year + add, mrp), 2)) for d, add, sh in FISH_SHARES]
    return [(date(quota_year + add, d.month, d.day), round(total * sh, 2)) for d, add, sh in FISH_SHARES]


def fauna_payment_before_permit(industrial_fishing: bool, total_fee_mrp: float) -> bool:
    """НК ст. 632 п. 2: уплата до получения разрешения; исключение: промысловое рыболовство при сумме больше 350 МРП (платят долями)."""
    return not (industrial_fishing and total_fee_mrp > FISH_INSTALLMENT_MRP)


# ---- лес и растения ----
WOOD_SPARSE = 'right'   # Р2-2-2: вариант А «right»: у строк 9, 14-16 числа относятся к правым колонкам; вариант Б «left»: к левым


def wood_rate(rid: str, cls: str, sparse: str = WOOD_SPARSE) -> float:
    """НК ст. 630 п. 2 таблица: ставка за 1 плотный куб. м (МРП): cls из WOOD_CLASSES. У строк 9 (саксаул), 14-16 (кустарники) в тексте меньше чисел, чем колонок, колонки не указаны:
    Р2-2-2: sparse 'right' (числа в правых колонках, т.е. дровяная и мелкая; вариант А) или 'left' (в левых). Ставка для колонки без числа: ValueError."""
    v = _row('wood', rid)['vals']
    idx = WOOD_CLASSES.index(cls)
    if len(v) < 4:
        pos = idx - (4 - len(v)) if sparse == 'right' else idx
        if pos < 0 or pos >= len(v):
            raise ValueError(f'для породы {rid} в колонке {cls} ставки нет (вариант {sparse})')
        return v[pos]
    return v[idx]


def distance_coefficient(km: float, relief: str = 'plain') -> float:
    """НК ст. 630 п. 3 пп. 1): коэффициент по удалённости лесосеки от дорог общего пользования (до 10 км 1,30; 10,1 - 25 1,20; 25,1 - 40 1,00; 40,1 - 60 0,75; 60,1 - 80 0,55;
    80,1 - 100 0,40; более 100 0,30). Удалённость по кратчайшему расстоянию, корректируется множителем рельефа: равнинный 1,1; холмистый или заболоченная местность 1,25; горный 1,5
    (расстояние умножается на множитель, потом по таблице; неопределённость рельефа: находка Н2-2-3). Промежутки между 10 и 10,1 и т.д. закрываются верхней границей (10,05 как больше 10: в строку «10,1 - 25»)."""
    d = km * RELIEF[relief]
    for ub, c in DIST_BANDS:
        if d <= ub:
            return c
    raise ValueError(km)


def wood_fee(rid: str, cls: str, volume_m3: float, km: float = 0.0, relief: str = 'plain', cut: str = 'none', slope_over_20: bool = False,
             mrp_jan1: float = MRP_2026, sparse: str = WOOD_SPARSE, use_distance: bool = True) -> float:
    """НК ст. 630 п. 2, 3, ст. 633 п. 3: объём × ставка (МРП на 1 января финансового года возникновения права лесопользования) × коэффициенты: удалённость × рельеф, вид рубки
    (промежуточного пользования 0,6; выборочные главного пользования 0,8), склон свыше 20 градусов 0,7. Коэффициенты перемножаются (норма говорит «применяются следующие»)."""
    k = (distance_coefficient(km, relief) if use_distance else 1.0) * CUT_COEF[cut] * (SLOPE_COEF if slope_over_20 else 1.0)
    return round(wood_rate(rid, cls, sparse) * volume_m3 * k * mrp_jan1, 2)


def slash_fee(rid: str, volume_m3: float, km: float = 0.0, relief: str = 'plain', cut: str = 'none', slope_over_20: bool = False, mrp_jan1: float = MRP_2026,
              sparse: str = WOOD_SPARSE) -> float:
    """НК ст. 630 п. 4: порубочные остатки (дрова из кроны) при отпуске на корню: 20% от ставки на дровяную древесину соответствующей породы."""
    k = distance_coefficient(km, relief) * CUT_COEF[cut] * (SLOPE_COEF if slope_over_20 else 1.0)
    return round(SLASH_SHARE * wood_rate(rid, 'firewood', sparse) * volume_m3 * k * mrp_jan1, 2)


def wood_recalc(rate_total_per_m3: float, planned_m3: float, actual_m3: float) -> float:
    """НК ст. 633 п. 6: фактически заготовленный объём не совпадает с лесорубочным билетом: перерасчёт платы за фактический объём; разница (положительная доплата, отрицательная
    излишек) уплачивается в очередной срок. Возврат: сумма к доплате (может быть отрицательной: норма о возврате молчит, Н2-2-4)."""
    return round((actual_m3 - planned_m3) * rate_total_per_m3, 2)


def quarterly_deadlines(year: int, kind: str, reading_64: str = 'B') -> list[date]:
    """НК ст. 633 п. 4 пп. 1), 3), п. 5: сроки по кварталам: 'long' (долгосрочное лесопользование) и 'plants' (растения вне лесфонда): 20 число месяца после квартала;
    'timber_standing' (древесина на корню по лесорубочным билетам): 15 число. Краткосрочное лесопользование: до или в день получения разрешения (п. 4 пп. 2)); изъятие редких
    растений: по решению Правительства (пп. 4)): здесь не квартальные.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    day = {'long': 20, 'plants': 20, 'timber_standing': 15}[kind]
    out = []
    for q in range(1, 5):
        m = q * 3 + 1
        out.append(shift_64(date(year + (m - 1) // 12, (m - 1) % 12 + 1, day), reading_64))
    return out


def quarterly_installments(annual: float) -> list[float]:
    """НК ст. 633 п. 4 пп. 1), 3), п. 5: ежеквартально равными долями от годовой суммы."""
    q = round(annual / 4, 2)
    return [q, q, q, round(annual - 3 * q, 2)]


def forest_payment_before_permit(short_term: bool) -> bool:
    """НК ст. 633 п. 4 пп. 2): краткосрочное лесопользование: оплата до или в день получения разрешительных документов."""
    return short_term


def cash_handover_days(daily_receipts_mrp: float) -> int:
    """НК ст. 633 п. 8 часть вторая: наличные от плательщиков сдаются в банк не позднее следующего операционного дня; ежедневные поступления менее 10 МРП: раз в три операционных дня."""
    return 3 if daily_receipts_mrp < 10 else 1
