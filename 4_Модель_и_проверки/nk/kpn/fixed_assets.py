"""КПН: фиксированные активы (НК ст. 275-282): группы, стоимостные балансы, стоимость выбытия, амортизация, малый остаток."""
from typing import Optional

GROUPS = ('I', 'II', 'III', 'IV')                                    # НК ст. 276 п. 1
CAP_NORM = {'I': 0.10, 'II': 0.25, 'III': 0.40, 'IV': 0.15}          # ст. 280 п. 2: предельные годовые нормы
MONTHLY_NORM = {'I': 0.0083, 'II': 0.0208, 'III': 0.0333, 'IV': 0.0125}   # ст. 278 п. 3: месячные нормы при переходе со спецрежима
SMALL_BALANCE_MRP = 300                                              # ст. 282 п. 4


def initial_cost(purchase: float = 0.0, production: float = 0.0, construction: float = 0.0, installation: float = 0.0,
                 other_ifrs: float = 0.0, excluded_286_287_257: float = 0.0, depreciation_included: float = 0.0) -> float:
    """НК ст. 277 п. 3-4: первоначальная стоимость = затраты на приобретение, производство, строительство, монтаж и установку и другие затраты по МСФО;
    не включаются затраты по ст. 286 пп. 2), 13), 16), ст. 287, амортизационные отчисления и затраты по ст. 257 п. 6.
    НК ст. 277 п. 13 ч. 2: объект концессии: затраты концессионера «с учетом положений статей 257 – 273»; какие затраты исключены, определяет вызывающий (передаёт в excluded_286_287_257)."""
    return max(purchase + production + construction + installation + other_ifrs - excluded_286_287_257 - depreciation_included, 0.0)


def initial_cost_free(taxed_value: float, extra_costs: float = 0.0) -> float:
    """НК ст. 277 п. 7: безвозмездно полученный актив = стоимость, включённая в СГД (ст. 246) + затраты, увеличивающие стоимость."""
    return taxed_value + extra_costs


def initial_cost_contribution(asset_value: float, paid_for: float, extra_costs: float = 0.0) -> float:
    """НК ст. 277 п. 9: вклад в уставный капитал = стоимость актива, но не более суммы, в счёт оплаты которой получен, + затраты."""
    return min(asset_value, paid_for) + extra_costs


def initial_cost_trust_return(value_279_14: float, cap_norm: float, periods_in_trust: int, reading: str = 'A') -> float:
    """НК ст. 277 п. 12 пп. 2): актив из доверительного управления = стоимость по ст. 279 п. 14 минус амортизация: стоимость x предельная норма x число прошедших периодов.
    Развилка Р-23 (как Р-17): нижней границы в норме нет; 'A' (по умолчанию) не ниже нуля, 'B' буквально, со знаком (группа II 25%, 5 периодов, 1 000 000: А 0, Б -250 000)."""
    r = value_279_14 - value_279_14 * cap_norm * periods_in_trust
    return max(r, 0.0) if reading == 'A' else r


def balance_end(opening: float, additions: float, disposals: float, subsequent: float = 0.0) -> float:
    """НК ст. 276 п. 4, 277 п. 2, 279 п. 3, 281 п. 3 пп. 2): стоимостный баланс на конец периода = на начало + поступления - выбытия + последующие расходы (по выбору),
    не меньше нуля."""
    return max(opening + additions - disposals + subsequent, 0.0)


def depreciation(group: str, balance_end_value: float, norm: Optional[float] = None, months: int = 12) -> float:
    """НК ст. 280 п. 2: амортизация = установленная налогоплательщиком норма (не выше предельной) x стоимостный баланс объекта группы I или группы на конец периода.
    П. 3: при ликвидации, реорганизации, переходе со спецрежима на КПН (НК ст. 280 п. 3 пп. 3)) амортизация корректируется на период деятельности (months из 12)."""
    cap = CAP_NORM[group]
    n = cap if norm is None else min(norm, cap)
    return max(balance_end_value, 0.0) * n * months / 12


def transition_depreciation(cost: float, group: str, months: int) -> float:
    """НК ст. 278 п. 1-3: при переходе со спецрежима на общий порядок расчётная сумма амортизации = стоимость приобретения x месячная норма (0,83; 2,08; 3,33; 1,25%)
    x число месяцев с первого ввода в эксплуатацию."""
    return cost * MONTHLY_NORM[group] * months


def residual_value_group1(balance_start: float, subsequent_281: float = 0.0) -> float:
    """НК ст. 276 п. 6: остаточная стоимость объекта группы I на конец налогового периода = стоимостный баланс объекта группы I на начало периода
    плюс последующие расходы по ст. 281 (нужна для ст. 279 при утрате без страховки)."""
    return balance_start + subsequent_281


def reverse_transfer_cost(book_cost: float, limit_279_4: float) -> float:
    """НК ст. 277 п. 6 ч. 2: при обратном переводе из запасов в фиксированные активы первоначальная стоимость не может превышать стоимость,
    указанную в п. 4 ст. 279 (limit_279_4)."""
    return min(book_cost, limit_279_4)


def transition_initial_cost(cost: float, group: str, months: int, reading: str = 'A') -> float:
    """НК ст. 278 п. 1-2: первоначальная стоимость при переходе со спецрежима = стоимость приобретения, уменьшенная на расчётную сумму амортизации
    (стоимость x месячная норма x число месяцев с первого ввода). Нижней границы норма не задаёт. Развилка Р-17: вариант А (по умолчанию): не ниже нуля;
    вариант Б: буквально, со знаком (при 60 месяцах группы II расчётная амортизация 124,8% и стоимость отрицательна).
    Пример: станок группы II 10 000 000 тг, 60 месяцев: А 0, Б -2 480 000."""
    r = cost - transition_depreciation(cost, group, months)
    return max(r, 0.0) if reading == 'A' else r


def special_regime_return_cost(balance_day_before: float, deductions_during_regime: float, reading: str = 'A') -> float:
    """НК ст. 278 п. 4: спецрежим менее 12 месяцев после общего порядка: первоначальная стоимость = стоимостный баланс на день перед началом спецрежима
    минус вычеты по ст. 275-277, 279-282 за период спецрежима.
    Развилка Р3.9-A54 (Е4-19 п. 1, ч. 2 «исходя из ... и вычетов», действие не названо): reading='A' (по умолчанию, прежнее поведение): баланс минус вычеты;
    reading='B': баланс на день до режима, вычеты за период режима на него не влияют. Пример: 10 000 000 и 1 000 000: А 9 000 000, Б 10 000 000."""
    if reading == 'A':
        return balance_day_before - deductions_during_regime
    if reading == 'B':
        return balance_day_before
    raise ValueError(reading)


def lease_return_difference(initial_cost: float, lease_payments_value: float) -> float:
    """НК ст. 277 п. 19 (первоначальная стоимость у лизингодателя при возврате), ст. 279 п. 13 (стоимость выбытия у лизингополучателя): положительная
    разница между стоимостью, по которой предмет лизинга передан (у лизингополучателя: включён в состав фиксированных активов), и стоимостью предмета
    лизинга, включённой в сумму лизинговых платежей за период с даты передачи до даты возврата."""
    return max(initial_cost - lease_payments_value, 0.0)


def declining_cost(initial_cost: float, norm: float, periods: int) -> float:
    """НК ст. 279 п. 15 пп. 2) абзац третий: первоначальная стоимость, уменьшенная на амортизацию по предельной норме за каждый период, исчисляемую
    от стоимости, уменьшенной на амортизацию предыдущих периодов: стоимость x (1 - норма)^n. Пример: 1 000 000, группа II (25%), 2 периода: 562 500."""
    return initial_cost * (1 - norm) ** periods


def concession_cost(initial_cost: float, group: str, periods: int, registry_norm: float | None = None) -> float:
    """НК ст. 279 п. 16 пп. 2) абзац третий: как declining_cost, но по нормам из налогового регистра концессионера (registry_norm, не выше предельной
    нормы группы), а при их отсутствии по предельной норме группы."""
    cap = CAP_NORM[group]
    norm = cap if registry_norm is None else min(registry_norm, cap)
    return declining_cost(initial_cost, norm, periods)


def preference_annulment_recalc(initial_cost: float, group: str, start_year: int, end_year: int, norm: Optional[float] = None) -> dict:
    """НК ст. 277 п. 15: активы, по которым инвестиционные налоговые преференции аннулированы, учитываются как фиксированные активы с даты начала применения
    преференций. Возвращает амортизацию по годам start_year..end_year при начальном балансе = initial_cost и амортизации на конец года по ст. 280 п. 2
    (баланс на конец = баланс на начало минус амортизация предыдущего года; амортизация = норма x баланс на конец года). Пример: 1 000 000, группа II, 2 года:
    {2026: 250 000, 2027: 187 500} (баланс на конец 1 000 000, затем 750 000)."""
    out, balance = {}, initial_cost
    for y in range(start_year, end_year + 1):
        d = depreciation(group, balance, norm)
        out[y] = d
        balance -= d
    return out


def disposal_value(kind: str, **kw) -> float:
    """НК ст. 279 п. 4-12: стоимость выбытия. kind: 'sale' (price без НДС или book по п. 5), 'lease' (цена передачи по лизингу), 'gratuitous' (max(акт, баланс)), 'contribution' (по ГК),
    'loss_insured' (страховые выплаты), 'loss_uninsured' (остаточная стоимость группы I), 'book' (балансовая на дату)."""
    if kind == 'sale':
        return kw['price'] if kw.get('price_is_basis', True) else kw['book']
    if kind == 'lease':
        return kw['lease_price']
    if kind == 'gratuitous':
        return max(kw['act_value'], kw['book'])
    if kind == 'contribution':
        return kw['value']
    if kind == 'loss_insured':
        return kw['insurance']
    if kind == 'loss_uninsured':
        return kw['residual']
    if kind == 'book':
        return kw['book']
    if kind == 'lease_return_lessee':
        # ст. 279 п. 13
        return lease_return_difference(kw['initial_cost'], kw['lease_payments_value'])
    if kind == 'trust_return':
        # ст. 279 п. 15: пп. 1) группа I: остаточная; пп. 2) все активы группы: баланс группы; иначе первоначальная минус амортизация по предельной норме
        if kw['group'] == 'I':
            return kw['residual']
        if kw.get('all_group_assets'):
            return kw['group_balance']
        return declining_cost(kw['initial_cost'], CAP_NORM[kw['group']], kw['periods'])
    if kind == 'concession_return':
        # ст. 279 п. 16
        if kw['group'] == 'I':
            return kw['residual']
        if kw.get('all_group_assets'):
            return kw['group_balance']
        return concession_cost(kw['initial_cost'], kw['group'], kw['periods'], kw.get('registry_norm'))
    raise ValueError(kind)


SUBSOIL_CAP_MRP = 150_000                                            # ст. 282 п. 5 ч. 3


def small_balance_deduction(balance: float, mrp: int = 4325, gratuitous: bool = False, reading_282: str = 'A', disposed_group1: bool = False,
                            tpi_subsoil_user: bool = False, liquidation_completed: bool = False, contract_no_income_or_loss: bool = False,
                            reading_282_p1: str = 'A') -> float:
    """НК ст. 282 п. 4: вправе отнести на вычет стоимостный баланс объекта группы I или группы, который меньше 300 МРП на последнее число периода.
    Развилка Р3.9-A56 (ст. 282 п. 3 и п. 4): при безвозмездной передаче объекта группы I или всех активов группы (gratuitous) п. 3 корректирует баланс
    до нуля без вычета, п. 4 разрешает вычет малого баланса; приоритета текст не задаёт. 'A' (по умолчанию): п. 3 специальная, вычета нет;
    'B': п. 4 применяется к балансу до корректировки. Пример: баланс 1 000 000 тг (меньше 1 297 500): А 0, Б 1 000 000 (КПН 20% меньше на 200 000).
    Значение reading_282 вне ('A', 'B'): ValueError.
    НК ст. 282 п. 1 (sources/nk/st_0282.txt:2-3): при выбытии объекта группы I, кроме безвозмездной передачи (disposed_group1), баланс на конец периода
    признаётся результатом выбытия (ст. 340 п. 2, 6), корректировка до нуля «не подлежит вычету»: вычета малого баланса нет (0) при любом reading_282.
    Развилка Р3.9-К282 (I11b, возврат аудитора; ст. 282 п. 1 и п. 4, образец Р3.9-A56): reading_282_p1 'A' (по умолчанию) п. 1 специальный, вычета
    нет; 'B' п. 4 оговорки о выбытии не содержит: малый баланс объекта группы I на конец периода вычитается (тогда по п. 1 баланс уже 0). Пример:
    баланс 1 000 000 (меньше 1 297 500), объект выбыл: А 0, Б 1 000 000. Иное значение: ValueError.
    НК ст. 282 п. 5 (st_0282.txt:7-9): недропользователь, добывающий твёрдые полезные ископаемые (tpi_subsoil_user), в периоде завершения ликвидации
    последствий разработки всех месторождений по контракту (liquidation_completed) вычитает весь баланс, но не более 150 000 МРП на последнее число периода
    (150 000 x 4 325 = 648 750 000). Нет СГД или убыток по этому контракту (contract_no_income_or_loss): вычет по нему 0, он производится по другому
    контракту недропользователя (вызывающий относит сумму туда). Вне периода завершения ликвидации у недропользователя действует только п. 4.
    Пример: баланс 700 000 000, ликвидация завершена: 648 750 000."""
    if reading_282 not in ('A', 'B'):
        raise ValueError(f"reading_282={reading_282!r}: допустимо 'A' или 'B' (развилка Р3.9-A56)")
    if reading_282_p1 not in ('A', 'B'):
        raise ValueError(f"reading_282_p1={reading_282_p1!r}: допустимо 'A' или 'B' (развилка Р3.9-К282)")
    if disposed_group1 and not gratuitous and reading_282_p1 == 'A':          # ст. 282 п. 1 (вариант А Р3.9-К282)
        return 0.0
    if tpi_subsoil_user and liquidation_completed and not gratuitous:   # ст. 282 п. 5
        if contract_no_income_or_loss:
            return 0.0
        return min(max(balance, 0.0), SUBSOIL_CAP_MRP * mrp)
    if gratuitous and reading_282 == 'A':
        return 0.0
    return balance if balance < SMALL_BALANCE_MRP * mrp else 0.0


def disposal_result_group1(disposal_value_: float, balance_start: float, subsequent: float = 0.0) -> float:
    """НК ст. 244 п. 1: результат выбытия объекта группы I = стоимость выбывшего - баланс на начало - последующие расходы (может быть убытком)."""
    return disposal_value_ - balance_start - subsequent


def deduct_remaining_on_disposal(balance_end_value: float, gratuitous: bool = False, group: str = 'I', all_group_assets: bool = False) -> float:
    """НК ст. 282 п. 1-3: при выбытии (кроме безвозмездной передачи) стоимостный баланс объекта группы I на конец периода признаётся результатом выбытия и корректируется
    до нуля (сумма корректировки к вычету не относится); при безвозмездной передаче корректируется до нуля без вычета. П. 2: при выбытии всех фиксированных
    активов группы II, III или IV (кроме безвозмездной передачи) стоимостный баланс группы на конец периода подлежит вычету. Пример: проданы все машины
    группы II, баланс 3 000 000 тг: вычет 3 000 000 (КПН меньше на 600 000)."""
    if group != 'I' and all_group_assets and not gratuitous:
        return max(balance_end_value, 0.0)
    return 0.0


def subsequent_costs_choice(amount: float, choice: str) -> tuple:
    """НК ст. 281 п. 3: по выбору налогоплательщика последующие расходы относятся на вычеты (deduct) или на увеличение стоимостного баланса (balance).
    Возвращает (вычет, прирост баланса)."""
    if choice == 'deduct':
        return amount, 0.0
    if choice == 'balance':
        return 0.0, amount
    raise ValueError(choice)


def is_fixed_asset(accounted_as_ppe_investment_intangible_biological: bool = True, life_years: float = 2.0, used_for_income: bool = True,
                   fully_deducted_before: bool = False, preference_object_in_control_period: bool = False,
                   indefinite_life_intangible: bool = False, public_use_structure: bool = False,
                   subsoil_pre_production: bool = False, lessee_leased_asset: bool = False,
                   concession: bool = False, trust_management: bool = False, leasehold_improvement_long_term: bool = False,
                   lessor_non_leasing: bool = False, no_accounting_depreciation: bool = False,
                   fair_value_exception: bool = False, concession_object: bool = False) -> bool:
    """НК ст. 275 п. 1 пп. 1): ОС, инвестиции в недвижимость, НМА, биологические активы, «предназначенные для использования в деятельности,
    направленной на получение дохода» (used_for_income проверяется и для учтённых активов). Иные активы только по пп. 2) (концессия), 3)
    (доверительное управление), 4) (улучшения арендованного, признанные долгосрочным активом), 5) (у арендодателя, кроме лизинга); срок службы
    более года (life_years) сам ФА не делает: такие активы неамортизируемые, ст. 250 п. 2 пп. 4). Не относятся (п. 2): стоимость полностью отнесена
    на вычеты ранее, объекты преференций в контрольном периоде, НМА с неопределённым сроком, сооружения общего пользования, актив недропользователя
    до добычи, у арендатора активы в аренде (кроме объектов концессии, пп. 3)); пп. 2): активы, по которым в бухучёте амортизация не начисляется
    (no_accounting_depreciation), кроме пп. 2), 4) п. 1, биологических активов и инвестиционной недвижимости по справедливой стоимости
    (fair_value_exception). Пример: земельный участок 50 000 000 тг, учтённый как ОС: не ФА."""
    if any([fully_deducted_before, preference_object_in_control_period, indefinite_life_intangible, public_use_structure,
            subsoil_pre_production]):
        return False
    if lessee_leased_asset and not concession_object:
        return False
    if no_accounting_depreciation and not (fair_value_exception or concession or leasehold_improvement_long_term):
        return False
    if concession or trust_management or leasehold_improvement_long_term or lessor_non_leasing:
        return True
    return accounted_as_ppe_investment_intangible_biological and used_for_income


# --- М-1 часть 30 (исполнитель 1): обязательный список аудитора 5, варианты с «неизвестно» через by_cases3 (nk/core/tri.py). ---
# Признак (bool) не задан (None или UNKNOWN): перебираются оба значения. Сумма, предел, год, вид: None значит то же, что в основной функции
# («предела нет», «основания нет», «не проверяется»), неизвестное значение передаётся как UNKNOWN (так стоит по умолчанию) и перебирается по
# крайним значениям. Исход известен, только если он один при всех доопределениях.
from nk.core.tri import UNKNOWN  # noqa: E402

_TF = (True, False)
FIXED_ASSET_FACTS = ('accounted_as_ppe_investment_intangible_biological', 'used_for_income', 'fully_deducted_before', 'preference_object_in_control_period',
                     'indefinite_life_intangible', 'public_use_structure', 'subsoil_pre_production', 'lessee_leased_asset', 'concession',
                     'trust_management', 'leasehold_improvement_long_term', 'lessor_non_leasing', 'no_accounting_depreciation', 'fair_value_exception',
                     'concession_object')


def small_balance_deduction_3vl(balance, mrp: int = 4325, gratuitous=None, reading_282: str = 'A'):
    """Вариант small_balance_deduction с «неизвестно»: НК ст. 282 п. 3-4, развилка Р3.9-A56. В основной функции передача по умолчанию не безвозмездная.
    Здесь признак не подставляется: в варианте А вычет малого баланса известен, только если он 0 при любом ответе (баланс не меньше 300 МРП или 0);
    в варианте Б признак на результат не влияет."""
    from nk.core.tri import UNKNOWN, by_cases3
    if balance is None or balance is UNKNOWN:
        return UNKNOWN
    return by_cases3(small_balance_deduction, {'gratuitous': _TF}, balance=balance, mrp=mrp, gratuitous=gratuitous, reading_282=reading_282)


def deduct_remaining_on_disposal_3vl(balance_end_value, gratuitous=None, group=None, all_group_assets=None):
    """Вариант deduct_remaining_on_disposal с «неизвестно»: НК ст. 282 п. 1-3. В основной функции по умолчанию передача не безвозмездная, группа I, выбыли
    не все активы группы (вычета нет). Здесь три факта не подставляются (группа перебирается: I и II как представитель групп II-IV): вычет известен,
    только если он один при всех значениях незаданных (группа I, безвозмездная передача, выбыли не все активы, баланс не больше нуля: 0)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if balance_end_value is None or balance_end_value is UNKNOWN:
        return UNKNOWN
    return by_cases3(deduct_remaining_on_disposal, {'gratuitous': _TF, 'group': ('I', 'II'), 'all_group_assets': _TF}, balance_end_value=balance_end_value,
                     gratuitous=gratuitous, group=group, all_group_assets=all_group_assets)


def is_fixed_asset_3vl(life_years: float = 2.0, **facts):
    """Вариант is_fixed_asset с «неизвестно»: НК ст. 275 п. 1, ст. 276. В основной функции 15 признаков имеют значение по умолчанию (учтён как основное
    средство и используется для дохода: «да», все исключения ст. 276 и особые случаи п. 1 пп. 2)-5): «нет»). Здесь ни один не подставляется: признаки из
    FIXED_ASSET_FACTS передаются по имени, незаданный (None, UNKNOWN или отсутствует) перебирается. Ответ известен, только если он один при всех
    значениях незаданных (например, стоимость полностью отнесена на вычеты ранее: False при любом остальном)."""
    from nk.core.tri import by_cases3
    extra = set(facts) - set(FIXED_ASSET_FACTS)
    if extra:
        raise TypeError(f'неизвестные признаки: {sorted(extra)}')
    return by_cases3(is_fixed_asset, {k: _TF for k in FIXED_ASSET_FACTS}, life_years=life_years, **{k: facts.get(k) for k in FIXED_ASSET_FACTS})
