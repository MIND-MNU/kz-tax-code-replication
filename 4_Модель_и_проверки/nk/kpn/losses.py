"""КПН: учёт убытков (НК ст. 338-344). Перенос на десять последующих периодов включительно; убытки от выбытия инвестиционных активов и ПФИ компенсируются
только доходами того же вида."""
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

CARRY_YEARS = 10          # ст. 339, 340 п. 6, 341 п. 6, 342 п. 2
LOSS_KINDS = ('business', 'long_term_assets', 'investment_assets', 'astana_hub_ip', 'derivative')     # ст. 338


@dataclass
class LossLedger:
    """Убытки одного вида: {год убытка: остаток}. Убыток года Y доступен в годы Y+1 ... Y+10; сначала компенсируются старые."""
    kind: str
    losses: Dict[int, float] = field(default_factory=dict)
    large: bool = False       # для astana_hub_ip: срок 5 лет по ст. 65 п. 2 пп. 1) (крупное предпринимательство, недропользователь по контракту, резидент с обязательствами по гл. 33; флаг ставит вызывающий); иначе 3 года (пп. 2))
    limitation_start: str = 'A'   # развилка Р-29: A отсчёт после окончания периода убытка (ст. 65 п. 3), B от подачи декларации (+1 год)

    def __post_init__(self):
        if self.kind not in LOSS_KINDS:
            raise ValueError(self.kind)

    def add(self, year: int, loss: float) -> None:
        """Учесть убыток года. Вид astana_hub_ip (ст. 338 пп. 4), ст. 343) действует до 01.01.2029 (ст. 848 п. 2 пп. 3), ключи '338/4', '343'): убыток, возникший в 2029
        и позже, не учитывается (в НК не сказано, что с уже накопленным остатком: он остаётся в ledger, переходной нормы нет, см. docs/voprosy.md)."""
        if self.kind == 'astana_hub_ip':
            from nk.core.sunset import sunset_active
            if not (sunset_active('338/4', year) and sunset_active('343', year)):
                return
        if loss > 0:
            self.losses[year] = self.losses.get(year, 0.0) + loss

    def carry_years(self) -> int:
        """Срок переноса в годах. Вид astana_hub_ip: НК ст. 343 п. 2 «в пределах срока исковой давности», срок по ст. 65 п. 2 (пять лет для крупного
        предпринимательства, пп. 1); три года для остальных, пп. 2)); отсчёт после окончания налогового периода убытка (ст. 65 п. 3): убыток года Y доступен
        в годы Y+1 ... Y+3 (Y+5). Остальные виды: десять периодов (ст. 339 п. 1). Вид derivative (ст. 342 п. 2 «на последующие десять лет включительно»):
        развилка Р3.9-80, здесь вариант А (десять календарных лет после года убытка); вариант Б по датам: derivative_loss_carry_allowed(reading_80='B')."""
        if self.kind == 'astana_hub_ip':
            return (5 if self.large else 3) + (1 if self.limitation_start == 'B' else 0)
        return CARRY_YEARS

    def compensate(self, year: int, income: float, reading_82: str = 'B') -> Tuple[float, float]:
        """Возвращает (доход после компенсации, использовано). Убыток не учитывается в периоде, за который определён (ст. 340 п. 6).
        Вид astana_hub_ip после 01.01.2029 (ст. 343 действует до этой даты, ст. 848 п. 2 пп. 3)), развилка Р3.9-82: 'B' (по умолчанию) остаток
        убытка, возникшего до 2029 года, переносится и дальше; 'A' остаток сгорает, компенсации с 2029 года нет.
        Пример: add(2028, 50 000 000), compensate(2029, 30 000 000): Б (0, 30 000 000), А (30 000 000, 0)."""
        used = 0.0
        if reading_82 not in ('A', 'B'):
            raise ValueError(reading_82)
        if income <= 0:
            return income, 0.0
        if self.kind == 'astana_hub_ip' and reading_82 == 'A':
            from nk.core.sunset import sunset_active
            if not sunset_active('343', year):
                return income, 0.0
        for y in sorted(self.losses):
            if year <= y or year - y > self.carry_years():
                continue
            take = min(income - used, self.losses[y])
            self.losses[y] -= take
            used += take
            if used >= income:
                break
        return income - used, used

    def expired(self, year: int) -> float:
        """Остаток убытков, срок переноса которых истёк к году year (ст. 339 п. 1: десять периодов)."""
        return sum(v for y, v in self.losses.items() if year - y > self.carry_years())


def business_loss(taxable_formula_value: float, cfc_income_included: float = 0.0, bank_subsidiary: bool = False) -> float:
    """НК ст. 339: убытком признаётся отрицательное значение формулы ст. 236 п. 1 (облагаемый доход КИК в формулу не включается как уменьшающий); п. 2: убытки дочерней организации
    банка, приобретающей сомнительные и безнадёжные активы, не переносятся."""
    if bank_subsidiary:
        return 0.0
    return max(-taxable_formula_value, 0.0)


def disposal_loss_by_kind(results_by_kind: Dict[str, List[float]]) -> Dict[str, float]:
    """НК ст. 340 п. 2-5, 341 п. 2-5: убыток по каждому виду = отрицательное значение общей суммы результатов всех операций выбытия вида за период."""
    return {k: max(-sum(v), 0.0) for k, v in results_by_kind.items()}


def compensate_same_kind(loss: float, gain_same_kind: float) -> Tuple[float, float]:
    """НК ст. 341 п. 6, 342 п. 2: убытки по виду активов (ПФИ) компенсируются за счёт дохода от прироста по тому же виду; возвращает (компенсировано, остаток убытка)."""
    used = min(loss, max(gain_same_kind, 0.0))
    return used, loss - used


def split_on_reorganization(losses: Dict[int, float], shares: List[float]) -> List[Dict[int, float]]:
    """НК ст. 344 п. 1: при разделении и выделении убытки распределяются между вновь созданными налогоплательщиками пропорционально долям (shares, сумма 1)."""
    if abs(sum(shares) - 1.0) > 1e-9:
        raise ValueError(shares)
    return [{y: v * s for y, v in losses.items()} for s in shares]


def merge_on_reorganization(*ledgers: Dict[int, float], government_decision: bool = False, successor_index: int | None = 0) -> Dict[int, float]:
    """НК ст. 344 п. 2: при присоединении и слиянии убытки реорганизуемого лица у правопреемника не учитываются. П. 3: только по решению Правительства РК
    убытки передаются правопреемнику однократно при каждой реорганизации (сохраняя годы) и переносятся по ст. 339-343 (government_decision=True).
    ledgers: убытки по годам всех участвующих лиц; successor_index: номер лица-правопреемника при присоединении (его собственные убытки остаются), None при
    слиянии (новое лицо без своих убытков). Пример: ТОО с убытком 50 000 000 присоединено к прибыльному: у правопреемника 0."""
    out: Dict[int, float] = {}
    for i, led in enumerate(ledgers):
        if not government_decision and i != successor_index:
            continue
        for y, v in led.items():
            out[y] = out.get(y, 0.0) + v
    return out


def ip_object_loss(deductions: float, annual_income: float, reductions_255: float = 0.0) -> float:
    """НК ст. 343 п. 1: убыток по объекту интеллектуальной собственности (участник «Астана Хаб», приоритетные виды деятельности) = превышение
    вычетов по разделу над совокупным годовым доходом с учётом уменьшений по ст. 255 (доход и вычеты берутся по одному объекту).
    Пример: вычеты 12 000 000, доход 10 000 000, уменьшение 1 000 000: убыток 12 000 000 - (10 000 000 - 1 000 000) = 3 000 000."""
    return max(deductions - (annual_income - reductions_255), 0.0)


class IpObjectLosses:
    """НК ст. 343 п. 1-2: убытки ведутся по каждому объекту интеллектуальной собственности отдельно и компенсируются только за счёт
    налогооблагаемого дохода того же объекта в пределах срока исковой давности (ст. 65 п. 2: 5 лет при large, иначе 3).
    Убыток одного объекта доход другого не уменьшает."""

    def __init__(self, large: bool = False, limitation_start: str = 'A'):
        self.large = large
        self.limitation_start = limitation_start
        self.by_object: Dict[str, LossLedger] = {}

    def _ledger(self, obj: str) -> LossLedger:
        if obj not in self.by_object:
            self.by_object[obj] = LossLedger('astana_hub_ip', large=self.large, limitation_start=self.limitation_start)
        return self.by_object[obj]

    def add(self, obj: str, year: int, loss: float) -> None:
        self._ledger(obj).add(year, loss)

    def compensate(self, obj: str, year: int, income: float, reading_82: str = 'B') -> Tuple[float, float]:
        """(доход объекта после компенсации, использовано) только убытками этого объекта. reading_82: развилка Р3.9-82 (остаток после 01.01.2029),
        см. LossLedger.compensate."""
        return self._ledger(obj).compensate(year, income, reading_82)


def derivative_loss_carry_allowed(loss_date, income_date, reading_80: str = 'A') -> bool:
    """НК ст. 342 п. 2 ч. 2: убытки по производным финансовым инструментам, не компенсированные в периоде возникновения, «могут переноситься на последующие
    десять лет включительно». Развилка Р3.9-80 (начало отсчёта текстом не задано): 'A' (по умолчанию; так же считает LossLedger вида 'derivative'):
    десять налоговых периодов (календарных лет) после периода убытка, доход годов Y+1 ... Y+10; 'B': десять лет от даты признания убытка, доход
    следующих периодов не позже десятой годовщины этой даты. Возвращает, можно ли убыток, признанный loss_date (datetime.date), перенести на доход,
    полученный income_date. Пример: убыток 01.07.2026, доход 15.12.2036: А True, Б False; доход 01.07.2036: True в обоих вариантах; доход 2037 года: False."""
    if reading_80 not in ('A', 'B'):
        raise ValueError(reading_80)
    if income_date.year <= loss_date.year or income_date.year - loss_date.year > CARRY_YEARS:
        return False
    if reading_80 == 'A':
        return True
    try:
        anniversary = loss_date.replace(year=loss_date.year + CARRY_YEARS)
    except ValueError:                      # 29 февраля: годовщина 28 февраля
        anniversary = loss_date.replace(year=loss_date.year + CARRY_YEARS, day=28)
    return income_date <= anniversary


# --- М-1 часть 29: варианты с «неизвестно» (nk/core/tri.py) ---
def business_loss_3vl(taxable_formula_value, cfc_income_included: float = 0.0, bank_subsidiary=None):
    """Вариант business_loss с «неизвестно»: НК ст. 339 п. 1-2. Не задано, является ли лицо дочерней организацией банка, приобретающей сомнительные и
    безнадёжные активы (п. 2: её убытки не переносятся; в основной функции по умолчанию «нет»): UNKNOWN, если значение формулы отрицательное
    (убыток есть только у обычного лица); при неотрицательном значении убытка нет при любом ответе: 0. Значение формулы не задано: UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    if taxable_formula_value is None or taxable_formula_value is UNKNOWN:
        return UNKNOWN
    return by_cases3(business_loss, {'bank_subsidiary': (True, False)}, taxable_formula_value=taxable_formula_value,
                     cfc_income_included=cfc_income_included, bank_subsidiary=bank_subsidiary)


def merge_on_reorganization_3vl(*ledgers: Dict[int, float], government_decision=None, successor_index: int | None = 0):
    """Вариант merge_on_reorganization с «неизвестно»: НК ст. 344 п. 2-3. Не задано, есть ли решение Правительства РК о передаче убытков правопреемнику
    (п. 3; в основной функции по умолчанию «нет»): UNKNOWN, если у реорганизуемых лиц есть ненулевые убытки (с решением они переходят, без решения нет);
    если передавать нечего, результат один при любом ответе и он возвращается."""
    from nk.core.tri import UNKNOWN
    if government_decision is None or government_decision is UNKNOWN:
        a = merge_on_reorganization(*ledgers, government_decision=False, successor_index=successor_index)
        b = merge_on_reorganization(*ledgers, government_decision=True, successor_index=successor_index)
        nz = lambda d: {y: v for y, v in d.items() if v}
        return a if nz(a) == nz(b) else UNKNOWN
    return merge_on_reorganization(*ledgers, government_decision=government_decision, successor_index=successor_index)


def carry_years_3vl(kind: str, large=None, limitation_start: str = 'A'):
    """Вариант LossLedger.carry_years с «неизвестно»: НК ст. 339 п. 1, ст. 343 п. 2, ст. 65 п. 2. Для убытков по объектам интеллектуальной собственности
    (astana_hub_ip) срок переноса равен сроку исковой давности: пять лет (пп. 1)) или три года (пп. 2)); в LossLedger признак large по умолчанию False
    (три года). Здесь не заданный признак даёт UNKNOWN; для остальных видов убытков срок десять периодов при любом ответе."""
    from nk.core.tri import UNKNOWN
    unknown = large is None or large is UNKNOWN
    if kind == 'astana_hub_ip' and unknown:
        return UNKNOWN
    return LossLedger(kind, large=False if unknown else bool(large), limitation_start=limitation_start).carry_years()

