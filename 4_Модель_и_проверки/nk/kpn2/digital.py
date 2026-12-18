"""КПН: цифровые активы и цифровой майнинг (НК ст. 325-327)."""
from typing import Optional

CASES = ('sale', 'charter_contribution', 'reorg_merge_accession_split', 'reorg_spin_off')


def mining_income(units_distributed: float, unit_value: float, commission_units_retained_by_pool: float = 0.0) -> float:
    """НК ст. 325 п. 1-2, 4: доход лица, осуществляющего цифровой майнинг = количество распределённых ему пулом цифровых активов × стоимость (порядок определения, публикации и перечень видов определяет уполномоченный орган:
    вход unit_value); стоимость активов, удержанных пулом в качестве комиссии, к доходу не относится (в количество, распределённое майнеру, не входит)."""
    return max(units_distributed, 0.0) * max(unit_value, 0.0)


def pool_or_exchange_income(digital_assets_received: float, unit_value: float) -> float:
    """НК ст. 325 п. 3: доход майнингового пула, биржи цифровых активов, полученный в виде цифровых активов, рассчитывается по стоимости, определённой по п. 4 (уполномоченным органом)."""
    return max(digital_assets_received, 0.0) * max(unit_value, 0.0)


def gain_recognition_period(case: str, sale_period: Optional[int] = None, contribution_period: Optional[int] = None, liquidation_report_period: Optional[int] = None,
                            division_balance_approved_period: Optional[int] = None) -> Optional[int]:
    """НК ст. 326 п. 1: доход от прироста стоимости признаётся: при реализации: в периоде реализации; при передаче в уставный капитал: в периоде передачи; при реорганизации слиянием, присоединением,
    разделением: в периоде, за который представлена ликвидационная отчётность; при выделении: в периоде утверждения разделительного баланса."""
    if case not in CASES:
        raise ValueError(case)
    return {'sale': sale_period, 'charter_contribution': contribution_period, 'reorg_merge_accession_split': liquidation_report_period,
            'reorg_spin_off': division_balance_approved_period}[case]


def contribution_value(value_by_acceptance_document: float, payment_amount_for_which_transferred: float) -> float:
    """НК ст. 326 п. 1 пп. 2) часть вторая: стоимость вклада в уставный капитал = стоимость по документу о приёмке и передаче, но не более суммы, в счёт оплаты которой передан актив."""
    return min(max(value_by_acceptance_document, 0.0), max(payment_amount_for_which_transferred, 0.0))


def initial_cost(base_cost: float, other_costs: float = 0.0, excluded_costs_286_287: float = 0.0) -> float:
    """НК ст. 326 п. 3: первоначальная стоимость = (фактические затраты на приобретение, и (или) стоимость переданного или полученного в вклад, и (или) стоимость по передаточному акту или разделительному
    балансу, и (или) балансовая стоимость при распределении имущества, и (или) стоимость безвозмездно полученного, включённая в доход) плюс другие затраты, увеличивающие стоимость, кроме затрат по пп. 2), 13), 16)
    ст. 286 и ст. 287 (excluded_costs_286_287 вычитаются)."""
    return max(base_cost, 0.0) + max(other_costs - max(excluded_costs_286_287, 0.0), 0.0)


def disposal_difference(case: str, value: float, initial: float) -> float:
    """НК ст. 326 п. 2: разница при выбытии: реализация: стоимость реализации минус первоначальная; вклад: стоимость вклада минус первоначальная; реорганизация: стоимость в передаточном акте или разделительном
    балансе минус первоначальная. Возвращает разницу со знаком; доход = положительная часть (п. 2), отрицательная учитывается по п. 5."""
    if case not in CASES:
        raise ValueError(case)
    return value - initial


def period_gain_and_loss(differences: list, loss_carried: float = 0.0) -> dict:
    """НК ст. 326 п. 5: отрицательная разница при выбытии уменьшает доход от прироста стоимости цифровых активов периода выбытия; превышение отрицательных над положительными за период признаётся убытком, который
    компенсируется только за счёт дохода от прироста стоимости при реализации исключительно цифровых активов в пределах срока исковой давности (ст. 65 п. 2). Возвращает {'gain', 'loss_new', 'loss_left'}."""
    net = sum(differences)
    if net >= 0:
        used = min(net, max(loss_carried, 0.0))
        return {'gain': net - used, 'loss_new': 0.0, 'loss_left': max(loss_carried, 0.0) - used}
    return {'gain': 0.0, 'loss_new': -net, 'loss_left': max(loss_carried, 0.0)}


def period_gain_with_dated_losses(differences: list, year: int, losses_by_year: dict, large_or_special: bool = False) -> dict:
    """НК ст. 326 п. 5 ч. 2: убыток от цифровых активов компенсируется за счёт доходов от прироста стоимости при реализации исключительно цифровых активов только в течение срока исковой
    давности по ст. 65 п. 2: пять лет для крупного предпринимательства и иных лиц пп. 1) (large_or_special), три года для остальных; просроченный остаток списывается.
    losses_by_year: год возникновения убытка -> сумма; убытки погашаются начиная с самых ранних. Пример: убыток 2026 года 1 000 000, доход от прироста 2031 года 1 000 000, не крупный:
    зачёта нет, доход 1 000 000 (КПН 200 000). Возвращает {'gain', 'loss_new', 'losses_left', 'expired'}."""
    limit = 5 if large_or_special else 3
    net = sum(differences)
    losses = {y: v for y, v in losses_by_year.items() if v > 0}
    expired = {y: v for y, v in losses.items() if year - y > limit}
    alive = {y: v for y, v in losses.items() if y not in expired}
    if net < 0:
        alive[year] = alive.get(year, 0.0) + (-net)
        return {'gain': 0.0, 'loss_new': -net, 'losses_left': alive, 'expired': expired}
    left = net
    for y in sorted(alive):
        use = min(left, alive[y])
        alive[y] -= use
        left -= use
    alive = {y: v for y, v in alive.items() if v > 0}
    return {'gain': left, 'loss_new': 0.0, 'losses_left': alive, 'expired': expired}


def miner_uses_art326(miner_income_by_art325_p1: bool) -> bool:
    """НК ст. 326 п. 4: положения ст. 326 не применяются лицами, осуществляющими цифровой майнинг, если доход от майнинга определяется по п. 1 ст. 325."""
    return not miner_income_by_art325_p1


def pool_services_deductible(costs_of_pool_services: float) -> float:
    """НК ст. 327: затраты по услугам, оказываемым цифровым майнинговым пулом, при определении налогооблагаемого дохода майнера не вычитаются."""
    return 0.0
