"""Доход ИП и лица, занимающегося частной практикой (НК ст. 392-394) и уступка права требования (ст. 391)."""
from datetime import date
from typing import Optional
from .other import PRACTICE_RATE
from nk.core.tri import UNKNOWN


def ip_taxable_income(total_income: float, income_adjustment: float, deductions: float,
                      deductions_adjustment: float) -> float:
    """НК ст. 393 п. 2: налогооблагаемый доход ИП (общий порядок) = доход +(-) корректировка дохода (ст. 255, 256)
    - вычеты (ст. 257-287, с особенностями гл. 27-31) +(-) корректировка вычетов (ст. 288).
    Результат может быть отрицательным (убыток, переносимый по ст. 339-342)."""
    return total_income + income_adjustment - deductions + deductions_adjustment


def ip_assessable_income(taxable: float, reduction: float = 0.0, loss_carryforward: float = 0.0) -> float:
    """НК ст. 393 п. 1: облагаемый доход = налогооблагаемый - уменьшение (в порядке, аналогичном ст. 337 КПН) - переносимые убытки
    (аналог ст. 339-342). Не меньше нуля."""
    return max(taxable - reduction - loss_carryforward, 0.0)


def practice_income_date(act_date: Optional[date], other_doc_date: Optional[date] = None,
                         deposit_paid_from_date: Optional[date] = None) -> Optional[date]:
    """НК ст. 394 п. 4 и п. 3: дата признания дохода: дата услуг по акту; нет акта: по другому документу;
    сумма залога признаётся доходом с даты оплаты услуг из залоговых денег."""
    if deposit_paid_from_date is not None:
        return deposit_paid_from_date
    return act_date or other_doc_date


def practice_tax_by_month(monthly_income: list[float]) -> float:
    """НК ст. 394 п. 5: налог ЧП исчисляется по итогам каждого месяца ставкой 9% (ст. 363 пп. 2)) к облагаемому
    доходу месяца; отрицательный месяц налога не даёт и на другие месяцы не переносится."""
    return sum(max(m, 0.0) * PRACTICE_RATE for m in monthly_income)


def claim_assignment_gain(price: float, claim_size: float, acquired_cost: Optional[float] = None,
                          variant: str = 'A') -> float:
    """НК ст. 391 п. 1: доход = max(стоимость уступки - размер требования на дату уступки, 0); если требование
    приобретено уступкой или получено безвозмездно: не более стоимости, по которой оно приобретено (acquired_cost)."""
    if acquired_cost is not None and variant == 'B':
        return max(price - min(claim_size, acquired_cost), 0.0)      # Развилка Р-10, вариант Б: ограничено вычитаемое
    g = max(price - claim_size, 0.0)
    return g if acquired_cost is None else min(g, acquired_cost)  # вариант А: ограничен доход


def ddu_claim_gain(price: float, ddu_price: float, years_since_contract: float,
                   acquired_cost: Optional[float] = None, years_since_acquired: Optional[float] = None) -> float:
    """НК ст. 391 п. 2-3: уступка права по ДДУ. Первичный участник: max(стоимость уступки - цена ДДУ, 0), если от
    договора менее трёх лет (иначе 0, ст. 382 п. 6). Приобретший уступкой или безвозмездно: max(стоимость уступки -
    стоимость приобретения, 0), если от приобретения менее трёх лет."""
    if acquired_cost is None:
        return max(price - ddu_price, 0.0) if years_since_contract < 3 else 0.0
    return max(price - acquired_cost, 0.0) if (years_since_acquired or 0.0) < 3 else 0.0


def _unk(x) -> bool:
    return x is UNKNOWN


def practice_income_date_3vl(act_date=UNKNOWN, other_doc_date=UNKNOWN, deposit_paid_from_date=None):
    """Вариант practice_income_date с «неизвестно» (М-1 часть 14): НК ст. 394 п. 4 и п. 3. None означает «известно, что нет»
    (акта, другого документа, оплаты услуг из залога), UNKNOWN означает «не задано». Залог: дата оплаты из залога главнее;
    его неизвестность даёт UNKNOWN. Иначе дата акта, нет акта: дата другого документа; неизвестный акт даёт UNKNOWN."""
    if _unk(deposit_paid_from_date):
        return UNKNOWN
    if deposit_paid_from_date is not None:
        return deposit_paid_from_date
    if _unk(act_date):
        return UNKNOWN
    if act_date is not None:
        return act_date
    return other_doc_date


def claim_assignment_gain_3vl(price: float, claim_size, acquired_cost=UNKNOWN, variant: str = 'A'):
    """Вариант claim_assignment_gain с «неизвестно» (М-1 часть 14): НК ст. 391 п. 1. claim_size не задан: UNKNOWN. acquired_cost:
    None означает «требование не приобретено уступкой и не получено безвозмездно», UNKNOWN означает «не задано»: исход известен,
    только если при любой стоимости приобретения он одинаков (доход без ограничения равен нулю)."""
    if _unk(claim_size):
        return UNKNOWN
    base = claim_assignment_gain(price, claim_size, None, variant)
    if acquired_cost is None:
        return base
    if _unk(acquired_cost):
        if variant == 'B':
            # Р-10 вариант Б: max(price - min(claim_size, c), 0); исход одинаков при любой c >= 0, только если
            # price <= 0 (всегда 0) или claim_size <= 0 (min равно 0 при любой c)
            return max(price, 0.0) if (price <= 0 or claim_size <= 0) else UNKNOWN
        return base if base == 0.0 and price <= claim_size else UNKNOWN
    return claim_assignment_gain(price, claim_size, acquired_cost, variant)


def ddu_claim_gain_3vl(price: float, ddu_price=UNKNOWN, years_since_contract=UNKNOWN, acquired_cost=UNKNOWN,
                       years_since_acquired=UNKNOWN):
    """Вариант ddu_claim_gain с «неизвестно» (М-1 часть 14): НК ст. 391 п. 2-3. acquired_cost: None означает «первичный участник»,
    UNKNOWN означает «неизвестно, первичный ли»; срок до трёх лет не задан: UNKNOWN. Неизвестный первичный статус даёт известный
    исход только если оба исхода совпадают."""
    def primary():
        if _unk(ddu_price) or _unk(years_since_contract):
            return UNKNOWN
        return ddu_claim_gain(price, ddu_price, years_since_contract)

    def secondary():
        if _unk(years_since_acquired):
            return UNKNOWN
        if years_since_acquired >= 3:
            return 0.0
        return UNKNOWN if _unk(acquired_cost) else ddu_claim_gain(price, 0.0, 0.0, acquired_cost, years_since_acquired)

    if acquired_cost is None:
        return primary()
    if not _unk(acquired_cost):
        return secondary()
    a, b = primary(), secondary()
    return a if (a is not UNKNOWN and b is not UNKNOWN and a == b) else UNKNOWN
