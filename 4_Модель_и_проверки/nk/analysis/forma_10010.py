"""Форма 100.10 (НКО) против НК ст. 329 (В3-62 пп. 1, 2; Н3.7-48, Н3.7-49).

Закон: НК ст. 329 п. 1 ч. 2 исключает из СГД взносы по Закону «О жилищных отношениях» и пени за просрочку оплаты собственником (абз. 8);
п. 2: остальное облагается, расходы на вычеты по удельному весу облагаемых доходов; п. 3: АО, учреждения, потребительские кооперативы статью не применяют.
Форма (пояснение, файл форм 511-523): 100.10.005 «взносы участников кондоминиума», строки для пени нет, пени попадают в 100.10.012 и облагаются;
п. 47 формы не воспроизводит п. 3 ст. 329.
"""
from nk.kpn.reduction_337 import nonprofit_income_split, nonprofit_deductible_expenses


def _kpn(taxable_income: float, expenses: float, share: float, rate: float) -> float:
    return max(taxable_income - nonprofit_deductible_expenses(expenses, share), 0.0) * rate


def npo_kpn_law(contributions: float, penalties: float, expenses: float, rate: float = 0.20, form: str = 'fund') -> float:
    """НК ст. 329 п. 1 ч. 2 абз. 8: взносы и пени исключаются из СГД."""
    total = contributions + penalties
    taxable, share = nonprofit_income_split(total, contributions + penalties, form=form)
    return _kpn(taxable, expenses, share, rate)


def npo_kpn_form(contributions: float, penalties: float, expenses: float, rate: float = 0.20, form: str = 'fund') -> float:
    """Форма 100.10 буквально: исключаются только взносы (100.10.005), пени идут в 100.10.012; ограничение п. 3 ст. 329 в форме не воспроизведено
    (потребительский кооператив: взносы по 100.10.003 исключаются при любой форме)."""
    total = contributions + penalties
    taxable, share = nonprofit_income_split(total, contributions, form='fund')
    return _kpn(taxable, expenses, share, rate)
