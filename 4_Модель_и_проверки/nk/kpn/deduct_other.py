"""КПН: прочие вычеты и ограничения (НК ст. 268-274, 283-288)."""
from typing import Optional


def landfill_fund_deduction(deposit_paid: float, costs_total: float, costs_from_fund: float) -> float:
    """НК ст. 268: вычитаются отчисления на специальный депозитный счёт (п. 1) и фактические расходы на ликвидацию полигона (п. 2), кроме расходов за счёт
    средств ликвидационного фонда."""
    return deposit_paid + max(costs_total - costs_from_fund, 0.0)


def rnd_deduction(costs: float, documents: bool = True, fixed_asset_part: float = 0.0, science_notification: Optional[bool] = None) -> float:
    """НК ст. 269 п. 1: расходы на НИОКР (кроме приобретения, установки фиксированных активов и других расходов капитального характера) относятся на вычеты
    «при наличии уведомлений уполномоченного органа в области науки» (science_notification, ч. 1) и при основании ч. 2: отчёт и подтверждающие документы
    либо исполненное техническое задание и акты приёмки (documents). Наличие уведомления по умолчанию не подставляется: не задано: ValueError
    (факт не установлен: rnd_deduction_3vl). Пример: расходы 100, из них капитальных 30, уведомление и документы есть: 70; уведомления нет: 0."""
    if science_notification is None:
        raise ValueError('ст. 269 п. 1: укажите science_notification (есть ли уведомление уполномоченного органа в области науки)')
    return max(costs - fixed_asset_part, 0.0) if (documents and science_notification) else 0.0


IP_SELLERS_269 = ('university', 'science_org', 'autonomous_education_org', 'startup')   # НК ст. 269 п. 2 ч. 1: у кого приобретено право
IP_CONTRACTS_269 = ('license', 'assignment')                                              # лицензионный договор или договор уступки исключительного права


def ip_rights_deduction(cost: float, seller_kind: str, contract_kind: str, contract_registered: bool, for_commercialization: bool) -> float:
    """НК ст. 269 п. 2: расходы на приобретение исключительных прав на объекты интеллектуальной собственности относятся на вычеты, если право приобретено
    «у высших учебных заведений, научных организаций, автономных организаций образования, стартап-компаний» (seller_kind из IP_SELLERS_269) «по
    лицензионному договору или договору уступки исключительного права» (contract_kind из IP_CONTRACTS_269) и расходы направлены «на их дальнейшую
    коммерциализацию» (for_commercialization, ч. 1); основание вычета: договор, «зарегистрированный уполномоченным государственным органом»
    (contract_registered, ч. 2). Все факты обязательны, по умолчанию не подставляются. Пример: право куплено у научной организации по
    зарегистрированному лицензионному договору за 5 000 000 для коммерциализации: вычет 5 000 000; договор не зарегистрирован или продавец иной: 0
    (по ст. 269 п. 2; вычет по другим статьям этой функцией не решается)."""
    ok = seller_kind in IP_SELLERS_269 and contract_kind in IP_CONTRACTS_269 and bool(contract_registered) and bool(for_commercialization)
    return max(cost, 0.0) if ok else 0.0


def science_center_financing_deduction(amount: float, at_research_university: bool, creation_notification: bool, art302_applies: bool) -> float:
    """НК ст. 269 п. 3: «Если иное не предусмотрено статьей 302 настоящего Кодекса, финансирование создания научных центров при исследовательских
    университетах относится на вычеты при наличии уведомления уполномоченного органа в области науки о создании научного центра»
    (creation_notification). art302_applies: расходы недропользователя по контрактной деятельности, которые идут по ст. 302 (вычет в пределе п. 2
    ст. 302, считается не здесь): по п. 3 ст. 269 тогда 0. Что именно «иное» ст. 302 устанавливает для научных центров, её текст не говорит (в ней
    названы научные исследования и предел 1% СГД за вычетом расходов по ст. 269; находка Н3.9-269-1): признак подаёт вызывающий, функция его не выводит. Все факты
    обязательны. Пример: 10 000 000 на создание центра при исследовательском университете, уведомление есть, ст. 302 не применяется: 10 000 000;
    уведомления нет: 0."""
    if art302_applies:
        return 0.0
    return max(amount, 0.0) if (at_research_university and creation_notification) else 0.0


def wage_deduction(wages_426: float, capitalized: float = 0.0, employer_non_income_items: float = 0.0) -> float:
    """НК ст. 270: вычитаются расходы по доходам работников (ст. 426 пп. 1)), кроме включаемых в первоначальную стоимость активов, себестоимость запасов,
    последующие расходы по фиксированным активам (они вычитаются иначе), и расходы работодателя по ст. 366 (не доход работника)."""
    return max(wages_426 - capitalized, 0.0) + employer_non_income_items


def fx_loss_deduction(negative_difference: float, positive_difference: float) -> float:
    """НК ст. 271: вычитается превышение отрицательной курсовой разницы над положительной."""
    return max(negative_difference - positive_difference, 0.0)


TAX_NON_DEDUCTIBLE = ('taxes_excluded_before_sgd', 'kpn_and_similar_abroad', 'low_tax_jurisdiction_taxes', 'windfall_tax', 'subsoil_alt_tax')   # ст. 272 п. 2


def taxes_deduction(paid: float, accrued: float, kind: Optional[str] = None) -> float:
    """НК ст. 272: вычитаются налоги и платежи, уплаченные в пределах начисленных; не вычитаются КПН и аналогичные налоги, налоги в льготных юрисдикциях,
    налог на сверхприбыль, альтернативный налог недропользования, налоги, исключаемые до определения СГД."""
    if kind in TAX_NON_DEDUCTIBLE:
        return 0.0
    return max(min(paid, accrued), 0.0)


def is_reconstruction(design_changed: bool, life_extended_years: float, characteristics_improved: bool) -> bool:
    """НК ст. 273 п. 5: реконструкция и модернизация: одновременно изменение конструкции, увеличение срока службы более чем на три года и улучшение
    технических характеристик."""
    return design_changed and life_extended_years > 3 and characteristics_improved


def subsequent_expense_deduction(amount: float, in_fixed_assets_group: bool = False, capitalized_nondepreciable: bool = False,
                                 under_construction: bool = False) -> float:
    """НК ст. 273 п. 3: последующие расходы вычитаются в периоде затрат, кроме расходов по фиксированным активам групп (ст. 281) и по активам, не подлежащим
    амортизации, включаемым в стоимость. Для объектов незавершённого строительства (п. 2) ст. 273 не применяется."""
    if in_fixed_assets_group or capitalized_nondepreciable or under_construction:
        return 0.0
    return amount


def preferences_available(astana_hub: bool = False, mfc: bool = False, excise_alcohol_tobacco: bool = False,
                          special_regime: bool = False, legal_entity_kz: bool = True) -> bool:
    """НК ст. 283 п. 1: инвестиционные налоговые преференции вправе применять ЮЛ РК, кроме участников «Астана Хаб» и МФЦА, производителей спирта,
    алкоголя, табака, применяющих спецрежимы."""
    return legal_entity_kz and not any([astana_hub, mfc, excise_alcohol_tobacco, special_regime])


PREFERENCE_CLASSES = ('building', 'structure', 'machine', 'equipment', 'software')   # ст. 283 п. 3: классификатор основных фондов


def preference_object_eligible(asset_class: str, recognized_in_accounts: bool = True, lessor_non_leasing: bool = False, concessionaire: bool = False,
                               in_kz: bool = True, intangible_machine_equipment: bool = False, used_for_income: bool = True,
                               subsoil_contract: bool = False, priority_investment_project: bool = False, sez_priority_activity: bool = False, subsoil_only_groundwater: bool = False) -> bool:
    """НК ст. 283 п. 3 (пп. 4): контракт на добычу подземных вод у лица, являющегося недропользователем исключительно из-за этого права, объект не снимает, subsoil_only_groundwater): объекты преференций только здания, сооружения, машины, оборудование, программное обеспечение (asset_class), и в течение контрольного
    периода одновременно: пп. 1) учтены как ОС, инвестиционная недвижимость, НМА, либо переданы арендодателем (кроме лизинга), либо получены концессионером;
    пп. 2) находятся в РК (не применяется к НМА, машинам и оборудованию: intangible_machine_equipment); пп. 3) используются для получения дохода; пп. 4) не по
    контрактам на недропользование; пп. 5) не в инвестиционном приоритетном проекте и соглашении об инвестициях; пп. 6) не в приоритетной деятельности участника СЭЗ."""
    if asset_class not in PREFERENCE_CLASSES:
        return False
    if not (recognized_in_accounts or lessor_non_leasing or concessionaire):
        return False
    if not (in_kz or intangible_machine_equipment or asset_class in ('machine', 'equipment', 'software')):
        return False
    return used_for_income and not ((subsoil_contract and not subsoil_only_groundwater) or priority_investment_project or sez_priority_activity)


CONTROL_PERIOD_MIN = 3   # ст. 283 п. 6: контрольный период не менее трёх налоговых периодов после периода признания


def control_period_end(recognition_year: int, periods: int = CONTROL_PERIOD_MIN) -> int:
    """НК ст. 283 п. 6: контрольный период не менее трёх налоговых периодов после периода признания объекта преференций (periods не меньше 3).
    Возвращает последний год контрольного периода. Пример: признан в 2026: не раньше 2029."""
    return recognition_year + max(periods, CONTROL_PERIOD_MIN)


def preference_deduction(initial_cost: float, method: str = 'after', costs_to_recognition: float = 0.0) -> float:
    """НК ст. 284 п. 2-3: метод вычета после признания объекта: вычет первоначальной стоимости в периоде признания; до признания: вычет затрат, включаемых
    в первоначальную стоимость, в периоде их осуществления (costs_to_recognition)."""
    if method == 'after':
        return initial_cost
    if method == 'before':
        return costs_to_recognition
    raise ValueError(method)


def preference_cancellation(deducted_by_period: dict, violation: bool = True, violation_year: int | None = None, recognition_year: int | None = None,
                            control_periods: int = CONTROL_PERIOD_MIN) -> dict:
    """НК ст. 285 п. 1: преференции аннулируются с даты начала применения: вычеты за каждый период, в котором применялись, уменьшаются на сумму преференций.
    Ст. 283 п. 6: нарушение учитывается только в контрольном периоде (не менее трёх налоговых периодов после периода признания): если заданы
    violation_year и recognition_year и нарушение позже конца контрольного периода, аннулирования нет."""
    if violation_year is not None and recognition_year is not None and violation_year > control_period_end(recognition_year, control_periods):
        return {}
    return {k: -v for k, v in deducted_by_period.items()} if violation else {}


NON_DEDUCTIBLE_KINDS = {
    'no_income_purpose': 'ст. 286 пп. 1)', 'fictitious': 'ст. 286 пп. 2)', 'budget_penalty': 'ст. 286 пп. 3)', 'over_norm': 'ст. 286 пп. 4)',
    'overpaid_taxes': 'ст. 286 пп. 5)', 'gratuitous_transfer': 'ст. 286 пп. 6)', 'vat_excess_credit': 'ст. 286 пп. 7)', 'reserve_fund': 'ст. 286 пп. 8)',
    'inventory_in_enterprise_sale': 'ст. 286 пп. 9)', 'costs_in_nondepreciable_cost': 'ст. 286 пп. 10)', 'leased_out_assets_book': 'ст. 286 пп. 11)',
    'nonprofit_exempt_income': 'ст. 286 пп. 12)', 'ip_vat_payer_registration': 'ст. 286 пп. 13)', 'ship_charter_income': 'ст. 286 пп. 14)',
    'national_film_income': 'ст. 286 пп. 15)', 'simplified_supplier': 'ст. 286 пп. 16)', 'subsidized_costs': 'ст. 286 пп. 17)',
}


def non_deductible(kind: str, amount: float, limit: Optional[float] = None, public_procurement: bool = False, reserve_per_268_301_323: bool = False, year: int = 2026) -> float:
    """НК ст. 286 (пп. 15) действует до 01.01.2028, пп. 17) до 01.01.2029 по ст. 848 п. 2 пп. 2), 3): после этих лет год year даёт 0): сумма, которая не вычитается. Виды в NON_DEDUCTIBLE_KINDS: 'no_income_purpose', 'fictitious', 'budget_penalty', 'over_norm' (превышение
    нормы, limit норма), 'overpaid_taxes', 'gratuitous_transfer', 'vat_excess_credit', 'reserve_fund', 'inventory_in_enterprise_sale', 'costs_in_nondepreciable_cost',
    'leased_out_assets_book', 'nonprofit_exempt_income', 'ip_vat_payer_registration', 'ship_charter_income', 'national_film_income', 'simplified_supplier',
    'subsidized_costs'. Пп. 3): исключение для неустоек, подлежащих внесению в бюджет по договорам о государственных закупках (public_procurement=True: вычет по
    ст. 258 п. 3; пример: пеня 500 000 тг: КПН меньше на 100 000). Пп. 8): исключение для вычетов по ст. 268, 301, 323 (reserve_per_268_301_323=True, см.
    `landfill_fund_deduction`)."""
    if kind not in NON_DEDUCTIBLE_KINDS:
        raise KeyError(kind)
    from nk.core.sunset import sunset_active
    if (kind == 'national_film_income' and not sunset_active('286/15', year)) or (kind == 'subsidized_costs' and not sunset_active('286/17', year)):
        return 0.0
    if kind == 'over_norm':
        return max(amount - (limit or 0.0), 0.0)
    if kind == 'budget_penalty' and public_procurement:
        return 0.0
    if kind == 'reserve_fund' and reserve_per_268_301_323:
        return 0.0
    return amount


def exclusion_of_prior_expenses(amounts: dict) -> float:
    """НК ст. 287: исключаются из ранее учтённых затрат расходы по операциям без фактического исполнения, с бездействующим налогоплательщиком, по счетам-фактурам, признанным
    судом недействительными, по недействительным сделкам. Возвращает общую сумму исключения."""
    return sum(amounts.values())


def deduction_adjustment(previously_recognized: float, change: float) -> float:
    """НК ст. 288: корректировка вычетов: увеличение или уменьшение в пределах ранее признанного вычета (возврат товаров, изменение условий или цены, скидки)."""
    return change if change >= 0 else max(change, -previously_recognized)


# М-1 часть 28 (исполнитель 1, 10.12.2026): варианты с «неизвестно» (nk/core/tri.py). Существенный факт не задан: UNKNOWN, а не значение по умолчанию.
def _unk3(x) -> bool:
    from nk.core.tri import UNKNOWN
    return x is UNKNOWN or x is None


def rnd_deduction_3vl(costs, science_notification=None, documents=None, fixed_asset_part=0.0):
    """Вариант rnd_deduction с «неизвестно»: НК ст. 269 п. 1. Расходы на НИОКР (кроме приобретения и установки фиксированных активов) относятся на вычеты
    «при наличии уведомлений уполномоченного органа в области науки» (science_notification) И при основании: отчёт и подтверждающие документы или исполненное
    техническое задание и акты (documents). Основная функция требует задать уведомление явно (иначе ValueError), здесь незаданный факт даёт UNKNOWN. Установленное отсутствие любого
    из двух условий: 0; иначе не задано: UNKNOWN; сумма к вычету нулевая: 0 при любом исходе. costs не задан: UNKNOWN."""
    from nk.core.tri import UNKNOWN, and3
    if _unk3(costs):
        return UNKNOWN
    value = max(costs - fixed_asset_part, 0.0)
    cond = and3(science_notification, documents)
    if cond is True:
        return value
    if cond is False or value == 0.0:
        return 0.0
    return UNKNOWN


def preferences_available_3vl(legal_entity_kz=None, astana_hub=None, mfc=None, excise_alcohol_tobacco=None, special_regime=None):
    """Вариант preferences_available с «неизвестно»: НК ст. 283 п. 1. Право на преференции у юридических лиц РК, кроме участников «Астана Хаб» (пп. 1)),
    МФЦА (пп. 2)), производителей и продавцов спирта, алкоголя, табака (пп. 3)), применяющих спецрежим раздела 16 (пп. 4)). Старая функция считает
    по умолчанию, что лицо ЮЛ РК и ни одного исключения нет. Здесь: установленное исключение или «не ЮЛ РК»: False; все факты заданы и отрицательны: True;
    иначе UNKNOWN."""
    from nk.core.tri import and3, or3, UNKNOWN
    excl = or3(astana_hub, mfc, excise_alcohol_tobacco, special_regime)
    return and3(legal_entity_kz, UNKNOWN if excl is UNKNOWN else (not excl))


def preference_object_eligible_3vl(asset_class, recognized_in_accounts=None, lessor_non_leasing=None, concessionaire=None, in_kz=None,
                                   used_for_income=None, subsoil_contract=None, subsoil_only_groundwater=None, priority_investment_project=None,
                                   sez_priority_activity=None):
    """Вариант preference_object_eligible с «неизвестно»: НК ст. 283 п. 3. Объект преференций: класс из классификатора (здания, сооружения, машины,
    оборудование, программы; иной класс: False; класс не задан: UNKNOWN) И пп. 1) учтён как ОС (или у арендодателя не по лизингу, или у концессионера)
    И пп. 2) находится в РК (кроме машин, оборудования, программ) И пп. 3) используется для получения дохода И пп. 4) не по контракту на недропользование
    (кроме лица, недропользователя только по подземным водам) И пп. 5) не в инвестиционном приоритетном проекте И пп. 6) не в приоритетной деятельности СЭЗ.
    Старая функция по умолчанию считает учёт, нахождение в РК и использование для дохода выполненными. Установленное нарушение любого условия: False.
    Е4-17: альтернативы пп. 1) (передано арендодателем не по лизингу, получено концессионером) и исключение пп. 4) (недропользователь только из-за права
    на добычу подземных вод) тоже не подставляются: не учтён в бухучёте и про аренду, концессию не известно: UNKNOWN; контракт на недропользование есть,
    а про подземные воды не известно: UNKNOWN."""
    from nk.core.tri import and3, or3, UNKNOWN

    def neg(x):
        return UNKNOWN if _unk3(x) else (not x)

    if _unk3(asset_class):
        cls_ok = UNKNOWN
    else:
        cls_ok = asset_class in PREFERENCE_CLASSES
    accounted = or3(recognized_in_accounts, lessor_non_leasing, concessionaire)
    located = True if asset_class in ('machine', 'equipment', 'software') else in_kz
    subsoil_bad = and3(UNKNOWN if _unk3(subsoil_contract) else bool(subsoil_contract), neg(subsoil_only_groundwater))
    return and3(cls_ok, accounted, located, used_for_income, neg(subsoil_bad), neg(priority_investment_project), neg(sez_priority_activity))


# --- М-1 часть 30 (исполнитель 1): обязательный список аудитора 5, варианты с «неизвестно» через by_cases3 (nk/core/tri.py). ---
# Признак (bool) не задан (None или UNKNOWN): перебираются оба значения. Сумма, предел, год, вид: None значит то же, что в основной функции
# («предела нет», «основания нет», «не проверяется»), неизвестное значение передаётся как UNKNOWN (так стоит по умолчанию) и перебирается по
# крайним значениям. Исход известен, только если он один при всех доопределениях.
from nk.core.tri import UNKNOWN  # noqa: E402

_TF = (True, False)


def taxes_deduction_3vl(paid, accrued, kind=UNKNOWN):
    """Вариант taxes_deduction с «неизвестно»: НК ст. 272. В основной функции вид налога по умолчанию None: налог не из перечня п. 2, вычитается. Здесь
    kind=None значит то же, а неизвестный вид (UNKNOWN или не задан) перебирается (обычный налог и налог из перечня TAX_NON_DEDUCTIBLE): вычет известен,
    только если он нулевой при любом виде."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk3(paid) or _unk3(accrued):
        return UNKNOWN
    unknown = kind is UNKNOWN
    return by_cases3(taxes_deduction, {'kind': (None, TAX_NON_DEDUCTIBLE[0])} if unknown else {}, paid=paid, accrued=accrued, kind=kind)


def subsequent_expense_deduction_3vl(amount, in_fixed_assets_group=None, capitalized_nondepreciable=None, under_construction=None):
    """Вариант subsequent_expense_deduction с «неизвестно»: НК ст. 273 п. 2-3. В основной функции по умолчанию расходы не по фиксированным активам групп,
    не включаются в стоимость неамортизируемого актива и объект не в незавершённом строительстве. Здесь признаки не подставляются: один установленный
    «да» или нулевая сумма дают 0, все три «нет»: сумма, иначе UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk3(amount):
        return UNKNOWN
    return by_cases3(subsequent_expense_deduction, {'in_fixed_assets_group': _TF, 'capitalized_nondepreciable': _TF, 'under_construction': _TF},
                     amount=amount, in_fixed_assets_group=in_fixed_assets_group, capitalized_nondepreciable=capitalized_nondepreciable,
                     under_construction=under_construction)


def preference_cancellation_3vl(deducted_by_period: dict, violation=None, violation_year=UNKNOWN, recognition_year=UNKNOWN,
                                control_periods: int = CONTROL_PERIOD_MIN):
    """Вариант preference_cancellation с «неизвестно»: НК ст. 285 п. 1, ст. 283 п. 6. В основной функции нарушение по умолчанию есть, а годы нарушения и
    признания None: аннулирование без проверки контрольного периода. Здесь violation не подставляется; год, равный None, значит то же, что в основной
    функции («не проверяется»), а неизвестный год (UNKNOWN или не задан) перебирается по двум случаям: нарушение в контрольном периоде и после него.
    Исход известен, только если он один (нарушения нет: {}; преференции не применялись: {})."""
    from nk.core.tri import UNKNOWN, by_cases3
    if deducted_by_period is None or deducted_by_period is UNKNOWN:
        return UNKNOWN
    vy_unk = violation_year is UNKNOWN
    ry_unk = recognition_year is UNKNOWN
    span = max(control_periods, CONTROL_PERIOD_MIN) + 1
    cases = {'violation': _TF}
    if vy_unk and ry_unk:
        violation_year, recognition_year = UNKNOWN, 2026
        cases['violation_year'] = (2026, 2026 + span)
    elif vy_unk:
        violation_year = UNKNOWN
        if recognition_year is not None:
            cases['violation_year'] = (recognition_year, recognition_year + span)
        else:
            cases['violation_year'] = (2026,)                                  # год признания «не проверяется»: год нарушения на исход не влияет
    elif ry_unk:
        recognition_year = UNKNOWN
        cases['recognition_year'] = (violation_year, violation_year - span) if violation_year is not None else (2026,)

    def frozen(**kw):
        return tuple(sorted(preference_cancellation(**kw).items()))
    r = by_cases3(frozen, cases, deducted_by_period=deducted_by_period, violation=violation, violation_year=violation_year,
                  recognition_year=recognition_year, control_periods=control_periods)
    return r if r is UNKNOWN else dict(r)


def non_deductible_3vl(kind: str, amount, limit=UNKNOWN, public_procurement=None, reserve_per_268_301_323=None, year: int = 2026):
    """Вариант non_deductible с «неизвестно»: НК ст. 286 пп. 3), 4), 8). В основной функции по умолчанию нормы нет (limit None: не вычитается вся сумма
    вида 'over_norm'), неустойка не по договору о государственных закупках, резервный фонд не по ст. 268, 301, 323. Здесь признаки не подставляются;
    limit=None значит то же, что в основной функции, неизвестная норма (UNKNOWN или не задана) перебирается (нормы нет и норма без ограничения). Для видов,
    где эти факты не участвуют, результат основной функции."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk3(amount):
        return UNKNOWN
    unknown = limit is UNKNOWN
    cases = {'public_procurement': _TF, 'reserve_per_268_301_323': _TF}
    if unknown:
        cases['limit'] = (None, float('inf'))
    return by_cases3(non_deductible, cases, kind=kind, amount=amount, limit=limit, public_procurement=public_procurement,
                     reserve_per_268_301_323=reserve_per_268_301_323, year=year)
