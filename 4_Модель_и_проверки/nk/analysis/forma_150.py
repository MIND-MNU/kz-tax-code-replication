"""Форма 150.01 / 150.02 (недропользователь) против НК ст. 339 п. 1, ст. 689 п. 1, ст. 335 (В3-69, В3-73 пп. 1-2; Н3.5-27, Н3.5-28).

Закон: НК ст. 339 п. 1 ч. 1: убыток переносится последовательно на десять периодов и компенсируется за счёт налогооблагаемого дохода, то есть переносится
непогашенный остаток; НК ст. 689 п. 1: КПН на чистый доход постоянного учреждения нерезидента 15% (ст. 689 п. 1 «по ставке 15 процентов»).
Форма (sources/forms/formy_nalogovoy_otchetnosti_rus.txt, строки 1951, 2119, 1971, 2139, 1938, 1965) задаёт строки буквально; здесь «форма буквально» против «закон».
Допущение: строки 150.01.056 (убыток от выбытия, ст. 340) в примерах равны 0, если не задано иное.
"""

RATE_KPN = 0.20            # НК ст. 357 п. 1 пп. 1), п. 2 пп. 5) (ставка 20%; п. 1 пп. 5) только КИК), см. nk/kpn/rates.py
RATE_PE_NET = 0.15         # НК ст. 689 п. 1


def carry_out_law(loss_period: float, disposal_loss: float, prior_losses: float, taxable_reduced: float) -> float:
    """НК ст. 339 п. 1 ч. 1: к переносу идёт убыток периода (053), убыток от выбытия (056) и непогашенный остаток прежних убытков (059 - 058, не меньше 0)."""
    return loss_period + disposal_loss + max(prior_losses - max(taxable_reduced, 0.0), 0.0)


def carry_out_form(loss_period: float, disposal_loss: float, prior_losses: float, taxable_reduced: float, reading: str = 'A') -> float:
    """150.01.060 (строка файла форм 1951): «значение строки 056 или сумма строк 053 + 056 + 059».
    Чтение А («или» делит год с доходом и год с убытком): в году с доходом (053 = 0) это 056, в году с убытком 053 + 056 + 059; остаток 059 - 058 в году с доходом пропадает.
    Чтение Б (В3-77): всегда 053 + 056 + 059, в году с доходом переносится и зачтённая часть прежних убытков (058 в расчёте не участвует).
    Ни одно чтение не совпадает с НК ст. 339 п. 1 ч. 1 (carry_out_law)."""
    if reading == 'B':
        return loss_period + disposal_loss + prior_losses
    if loss_period > 0:
        return loss_period + disposal_loss + prior_losses
    return disposal_loss


def three_years(income: list, prior1: float, reading: str, rate: float = RATE_KPN) -> dict:
    """Три года (В3-77): income = [058 года 1, 2, 3], prior1 = 059 года 1. reading: 'law', 'A', 'B'. Возвращает КПН 150.01.063 по годам и перенос в конце каждого года."""
    prior, taxes, carries = prior1, [], []
    for inc in income:
        taxes.append(tax_year_law(inc, prior, rate))
        prior = carry_out_law(0.0, 0.0, prior, inc) if reading == 'law' else carry_out_form(0.0, 0.0, prior, inc, reading)
        carries.append(prior)
    return {'tax': taxes, 'carry': carries}


def tax_year_law(taxable_reduced: float, prior_losses: float, rate: float = RATE_KPN) -> float:
    """150.01.061 = max(058 - 059, 0), 063 = 061 x ставка."""
    return max(taxable_reduced - prior_losses, 0.0) * rate


def two_years(income1: float, prior1: float, income2: float, form: bool, rate: float = RATE_KPN) -> dict:
    """Год 1: 058 = income1, 059 = prior1; год 2: 058 = income2, 059 = перенос из года 1 по выбранному правилу. Возвращает КПН 150.01.063 по годам и перенос."""
    carry_fn = carry_out_form if form else carry_out_law
    carry1 = carry_fn(0.0, 0.0, prior1, income1)
    return {'tax1': tax_year_law(income1, prior1, rate), 'carry1': carry1, 'tax2': tax_year_law(income2, carry1, rate)}


def pe_net_income_tax_law(pe_net_income: float) -> float:
    """НК ст. 689 п. 1: 15% от чистого дохода (150.01.069 по пояснению п. 9)."""
    return max(pe_net_income, 0.0) * RATE_PE_NET


def pe_net_income_tax_form_literal(kpn_calculated_150_00_069: float) -> float:
    """150.01.070 I (строка 1971) «150.00.069 х 15 %»: код 150.00.069 принадлежит декларации, а не форме 150.01; в 150.00 строка 069 в пояснении этой формулы
    называется исчисленным КПН (в примере 20% от налогооблагаемого дохода): буквально 15% берутся от КПН, а не от чистого дохода."""
    return max(kpn_calculated_150_00_069, 0.0) * RATE_PE_NET


def kik_taxable_law(profit_150_01_054: float, losses_150_01_054_I: float) -> float:
    """150.01.055 по норме и по аналогии со строкой 150.02.049 (048 - 048 I): 054 - 054 I."""
    return profit_150_01_054 - losses_150_01_054_I


def kik_taxable_form_literal(carry_out_150_02_054: float, losses_150_01_054_I: float) -> float:
    """150.01.055 буквально (строка 1938): «разница строк 150.02.054 и 150.01.054 I»: из убытка к переносу по внеконтрактной деятельности вычитается 054 I."""
    return carry_out_150_02_054 - losses_150_01_054_I


def kik_tax_law(profit_150_01_054: float, losses_150_01_054_I: float, rate: float = RATE_KPN) -> float:
    """150.01.066 по норме: 150.01.055 x 150.01.062 (ставка КПН; НК ст. 235 пп. 4))."""
    return kik_taxable_law(profit_150_01_054, losses_150_01_054_I) * rate


def kik_tax_form_literal(carry_out_150_02_054: float, losses_150_01_054_I: float, total_kpn_150_02_062: float, income_150_02_055: float = 0.0) -> float:
    """150.01.066 буквально (строка 1965): «150.02.055 x 150.02.062»: берутся строки формы 150.02 (внеконтрактная деятельность), а не 150.01.
    Строка 150.02.062 (файл форм 2136) это «итоговая сумма исчисленного КПН» (058 - 059 + 061), а не ставка (ставка 150.02.056, файл форм 2122):
    форма буквально перемножает две суммы (тенге x тенге), параметр total_kpn_150_02_062 это сумма. income_150_02_055
    это налогооблагаемый доход внеконтрактной деятельности: при одном контракте и отсутствии внеконтрактной деятельности равен 0, КПН с КИК по контракту 0."""
    return income_150_02_055 * total_kpn_150_02_062
