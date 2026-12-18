"""КПН недропользователей: доходы и вычеты (НК ст. 297-302, 314, 315, 317, 318). Стоимостные балансы групп (ст. 303-313) и ст. 316 вынесены в отдельные пункты."""
from datetime import date
from typing import Optional


# --- ст. 297-299: доходы ---
def balance_adjustment_income(adjustments_under_art310: float, balance_at_period_start: float, expenses_in_period: float, financing_interest_unpaid: float = 0.0,
                              reading: str = 'A', corrections: Optional[dict] = None, contract_completed: bool = False,
                              re_registered_to_license_regime: bool = False) -> dict:
    """НК ст. 297: если суммы, корректирующие по ст. 310 стоимостный баланс группы по расходам до начала добычи, превышают баланс на начало периода с учётом расходов периода, превышение включается
    в совокупный годовой доход; баланс группы на конец периода равен нулю. Возвращает {'income': превышение, 'balance_end': 0 или остаток}.
    financing_interest_unpaid: начисленное, но невыплаченное вознаграждение по инвестиционному финансированию в балансе: по ст. 310 п. 1 вводная часть (sources/nk/st_0310.txt,
    строка 2) баланс «(кроме начисленного, но невыплаченного вознаграждения ...)» корректировками не уменьшается; развилка Р2-3-24 как в closing_balance: reading 'A' (по умолчанию)
    превышение считается от баланса без вознаграждения, 'B' оговорка сумму не ограничивает. Пример: корректировки 12 млн, баланс 10 млн, из них вознаграждение 2 млн: А доход 4 млн, Б 2 млн.
    corrections: состав корректировок по ст. 310 п. 1-2 словарём аргументов nk/kpn2/subsoil_balances.py::corrections_art310 (доходы до даты начала добычи, реализация права по этому
    контракту, вклад по учредительным документам, безвозмездная передача не менее балансовой стоимости, коэффициент ст. 305 п. 5 по сложным проектам); при нём
    adjustments_under_art310 не читается. Пример: безвозмездно передан актив по акту 12 млн, балансовая стоимость 13 млн, баланс 10 млн: доход 3 млн.
    contract_completed: последний период контракта (ст. 310 п. 3, строка 8): остаток баланса относится на вычеты (ключ 'deduction_contract_end' через contract_end_deduction),
    баланс на конец 0; при переоформлении на лицензионный режим (re_registered_to_license_regime) вычета нет, остаток сохраняется. Пример: корректировки 8 млн, баланс 10 млн,
    контракт завершён: вычет 2 млн, баланс 0."""
    if reading not in ('A', 'B'):
        raise ValueError("reading: 'A' или 'B'")
    if corrections is not None:
        from nk.kpn2.subsoil_balances import corrections_art310
        adjustments_under_art310 = corrections_art310(**corrections)
    base = balance_at_period_start + expenses_in_period
    reducible = base - max(financing_interest_unpaid, 0.0) if reading == 'A' else base
    if adjustments_under_art310 > reducible:
        res = {'income': adjustments_under_art310 - reducible, 'balance_end': 0.0}
    else:
        res = {'income': 0.0, 'balance_end': base - adjustments_under_art310}
    if contract_completed:
        from nk.kpn2.subsoil_balances import contract_end_deduction
        end = contract_end_deduction(res['balance_end'], re_registered_to_license_regime)
        res = {'income': res['income'], 'balance_end': end['balance_end'], 'deduction_contract_end': end['deduction']}
    return res


def liquidation_fund_excess_income(contributions_total: float, actual_costs_from_fund_total: float, art301_corrections_for_misuse: float, contract_terminates_in_period: bool) -> float:
    """НК ст. 298: если фактические расходы недропользователя по ликвидации за весь срок контракта за счёт фонда ниже отчислений в фонд, разница включается в совокупный годовой доход периода
    прекращения контракта; уменьшается на корректировки дохода по ст. 301 из-за нецелевого использования средств фонда."""
    if not contract_terminates_in_period:
        return 0.0
    return max(max(contributions_total - actual_costs_from_fund_total, 0.0) - max(art301_corrections_for_misuse, 0.0), 0.0)


def in_kind_tax_payment(tax_paid_in_kind: float, cost_of_minerals_transferred: float, reading: str = 'A', accrued: Optional[float] = None,
                        tax_kind: Optional[str] = None, transfer_date: Optional[date] = None) -> dict:
    """НК ст. 299: при исполнении налогового обязательства в натуральной форме на дату передачи полезных ископаемых от имени государства: 1) сумма исполненного обязательства включается в совокупный годовой
    доход; 2) себестоимость переданных полезных ископаемых относится на вычеты; 3) сумма исполненного обязательства относится на вычеты по ст. 272. Возвращает {'income', 'deduction_cost', 'deduction_art272'}.
    Ограничение ст. 318 пп. 2)-4): расходы по реализации переданных ископаемых и стоимость объёмов не вычитаются.
    Развилка Р2-3-18 (ст. 299 пп. 2) и ст. 318 пп. 4)): вариант А (по умолчанию): пп. 4) ст. 318 о рыночной стоимости объёмов, себестоимость по ст. 299 пп. 2) вычитается;
    вариант Б (reading='B'): пп. 4) ст. 318 запрещает и себестоимость (deduction_cost 0). Пример: налог в натуральной форме 1 000 000, себестоимость 400 000: А вычеты 1 400 000,
    Б 1 000 000, разница КПН 80 000. Вариант В (reading='C'): пп. 4) запрещает вычет суммы исполненного обязательства по ст. 299 пп. 3) (deduction_art272 0), себестоимость вычитается
    по пп. 2): вычеты 400 000, КПН против А меньше на 200 000 (20% от 1 000 000). При А пп. 4) ничего сверх ст. 299 не запрещает (ограничение пустое), что и делает В и Б самостоятельными
    прочтениями.
    Вычет пп. 3) «в порядке, определенном статьей 272» считает nk/kpn/deduct_other.py::taxes_deduction: accrued (умолчание None: равно переданному) сумма, начисленная за отчётный
    и предшествующие периоды (ст. 272 п. 1 пп. 1)) или за отчётный период при передаче в прошлых периодах (пп. 2)), вычет в её пределах; tax_kind: вид налога из перечня
    ст. 272 п. 2 (TAX_NON_DEDUCTIBLE того модуля) не вычитается. Пример: передано 1 000 000, начислено 800 000: вычет 800 000.
    transfer_date: дата передачи полезных ископаемых получателю (ст. 299 вводная часть): доход и вычеты признаются на неё, возвращается ключом 'recognition_date'."""
    if reading not in ('A', 'B', 'C'):
        raise ValueError('reading: A, B или C')
    from nk.kpn.deduct_other import taxes_deduction
    paid = max(tax_paid_in_kind, 0.0)
    cost = 0.0 if reading == 'B' else max(cost_of_minerals_transferred, 0.0)
    art272 = 0.0 if reading == 'C' else taxes_deduction(paid, paid if accrued is None else accrued, tax_kind)
    res = {'income': paid, 'deduction_cost': cost, 'deduction_art272': art272}
    if transfer_date is not None:
        res['recognition_date'] = transfer_date
    return res


# --- ст. 300 ---
def vat_deduction_psa_consortium(vat_in_operator_declaration: float, share: float, operator_fulfils_vat_duties: bool, goods_under_art314: bool = False) -> float:
    """НК ст. 300: недропользователь по СРП в составе простого товарищества (консорциума), НДС отчётность которого ведёт оператор по п. 3 ст. 507: на вычеты относится НДС по п. 3 ст. 259 в размере доли
    недропользователя по декларации оператора. Не применяется по НДС на товары, работы, услуги, стоимость которых вычитается по ст. 314."""
    if not operator_fulfils_vat_duties or goods_under_art314:
        return 0.0
    return max(vat_in_operator_declaration, 0.0) * min(max(share, 0.0), 1.0)


# --- ст. 301 ---
def liquidation_fund_deduction(contributions_to_special_deposit_in_period: float, contract_on_subsoil: bool = True, in_resident_second_tier_bank: bool = True) -> float:
    """НК ст. 301 п. 1 части первая-вторая: вычет в размере фактически произведённых за период отчислений на специальный депозитный счёт в любом банке второго уровня в РК (размер и порядок по контракту
    или проекту разработки)."""
    return max(contributions_to_special_deposit_in_period, 0.0) if (contract_on_subsoil and in_resident_second_tier_bank) else 0.0


def misuse_income(misuse_amount: float, misuse_period: int, detected_period: int, limitation_years_: int = 5, reading_73: str = 'A',
                  established_by_authority: bool = True) -> dict:
    """НК ст. 301 п. 1 часть третья: нецелевое использование средств ликвидационного фонда: сумма включается в совокупный годовой доход периода, в котором оно допущено; если факт выявлен за
    пределами срока исковой давности: в доход периода, по которому давность истекает в последующем периоде за текущим. Возвращает {'income_period', 'income'}.
    Развилка Р3.9-73: что такое «текущий налоговый период». 'A' (по умолчанию): период, в котором факт выявлен; 'B': период, в котором нецелевое использование допущено.
    established_by_authority: «В случае установления уполномоченным органом в области углеводородов или в области твердых полезных ископаемых факта нецелевого использования»
    (sources/nk/st_0301.txt, строка 4); False (факт не установлен этим органом): часть третья не применяется, {'income_period': None, 'income': 0}."""
    if reading_73 not in ('A', 'B'):
        raise ValueError(reading_73)
    if not established_by_authority:
        return {'income_period': None, 'income': 0.0}
    if detected_period - misuse_period > limitation_years_:
        current = detected_period if reading_73 == 'A' else misuse_period
        return {'income_period': current - limitation_years_ + 1, 'income': max(misuse_amount, 0.0)}
    return {'income_period': misuse_period, 'income': max(misuse_amount, 0.0)}


def transferred_fund_received(amount: float, placed_on_special_deposit_in_year_or_30_days: bool) -> dict:
    """НК ст. 301 п. 1 часть четвёртая: средства ликвидационного фонда, полученные от другого недропользователя при передаче контракта: в доход не включаются при размещении на специальном депозитном
    счёте в любом банке второго уровня в РК в году получения или в течение 30 календарных дней; на вычеты не относятся."""
    return {'income': 0.0 if placed_on_special_deposit_in_year_or_30_days else max(amount, 0.0), 'deduction': 0.0}


def liquidation_expenses_deduction(incurred_in_period: float, paid_from_fund_on_special_deposit: float = 0.0) -> float:
    """НК ст. 301 п. 2: фактические расходы на ликвидацию последствий разработки относятся на вычеты в периоде, в котором понесены, кроме расходов за счёт средств ликвидационного фонда на специальном
    депозитном счёте."""
    return max(incurred_in_period - max(paid_from_fund_on_special_deposit, 0.0), 0.0)


# --- ст. 302 ---
def research_deduction(research_financing: float, contract_income_previous_period: float, art269_deducted_current: float, recipient_ok: bool = True,
                       paid_in_money: bool = True, is_subsoil_user: bool = True, contract_activity: bool = True, under_subsoil_law: bool = True,
                       science_center_financing: float = 0.0, reading_269: str = 'B') -> float:
    """НК ст. 302: вычет по контрактной деятельности расходов на финансирование научных исследований (аккредитованные организации науки, автономные организации образования, автономный кластерный фонд
    «Астана Хаб») не более положительной разницы: 1% совокупного годового дохода по контрактной деятельности за предыдущий период минус расходы, отнесённые на вычеты по ст. 269 в отчётном периоде.
    Условия п. 1 (sources/nk/st_0302.txt, строка 2), каждое False даёт 0: paid_in_money «финансирование (перечисление денег)»; is_subsoil_user «Недропользователь»; contract_activity
    «по контрактной деятельности»; under_subsoil_law «в соответствии с законодательством Республики Казахстан о недрах и недропользовании» (Кодекса о недрах в sources нет: факт
    передаёт вызывающий).
    Развилка Р3.9-269-1 (ст. 269 п. 3 «Если иное не предусмотрено статьей 302»): science_center_financing часть research_financing на создание научного центра при исследовательском
    университете (art269_deducted_current передаётся без него). reading_269 'B' (по умолчанию, как раньше): для недропользователя «иное» это ст. 302, всё финансирование идёт в предел п. 2; 'A' (оговорка пуста): центр вычитается
    по ст. 269 п. 3, уменьшает предел ст. 302 и в вычет ст. 302 не входит. Пример: центр 150 000 000 и другая наука 50 000 000, доход прошлого периода 10 млрд: Б 100 000 000,
    А 0 (предел 100 000 000 - 150 000 000 < 0)."""
    if reading_269 not in ('A', 'B'):
        raise ValueError("reading_269: 'A' или 'B'")
    if not (recipient_ok and paid_in_money and is_subsoil_user and contract_activity and under_subsoil_law):
        return 0.0
    financing, a269 = max(research_financing, 0.0), max(art269_deducted_current, 0.0)
    if reading_269 == 'A':
        center = min(max(science_center_financing, 0.0), financing)
        financing, a269 = financing - center, a269 + center
    cap = max(0.01 * max(contract_income_previous_period, 0.0) - a269, 0.0)
    return min(financing, cap)


# --- ст. 314, 315 ---
def unproductive_well_costs(costs_before_production_start: float, costs_after_production_start: float, liquidated_in_period: bool) -> dict:
    """НК ст. 314: непродуктивная скважина (ликвидирована, промышленный приток не получен): расходы на строительство и ликвидацию до даты начала добычи вычитаются по ст. 305 (группа расходов до начала
    добычи); после даты начала добычи: в периоде ликвидации скважины. Возвращает {'to_pre_production_group': ..., 'deduction_now': ...}."""
    return {'to_pre_production_group': max(costs_before_production_start, 0.0), 'deduction_now': max(costs_after_production_start, 0.0) if liquidated_in_period else 0.0}


def non_contract_expense(kind: str, signature_bonus: bool = False) -> bool:
    """НК ст. 315: расходы по внеконтрактной деятельности, связанные с контрактом: 1) расходы заключения контракта и приобретения права недропользования до даты заключения контракта, кроме подписного
    бонуса ('before_contract'); 2) расходы, перенесённые из контракта с расходами до начала добычи по п. 1 ст. 312 ('transferred_art312')."""
    if kind == 'before_contract':
        return not signature_bonus
    return kind == 'transferred_art312'


# --- ст. 317 ---
def training_social_deduction(training_non_employees: float, social_sphere: float, contract_limit_training: float, contract_limit_social: float, before_production: bool = False) -> dict:
    """НК ст. 317 п. 1-2: расходы на обучение казахстанских кадров, не являющихся работниками, и развитие социальной сферы регионов вычитаются в пределах сумм, установленных контрактом; понесённые до начала
    добычи после коммерческого обнаружения вычитаются по ст. 305 (в пределах сумм контракта). Расходы на обучение своих работников: по ст. 270. Возвращает {'deduction_now', 'to_pre_production_group'}."""
    amount = min(max(training_non_employees, 0.0), contract_limit_training) + min(max(social_sphere, 0.0), contract_limit_social)
    return {'deduction_now': 0.0 if before_production else amount, 'to_pre_production_group': amount if before_production else 0.0}


def training_expense_kind_ok(kind: str) -> bool:
    """НК ст. 317 п. 3: фактически понесёнными признаются: деньги на обучение, повышение квалификации и переподготовку граждан РК; деньги, перечисленные на это в госбюджет; товары, работы, услуги для улучшения
    материально-технической базы организаций образования по перечню местных органов и согласованному компетентным органом; для социальной сферы: расходы на развитие и поддержание объектов социальной
    инфраструктуры региона и деньги, перечисленные на эти цели в госбюджет."""
    return kind in ('money_for_training', 'money_to_budget_for_training', 'goods_for_education_base_by_list', 'social_infrastructure', 'money_to_budget_for_social')


# --- ст. 318 ---
def non_deductible_subsoil(kind: str) -> bool:
    """НК ст. 318: не относятся на вычеты недропользователя: 1) дополнительный платёж недропользователя по СРП ('additional_payment_psa'); 2) расходы по реализации полезных ископаемых, переданных в счёт
    налога в натуральной форме ('sale_costs_of_in_kind_minerals'); 3) стоимость объёмов полезных ископаемых, передаваемых в счёт налога в натуральной форме, у получателя от имени государства
    ('value_at_state_recipient'); 4) стоимость этих объёмов у недропользователя ('value_of_in_kind_volumes')."""
    return kind in ('additional_payment_psa', 'sale_costs_of_in_kind_minerals', 'value_at_state_recipient', 'value_of_in_kind_volumes')
