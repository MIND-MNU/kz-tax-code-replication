"""Сборы (НК ст. 612-616, глава 69). Ставки в МРП на дату уплаты (ст. 615 п. 1, ст. 616 п. 1). Таблицы: nk/fees/tables.json (tools/make_fee_tables.py)."""
import json
from datetime import date, timedelta
from pathlib import Path

TABLES = json.loads(Path(__file__).with_name('tables.json').read_text(encoding='utf-8'))
MRP_2026 = 4325
LICENSE_DUPLICATE_TENTH_NUMBERS = tuple(range(45, 48)) + tuple(range(49, 54))      # ст. 616 п. 4 табл. п. 2.2: 1.45-1.47.1, 1.49-1.53
LICENSE_DUPLICATE_SPECIAL_NUMBERS = tuple(range(67, 75))                              # п. 2.1 исключает 1.67-1.74, дубликат по п. 2.3 (1 МРП, Б2-18)
LICENSE_REISSUE_SHARE, LICENSE_REISSUE_EXPORT_MRP = 0.10, 1.0          # ст. 616 п. 4 табл. п. 3.1, 3.2
HC_REISSUE_SHARE, HC_DUPLICATE_SHARE = 0.08, 0.80                       # ст. 616 п. 5 табл. п. 2, 3
IMR_RESIDENCY_MRP = 7000                                                # ст. 616 п. 7
PASS_EXIT_DOMESTIC_MRP, PASS_EXIT_DOMESTIC_ANNUAL_MRP, PASS_FOREIGN_MRP = 1, 10, 30    # ст. 616 п. 2
MASS_RATE_MRP_PER_T_KM = 0.005                                          # ст. 616 п. 3 пп. 1)
AXLE_GRADES = ((10.0, 0.011), (20.0, 0.014), (30.0, 0.190), (40.0, 0.380), (50.0, 0.500), (float('inf'), 1.0))   # ст. 616 п. 3 пп. 2) (МРП за км)
HEIGHT_GRADES = ((4.0, 0.0), (4.5, 0.009), (5.0, 0.018), (float('inf'), 0.036))      # ст. 616 п. 3 пп. 3): высота, м
WIDTH_GRADES = ((2.55, 0.0), (3.0, 0.009), (3.75, 0.019), (float('inf'), 0.038))      # ширина (для изометрических кузовов 2,6)
LENGTH_RATE_MRP_PER_M_KM = 0.004


def legal_registration_fee(code: str, mrp: float = MRP_2026) -> float:
    """НК ст. 615 п. 2: регистрация юрлиц, филиалов и представительств (кроме коммерческих организаций) по таблице (коды 1.1, 1.2, 2.1, 2.2, 3.1, 3.2)."""
    return TABLES['reg_legal'][code]['mrp'] * mrp


def vehicle_registration_fee(code: str, mrp: float = MRP_2026) -> float:
    """НК ст. 615 п. 3: регистрация, перерегистрация, дубликат (коды 1.x, 2.x, 3.x) и первичная регистрация механических транспортных средств (4.x) по таблице."""
    return TABLES['reg_transport'][code]['mrp'] * mrp


def first_registration_code(category: str, age_years: float, electric: bool = False, tractor_unit: bool = False, boundary: str = 'older_group') -> str | None:
    """НК ст. 615 п. 3 таблица, п. 4: первичная регистрация механических ТС: M1 с электродвигателями 4.1.x; M1 прочие 4.2.x; M2, M3, N1-N3 (кроме седельных тягачей) 4.3.x; седельные тягачи N3 4.4.x.
    Возраст «до 2 лет, включая год выпуска» и «от 2 до 3 лет, включая год выпуска» перекрываются при ровно 2 годах (и 3, 5, 7): boundary выбирает группу
    ('older_group': старшая, развилка Р2-8 вариант А; 'younger_group': младшая)."""
    if category not in ('M1', 'M2', 'M3', 'N1', 'N2', 'N3'):
        return None     # Б2-17, ст. 615 п. 3 таблица строка 4 называет только M1, M2, M3, N1, N2, N3: ставка первичной регистрации категорий L, тракторов, прицепов не определена (пробел, Н2-17-1)
    if category == 'M1':
        base, cuts = ('4.1', (2, 3)) if electric else ('4.2', (2, 3))
        n = 1 + sum(1 for c in cuts if (age_years > c or (age_years == c and boundary == 'older_group')))
        return f'{base}.{n}'
    if tractor_unit:
        cuts = (2, 3, 7)
        base = '4.4'
    else:
        cuts = (2, 3, 5)
        base = '4.3'
    n = 1 + sum(1 for c in cuts if (age_years > c or (age_years == c and boundary == 'older_group')))
    return f'{base}.{n}'


def first_registration_fee(category: str, age_years: float, electric: bool = False, tractor_unit: bool = False, mrp: float = MRP_2026, boundary: str = 'older_group') -> float | None:
    code = first_registration_code(category, age_years, electric, tractor_unit, boundary)
    return None if code is None else vehicle_registration_fee(code, mrp)


def license_fee(code: str, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 4 табл. п. 1: сбор за выдачу лицензии на вид деятельности по коду строки (1.1 ... 1.76.x)."""
    return TABLES['license_activities'][code]['mrp'] * mrp


def license_duplicate_fee(code: str, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 4 табл. п. 2: дубликат: 100% ставки для всех видов, кроме 1.45-1.47.1, 1.49-1.53, 1.67-1.74; 10% для 1.45-1.47.1, 1.49-1.53. Для 1.67-1.74
    строка 2.3 («на виды деятельности, указанные в пунктах 1.67. – 1.74.»): 1 МРП (Б2-18; прежний вывод о пробеле Н2-13 снят)."""
    n = int(code.split('.')[1])
    if n in LICENSE_DUPLICATE_TENTH_NUMBERS:
        return license_fee(code, mrp) * 0.10
    if n in LICENSE_DUPLICATE_SPECIAL_NUMBERS:
        return TABLES['license_activities']['2.3']['mrp'] * mrp
    return license_fee(code, mrp)


def license_reissue_fee(code: str, export_import: bool = False, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 4 табл. п. 3: переоформление: 10% ставки; лицензия на экспорт и импорт товаров и продукции экспортного контроля: 1 МРП."""
    return LICENSE_REISSUE_EXPORT_MRP * mrp if export_import else license_fee(code, mrp) * LICENSE_REISSUE_SHARE


def hydrocarbon_license_fee(code: str, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 5: подвиды деятельности в сфере углеводородов по таблице (1.1-1.13)."""
    return TABLES['license_hydrocarbon'][code]['mrp'] * mrp


def hydrocarbon_reissue_fee(code: str, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 5 табл. п. 2: 8% от ставки при выдаче (электронная подача)."""
    return hydrocarbon_license_fee(code, mrp) * HC_REISSUE_SHARE


def hydrocarbon_duplicate_fee(code: str, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 5 табл. п. 3: 80% от ставки при выдаче (электронная подача)."""
    return hydrocarbon_license_fee(code, mrp) * HC_DUPLICATE_SHARE


def vehicle_passage_fee(kind: str, annual_permit: bool = False, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 2: выезд отечественного (1 МРП; пассажиры и багаж регулярно с иностранным разрешением на календарный год: 10 МРП);
    въезд, выезд, транзит иностранного: 30 МРП. kind: 'domestic_exit', 'foreign'."""
    if kind == 'foreign':
        return PASS_FOREIGN_MRP * mrp
    return (PASS_EXIT_DOMESTIC_ANNUAL_MRP if annual_permit else PASS_EXIT_DOMESTIC_MRP) * mrp


def overweight_fee(excess_t: float, km: float, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 3 пп. 1): 0,005 МРП за каждую тонну (включая неполную) превышения на километр маршрута."""
    from math import ceil
    return MASS_RATE_MRP_PER_T_KM * ceil(excess_t) * km * mrp if excess_t > 0 else 0.0


AXLE_SHARED_BOUNDS = (10.0, 20.0, 30.0, 40.0)      # ст. 616 п. 3 пп. 2) таблица: значение стоит в двух строках («до a включительно» и «от a»); 50: «свыше 50,0%», не общее


def axle_fee(excess_pct: float, km: float, mrp: float = MRP_2026, boundary: str = 'younger_group', axles: int = 1, excess_t: float = 0.0,
             dimensions: dict | None = None) -> float:
    """НК ст. 616 п. 3 пп. 2): тариф по проценту превышения осевой нагрузки (до 10% включительно 0,011 ... свыше 50% 1 МРП) × километры (за каждую перегруженную ось).
    Параметр boundary (Б2-16): 10%, 100 км: 'younger_group' 0,011 x 100 x 4 325 = 4 757,5; 'older_group' 0,014 x 100 x 4 325 = 6 055.
    Границы «до 10% включительно» и «от 10,0% до 20,0% включительно» перекрываются при ровно 10%: берётся первая подходящая (меньшая) строка (Р2-8).
    Пачка p10 (sources/nk/st_0616.txt:12-37): ровно 50% всегда строка 5 «от 40,0 % до 50,0% включительно» (0,500), строка 6 «свыше 50,0%» с ней не
    перекрывается, 'older_group' действует только на границах 10, 20, 30, 40. axles: число перегруженных осей (групп осей) с этим превышением («за каждые
    перегруженные одиночные, сдвоенные и утроенные оси»): сбор умножается; оси с разным превышением считаются отдельными вызовами и складываются.
    Сбор за проезд по п. 3 у того же транспорта: excess_t (превышение общей массы, т: + overweight_fee, пп. 1)) и dimensions (словарь height_m, width_m,
    extra_length_m, isometric_body: + dimension_fee, пп. 3)); по умолчанию только часть пп. 2), как раньше."""
    if boundary not in ('younger_group', 'older_group'):
        raise ValueError(boundary)
    if axles < 0:
        raise ValueError(axles)
    other = overweight_fee(excess_t, km, mrp) + (dimension_fee(km=km, mrp=mrp, **dimensions) if dimensions else 0.0)
    if excess_pct <= 0:
        return other
    for hi, t in AXLE_GRADES:
        # Р2-8 (Б2-16): вариант А 'younger_group' (по умолчанию): ровно на границе (10, 20, 30, 40) младшая строка; вариант Б 'older_group': старшая строка
        if (excess_pct < hi) if (boundary == 'older_group' and hi in AXLE_SHARED_BOUNDS) else (excess_pct <= hi):
            return t * km * mrp * axles + other


def dimension_fee(height_m: float, width_m: float, extra_length_m: float, km: float, isometric_body: bool = False, mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 3 пп. 3): высота (свыше 4 до 4,5: 0,009 ... свыше 5: 0,036), ширина (свыше 2,55 (2,6 для изометрических кузовов) до 3: 0,009; до 3,75: 0,019; свыше: 0,038),
    длина 0,004 за каждый метр (включая неполный) превышения; сумма умножается на километры и складывается."""
    from math import ceil
    h = next(t for hi, t in HEIGHT_GRADES if height_m <= hi)
    w_lim = 2.6 if isometric_body else 2.55
    w = 0.0 if width_m <= w_lim else next(t for hi, t in WIDTH_GRADES[1:] if width_m <= hi)
    L = LENGTH_RATE_MRP_PER_M_KM * ceil(extra_length_m) if extra_length_m > 0 else 0.0
    return (h + w + L) * km * mrp


def imr_residency_fee(mrp: float = MRP_2026) -> float:
    """НК ст. 616 п. 7: документ о резидентстве инвестиционного резидента МФЦА: 7000 МРП (ст. 612 п. 3 пп. 4))."""
    return IMR_RESIDENCY_MRP * mrp


def is_payer_labor_permit(exempt_by_law: bool) -> bool:
    """НК ст. 613 п. 2: не плательщики сбора за разрешение на привлечение иностранной рабочей силы: лица в случаях, определённых законодательством (вход exempt_by_law)."""
    return not exempt_by_law


def payment_deadline_no_permit(found: date) -> date:
    """НК ст. 614 п. 2: проезд без разрешительных документов или с нарушением параметров: сбор уплачивается не позднее пяти рабочих дней со дня выявления (без учёта праздников)."""
    d, n = found, 0
    while n < 5:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return d
