"""ИПН физлица, налогообложение самостоятельно: сборка годового дохода (НК ст. 371 п. 2, ст. 411 п. 1, ст. 412 п. 2-3).
Облагаемая сумма = доходы самостоятельно + доходы у агента (кроме дивидендов) - уменьшения (ст. 400 п. 1) - вычеты (ст. 401).
Вычеты в декларации применяются при превышении совокупного дохода 8500 МРП (ст. 411 п. 1 абз. 6, см. находку Н-2)."""
from dataclasses import dataclass
from .params import Params
from .worker import ipn_scale, social_deduction

P = Params()


@dataclass
class Person:
    self_income: float = 0.0          # доходы, облагаемые самостоятельно (без дивидендов и ИП)
    agent_income: float = 0.0         # начисленные агентом доходы (ст. 411 п. 1 абз. 4)
    property_gain: float = 0.0        # имущественный доход (ст. 382-384)
    rent_gross: float = 0.0
    rent_expenses: float = 0.0
    reductions_400: float = 0.0       # уменьшение дохода по ст. 400 п. 1
    social_payments: float = 0.0      # ОПВ + ВОСМС (ст. 402)
    base_months: int = 0              # месяцев базового вычета, не применённого у агента (ст. 409 п. 2)
    base_excess: float = None         # сумма не применённого у агента базового вычета (ст. 411 п. 1 абз. 8), тг; если задана, заменяет base_months
    social_group: str = None
    agent_tax_withheld: float = 0.0   # удержано агентом (ст. 412 п. 3 абз. 4)
    foreign_tax_credit: float = 0.0   # ст. 413
    base_applied: float = 0.0         # базовый вычет, применённый у агента за год, тг (ст. 403: годовой предел 360 МРП общий)
    dividends: float = 0.0            # дивиденды (у источника и самостоятельно): только в совокупной сумме для порога 8500 МРП (ст. 411 п. 1 последний абзац)
    ip_income: float = 0.0            # доход ИП (облагается по ст. 411 п. 2): только в совокупной сумме для порога
    immigrant_income: float = 0.0     # доход трудового иммигранта - резидента (облагается по ст. 411 п. 4): только в совокупной сумме для порога
    deduction_docs: bool = True       # ст. 409 п. 1: документы, подтверждающие вычет социальных платежей и социальный вычет
    cfc_kpn_credit: float = 0.0       # ст. 412 п. 3, ст. 414: зачёт КПН контролируемой иностранной компании
    foreign_income: float = None      # ст. 413 п. 1: доход из источников за пределами РК (предел зачёта); None: предел не проверяется
    practice_taxable: float = 0.0     # облагаемая сумма частной практики (other.private_practice_taxable): ставка ст. 363 пп. 2) 9%, не шкала


def total_income(x: Person, rent_net: bool = False) -> float:
    """Совокупная сумма доходов для порога 8500 МРП (НК ст. 411 п. 1 последний абзац, sources/nk/st_0411.txt строка 10): «совокупной суммы доходов,
    подлежащих налогообложению у источника выплаты и физическим лицом самостоятельно»; исключение дивидендов, дохода ИП и трудового иммигранта
    стоит только в абзацах первом, втором и четвёртом, в последнем абзаце его нет: dividends, ip_income, immigrant_income входят в сумму для порога
    (в облагаемую сумму п. 1 они не входят, см. taxable_self)."""
    rent = max(x.rent_gross - (x.rent_expenses if rent_net else 0.0), 0.0)
    return x.self_income + x.agent_income + x.property_gain + rent + x.dividends + x.ip_income + x.immigrant_income


def _base_unapplied(x: Person, p: Params = P) -> float:
    """НК ст. 409 п. 2, ст. 411 п. 1 абз. 8: вычет, не применённый у агента: сумма превышения (base_excess) и не применённые
    целые месяцы (base_months); НК ст. 409 п. 2 (sources/nk/st_0409.txt, строка 3): «Сумма превышения ..., а также не примененная у налогового
    агента сумма налогового вычета учитываются»: обе величины вместе. Ст. 403: годовой предел 360 МРП общий для вычета у агента и
    самостоятельно: не более 360 МРП минус применённое у агента (base_applied).
    Порог 8500 МРП (Р-6) решает вызывающий taxable_self (abz); вид дохода «только дивиденды» (Р3.5-3) решает вызывающий
    nk/analysis/formy.py::ipn_270_02_dividends (art409)."""
    cap = max(p.base_deduction_year_mrp * p.mrp - max(x.base_applied, 0.0), 0.0)
    excess = max(x.base_excess, 0.0) if x.base_excess is not None else 0.0
    return min(excess + p.base_deduction_month_mrp * p.mrp * x.base_months, cap)


def _deductions(x: Person, p: Params) -> float:
    """НК ст. 401 п. 1 в порядке п. 3: социальные платежи, базовый (не применённый у агента), социальный. НК ст. 409 п. 1: вычет социальных
    платежей и социальный вычет «на основании документов» (deduction_docs=False: не применяются)."""
    d = _base_unapplied(x, p)
    if x.deduction_docs:
        d += x.social_payments + social_deduction(x.social_group, p)
    return d


def taxable_self(x: Person, p: Params = P, rent_net: bool = False, abz: str = 'B') -> float:
    """НК ст. 411 п. 1. Развилка Р-6 (счёт «абзацев третьего и четвертого»), переключатель abz:
    'B' (по умолчанию, прежнее поведение): уменьшения и вычеты в декларации применяются только выше 8500 МРП;
    'A' (обычный счёт с вводным абзацем): условие 8500 МРП касается добавления доходов у агента (абз. 3-4), а
    уменьшения и вычеты (абз. 5-8) применяются всегда. Иное значение abz: ValueError.
    Вариант 'B' (docs/razvilki.md Р-6): ниже порога не применяется и уменьшение ст. 400 п. 1 (reductions_400).
    Порог считается по total_income (с дивидендами, доходом ИП и трудового иммигранта); облагаемая сумма п. 1 их не включает (п. 2, 4, 5).
    НК ст. 409 п. 1: без документов (deduction_docs=False) вычет социальных платежей и социальный вычет не применяются."""
    if abz not in ('A', 'B'):
        raise ValueError(f"abz: 'A' или 'B', получено {abz!r}")
    own = x.self_income + x.property_gain + max(x.rent_gross - (x.rent_expenses if rent_net else 0.0), 0.0)
    over = total_income(x, rent_net) > p.scale_threshold
    if abz == 'A':
        base = own + (x.agent_income if over else 0.0) - x.reductions_400
        base -= _deductions(x, p)
        return max(base, 0.0)
    base = own + x.agent_income
    if over:
        base -= x.reductions_400
        base -= _deductions(x, p)
    return max(base, 0.0)


def _agent_included(x: Person, p: Params, rent_net: bool, abz: str) -> bool:
    """Доходы у агента включены в облагаемую сумму: вариант 'B' всегда, вариант 'A' только выше порога 8500 МРП (ст. 411 п. 1 последний абзац)."""
    return abz == 'B' or total_income(x, rent_net) > p.scale_threshold


def _foreign_credit(x: Person, p: Params) -> float:
    """НК ст. 413 п. 1 (sources/nk/st_0413.txt, строка 2): зачёт «в пределах ставки индивидуального подоходного налога» с дохода из-за рубежа:
    не более налога по шкале с foreign_income (None: предел не проверяется, прежнее)."""
    if x.foreign_income is None:
        return x.foreign_tax_credit
    return min(x.foreign_tax_credit, ipn_scale(max(x.foreign_income, 0.0), p))


def ipn_due(x: Person, p: Params = P, rent_net: bool = False, abz: str = 'B') -> float:
    """НК ст. 412 п. 3: исчисленный налог - зачёт иностранного - налог, удержанный агентом (abz: развилка Р-6).
    Ст. 412 п. 3 (sources/nk/st_0412.txt, строки 6-13): минус зачёт иностранного налога (ст. 413, в пределах ставки: foreign_income), минус зачёт
    КПН КИК (ст. 414, cfc_kpn_credit), минус налог с доходов у источника «в случае включения их в облагаемую сумму» (при abz='A' ниже порога доходы
    у агента не включены: agent_tax_withheld не вычитается). Ст. 412 п. 2: ставки ст. 363; облагаемая сумма частной практики (practice_taxable)
    по пп. 2) 9% (other.ipn_private_practice), остальное по шкале пп. 1)."""
    from .other import ipn_private_practice
    tax = ipn_scale(taxable_self(x, p, rent_net, abz), p) + ipn_private_practice(x.practice_taxable)
    withheld = x.agent_tax_withheld if _agent_included(x, p, rent_net, abz) else 0.0
    return tax - _foreign_credit(x, p) - x.cfc_kpn_credit - withheld


def taxable_self_3vl(x: Person, p: Params = P, rent_net: bool = False, abz: str = 'B'):
    """НК ст. 411 п. 1 (М-1): как taxable_self, но любое поле Person может быть UNKNOWN (или None там, где None не значимо).
    Возвращает сумму или UNKNOWN. Неизвестное поле, которое при известных остальных не влияет на результат (например,
    вычеты ниже порога 8500 МРП при abz='B'), результат не портит; неизвестный доход или доход у агента делает порог неизвестным."""
    from nk.core.tri import UNKNOWN

    def unk(v):
        return v is UNKNOWN

    if any(unk(v) for v in (x.self_income, x.property_gain, x.rent_gross, x.agent_income)):
        return UNKNOWN
    if rent_net and unk(x.rent_expenses):
        return UNKNOWN
    if unk(x.reductions_400) and abz == 'A':
        return UNKNOWN
    if abz not in ('A', 'B'):
        raise ValueError(f"abz: 'A' или 'B', получено {abz!r}")
    own = x.self_income + x.property_gain + max(x.rent_gross - (x.rent_expenses if rent_net else 0.0), 0.0)
    over = total_income(x, rent_net) > p.scale_threshold
    if abz == 'A':
        need_ded = True
        base = own + (x.agent_income if over else 0.0) - x.reductions_400
    else:
        need_ded = over
        if over and unk(x.reductions_400):
            return UNKNOWN
        base = own + x.agent_income - (x.reductions_400 if over else 0.0)
    if need_ded:
        # ст. 409 п. 2: превышение (base_excess) и не применённые месяцы (base_months) учитываются вместе: оба значимы
        if unk(x.social_payments) or unk(x.base_excess) or unk(x.base_months) or unk(x.social_group):
            return UNKNOWN
        base -= _deductions(x, p)
    return max(base, 0.0)


def ipn_due_3vl(x: Person, p: Params = P, rent_net: bool = False, abz: str = 'B'):
    """НК ст. 412 п. 3 (М-1): налог к доплате, UNKNOWN, если облагаемая сумма, зачёт иностранного налога или удержанное агентом неизвестны."""
    from nk.core.tri import UNKNOWN
    t = taxable_self_3vl(x, p, rent_net, abz)
    if t is UNKNOWN or x.foreign_tax_credit is UNKNOWN or x.agent_tax_withheld is UNKNOWN:
        return UNKNOWN
    from .other import ipn_private_practice
    withheld = x.agent_tax_withheld if _agent_included(x, p, rent_net, abz) else 0.0
    return ipn_scale(t, p) + ipn_private_practice(x.practice_taxable) - _foreign_credit(x, p) - x.cfc_kpn_credit - withheld
