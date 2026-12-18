"""12.13: цена отказа и задержки возврата превышения НДС экспортёру (НК ст. 125-128, ст. 166 п. 11, ст. 5 пп. 2)).

Ядро: сроки возврата nk.admin.vat_refund.refund_deadline (НК ст. 127 п. 4, ст. 128 п. 5), календарь nk.core.calendar.is_workday,
сумма возврата при основаниях отказа nk.admin.audit_proc.vat_refund_amount (развилка Р2-4-16: 'A' отказ во всей сумме, 'B' в затронутой части),
пени nk.admin.vat_refund.late_refund_penalty и unconfirmed_refund_repayment (НК ст. 5 пп. 2), ст. 125 п. 10, 11).
Здесь только сборка сценариев: дата декларации, повторное требование после отпадения основания, сравнение с НК 2017, вероятность основания по числу поставщиков.
"""
from dataclasses import dataclass, replace
from datetime import date, timedelta

from nk.core.calendar import is_workday
from nk.admin.closure import add_workdays
from nk.admin.vat_refund import refund_deadline, late_refund_penalty, unconfirmed_refund_repayment
from nk.admin.audit_proc import vat_refund_amount

YEAR_DAYS = 365
PENALTY_K = 1.25            # НК ст. 5 пп. 2) ч. 2: 1,25 базовой ставки (для иных налогоплательщиков)
DAYS_2017_SHIFT = 30        # НК 2017 ст. 431 п. 2 ч. 2: течение 55 рабочих дней после 30 календарных дней со срока декларации
THEMATIC_WD = 55            # НК ст. 128 п. 5; НК 2017 ст. 431 п. 2 (для доли нулевой ставки не менее 70 процентов)


@dataclass(frozen=True)
class Params:
    claim: float = 48_000_000.0     # квартальное требование: 192 000 000 тг ввозного НДС в год / 4 (типовой переработчик 9.2, допущение 13-1)
    rate: float = 0.16              # цена денег, годовая (допущение 13-2, диапазон 0,12-0,25, как в 9.2)
    base_rate: float = 0.1575       # базовая ставка НБРК (istochniki.csv), для пени по НК ст. 5 пп. 2)
    year: int = 2026
    quarter: int = 1                # требование за 1 квартал 2026 года


def decl_deadline(year: int, quarter: int) -> date:
    """НК ст. 505 п. 1: декларация по НДС не позднее 15 числа второго месяца, следующего за налоговым периодом (кварталом)."""
    m = quarter * 3 + 2
    y = year + (m - 1) // 12
    m = (m - 1) % 12 + 1
    return date(y, m, 15)


def add_quarters(year: int, quarter: int, k: int) -> tuple:
    n = (year * 4 + quarter - 1) + k
    return n // 4, n % 4 + 1


def money_cost(amount: float, days: int, rate: float) -> float:
    """Цена денег: сумма x годовая ставка x дни / 365 (как в 9.1, 9.2)."""
    return amount * rate * days / YEAR_DAYS


def refund_date(kind: str, decl: date) -> date:
    """Ядро: 'simplified' 15 рабочих дней со дня требования (НК ст. 127 п. 4; требование подано в последний день срока декларации),
    'thematic' 55 рабочих дней со дня истечения срока декларации (НК ст. 128 п. 5)."""
    return refund_deadline(kind, decl, is_workday)


def refund_date_2017(decl: date) -> date:
    """НК 2017 ст. 431 п. 2: 55 рабочих дней, течение которых начинается после истечения 30 календарных дней со срока декларации."""
    return add_workdays(decl + timedelta(days=DAYS_2017_SHIFT), THEMATIC_WD, is_workday)


SUPPLIER_ONLY = ('understated_vat_vs_esf', 'supplier_arrears')     # НК ст. 166 п. 11 пп. 2), 5): занижение и недоимка у поставщика


def effective_reasons(reasons: tuple, reading_30: str = 'A') -> tuple:
    """Развилка Р4.13-1 (docs/v4/vozvrat_otkaz/razvilki.md). НК ст. 30 п. 2 ч. 2: «Занижение сумм налогов и платежей в бюджет в налоговой отчетности и (или)
    их неуплата поставщиком не могут являться единственным обоснованием для неподтверждения факта взаиморасчетов с этим поставщиком».
    'A' (по умолчанию, как ядро): ст. 166 п. 11 специальная, основания пп. 2), 5) действуют сами по себе. 'B': если других оснований нет,
    пп. 2), 5) отказа не дают (ст. 30 п. 2 ч. 2 как общий принцип, ст. 30 п. 5 толкование в пользу плательщика). Иное: ValueError."""
    if reading_30 not in ('A', 'B'):
        raise ValueError(f"reading_30 {reading_30!r}: допустимо 'A' или 'B' (Р4.13-1)")
    if reading_30 == 'B' and reasons and all(r in SUPPLIER_ONLY for r in reasons):
        return ()
    return tuple(reasons)


def refusal_scenario(k: int, p: Params = Params(), reading: str = 'A', affected_share: float = 1.0, reason: str = 'supplier_arrears',
                     reading_30: str = 'A') -> dict:
    """Требование за квартал (p.year, p.quarter) идёт через тематическую проверку; на дату проверки действует основание НК ст. 166 п. 11 (reason).
    Отказанная сумма остаётся в превышении, которое считается нарастающим итогом (НК ст. 125 п. 1), и заявляется снова в декларации за квартал,
    наступающий через k кварталов, когда основание отпало (допущение 13-3); повторное требование идёт через тематическую проверку (подтверждения за
    12 месяцев нет, НК ст. 127 п. 3 пп. 2)). k=0: основания нет. Пеня бюджету: срок нарушен не был (сумма не подтверждалась к возврату), пени 0;
    для сравнения считается пеня, которую бюджет заплатил бы за ту же задержку как просрочку (НК ст. 5 пп. 2), ст. 125 п. 10)."""
    d0 = decl_deadline(p.year, p.quarter)
    base = refund_date('thematic', d0)
    reasons = effective_reasons((reason,), reading_30) if k > 0 else ()
    paid_now = vat_refund_amount(p.claim, reasons, reading=reading, affected_part=p.claim * affected_share)['refund']   # ядро, Р2-4-16
    delayed = p.claim - paid_now
    y, q = add_quarters(p.year, p.quarter, k)
    later = refund_date('thematic', decl_deadline(y, q)) if delayed > 0 else base
    days_base = (base - d0).days
    days_late = (later - d0).days
    extra = days_late - days_base
    cost = money_cost(paid_now, days_base, p.rate) + money_cost(delayed, days_late, p.rate)
    cost_extra = money_cost(delayed, extra, p.rate)
    hyp_pen = late_refund_penalty(delayed, [p.base_rate] * extra) if extra > 0 else 0.0
    return {'k_kvartalov': k, 'chtenie': reading, 'chtenie_st30': reading_30, 'osnovanie': reason if k > 0 else '', 'dolya_zatronutaya': affected_share if k > 0 else 0.0,
            'deklaraciya': d0, 'vozvrat_bez_otkaza': base, 'vozvrat_posle_otkaza': later, 'dney_bez_otkaza': days_base, 'dney_posle_otkaza': days_late,
            'lishnih_dney': extra if delayed > 0 else 0, 'zaderzhano_tg': delayed, 'vozvrashcheno_v_srok_tg': paid_now,
            'cena_deneg_tg': cost, 'cena_otkaza_tg': cost_extra, 'penya_byudzheta_tg': 0.0, 'penya_esli_by_prosrochka_tg': hyp_pen}


def later_audit_scenario(months: int, p: Params = Params()) -> dict:
    """Требование за квартал возвращено в упрощённом порядке (НК ст. 127 п. 4); через months месяцев тематическая проверка ранее возвращённых сумм
    (НК ст. 166 п. 1 пп. 3), п. 3 пп. 4)) находит основание п. 11 (например, недоимку у непосредственного поставщика на дату этой проверки);
    сумма не подтверждена и уплачивается с пенями с даты возврата до даты уплаты (НК ст. 125 п. 11). Уплата в день, когда исполнилось months месяцев."""
    d0 = decl_deadline(p.year, p.quarter)
    paid = refund_date('simplified', d0)
    m = paid.month - 1 + months
    back = date(paid.year + m // 12, m % 12 + 1, min(paid.day, 28))
    days = (back - paid).days
    total = unconfirmed_refund_repayment(p.claim, [p.base_rate] * days)     # ядро: сумма + пени
    pen = total - p.claim
    return {'mesyacev': months, 'vozvrat_uproshchennyy': paid, 'uplata_obratno': back, 'dney': days, 'summa_tg': p.claim,
            'penya_platelshchika_tg': pen, 'dolya_peni': pen / p.claim, 'cena_deneg_za_tot_zhe_srok_tg': money_cost(p.claim, days, p.rate)}


def prob_any(n_suppliers: int, p_one: float) -> float:
    """Вероятность, что хотя бы у одного из n непосредственных поставщиков на дату проверки есть основание п. 11 (недоимка и т. п.),
    при независимых поставщиках с вероятностью p_one каждый (допущение 13-5)."""
    return 1.0 - (1.0 - p_one) ** n_suppliers


def expected_delay(n_suppliers: int, p_one: float, annual: float, extra_days: int, rate: float) -> dict:
    """Ожидаемая цена задержки за год при равных долях поставщиков: чтение А (Р2-4-16) задерживает всю сумму с вероятностью prob_any;
    чтение Б задерживает долю поставщиков с основанием, в среднем p_one от суммы."""
    pa = prob_any(n_suppliers, p_one)
    return {'n': n_suppliers, 'p': p_one, 'P_otkaza_A': pa, 'dolya_B': p_one,
            'cena_A_tg_god': money_cost(annual * pa, extra_days, rate), 'cena_B_tg_god': money_cost(annual * p_one, extra_days, rate)}


def compare_2017(p: Params = Params()) -> dict:
    """Срок общего порядка для требования за квартал: НК 2025 (ст. 128 п. 5) против НК 2017 (ст. 431 п. 2); упрощённый (ст. 127 п. 4 против ст. 434 п. 3,
    оба по 15 рабочих дней; в НК 2017 со срока декларации, при подаче в последний день совпадает)."""
    d0 = decl_deadline(p.year, p.quarter)
    t25 = refund_date('thematic', d0)
    t17 = refund_date_2017(d0)
    return {'deklaraciya': d0, 'obshchiy_2025': t25, 'obshchiy_2017': t17, 'dney_2025': (t25 - d0).days, 'dney_2017': (t17 - d0).days,
            'raznica_dney': (t17 - t25).days, 'uproshchennyy': refund_date('simplified', d0), 'dney_uproshchennyy': (refund_date('simplified', d0) - d0).days}
