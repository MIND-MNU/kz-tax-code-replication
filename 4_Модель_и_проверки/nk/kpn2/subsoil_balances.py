"""КПН недропользователей: расходы до начала добычи, стоимостные балансы групп (НК ст. 303-313). Параграф 3 главы 29."""
from datetime import date
from typing import Optional

IN_SCOPE_CONTRACTS = ('exploration', 'state_geological_study', 'geological_study', 'combined_exploration_production', 'production_with_preparatory_works', 'underground_structures_for_exploration_production')
OUT_OF_SCOPE_CONTRACTS = ('common_minerals_nonmetal_groundwater_mud', 'underground_structures_not_related', 'art755_p1_contract')
COEFF_ONSHORE_COMPLEX = 1.5     # ст. 305 п. 5
COEFF_OFFSHORE_COMPLEX = 2.0
CAP_OFFSHORE_PERIOD = 0.375     # ст. 306 п. 1 пп. 1)
CAP_OTHER = 0.25                # ст. 306 п. 1 пп. 2)


# --- ст. 303, 304 ---
def paragraph_applies(contract_kind: str, part_of_hydrocarbon_or_solid_contract: bool = False) -> bool:
    """НК ст. 303 п. 2-3: параграф применяется к контрактам на разведку, государственное геологическое изучение, геологическое изучение, совмещённую разведку и добычу, добычу с подготовительными работами,
    строительство и (или) эксплуатацию подземных сооружений, связанных с разведкой и (или) добычей. Не применяется к контрактам: на общераспространённые полезные ископаемые, нерудные твёрдые (строка 13
    таблицы пп. 1) п. 1 ст. 781), подземные воды, лечебные грязи (кроме операций, являющихся частью контрактов на углеводороды или твёрдые полезные ископаемые); на подземные сооружения, не связанные с
    разведкой и добычей; по п. 1 ст. 755."""
    if contract_kind == 'common_minerals_nonmetal_groundwater_mud' and part_of_hydrocarbon_or_solid_contract:
        return True
    if contract_kind in OUT_OF_SCOPE_CONTRACTS:
        return False
    return contract_kind in IN_SCOPE_CONTRACTS


def production_start_date(kind: str, reserves_approved_and_production: Optional[date] = None, production_after_approved_reserves: Optional[date] = None,
                          mining_after_preparatory_works: Optional[date] = None, notification_date: Optional[date] = None, solid_choice: str = 'earliest') -> Optional[date]:
    """НК ст. 304 п. 1 пп. 8): дата начала добычи после обнаружения. Углеводороды: наступившее первым из: запасы утверждены и осуществляется добыча; осуществлена добыча после утверждения запасов (либо при их
    наличии). Твёрдые полезные ископаемые: осуществлена добыча минерального сырья после завершения горно-подготовительных работ, или направлено уведомление с месяцем и годом начала добычи; определяется
    по выбору недропользователя (solid_choice: 'earliest', 'mining', 'notification')."""
    if kind == 'hydrocarbons':
        ds = [d for d in (reserves_approved_and_production, production_after_approved_reserves) if d is not None]
        return min(ds) if ds else None
    if kind == 'solid':
        if solid_choice == 'mining':
            return mining_after_preparatory_works
        if solid_choice == 'notification':
            return notification_date
        ds = [d for d in (mining_after_preparatory_works, notification_date) if d is not None]
        return min(ds) if ds else None
    raise ValueError(kind)


# --- ст. 305 ---
def group_inclusion(expense: float, normal_limit_art258_272_286_287: float, project: str = 'ordinary') -> float:
    """НК ст. 305 п. 2, 5: размер расходов до начала добычи при включении в группу не превышает норм вычета по ст. 258-272, 286, 287; для контракта на разведку и добычу или добычу углеводородов по сложным
    проектам (кроме газовых проектов на суше) к расходам применяется условный коэффициент: 1,5 по сложным проектам на суше и 2,0 по сложным морским. project: 'ordinary', 'complex_onshore', 'complex_offshore',
    'gas_onshore' (без коэффициента). Пример: расходы 100, норма 100, морской проект: в группу 200."""
    base = min(max(expense, 0.0), max(normal_limit_art258_272_286_287, 0.0))
    k = {'ordinary': 1.0, 'gas_onshore': 1.0, 'complex_onshore': COEFF_ONSHORE_COMPLEX, 'complex_offshore': COEFF_OFFSHORE_COMPLEX}[project]
    return base * k


def post_production_costs_regime(after_start_date: bool) -> str:
    """НК ст. 305 п. 6: расходы после даты начала добычи после обнаружения в рамках контракта с расходами до начала добычи учитываются по общим правилам (ст. 257-282, 286-288), если иное не установлено ст. 309."""
    return 'general_rules' if after_start_date else 'pre_production_group'


# --- ст. 306 ---
def max_amortization_rate(offshore_complex_within_art756_p4_period: bool) -> float:
    """НК ст. 306 п. 1: предельные нормы амортизации группы: 37,5% для контракта по сложным морским проектам на срок п. 4 ст. 756; 25% для иных контрактов (включая сложные морские после этого срока) и для
    внеконтрактной деятельности при переносе по п. 1 ст. 312."""
    return CAP_OFFSHORE_PERIOD if offshore_complex_within_art756_p4_period else CAP_OTHER


def amortization(balance_end_of_period: float, chosen_rate: float, offshore_complex_within_period: bool = False) -> float:
    """НК ст. 306 п. 1: амортизация = норма амортизации, установленная недропользователем в налоговом регистре (не выше предельной), × стоимостный баланс группы на конец налогового периода.
    Пример: баланс 800 млн, ставка 25%: 200 млн."""
    cap = max_amortization_rate(offshore_complex_within_period)
    return max(balance_end_of_period, 0.0) * min(max(chosen_rate, 0.0), cap)


def amortization_start_period(case: str, production_start_year: Optional[int] = None, transfer_year: Optional[int] = None) -> Optional[int]:
    """НК ст. 306 п. 2: амортизация начинается: по контракту с расходами до начала добычи: с периода, в котором наступила дата начала добычи после обнаружения ('own_contract'); по продолжающему контракту
    или другому контракту: с периода, в котором баланс (группы по расходам или переносимых активов) перенесён и увеличил или сформировал группу ('continuing_or_other'); по внеконтрактной деятельности:
    с периода переноса баланса ('non_contract')."""
    if case == 'own_contract':
        return production_start_year
    if case in ('continuing_or_other', 'non_contract'):
        return transfer_year
    raise ValueError(case)


# --- ст. 307 ---
def opening_balance(prev_closing: float, prev_amortization: float) -> float:
    """НК ст. 307 п. 1: баланс на начало периода = баланс на конец предыдущего минус амортизация предыдущего периода."""
    return prev_closing - prev_amortization


def closing_balance(opening: float, expenses_before_start: float = 0.0, later_capitalised_costs: float = 0.0, from_transferable_group: float = 0.0, transferred_in_art308_312: float = 0.0,
                    art309_balances_and_losses: float = 0.0, art310_corrections: float = 0.0, to_transferable_group: float = 0.0, transferred_out_art312: float = 0.0, transferred_out_art308: float = 0.0,
                    financing_interest_unpaid: float = 0.0, reading: str = 'A', art309_contract_ended: Optional[bool] = None,
                    art309_production_started: Optional[bool] = None, art310_items: Optional[dict] = None, contract_completed: bool = False,
                    re_registered_to_license_regime: bool = False, later_costs_capitalised_this_period: bool = True) -> float:
    """НК ст. 307 п. 2: баланс на конец периода = баланс на начало + расходы до даты начала добычи, подлежащие включению в группу + последующие расходы по основным средствам и НМА, введённым до даты начала
    добычи (ст. 273 п. 4) + перенос из группы переносимых активов + перенос из контракта с расходами до начала добычи (ст. 308 или 312) + балансы групп фиксированных активов и убытки (ст. 309) минус корректировки
    (ст. 310) минус перенос в группу переносимых активов минус перенос в другой контракт (ст. 312). Пример: 1000 + 300 - 100 - 200 = 1000.
    transferred_out_art308: перенос в продолжающий контракт «путем уменьшения стоимостного баланса» по ст. 308 п. 2 пп. 1); формула п. 2 ст. 307 его не называет (находка Н2.3-36),
    без вычитания баланс 1 000 000, перенесённый целиком, остался бы в источнике и вычитался бы ещё раз по ст. 310 п. 3 / ст. 311.
    Корректировки ст. 310 п. 1 вводная часть («кроме начисленного, но невыплаченного вознаграждения по инвестиционному финансированию») по развилке Р2-3-24: A (по умолчанию) корректировки не больше
    баланса до них минус невыплаченное вознаграждение; B без ограничения. Пример: баланс 1 000 000, вознаграждение 300 000, корректировки 900 000: A 300 000, B 100 000.
    Условия, которые функция теперь проверяет сама (умолчания прежние):
    art309_contract_ended, art309_production_started: ст. 309 (sources/nk/st_0309.txt, строка 2) «При завершении деятельности ... по которому наступила дата начала добычи»:
    если задан хотя бы один признак, art309_balances_and_losses проходит через art309_inclusion (незаданный признак считается выполненным); не выполнено: 0.
    art310_items: состав корректировок словарём аргументов corrections_art310 (в т. ч. безвозмездная передача «не менее чем балансовая стоимость», ст. 310 п. 1 пп. 4)),
    прибавляется к art310_corrections. Пример: передача по акту 50 000, балансовая 80 000: баланс 1 000 000 - 80 000 = 920 000.
    contract_completed: последний период контракта (ст. 310 п. 3, ст. 311): баланс относится на вычеты, группа на конец 0 (contract_end_deduction); при переоформлении на
    лицензионный режим (re_registered_to_license_regime) вычета нет, баланс остаётся.
    later_costs_capitalised_this_period: последующие расходы ст. 273 п. 4 увеличивают группу в периоде отнесения на балансовую стоимость; False (отнесены в следующем
    периоде): в этом периоде не прибавляются."""
    if reading not in ('A', 'B'):
        raise ValueError('reading: A или B')
    if art309_contract_ended is not None or art309_production_started is not None:
        art309_balances_and_losses = art309_inclusion(art309_balances_and_losses, art309_contract_ended is not False, art309_production_started is not False)
    if not later_costs_capitalised_this_period:
        later_capitalised_costs = 0.0
    if art310_items is not None:
        art310_corrections = max(art310_corrections, 0.0) + corrections_art310(**art310_items)
    before = (opening + expenses_before_start + later_capitalised_costs + from_transferable_group + transferred_in_art308_312 + art309_balances_and_losses
              - to_transferable_group - transferred_out_art312 - transferred_out_art308)
    corr = max(art310_corrections, 0.0)
    if reading == 'A':
        corr = min(corr, max(before - max(financing_interest_unpaid, 0.0), 0.0))
    if contract_completed:
        return contract_end_deduction(before - corr, re_registered_to_license_regime)['balance_end']
    return before - corr


# --- ст. 308-313 ---
def transfer_to_continuing_contracts(balance: float, share_requested: float, reserves_by_contract: list, accounting_policy_shares: Optional[list] = None,
                                  year: Optional[int] = None, continuing_contract_year: Optional[int] = None, tax_register: bool = True) -> list:
    """НК ст. 308 п. 2-5: перенос баланса в продолжающие контракты: полностью или в части по выбору недропользователя; несколько контрактов: по методу раздельного учёта из налоговой учётной политики
    (accounting_policy_shares), иначе по удельному весу утверждённых запасов каждого контракта. Возвращает суммы по контрактам. Размер определяется на дату переноса по ст. 307.
    п. 4: перенос осуществляется в том налоговом периоде, в котором заключен продолжающий контракт (year и continuing_contract_year заданы и различаются: ValueError).
    п. 3 (sources/nk/st_0308.txt, строка 8): распределяется «величина переносимого ... баланса»: доли учётной политики неотрицательные и в сумме 1, иначе ValueError
    (при 0,6 и 0,6 из 1 000 000 перенеслось бы 1 200 000); без метода в учётной политике и при нулевом общем объёме утверждённых запасов удельный вес не определён: ValueError.
    п. 6 (строка 11): перенос «на основании налогового регистра»: tax_register False: переноса нет (нули).
    Один продолжающий контракт (без долей учётной политики): вся переносимая сумма (п. 1, распределение п. 3 только при нескольких, I11b)."""
    if not tax_register:
        return [0.0 for _ in (accounting_policy_shares or reserves_by_contract)]
    if year is not None and continuing_contract_year is not None and year != continuing_contract_year:
        raise ValueError('ст. 308 п. 4: перенос только в периоде заключения продолжающего контракта')
    amount = max(balance, 0.0) * min(max(share_requested, 0.0), 1.0)
    if accounting_policy_shares:
        if any(x < 0 for x in accounting_policy_shares) or abs(sum(accounting_policy_shares) - 1.0) > 1e-9:
            raise ValueError('ст. 308 п. 3: доли метода раздельного учёта неотрицательные, в сумме 1')
        return [amount * s for s in accounting_policy_shares]
    if len(reserves_by_contract) == 1 and reserves_by_contract[0] >= 0:
        # I11b (возврат аудитора): распределение по запасам п. 3 только «в случае заключения ... нескольких продолжающих контрактов»
        # (sources/nk/st_0308.txt:8); один контракт получает всю переносимую величину (п. 1, строка 2), запасы не нужны (было ValueError при нуле)
        return [amount]
    total = sum(reserves_by_contract)
    if total <= 0 or any(r < 0 for r in reserves_by_contract):
        raise ValueError('ст. 308 п. 3: метода в учётной политике нет, общий объём утверждённых запасов должен быть больше нуля')
    return [amount * r / total for r in reserves_by_contract]


def art309_items() -> tuple:
    """НК ст. 309: при завершении деятельности по контракту с расходами до начала добычи, по которому наступила дата начала добычи, стоимостные балансы групп фиксированных активов и убытки от
    предпринимательской деятельности: 1) включаются в баланс группы по расходам до начала добычи; 2) переносятся в продолжающие контракты (ст. 308); 3) вычитаются там по ст. 306."""
    return ('include_in_pre_production_group', 'transfer_to_continuing_contracts_art308', 'deduct_by_art306')


def art309_inclusion(amount: float, contract_ended: bool, production_started: bool) -> float:
    """НК ст. 309: балансы групп фиксированных активов и убытки включаются в баланс группы по расходам до начала добычи только при завершении деятельности по контракту с расходами до
    начала добычи, по которому наступила дата начала добычи после обнаружения; иначе 0 (передавать в closing_balance(art309_balances_and_losses=...))."""
    return max(amount, 0.0) if (contract_ended and production_started) else 0.0


def balance_after_corrections(balance: float, corrections: float, financing_interest_unpaid: float = 0.0, reading: str = 'A') -> float:
    """НК ст. 310 п. 1 вводная часть: «Стоимостный баланс (кроме начисленного, но невыплаченного вознаграждения по инвестиционному финансированию ...) уменьшается на следующие суммы».
    Развилка Р2-3-24: A (по умолчанию): часть баланса, равная невыплаченному вознаграждению, корректировками не уменьшается (уменьшение не больше баланса минус вознаграждение);
    B: оговорка не ограничивает сумму корректировок. Пример: баланс 1 000 000, из них вознаграждение 300 000, корректировки 900 000: A 300 000, B 100 000 (баланс не ниже 0)."""
    if reading not in ('A', 'B'):
        raise ValueError('reading: A или B')
    cap = max(balance - max(financing_interest_unpaid, 0.0), 0.0) if reading == 'A' else max(balance, 0.0)
    return max(balance, 0.0) - min(max(corrections, 0.0), cap)


def corrections_art310(income_before_start: float, sale_of_subsoil_right: float, contributed_assets_value: float, gratuitous_assets_value: float, gratuitous_book_value: float,
                       project: str = 'ordinary', previously_applied_coefficient: float = 1.0) -> float:
    """НК ст. 310 п. 1-2: баланс уменьшается на: 1) доходы по контракту до даты начала добычи (включая реализацию полезных ископаемых и выбытие активов группы); 2) доходы от реализации права
    недропользования или его части; 3) стоимость активов группы при вкладе в уставный капитал (по учредительным документам); 4) стоимость безвозмездно переданных активов по акту, не менее балансовой.
    Ограничение на невыплаченное вознаграждение по инвестиционному финансированию применяется в closing_balance и balance_after_corrections (Р2-3-24). По сложным проектам (кроме газовых на суше) суммы пп. 3), 4) с ранее применённым коэффициентом ст. 305 п. 5."""
    k = previously_applied_coefficient if project in ('complex_onshore', 'complex_offshore') else 1.0
    gratuitous = max(gratuitous_assets_value, gratuitous_book_value)
    return max(income_before_start, 0.0) + max(sale_of_subsoil_right, 0.0) + max(contributed_assets_value, 0.0) * k + max(gratuitous, 0.0) * k


def contract_end_deduction(closing_balance_value: float, re_registered_to_license_regime: bool = False) -> dict:
    """НК ст. 310 п. 3, ст. 311: при завершении деятельности по контракту недропользователь вправе вычесть баланс группы по расходам до начала добычи на конец последнего периода действия контракта, кроме
    прекращения в связи с переоформлением права недропользования на лицензионный режим (ст. 310 п. 3; ст. 311 такого исключения не содержит: Н2.3-19). Баланс на конец периода становится нулём."""
    if re_registered_to_license_regime:
        return {'deduction': 0.0, 'balance_end': max(closing_balance_value, 0.0)}
    return {'deduction': max(closing_balance_value, 0.0), 'balance_end': 0.0}


def transfer_without_continuing_contract(balance: float, share_requested: float, shares_to_other_accounts: list) -> list:
    """НК ст. 312 п. 1-3: при отсутствии продолжающего контракта или обнаружения: перенос баланса по выбору в налоговый учёт другого контракта или внеконтрактной деятельности: уменьшение баланса по контракту
    с расходами до начала добычи (с учётом расходов, расходов после прекращения контракта по его обязательствам и корректировок) и увеличение (формирование) группы в другом учёте. Несколько получателей:
    по методу распределения общих расходов (п. 12 ст. 757), указанному в учётной политике (shares_to_other_accounts: доли, сумма 1). Возвращает суммы по получателям."""
    amount = max(balance, 0.0) * min(max(share_requested, 0.0), 1.0)
    return [amount * s for s in shares_to_other_accounts]


def transferable_group_distribution(balance_to_transfer: float, accounting_policy_shares: Optional[list], direct_incomes_by_contract: list) -> list:
    """НК ст. 313 п. 3-5: перенос группы переносимых активов в другие контракты: несколько контрактов: по методу раздельного учёта из учётной политики; без него: по удельному весу прямых доходов каждого
    контракта в общей сумме прямых доходов за налоговый период. Возвращает суммы по контрактам."""
    amount = max(balance_to_transfer, 0.0)
    if accounting_policy_shares:
        return [amount * s for s in accounting_policy_shares]
    total = sum(direct_incomes_by_contract)
    return [amount * d / total for d in direct_incomes_by_contract] if total > 0 else [0.0 for _ in direct_incomes_by_contract]


def transferable_group_return(not_transferred: float, production_started_or_discovery_contract_concluded: bool, contract_terminated: bool) -> float:
    """НК ст. 313 п. 8, п. 2 часть вторая: непереведённая часть группы переносимых активов включается в баланс группы по расходам до начала добычи в периоде начала добычи по контракту с расходами до начала
    добычи (или заключения контракта на добычу по обнаружению) и на дату прекращения контракта. Возвращает сумму, включаемую в группу."""
    return max(not_transferred, 0.0) if (production_started_or_discovery_contract_concluded or contract_terminated) else 0.0


def transferable_group_forms_deduction_by_art306() -> str:
    """НК ст. 313 п. 6-7: отнесение на вычеты в другом контракте: по ст. 306; раздельный налоговый учёт группы переносимых активов и группы по расходам до начала добычи обязателен."""
    return 'art306_separate_accounting'
