"""КПН базовый и НДС к уплате (юрлицо на ОУР)."""
from .constants import *


def kpn(taxable_income: float, activity: str = "other", year: int = 2026) -> float:
    """НК ст. 357 п. 2: ставка по виду деятельности, применяется к налогооблагаемому доходу.

    Убыточное значение даёт нулевой налог (отрицательного КПН нет; перенос убытка вне этой функции).
    Ставка 'social' по пп. 3): 5% в 2026, 10% с 2027.
    """
    if activity == "social":
        rate = KPN_RATES["social_2026"] if year <= 2026 else KPN_RATES["social_2027"]
    else:
        rate = KPN_RATES[activity]
    return rate * max(taxable_income, 0.0)


def vat_registration_required(turnover_cum: float) -> bool:
    """НК ст. 99 п. 4 пп. 2): оборот нарастающим итогом свыше 10 000 МРП обязывает встать на учёт (ст. 101 п. 1)."""
    return turnover_cum > VAT_REG_THRESHOLD_MRP * MRP


def vat_charged(turnover_std=0.0, turnover_med=0.0, turnover_press=0.0, turnover_zero=0.0, year=2026):
    """НК ст. 502 п. 2, ст. 503: начисленный НДС с облагаемого оборота (суммы без НДС)."""
    med = VAT_MED_2026 if year <= 2026 else VAT_MED_2027
    return VAT_STD * turnover_std + med * turnover_med + VAT_PRESS * turnover_press + VAT_ZERO * turnover_zero


def vat_credit_proportional(vat_input: float, taxable_turnover: float, total_turnover: float) -> float:
    """НК ст. 488 п. 1: НДСрз = НДСзач × Побл / Побщ; без оборота по реализации весь зачёт (ст. 488 п. 1 ч. 3)."""
    if total_turnover <= 0:
        return vat_input
    return vat_input * taxable_turnover / total_turnover


def vat_payable(charged: float, credit_allowed: float, extra_credit: float = 0.0) -> float:
    """НК ст. 502 п. 1: начислено минус разрешённый зачёт минус дополнительный зачёт ст. 490.

    Положительное значение к уплате, отрицательное превышение (ст. 502 п. 3).
    """
    return charged - credit_allowed - extra_credit


def ipn_dividends(div: float) -> float:
    """НК ст. 363 пп. 3): дивиденды за год, 5% до 230 000 МРП, свыше 15% с превышения."""
    thr = 230000 * MRP
    if div <= 0:
        return 0.0
    if div <= thr:
        return 0.05 * div
    return 0.05 * thr + 0.15 * (div - thr)


def taxable_after_loss(taxable_income: float, loss_prior: float) -> float:
    """I2: НК ст. 339 п. 1: убыток «переносится последовательно на последующие десять налоговых периодов включительно и
    компенсируется за счет налогооблагаемого дохода за эти налоговые периоды»; для ИП на ОУР ст. 393 п. 1: облагаемый доход
    равен налогооблагаемому «минус убытки, определенные и переносимые в порядке, аналогичном ... статьями 339 - 342».
    Компенсация не больше налогооблагаемого дохода периода (остаток убытка переносится дальше), отрицательного результата нет.
    Срок переноса (десять периодов) считается соблюдённым: в популяции года возникновения убытка нет."""
    inc = max(taxable_income, 0.0)
    return inc - min(max(loss_prior, 0.0), inc)
