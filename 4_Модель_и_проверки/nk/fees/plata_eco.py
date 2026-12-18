"""Плата за негативное воздействие на окружающую среду (НК ст. 636-642, параграф 3 главы 70).
Таблицы ставок ст. 639 разобраны из sources/nk инструментом tools/make_tables_eco.py (nk/fees/tables_eco.json)."""
import json
from datetime import date
from pathlib import Path
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP_2026 = 4325
T = json.loads(Path(__file__).with_name('tables_eco.json').read_text(encoding='utf-8'))
SULFUR_MRP_PER_T = 3.77       # НК ст. 639 п. 13
SMALL_PAYER_MRP = 100         # ст. 640 п. 8, ст. 642 п. 3
RADIO_ROWS = ('1.2.6.1', '1.2.6.2', '1.2.6.3', '1.2.6.4')   # ст. 638: радиоактивные отходы в единицах активности (ГБк): колонка «за 1 гигабеккерель»
BAP_UNITS = ('kg', 't')    # Р2-2-4 (docs/v2/razvilki.md)
KINDS = ('monopoly', 'landfill', 'other')   # вид плательщика ст. 640 п. 3-6
TABLE_READINGS = ('A', 'B')   # Р2-5-3
COEF_TARGETS = tuple(f'p{i}' for i in range(2, 14))   # пункты ст. 639 со ставками
CEP_TARGETS = ('p2', 'p3', 'p4', 'p5', 'p7', 'p8', 'p9', 'p10', 'p11', 'p12', 'p13')   # ст. 640 п. 2: пункты 2-5, 7-13 ст. 639 (без п. 6 передвижные)
STEP_2028, STEP_2031, STEP_2034, STEP_2037 = date(2028, 1, 1), date(2031, 1, 1), date(2034, 1, 1), date(2037, 1, 1)


def is_payer(category: int, kfh_regime_activity: bool = False) -> bool:
    """НК ст. 637 п. 1, 3: плательщики: операторы объектов I, II и III категорий (Экологический кодекс); не плательщики: КФХ-спецрежим по воздействию от деятельности режима."""
    return category in (1, 2, 3) and not kfh_regime_activity


def subdivision_decision_effective(decision_year: int, newly_created: bool = False, creation_date: date | None = None) -> date:
    """НК ст. 637 п. 2: структурное подразделение самостоятельным плательщиком по своим объёмам эмиссии: с 1 января года, следующего за решением (и отменой);
    для вновь созданного: со дня создания либо с 1 января следующего года."""
    return creation_date if newly_created and creation_date else date(decision_year + 1, 1, 1)


def object_volume(actual: float, category: int, norm: float | None = None, declared: float | None = None) -> float:
    """НК ст. 638: объект обложения: фактический объём в отчётном периоде: для I и II категорий в пределах установленных нормативов и лимитов (min(факт, норматив)),
    для III категории в пределах задекларированного объёма. Сверх: объектом по ст. 638 не является (Н2-2-8)."""
    if category in (1, 2):
        return min(actual, norm) if norm is not None else actual
    return min(actual, declared) if declared is not None else actual


# ---- выбор таблицы ставок ст. 639 ----
def table_key(family: str, year: int, category: int, life_support: bool = False, cat23_reading: str = 'A') -> str:
    """НК ст. 639 п. 2-4 (воздух, стационарные), п. 7-9 (сбросы), п. 10-12 (захоронение): family 'air' | 'water' | 'waste'. Объекты жизнеобеспечения I категории: таблица п. 4 / 9 / 12
    (ставки 2026 года, без ступеней). Объекты I категории: до 1.1.2028 п. 2 / 7 / 10, с 1.1.2028 до 1.1.2031 пп. 1) п. 3 / 8 / 11, с 1.1.2031 пп. 2).
    Объекты II и III категорий: п. 2 / 7 / 10 без ступеней (Р2-2-5: вариант А 'A'; вариант Б 'B': таблицы для них нет, ValueError)."""
    base = {'air': (2, 3, 4), 'water': (7, 8, 9), 'waste': (10, 11, 12)}[family]
    if category in (2, 3):
        if cat23_reading == 'B':
            raise ValueError('вариант Б Р2-2-5: ставок для объектов II и III категорий в п. 2, 7, 10 нет')
        return f'p{base[0]}'
    if life_support:
        return f'p{base[2]}'
    if year < 2028:
        return f'p{base[0]}'
    return f'p{base[1]}_1' if year < 2031 else f'p{base[1]}_2'


def row(table: str, rid: str) -> dict:
    for r in T[table]:
        if r['id'] == rid and r['vals']:
            return r
    raise KeyError((table, rid))


def rate_mrp(table: str, rid: str, bap_unit: str | None = None) -> float:
    """Ставка (МРП) строки таблицы: единица (тонна, кг, ГБк): см. rate_unit. bap_unit (Р2-2-4) None: число из текста без единицы (как прежде);
    'kg' или 't': ставка за тонну (ГБк для радиоактивных) по варианту развилки: при единице «за килограмм» (вариант А, строка 16 бенз(а)пирена таблиц
    п. 2-4 ст. 639) число умножается на 1 000 (996,6 МРП за кг = 996 600 МРП за тонну), вариант Б 996,6 за тонну. Иное значение: ValueError."""
    v = row(table, rid)['vals'][0]
    if bap_unit is None:
        return v
    if bap_unit not in BAP_UNITS:
        raise ValueError(f'bap_unit {bap_unit!r}: допустимы {BAP_UNITS}')
    return v * 1000 if rate_unit(table, rid, bap_unit) == 'kg' else v


def rate_unit(table: str, rid: str, bap_unit: str = 'kg') -> str:
    """Единица ставки. Таблицы воздуха п. 2-4 имеют колонки «за 1 тонну» и «за 1 килограмм», в тексте число одно: Р2-2-4: вариант А (bap_unit='kg'): за килограмм только у строки 16
    (бенз(а)пирен), остальные за тонну; вариант Б (bap_unit='t'): все за тонну. Захоронение: радиоактивные (1.2.6.x) за ГБк (ст. 638), прочие за тонну; остальные таблицы за тонну."""
    if table in ('p2', 'p3_1', 'p3_2', 'p4'):
        return 'kg' if (rid == '16' and bap_unit == 'kg') else 't'
    if table in ('p10', 'p11_1', 'p11_2', 'p12'):
        return 'GBq' if rid in RADIO_ROWS else 't'
    return 't'


# ---- коэффициенты ст. 640 п. 3-6 (при отсутствии комплексного разрешения) ----
def _period(year: int) -> int | None:
    if year < 2026:
        return None
    return 3 if year < 2028 else 4 if year < 2031 else 5 if year < 2034 else 6 if year < 2037 else None


# Вид плательщика: 'monopoly' (субъект естественной монополии при коммунальных услугах или энергопроизводящая при производстве электроэнергии), 'landfill' (оператор полигона,
# захоронение коммунальных отходов физлиц по месту жительства), 'other'. Цели: номер пункта ст. 639 или 'w124' (строка 1.2.4 зола и золошлаки), 'w121' (строка 1.2.1 коммунальные).
COEF = {
    3: {'top50': {'monopoly': {'p4': 0.6, 'p9': 0.86, 'w124': 0.1}, 'other': {'p2': 2, 'p5': 2, 'p7': 2, 'p10': 2, 'p13': 2}},
        'rest': {'monopoly': {'p4': 0.3, 'p9': 0.43, 'w124': 0.05}, 'landfill': {'w121': 0.2}}},
    4: {'top50': {'monopoly': {'p4': 1.2, 'p9': 1.72, 'w124': 0.2}, 'other': {'p3': 4, 'p5': 4, 'p8': 4, 'p11': 4, 'p13': 4}},
        'rest': {'monopoly': {'p4': 0.3, 'p8': 0.43, 'p9': 0.43, 'w124': 0.05}, 'landfill': {'w121': 0.2}}},
    5: {'top50': {'monopoly': {'p4': 2.4, 'p9': 3.44, 'w124': 0.4}, 'other': {'p3': 8, 'p5': 8, 'p8': 8, 'p11': 8, 'p13': 8}},
        'cat1': {'monopoly': {'p4': 0.6, 'p9': 0.86, 'w124': 0.1}, 'landfill': {'w121': 0.4}, 'other': {'p3': 2, 'p5': 2, 'p8': 2, 'p11': 2, 'p13': 2}},
        'cat23': {'monopoly': {'p2': 0.3, 'p7': 0.43, 'w124': 0.05}, 'landfill': {'w121': 0.2}}},
    6: {'top50': {'monopoly': {'p4': 2.4, 'p9': 3.44, 'w124': 0.4}, 'other': {'p3': 8, 'p5': 8, 'p8': 8, 'p11': 8, 'p13': 8}},
        'cat1': {'monopoly': {'p4': 1.2, 'p9': 0.72, 'w124': 0.2}, 'landfill': {'w121': 0.8}, 'other': {'p3': 4, 'p5': 4, 'p8': 4, 'p11': 4, 'p13': 4}},
        'cat23': {'monopoly': {'p2': 0.3, 'p7': 0.43, 'w124': 0.05}, 'landfill': {'w121': 0.2}}},
}


def target_of(table: str, rid: str | None = None) -> str:
    """Цель коэффициента по таблице и строке: p2..p13; строки 1.2.4 и 1.2.1 таблиц захоронения: 'w124', 'w121'."""
    if table in ('p10', 'p11_1', 'p11_2', 'p12') and rid == '1.2.4':
        return 'w124'
    if table in ('p10', 'p11_1', 'p11_2', 'p12') and rid == '1.2.1':
        return 'w121'
    return table.split('_')[0]


PERIOD_ASH_TABLE = {3: 'p12', 4: 'p11_1', 5: 'p11_2', 6: 'p11_2'}   # ст. 640 п. 3 «таблицы пункта 12», п. 4 «таблицы пп. 1) п. 11», п. 5, 6 «таблицы пп. 2) п. 11»


def coefficient(year: int, category: int, top50: bool, kind: str, table: str, rid: str | None = None, has_cep: bool = False, table_reading: str = 'A',
                before_cep_issue: bool = False, cep_loss_case: str | None = None, markers_share_achieved: float = 0.0, milestone_reduction: float = 1.0,
                substance_achieved: bool = False, regulated_activity: bool = True, household_msw: bool = True) -> float:
    """НК ст. 640 п. 2-6: комплексное экологическое разрешение: коэффициент 0 в пределах нормативов (п. 2). Без него: с 1.1.2026 до 1.1.2028 п. 3; 2028-2031 п. 4; 2031-2034 п. 5;
    2034-2037 п. 6; после 1.1.2037 коэффициентов в НК нет (возвращает 1; Н2-2-10). Группы: top50 (объекты I категории из перечня пятидесяти крупнейших на 1.1.2021),
    для п. 3, 4: rest (прочие I категории, II, III); для п. 5, 6: cat1 (прочие I) и cat23 (II и III). Нет записи для цели: 1.
    Развилка Р2-5-3 (п. 3-6: коэффициенты к строкам 1.2.4 и 1.2.1 текст привязывает к одной таблице: п. 3 таблицы п. 12 (жизнеобеспечение), п. 4 таблицы пп. 1) п. 11, п. 5, 6 таблицы пп. 2) п. 11):
    вариант А (по умолчанию, table_reading='A'): коэффициент применяется к строке во всех таблицах п. 10-12; вариант Б ('B'): только к названной таблице (иначе 1).
    kind вне KINDS, table_reading вне ('A', 'B'), таблица вне пунктов 2-13 ст. 639: ValueError.
    п. 2 (sources/nk/st_0640.txt строки 7-11): коэффициент 0 только к ставкам пунктов 2-5, 7-13 ст. 639 (п. 6 передвижные источники не назван: обычный коэффициент)
    и «со дня его выдачи»: before_cep_issue=True (объём до дня выдачи разрешения): коэффициент без п. 2.
    п. 11 (строки 102-105): при has_cep и cep_loss_case ('milestone', 'program_end', 'revoked', см. cep_loss с markers_share_achieved, milestone_reduction)
    коэффициент 0 заменяется коэффициентом п. 3-6; при 'program_end' и 'revoked' с достижением 70% и более пересчёт только по веществам, по которым нормативы
    не достигнуты (substance_achieved=False).
    п. 3-6 «субъектами естественных монополий, – при оказании коммунальных услуг, ... энергопроизводящими организациями, – при производстве электроэнергии»:
    regulated_activity=False (иная деятельность монополии): лицо «иной плательщик»; «операторами полигонов ... за объем твердых бытовых отходов, образуемых
    физическими лицами по месту их жительства»: household_msw=False (ил очистных, ТБО юрлиц): оператор полигона «иной плательщик». п. 3 пп. 1) (строки 13-19)
    оператора полигона не называет: по объектам перечня 50 он «иной плательщик»."""
    if kind not in KINDS:
        raise ValueError(f'kind {kind!r}: допустимы {KINDS}')
    if table_reading not in TABLE_READINGS:
        raise ValueError(f'table_reading {table_reading!r}: допустимы {TABLE_READINGS}')
    tgt = target_of(table, rid)
    base_tgt = table.split('_')[0]
    if base_tgt not in COEF_TARGETS:
        raise ValueError(f'table {table!r}: допустимы таблицы пунктов 2-13 ст. 639')
    if has_cep and base_tgt in CEP_TARGETS and not before_cep_issue:
        recalc = False
        if cep_loss_case is not None:
            r = cep_loss(cep_loss_case, markers_share_achieved, milestone_reduction)
            recalc = r in ('recalc_substance', 'recalc_all') or (r == 'recalc_unachieved' and not substance_achieved)
        if not recalc:
            return 0.0
    per = _period(year)
    if per is None:
        return 1.0
    if (kind == 'monopoly' and not regulated_activity) or (kind == 'landfill' and (not household_msw or (category == 1 and top50))):
        kind = 'other'
    if kind == 'other' and tgt in ('w124', 'w121'):
        tgt = table.split('_')[0]   # Ж2-30: у «иных плательщиков» коэффициент относится ко всем ставкам названных пунктов ст. 639 (в том числе строкам 1.2.4, 1.2.1 таблиц п. 10, 11); 'w124', 'w121' только для монополий и полигонов
    if table_reading == 'B' and kind != 'other' and tgt in ('w124', 'w121') and PERIOD_ASH_TABLE.get(per) != table:
        return 1.0
    grp = COEF[per]
    if category == 1 and top50:
        g = grp['top50']
    elif per in (3, 4):
        g = grp['rest']
    else:
        g = grp['cat1'] if category == 1 else grp['cat23']
    return float(g.get(kind, {}).get(tgt, 1.0))


def fee(family: str, rid: str, amount: float, year: int, category: int, life_support: bool = False, top50: bool = False, kind: str = 'other', has_cep: bool = False,
        mrp: float = MRP_2026, bap_unit: str = 'kg', cat23_reading: str = 'A', table_reading: str = 'A', norm: float | None = None, declared: float | None = None,
        amount_before_cep: float = 0.0, nuclear_zone_operator: bool = False, **coef_facts) -> float:
    """НК ст. 639, 640: сумма = объём (т; радиоактивные отходы: ГБк) × ставка за тонну (rate_mrp с bap_unit, Р2-2-4: вариант А 'kg' строка 16 бенз(а)пирена
    за килограмм, 1 т = 1 000 кг; Б 't' за тонну) × МРП на 1 января × коэффициент. family 'air' | 'water' | 'waste'.
    ст. 638 (sources/nk/st_0638.txt строка 2): объект в пределах нормативов и лимитов (I, II категории: norm) или задекларированного объёма (III: declared):
    object_volume; без norm и declared объём как передан. ст. 640 п. 2 «со дня его выдачи»: amount_before_cep (часть объёма до выдачи разрешения) без коэффициента 0.
    ст. 640 п. 7 (sources/nk/st_0640.txt строка 94): nuclear_zone_operator (размещение отходов ядерных испытаний в зоне ядерной безопасности): коэффициент 0
    к строкам 1.2.6.1-1.2.6.3. coef_facts: прочие факты coefficient (cep_loss_case, markers_share_achieved, milestone_reduction, substance_achieved,
    regulated_activity, household_msw)."""
    tk = table_key(family, year, category, life_support, cat23_reading)
    vol = object_volume(amount, category, norm, declared)
    before = min(amount_before_cep, vol) if has_cep else 0.0
    rate = rate_mrp(tk, rid, bap_unit)
    k_after = coefficient(year, category, top50, kind, tk, rid, has_cep, table_reading, **coef_facts)
    k_before = coefficient(year, category, top50, kind, tk, rid, has_cep, table_reading, before_cep_issue=True, **coef_facts)
    k_nuc = nuclear_test_waste_coefficient(nuclear_zone_operator, rid) if family == 'waste' else 1.0
    return round(((vol - before) * k_after + before * k_before) * rate * mrp * k_nuc, 2)


def flare_fee(rid: str, tonnes: float, year: int, category: int = 1, top50: bool = False, has_cep: bool = False, mrp: float = MRP_2026) -> float:
    """НК ст. 639 п. 5: сжигание газа в факелах (за тонну); коэффициенты ст. 640 п. 3-6 по цели p5."""
    return round(tonnes * rate_mrp('p5', rid) * mrp * coefficient(year, category, top50, 'other', 'p5', rid, has_cep), 2)


def mobile_fee(fuel_row: str, tonnes: float, mrp: float = MRP_2026) -> float:
    """НК ст. 639 п. 6: передвижные источники: за тонну использованного топлива (1: бензин неэтилированный 0,33; 2: дизельное 0,45; 3: газ, керосин 0,24). Коэффициентов ст. 640 п. 2-6 к ставкам п. 6 нет."""
    return round(tonnes * rate_mrp('p6', fuel_row) * mrp, 2)


def sulfur_fee(tonnes: float, year: int = 2026, category: int = 1, top50: bool = False, has_cep: bool = False, mrp: float = MRP_2026) -> float:
    """НК ст. 639 п. 13: 3,77 МРП за тонну серы на серных картах; коэффициенты ст. 640 п. 3-6 (цель p13) и ст. 640 п. 2 (комплексное разрешение)."""
    return round(tonnes * SULFUR_MRP_PER_T * mrp * coefficient(year, category, top50, 'other', 'p13', None, has_cep), 2)


def nuclear_test_waste_coefficient(is_zone_operator: bool, rid: str) -> float:
    """НК ст. 640 п. 7: юрлица, размещающие радиоактивные отходы ядерных испытаний на землях зоны ядерной безопасности: коэффициент 0 к строкам 1.2.6.1, 1.2.6.2, 1.2.6.3 таблиц п. 10-12."""
    return 0.0 if is_zone_operator and rid in RADIO_ROWS[:3] else 1.0


# ---- ст. 640 п. 1, 8-11: порядок ----
def who_calculates(category: int, undeclared_part: bool = False) -> str:
    """НК ст. 640 п. 1: I и II категории исчисляет плательщик по нормативам и лимитам; III категории плательщик по декларации; незадекларированную часть начисляет налоговый орган
    (с коэффициентами этой статьи), уведомление в течение 10 рабочих дней со дня получения сведений ст. 636 п. 3."""
    if undeclared_part:
        return 'tax_authority'
    return 'payer'


def buyout_allowed(annual_payments_mrp: float, category: int) -> bool:
    """НК ст. 640 п. 8: выкуп нормативов или лимитов: операторы объектов I и II категорий с суммарными годовыми платежами до 100 МРП (граница включена: «до»)."""
    return category in (1, 2) and annual_payments_mrp <= SMALL_PAYER_MRP


def buyout_deadline(year: int, permit_received: date | None = None, reading_64: str = 'B') -> date:
    """НК ст. 640 п. 8: полная предоплата за текущий год при оформлении разрешения не позднее 20 марта; при получении после этого срока: не позднее 20 числа месяца, следующего за месяцем получения.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    d = date(year, 3, 20)
    if permit_received is None or permit_received <= d:
        return shift_64(d, reading_64)
    m = permit_received.month + 1
    return shift_64(date(permit_received.year + (m - 1) // 12, (m - 1) % 12 + 1, 20), reading_64)


def declaration_deadline(year: int, quarter: int | None, annual_payments_mrp: float, permit_received: date | None = None, boundary: str = 'A',
                         reading_2421: str = 'B') -> date:
    """НК ст. 642 п. 2, 3: ежеквартально не позднее 15 числа второго месяца после квартала; плательщики с годовыми платежами до 100 МРП: не позднее 20 марта отчётного периода
    (после этого срока оформлено разрешение: 20 число месяца, следующего за получением).
    Р3.9-133 (граница): вариант А (boundary='A', по умолчанию): «до 100 МРП» включительно, ровно 100 МРП подают до 20 марта; вариант Б ('B'): «до» без включения, ровно 100 МРП подают ежеквартально.
    boundary вне ('A', 'B'), quarter вне 1..4 (для квартальной декларации обязателен): ValueError.
    НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): последний день срока нерабочий: срок в ближайший следующий рабочий день (nk/core/calendar.py::next_workday);
    развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос, 'A' без переноса. Пример: III квартал 2026: 15.11.2026 воскресенье, срок 16.11.2026."""
    if boundary not in ('A', 'B'):
        raise ValueError(f"boundary {boundary!r}: допустимы ('A', 'B') (Р3.9-133)")
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421 {reading_2421!r}: допустимы ('A', 'B') (Р2-4-21)")
    if quarter is not None and quarter not in (1, 2, 3, 4):
        raise ValueError(f'quarter {quarter!r}: допустимы 1..4')
    small = annual_payments_mrp < SMALL_PAYER_MRP if boundary == 'B' else annual_payments_mrp <= SMALL_PAYER_MRP
    if small:
        d = buyout_deadline(year, permit_received, reading_64='A')   # перенос ниже по reading_2421
    else:
        if quarter is None:
            raise ValueError('quarter: для квартальной декларации (ст. 642 п. 2) нужен квартал 1..4')
        m = quarter * 3 + 2
        d = date(year + (m - 1) // 12, (m - 1) % 12 + 1, 15)
    if reading_2421 == 'B':
        from nk.core.calendar import next_workday   # НК ст. 64 п. 2 ч. 2
        d = next_workday(d)
    return d


def payment_deadline(year: int, quarter: int, annual_payments_mrp: float, cross_ref: str = 'A', reading_64: str = 'B') -> date:
    """НК ст. 640 п. 10: текущие суммы не позднее 25 числа второго месяца после квартала, «за исключением плательщиков, указанных в пункте 3 настоящей статьи». Пункт 3 ст. 640 это
    коэффициенты, а малые плательщики до 100 МРП: п. 8 (и ст. 642 п. 3). Р2-2-6: вариант А (cross_ref='A', по умолчанию): исключение относится к малым плательщикам до 100 МРП
    (предоплата по п. 8); вариант Б ('B'): буквально п. 3: плательщики с коэффициентами п. 3 (2026-2027) платят не по квартальной схеме, срок в НК не назван (ValueError).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if cross_ref == 'B':
        raise ValueError('вариант Б Р2-2-6: срок для плательщиков п. 3 ст. 640 в НК не назван')
    if annual_payments_mrp <= SMALL_PAYER_MRP:
        return shift_64(buyout_deadline(year, reading_64=reading_64), reading_64)
    m = quarter * 3 + 2
    return shift_64(date(year + (m - 1) // 12, (m - 1) % 12 + 1, 25), reading_64)


def payment_place(mobile: bool, registered: bool = True) -> str:
    """НК ст. 640 п. 9, ст. 642 п. 1: стационарные: по месту объекта в разрешении; передвижные подлежащие регистрации: по месту регистрации; не подлежащие: по месту нахождения
    налогоплательщика (или структурного подразделения при возложении обязательства)."""
    if not mobile:
        return 'object_location'
    return 'registration_place' if registered else 'taxpayer_location'


def tax_period(year: int | None = None, created: date | None = None, liquidated: date | None = None, simplified_months: int = 0, **kw):
    """НК ст. 641: налоговый период по ст. 358 (sources/nk/st_0641.txt строка 2). Без аргументов: ссылка 'ст. 358' (как прежде). С year (или датами):
    период по ст. 358 п. 1-5 (sources/nk/st_0358.txt строки 2-7) через nk/kpn/rates.py::tax_period: (начало, конец, месяцев исключено): календарный год
    1 января - 31 декабря; создано после начала года: со дня государственной регистрации; ликвидировано: до дня завершения ликвидации, реорганизации;
    оба в одном году: от создания до завершения; период исключительно на упрощённой декларации исключается (simplified_months). kw: terminated,
    simplified_exclusive нижестоящей функции."""
    if year is None and created is None and liquidated is None and not simplified_months and not kw:
        return 'ст. 358'
    from nk.kpn.rates import tax_period as kpn_tax_period
    if year is None:
        year = (created or liquidated).year if (created or liquidated) else 2026
    return kpn_tax_period(created, liquidated, simplified_months, year, **kw)


def cep_loss(case: str, markers_share_achieved: float = 0.0, milestone_reduction: float = 1.0) -> str:
    """НК ст. 640 п. 11: возврат коэффициентов п. 3-6 вместо нулевого п. 2 (комплексное разрешение, объект I категории). Случаи:
    'milestone' (к сроку графика показатель поэтапного снижения по маркерному веществу достигнут менее чем на 30% от величины показателя: milestone_reduction в долях):
      коэффициенты п. 3-6 по этому веществу с налогового периода, предшествующего году недостижения, до даты достижения;
    'program_end' (к дате завершения программы технологические нормативы достигнуты по 30% и менее от числа маркерных веществ): коэффициенты п. 3-6 за соответствующие годы со дня
      получения разрешения по веществам, по которым нормативы не достигнуты;
    'revoked' (отзыв, лишение, прекращение разрешения, выданного под условием, в период программы): коэффициенты п. 3-6 по всем видам воздействия объекта со дня получения; исключение:
      нормативы достигнуты по 70% и более маркерных веществ: по достигнутым веществам до даты отзыва пересчёта нет.
    Пени на доначисленную сумму со дня применения коэффициентов. Результат: 'none' | 'recalc_substance' | 'recalc_all' | 'recalc_unachieved'."""
    if case == 'milestone':
        return 'recalc_substance' if milestone_reduction < 0.30 else 'none'
    if case == 'program_end':
        return 'recalc_unachieved' if markers_share_achieved <= 0.30 else 'none'
    if case == 'revoked':
        return 'recalc_unachieved' if markers_share_achieved >= 0.70 else 'recalc_all'
    raise ValueError(case)
