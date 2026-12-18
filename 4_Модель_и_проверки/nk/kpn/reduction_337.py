"""КПН: уменьшение налогооблагаемого дохода (НК ст. 337), некоммерческие организации и организации лиц с инвалидностью (ст. 328-331)."""
from nk.ipn.params import Params

P = Params()
CHARITY_MONITORED = 0.03          # ст. 337 п. 1 пп. 1)
CHARITY_OTHER = 0.04              # пп. 2)
TRAINING_PER_WORKER_MRP = 120     # пп. 4)
RND_MULTIPLIER = 2.0              # пп. 6): 200% от расходов, отнесённых на вычеты по ст. 269
DISABLED_WAGE_MULTIPLIER = 2.0    # пп. 3): 2-кратный размер расходов на оплату труда лиц с инвалидностью
LEASE_SHARE = 0.5                 # п. 2 пп. 1): 50% вознаграждения по лизингу, не более 50% налогооблагаемого дохода
HOLD_YEARS = 3                    # п. 2 пп. 7), 8): владение более трёх лет
SUBSOIL_MAX_SHARE = 0.5
DISABLED_COUNT_READINGS = ('A', 'B', 'C')   # Р3.9-331-1: среднегодовая, наименьшая, на конец периода
SUNSET_READINGS = ('A', 'B')                 # развилка Р-18 (ст. 848 п. 2)
CODE_IN_FORCE_YEAR = 2026                    # ст. 848 п. 1: кодекс вводится в действие с 1 января 2026 года
GOV_EMISSION_KINDS = (None, 'mof', 'other')  # ст. 337 п. 2 ч. 2-3: не государственная, ГЦБ Минфина, иная государственная эмиссионная бумага


def charity(actual: float, taxable_income: float, monitored: bool = False, horizontal_monitoring: bool = False) -> float:
    """НК ст. 337 п. 1 пп. 1), 2): благотворительность и безвозмездно переданное имущество НКО и организациям социальной сферы: не более 3% (monitored: на мониторинге крупных налогоплательщиков, кроме участников горизонтального мониторинга, ст. 3 пп. 15), 20)) или 4% налогооблагаемого дохода."""
    lim = CHARITY_MONITORED if (monitored and not horizontal_monitoring) else CHARITY_OTHER
    return max(min(actual, lim * max(taxable_income, 0.0)), 0.0)


def disabled_workers_reduction(wages_disabled: float, social_tax_on_them: float, variant: str = 'A') -> float:
    """НК ст. 337 п. 1 пп. 3): 2-кратный размер расходов на оплату труда лиц с инвалидностью и 50% исчисленного с них социального налога.
    Развилка Р3.2-6: вариант А (по умолчанию): 2 x расходов сверх обычного вычета ст. 242; вариант Б: 2-кратный размер включает обычный вычет, сверх него 1 x расходов.
    Пример: расходы 1 000, СН 100: А 2 050, Б 1 050."""
    if variant not in ('A', 'B'):
        raise ValueError(variant)
    return (DISABLED_WAGE_MULTIPLIER if variant == 'A' else DISABLED_WAGE_MULTIPLIER - 1) * wages_disabled + 0.5 * social_tax_on_them


def training_reduction(costs_per_worker: float, mrp: int = 4325, first_time: bool = True, in_social_registry: bool = True,
                       status_months: int = 12) -> float:
    """НК ст. 337 п. 1 пп. 4): субъекты социального предпринимательства, включённые в реестр (in_social_registry): расходы на обучение определённых категорий работников на
    одного работника не более 120 МРП за период; однократно по работнику. Ч. 3: при изменении статуса работника уменьшение исходя из удельного веса месяцев в налоговом периоде,
    когда работник соответствовал статусу (status_months из 12). Пример: расходы 500 МРП, статус 6 месяцев: 120 МРП x 6/12 = 60 МРП."""
    if not first_time or not in_social_registry:
        return 0.0
    return min(costs_per_worker, TRAINING_PER_WORKER_MRP * mrp) * status_months / 12


def rnd_reduction(deducted_rnd_269: float) -> float:
    """НК ст. 337 п. 1 пп. 6): 200% от суммы расходов на НИОКР и приобретение исключительных прав, отнесённых на вычеты по ст. 269."""
    return RND_MULTIPLIER * deducted_rnd_269


def lease_reduction(lease_remuneration: float, taxable_before_reduction: float) -> float:
    """НК ст. 337 п. 2 пп. 1): 50% вознаграждения по договору лизинга (кроме неустоек), но не более 50% налогооблагаемого дохода до уменьшения."""
    return min(LEASE_SHARE * lease_remuneration, LEASE_SHARE * max(taxable_before_reduction, 0.0))


def securities_gain_reduction(gain: float, kind: str, hold_years: float = 0.0, issuer_subsoil: bool = False, subsoil_share: float = 0.0,
                              listed_open_trading: bool = True, gov_emission: str | None = None, until_2031: bool = True, year: int = 2026,
                              listed_on_sale_day: bool = True, rk_exchange: bool = True, prior_owner_hold_years: float = 0.0,
                              issuer_water_only: bool = False, seller_preferential_resident: bool = False) -> float:
    """НК ст. 337 п. 2 пп. 5)-8): доходы от прироста стоимости: ценные бумаги в официальном списке биржи РК при открытых торгах (kind 'listed'); агентские облигации ('agency');
    акции и доли резидента: владение более 3 лет, эмитент не недропользователь, имущество недропользователей не более 50% ('shares'); долговые бумаги резидента: те же условия ('debt').
    Вознаграждение: 'listed_remuneration' (пп. 2): бумаги из официального списка), 'holding_remuneration' (пп. 4): бумаги национального управляющего
    холдинга, до 01.01.2031: until_2031). Ч. 2-3 п. 2: пп. 2) и 5) не применяются к государственным эмиссионным ценным бумагам (gov_emission='other': 0), а по бумагам
    Минфина применяются в размере 50% дохода (gov_emission='mof'). Пример: прирост по ГЦБ Минфина 1 000 000: уменьшение 500 000.
    gov_emission: None (не государственная), 'mof', 'other'; иное значение: ValueError.
    Условия по тексту (sources/nk/st_0337.txt): пп. 5) (строка 54) бумага «находящихся на день реализации в официальных списках» (listed_on_sale_day) биржи,
    «функционирующей на территории Республики Казахстан» (rk_exchange); пп. 7) ч. 2 (строка 60) срок владения совокупно со сроком прежних собственников при
    получении акций в результате их реорганизации (prior_owner_hold_years: срок прежних собственников, 0 без реорганизации); пп. 7), 8) (строки 63, 69)
    недропользователем не признаётся лицо с правом только на подземные воды и (или) общераспространённые полезные ископаемые для собственных нужд
    (issuer_water_only); пп. 8) (строка 65) кроме доходов резидента государства с льготным налогообложением (seller_preferential_resident).
    Виды 'holding_securities' (пп. 9), строка 73: прирост по бумагам национального управляющего холдинга, до 01.01.2031) и 'hub_shares' (пп. 10), строка 76:
    акции и доли участника «Астана Хаб», до 01.01.2029): без условия о сроке владения."""
    if gov_emission not in GOV_EMISSION_KINDS:
        raise ValueError(f'gov_emission={gov_emission!r}: допустимо {GOV_EMISSION_KINDS}')
    if kind == 'holding_securities':     # пп. 9), ст. 848 п. 2 пп. 5)
        return gain if sunset_active_core('337/2/9', year) else 0.0
    if kind == 'hub_shares':             # пп. 10), ст. 848 п. 2 пп. 3)
        return gain if sunset_active_core('337/2/10', year) else 0.0
    if issuer_water_only:                # пп. 7) ч. 3, пп. 8) ч. 2: такой недропользователь недропользователем не признаётся
        issuer_subsoil = False
    if kind in ('listed', 'listed_remuneration'):
        if gov_emission == 'other':
            return 0.0
        if not rk_exchange or (kind == 'listed' and not listed_on_sale_day):   # пп. 5): биржа РК, официальный список на день реализации
            return 0.0
        base = gain if listed_open_trading else 0.0
        if gov_emission == 'mof':   # ч. 3 п. 2 до 01.01.2031 (ст. 848 п. 2 пп. 5)); с 2031 к ГЦБ пп. 2), 5) не применяются (ч. 2)
            return base * 0.5 if sunset_active('part3', year) else 0.0
        return base
    if kind == 'holding_remuneration':
        return gain if until_2031 and sunset_active_core('337/2/4', year) else 0.0
    if kind == 'agency':
        return gain
    if kind in ('shares', 'debt'):
        if kind == 'debt' and seller_preferential_resident:     # пп. 8): кроме доходов резидента государства с льготным налогообложением
            return 0.0
        if kind == 'shares':             # пп. 7) ч. 2: срок совокупно со сроком прежних собственников при реорганизации
            hold_years = hold_years + max(prior_owner_hold_years, 0.0)
        ok = hold_years > HOLD_YEARS and not issuer_subsoil and subsoil_share <= SUBSOIL_MAX_SHARE
        return gain if ok else 0.0
    raise ValueError(kind)


def total_reduction(parts: list) -> float:
    """НК ст. 337 п. 1-2: общее уменьшение налогооблагаемого дохода = сумма применимых видов (каждый вид по своим пределам)."""
    return sum(parts)


# --- ст. 328-331 ---
def nonprofit_income_split(total_income: float, excluded: float, public_interest: bool = True, no_profit_purpose: bool = True,
                           no_distribution: bool = True, form: str = 'fund') -> tuple[float, float]:
    """НК ст. 329 п. 1-2: НКО исключает из СГД взносы, гранты, безвозмездно полученное имущество и т. д. (excluded); остальной доход облагается в общем порядке.
    Возвращает (облагаемая часть дохода, удельный вес облагаемой части): по нему определяется доля расходов, относимых на вычеты (один из способов п. 2).
    Условия п. 1: НКО осуществляет деятельность в общественных интересах и одновременно 1) не имеет цели извлечения дохода как такового, 2) не распределяет чистый
    доход или имущество между участниками; ч. 3: при несоблюдении исключение не производится. П. 3: статью не вправе применять НКО в форме акционерного общества,
    учреждения, потребительского кооператива (form 'joint_stock', 'institution', 'consumer_coop')."""
    if not (public_interest and no_profit_purpose and no_distribution) or form in ('joint_stock', 'institution', 'consumer_coop'):
        excluded = 0.0
    taxable = max(total_income - excluded, 0.0)
    share = taxable / total_income if total_income > 0 else 0.0
    return taxable, share


def nonprofit_deductible_expenses(total_expenses: float, taxable_share: float) -> float:
    """НК ст. 329 п. 2 (первый способ): расходы, относимые на вычеты, пропорционально удельному весу облагаемых доходов в общей сумме доходов."""
    return total_expenses * taxable_share


def disabled_org_status(avg_disabled: float, avg_workers: float, disabled_wage: float, total_wage: float, prev: tuple | None = None,
                        new_org: bool = False, long_term_contract_all_period_ok: bool | None = None) -> bool:
    """НК ст. 331 п. 1: организация лиц с инвалидностью: среднегодовая численность лиц с инвалидностью не менее 51% и расходы на оплату их труда не менее 51%
    за отчётный и предшествующий налоговый период (prev: кортеж (avg_disabled, avg_workers, disabled_wage, total_wage) за предыдущий период); вновь созданные:
    за период регистрации (new_org=True, prev не нужен); долгосрочный контракт: весь срок контракта (long_term_contract_all_period_ok задаёт результат).
    Пример: в 2025 инвалидов 40%, в 2026 60%: в 2026 не организация лиц с инвалидностью.
    Без prev, не новая и без контракта: данных для вывода нет, ValueError (А-128)."""
    def ok(d, w, dw, tw):
        return w > 0 and tw > 0 and d / w >= 0.51 and dw / tw >= 0.51
    if long_term_contract_all_period_ok is not None:
        return long_term_contract_all_period_ok
    cur = ok(avg_disabled, avg_workers, disabled_wage, total_wage)
    if new_org:
        return cur
    if prev is None:
        raise ValueError('ст. 331 п. 1: нужны данные за предшествующий период (prev), либо new_org=True, либо долгосрочный контракт')
    return cur and ok(*prev)


def disabled_org_kpn_reduction(computed_kpn: float, disabled_count: int, income_share_participation: float, double_employment: bool = False,
                               income_used_for_activity: bool = True, sez_participant: bool = False, invest_holder: bool = False,
                               hub_participant: bool = False, disabled_counts: list | None = None, count_reading: str = 'A') -> float:
    """НК ст. 331 п. 2-3: при выполнении условий (90% доходов от реализации с участием лиц с инвалидностью, они не работают в других таких организациях) исчисленный КПН
    уменьшается: на 50% при численности лиц с инвалидностью от 3 до 10, на 100% при 10 и более.
    Развилка Р3.9-331-1 (ст. 331 п. 3, sources/nk/st_0331.txt строка 12: «в зависимости от численности работников, являющихся лицами с инвалидностью, в течение
    отчетного налогового периода»): disabled_counts (численность по месяцам периода) и count_reading: 'A' (по умолчанию) среднегодовая, 'B' наименьшая за период,
    'C' на конец периода. Без disabled_counts численность задаёт disabled_count (готовое число, как раньше). Пример: полгода 8, полгода 12, КПН 1 000 000:
    А 1 000 000, Б 500 000, В 1 000 000.
    НК ст. 735 п. 8 (sez_participant): участник СЭЗ не вправе применять другие положения об уменьшении КПН на 100%: уменьшение на 100% (10 и более лиц) не применяется, 0;
    уменьшение на 50% не на 100%, п. 8 его не запрещает.
    НК ст. 739 п. 5 (hub_participant): участник «Астана Хаб» не вправе применять другие положения об уменьшении КПН на 100% (как sez_participant): 100% по 10 и более лицам не применяется, 50% остаётся.
    НК ст. 736 п. 7 (invest_holder): держатель соглашения об инвестициях не вправе применять другие положения об уменьшении КПН (любое): 0."""
    if count_reading not in DISABLED_COUNT_READINGS:
        raise ValueError(f'count_reading={count_reading!r}: допустимо {DISABLED_COUNT_READINGS} (Р3.9-331-1)')
    if disabled_counts is not None:      # ст. 331 п. 3: численность «в течение отчетного налогового периода», способ счёта по Р3.9-331-1
        if len(disabled_counts) == 0:
            raise ValueError('disabled_counts: нужна численность хотя бы за один месяц периода')
        disabled_count = {'A': sum(disabled_counts) / len(disabled_counts), 'B': min(disabled_counts), 'C': disabled_counts[-1]}[count_reading]
    if invest_holder:
        return 0.0
    # ст. 331 п. 2 пп. 1): доходы направлены на деятельность организации; доходы от аренды в расчёт доли не входят (учитывать при подготовке income_share_participation)
    if income_share_participation < 0.90 or double_employment or not income_used_for_activity:
        return 0.0
    if disabled_count >= 10:
        return 0.0 if (sez_participant or hub_participant) else computed_kpn
    if disabled_count >= 3:
        return 0.5 * computed_kpn
    return 0.0


def training_nonemployee_reduction(costs: float, employed_within_3_months: bool, kept_years: float, reimbursed_by_person: float = 0.0) -> float:
    """НК ст. 337 п. 1 пп. 5): расходы на обучение лица вне трудовых отношений при договоре об обязательстве отработать не менее трёх лет; не применяется, если трудовой договор
    не заключён в течение трёх месяцев после окончания обучения или расторгнут до трёх лет. Исключение: при полном или частичном возмещении обучения физлицом
    (в налоговом периоде окончания обучения или расторжения и в следующем) положения не применяются только в размере невозмещённой им суммы расходов:
    уменьшение сохраняется на возмещённую сумму (reimbursed_by_person)."""
    if employed_within_3_months and kept_years >= 3:
        return costs
    return min(max(reimbursed_by_person, 0.0), costs)


def endowment_reduction(amount: float, recipient_is_target_capital_fund: bool, irrevocable: bool, documents: bool) -> float:
    """НК ст. 337 п. 1 пп. 7): эндаумент (целевой вклад) в размере произведённых расходов при одновременных условиях: получатель фонд целевого капитала, бессрочная и безотзывная передача,
    документы."""
    return amount if (recipient_is_target_capital_fund and irrevocable and documents) else 0.0


EXEMPT_INCOME_337 = {9: 'доход от прироста стоимости при реализации ценных бумаг национального управляющего холдинга (до 01.01.2031)', 10: 'акции участников «Астана Хаб» (до 2029)', 11: 'гуманитарная помощь через уполномоченные органы',
                     12: 'имущество республиканского госпредприятия от государства', 13: 'вознаграждение по вкладу организации устойчивости (до 2027, 2029)',
                     14: 'доход от перевозки грузов и бербоут-, тайм-чартера морским судном международного реестра', 15: 'доходы правообладателя национального фильма (до 2028)'}


def exempt_income_reduction(sub: int, amount: float, year: int = 2026, reading: str = 'A', issuer_national_holding: bool = True,
                            issuer_hub_participant: bool = True, via_authorities_for_emergency: bool = True, used_as_intended: bool = True,
                            rgp_gov_decision: bool = True, stability_org_program: bool = True, international_register: bool = True,
                            cargo_or_charter: bool = True, exclusive_right: bool = True, national_film_rk_screening: bool = True) -> float:
    """НК ст. 337 п. 2 пп. 9)-15): доходы, на которые налогооблагаемый доход уменьшается полностью. Условия подпунктов (sources/nk/st_0337.txt, строки 73-87),
    по умолчанию выполнены; не выполнено: 0:
    пп. 9) issuer_national_holding (бумаги выпущены национальным управляющим холдингом); пп. 10) issuer_hub_participant (акции, доли участника «Астана Хаб»);
    пп. 11) via_authorities_for_emergency (получено через уполномоченные органы как гуманитарная помощь, распределяемая Правительством, для предупреждения и
    ликвидации чрезвычайных ситуаций), used_as_intended (использовано по назначению); пп. 12) rgp_gov_decision (получатель республиканское государственное
    предприятие, передал государственный орган или РГП, есть решение Правительства); пп. 13) stability_org_program (получатель организация устойчивости,
    100 % голосующих акций которой у Национального Банка, вклад в рамках программы рефинансирования ипотечных займов); пп. 14) international_register
    (судно в международном судовом реестре РК), cargo_or_charter (перевозка груза, бербоут- или тайм-чартер, не перевозка пассажиров); пп. 15)
    exclusive_right (исключительное право по закону об авторском праве), national_film_rk_screening (фильм признан национальным, доход от проката и показа в
    кинозалах на территории РК). reading (Р-18, пп. 13)): 'A' или 'B', иное: ValueError."""
    if sub not in EXEMPT_INCOME_337:
        raise KeyError(sub)
    conditions = {9: issuer_national_holding, 10: issuer_hub_participant, 11: via_authorities_for_emergency and used_as_intended,
                  12: rgp_gov_decision, 13: stability_org_program, 14: international_register and cargo_or_charter,
                  15: exclusive_right and national_film_rk_screening}
    if reading not in SUNSET_READINGS:
        raise ValueError(f'reading={reading!r}: допустимо {SUNSET_READINGS} (Р-18)')
    if not conditions[sub]:
        return 0.0
    if sub == 13:                                        # развилка Р-18 (reading)
        return amount if sunset_active('sub13', year, reading) else 0.0
    key = {9: '337/2/9', 10: '337/2/10', 15: '337/2/15'}.get(sub)
    if key and not sunset_active_core(key, year):        # сроки по ст. 848 п. 2: пп. 9) до 2031, пп. 10) до 2029, пп. 15) до 2028
        return 0.0
    return amount


from nk.core.sunset import sunset_active as sunset_active_core


def sunset_active(item: str, year: int, reading: str = 'A') -> bool:
    """НК ст. 848 п. 2 (развилка Р-18): действует ли в году year норма ст. 337 п. 2. item: 'sub13' (пп. 13) ч. 1: вознаграждение по вкладу организации устойчивости)
    и 'part3' (ч. 3: правило 50% по ГЦБ Минфина). Вариант А: пп. 1) ст. 848 п. 2 (sub13 до 01.01.2027) и пп. 5) (часть третья до 01.01.2031 понимается как
    правило 50%). Вариант Б: пп. 3) (sub13 до 01.01.2029). Для part3 вариант Б отвергнут (ст. 252 п. 4): всегда до 01.01.2031.
    Нижняя граница: НК ст. 848 п. 1 (sources/nk/st_0848.txt, строка 2) «Настоящий Кодекс вводится в действие с 1 января 2026 года», ст. 337 в исключениях
    пп. 1), 2) нет: до 2026 года False. reading вне ('A', 'B'): ValueError (для обоих item)."""
    if reading not in SUNSET_READINGS:
        raise ValueError(f'reading={reading!r}: допустимо {SUNSET_READINGS} (Р-18)')
    if item in ('sub13', 'part3') and year < CODE_IN_FORCE_YEAR:     # ст. 848 п. 1
        return False
    if item == 'sub13':
        return sunset_active_core('337/2/13', year) if reading == 'A' else year < 2029   # Б: пп. 3) ст. 848 п. 2
    if item == 'part3':
        return sunset_active_core('337/2/ч3', year)      # вариант Б отвергнут (Р-18, ст. 252 п. 4): reading не влияет
    raise ValueError(item)


def npo_social_kpn(taxable_income: float, is_npo: bool, meets_social_sphere_conditions: bool | None, year: int = 2026, incomes: tuple | None = None,
                   sez_participant: bool = False, invest_holder: bool = False, hub_participant: bool = False) -> tuple[float, float]:
    """НК ст. 330: некоммерческая организация, соответствующая в налоговом периоде условиям организации социальной сферы (ст. 15), уменьшает исчисленный КПН
    на 100%; ставка ст. 357 п. 2 пп. 3) (5% в 2026, 10% с 2027) применяется к остальным организациям социальной сферы (кроме применяющих ст. 330);
    исчисленный налог НКО по ст. 330 считается по ставке пп. 5) 20% (размер льготы 20% дохода).
    НК ст. 735 п. 8 (sez_participant) и ст. 736 п. 7 (invest_holder): уменьшение на 100% по ст. 330 участнику СЭЗ и держателю инвестсоглашения не применяется:
    ст. 330 к ним не применяется, ставка по общим правилам ст. 357 п. 2 пп. 3) (организация социальной сферы) или пп. 5).
    НК ст. 739 п. 5 (hub_participant): участнику «Астана Хаб» то же, что участнику СЭЗ (уменьшение на 100% по ст. 330 не применяется).
    НК ст. 15 п. 1: лицо, не выполняющее условий организации социальной сферы (meets_social_sphere_conditions=False), ни ст. 330, ни ставку пп. 3) не
    применяет: ставка пп. 5) 20%. Признак обязателен: либо meets_social_sphere_conditions, либо incomes; оба None: ValueError.
    Возвращает (исчислено по ставке, к уплате после уменьшения)."""
    from nk.kpn.core import rate
    if incomes is not None:    # (СГД, доход по п. 2 ст. 15, доходы п. 3 ст. 15, доход от подакцизных): признак по ст. 15 вычисляется
        from nk.kpn.status import social_sphere_org
        meets_social_sphere_conditions = social_sphere_org(*incomes)
    if meets_social_sphere_conditions is None:
        raise ValueError('ст. 15 п. 1: укажите meets_social_sphere_conditions или incomes (признак организации социальной сферы по умолчанию не подставляется)')
    social = bool(meets_social_sphere_conditions)
    applies_330 = bool(is_npo) and social and not (sez_participant or invest_holder or hub_participant)
    # ст. 357 п. 2 пп. 3): 5% только «от деятельности организаций, осуществляющих деятельность в социальной сфере, кроме применяющих статью 330»;
    # лицо, не выполняющее условий ст. 15 п. 1 (90% СГД), такой организацией не признаётся: ставка пп. 5) 20% (исправлено 10.12.2026, раньше было 5%).
    # Для НКО по ст. 330 ставка пп. 5) (20%), затем уменьшение на 100% по ст. 330.
    computed = max(taxable_income, 0.0) * (rate('social', year) if (social and not applies_330) else rate('other', year))
    return computed, (0.0 if applies_330 else computed)


def npo_chapter32_tax(chosen_article: int, total_income: float, total_expenses: float, excluded: float = 0.0, kpn_rate: float = 0.20,
                      disabled_count: int = 0, income_share_participation: float = 0.0, meets_social_sphere_conditions: bool = False, year: int = 2026,
                      status_args: tuple | None = None, disabled_status: bool | None = None) -> float:
    """НК ст. 328: НКО вправе применять положения одной из статей главы 32 (329, 330 или 331): выбор chosen_article, остальные статьи не применяются.
    329: (облагаемый доход - расходы x доля облагаемого) x ставка; 330: см. `npo_social_kpn`; 331: (доход - расходы) x ставка с уменьшением по `disabled_org_kpn_reduction`.
    Пример: НКО лиц с инвалидностью (5 работников), доход 30 000 000, гранты 10 000 000, расходы 14 000 000, ставка 20%: ст. 331: 1 600 000; ст. 329: 2 133 333;
    обе сразу (код раньше не запрещал) 1 066 667: по ст. 328 так нельзя.
    НК ст. 331 п. 1: уменьшение только у организации лиц с инвалидностью (51% численности и 51% ФОТ за отчётный и предшествующий период). Статус задаёт либо
    disabled_status (готовый результат), либо status_args = аргументы `disabled_org_status` (кортеж); оба None: ValueError (статус обязателен, А-128).
    Пример: 5 из 100 работников с инвалидностью, доля доходов с их участием 95%: статуса нет, к уплате 3 200 000, а не 1 600 000."""
    if chosen_article == 329:
        taxable, share = nonprofit_income_split(total_income, excluded)
        return max(taxable - nonprofit_deductible_expenses(total_expenses, share), 0.0) * kpn_rate
    if chosen_article == 330:
        return npo_social_kpn(total_income - total_expenses, True, meets_social_sphere_conditions, year)[1]
    if chosen_article == 331:
        computed = max(total_income - total_expenses, 0.0) * kpn_rate
        if status_args is not None:
            disabled_status = disabled_org_status(*status_args)
        if disabled_status is None:
            raise ValueError('ст. 331 п. 1: укажите status_args или disabled_status')
        if disabled_status is False:
            return computed
        return computed - disabled_org_kpn_reduction(computed, disabled_count, income_share_participation)
    raise ValueError(chosen_article)


# --- М-1 часть 29 и Е4-16 п. 8: варианты с «неизвестно» (nk/core/tri.py) ---
def _unk337(x) -> bool:
    from nk.core.tri import UNKNOWN
    return x is None or x is UNKNOWN


def charity_3vl(actual, taxable_income, monitored=None, horizontal_monitoring=None):
    """Вариант charity с «неизвестно»: НК ст. 337 п. 1 пп. 1), 2). Не задано, состоит ли лицо на мониторинге крупных налогоплательщиков (предел 3%) и
    участвует ли в горизонтальном мониторинге (тогда предел 4%; в основной функции по умолчанию «нет» и «нет», то есть 4%): UNKNOWN, только если пределы
    3% и 4% дают разный результат (фактические расходы выше 3% налогооблагаемого дохода). Сумма расходов или дохода не задана: UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk337(actual) or _unk337(taxable_income):
        return UNKNOWN
    return by_cases3(charity, {'monitored': (True, False), 'horizontal_monitoring': (True, False)}, actual=actual, taxable_income=taxable_income,
                     monitored=monitored, horizontal_monitoring=horizontal_monitoring)


def training_reduction_3vl(costs_per_worker, mrp: int = 4325, first_time=None, in_social_registry=None, status_months=None):
    """Вариант training_reduction с «неизвестно»: НК ст. 337 п. 1 пп. 4). Включение в реестр субъектов социального предпринимательства, однократность по
    работнику и число месяцев соответствия работника статусу (ч. 3; в основной функции по умолчанию «да», «да», 12) не подставляются. Установленное «нет»
    по реестру или однократности: 0; нулевые расходы: 0; иначе при незаданном факте UNKNOWN (число месяцев перебирается от 0 до 12)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk337(costs_per_worker):
        return UNKNOWN
    return by_cases3(training_reduction, {'first_time': (True, False), 'in_social_registry': (True, False), 'status_months': tuple(range(13))},
                     costs_per_worker=costs_per_worker, mrp=mrp, first_time=first_time, in_social_registry=in_social_registry, status_months=status_months)


def securities_gain_reduction_3vl(gain, kind: str, hold_years=None, issuer_subsoil=None, subsoil_share=None, listed_open_trading=None,
                                  gov_emission=None, until_2031=None, year: int = 2026):
    """Вариант securities_gain_reduction с «неизвестно»: НК ст. 337 п. 2 пп. 2), 4)-8), ч. 2-3. Факты без подстановки: срок владения (не задан: перебор
    «не более трёх лет» и «более трёх лет»), эмитент недропользователь, доля имущества недропользователей (перебор 0 и 1), открытые торги, вид
    государственной эмиссионной бумаги. gov_emission здесь: 'none' (не государственная), 'mof', 'other' или None/UNKNOWN (не установлено); в основной
    функции None значит «не государственная». Исход известен, если одинаков при всех значениях незаданных фактов (например, kind='agency' или прирост 0)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk337(gain):
        return UNKNOWN

    def f(**kw):
        g = kw.pop('gov_emission')
        return securities_gain_reduction(gain, kind, gov_emission=None if g == 'none' else g, year=year, **kw)
    return by_cases3(f, {'hold_years': (0.0, HOLD_YEARS + 1.0), 'issuer_subsoil': (True, False), 'subsoil_share': (0.0, 1.0),
                         'listed_open_trading': (True, False), 'gov_emission': ('none', 'mof', 'other'), 'until_2031': (True, False)},
                     hold_years=hold_years, issuer_subsoil=issuer_subsoil, subsoil_share=subsoil_share, listed_open_trading=listed_open_trading,
                     gov_emission=gov_emission, until_2031=until_2031)


def nonprofit_income_split_3vl(total_income, excluded, public_interest=None, no_profit_purpose=None, no_distribution=None, form=None):
    """Вариант nonprofit_income_split с «неизвестно»: НК ст. 329 п. 1-3. Условия п. 1 (деятельность в общественных интересах, нет цели извлечения дохода,
    чистый доход не распределяется; в основной функции по умолчанию все «да») и организационная форма (п. 3; по умолчанию фонд) не подставляются.
    Установленное нарушение любого условия или форма из п. 3: исключения нет; все условия установлены: исключение есть; иначе UNKNOWN. Исключаемая сумма 0:
    результат один при любом ответе. Возвращает кортеж (облагаемая часть, удельный вес) или UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk337(total_income) or _unk337(excluded):
        return UNKNOWN
    return by_cases3(nonprofit_income_split, {'public_interest': (True, False), 'no_profit_purpose': (True, False), 'no_distribution': (True, False),
                                              'form': ('fund', 'joint_stock')},
                     total_income=total_income, excluded=excluded, public_interest=public_interest, no_profit_purpose=no_profit_purpose,
                     no_distribution=no_distribution, form=form)


def disabled_org_kpn_reduction_3vl(computed_kpn, disabled_count=None, income_share_participation=None, double_employment=None,
                                   income_used_for_activity=None, sez_participant=None, invest_holder=None, hub_participant=None):
    """Вариант disabled_org_kpn_reduction с «неизвестно» (Е4-16 п. 8): НК ст. 331 п. 2-3, ст. 735 п. 8, ст. 736 п. 7, ст. 739 п. 5. В основной функции по
    умолчанию: доходы направлены на деятельность организации (п. 2 пп. 1)), работники не состоят в трудовых отношениях с другими организациями лиц с
    инвалидностью (пп. 2)), лицо не участник СЭЗ, не держатель соглашения об инвестициях, не участник «Астана Хаб». Здесь эти факты, численность
    (перебор 0, 3, 10) и доля доходов с участием лиц с инвалидностью (перебор 0 и 1) не подставляются: исход известен, только если он одинаков при всех
    значениях незаданных фактов (установленное нарушение условия п. 2, держатель соглашения об инвестициях, исчисленный налог 0: уменьшение 0)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk337(computed_kpn):
        return UNKNOWN
    return by_cases3(disabled_org_kpn_reduction, {'disabled_count': (0, 3, 10), 'income_share_participation': (0.0, 1.0), 'double_employment': (True, False),
                                                  'income_used_for_activity': (True, False), 'sez_participant': (True, False),
                                                  'invest_holder': (True, False), 'hub_participant': (True, False)},
                     computed_kpn=computed_kpn, disabled_count=disabled_count, income_share_participation=income_share_participation,
                     double_employment=double_employment, income_used_for_activity=income_used_for_activity, sez_participant=sez_participant,
                     invest_holder=invest_holder, hub_participant=hub_participant)


# --- М-1 часть 30: варианты с «неизвестно» для главы 32 (обязательный список аудитора 5, строки 62, 63) ---
def npo_social_kpn_3vl(taxable_income, is_npo=None, meets_social_sphere_conditions=None, year: int = 2026, incomes: tuple | None = None,
                       sez_participant=None, invest_holder=None, hub_participant=None):
    """Вариант npo_social_kpn с «неизвестно»: НК ст. 15 п. 1, ст. 330, ст. 357 п. 2 пп. 3), 5), ст. 735 п. 8, ст. 736 п. 7, ст. 739 п. 5. В основной
    функции по умолчанию лицо не участник СЭЗ, не держатель соглашения об инвестициях, не участник «Астана Хаб». Здесь эти факты, признак НКО и признак
    организации социальной сферы не подставляются: исход (исчислено, к уплате) известен, только если он одинаков при всех значениях незаданных фактов
    (например, условия ст. 15 не выполнены: 20% при любом остальном; доход не больше нуля: (0, 0)). incomes (СГД, доход по п. 2 ст. 15, доходы п. 3,
    доход от подакцизных) с неизвестным элементом: признак социальной сферы неизвестен."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk337(taxable_income):
        return UNKNOWN
    if incomes is not None:
        if any(_unk337(x) for x in incomes):
            meets_social_sphere_conditions = None
        else:
            from nk.kpn.status import social_sphere_org
            meets_social_sphere_conditions = social_sphere_org(*incomes)
    tf = (True, False)
    return by_cases3(npo_social_kpn, {'is_npo': tf, 'meets_social_sphere_conditions': tf, 'sez_participant': tf, 'invest_holder': tf, 'hub_participant': tf},
                     taxable_income=taxable_income, is_npo=is_npo, meets_social_sphere_conditions=meets_social_sphere_conditions, year=year,
                     sez_participant=sez_participant, invest_holder=invest_holder, hub_participant=hub_participant)


def npo_chapter32_tax_3vl(chosen_article: int, total_income, total_expenses, excluded: float = 0.0, kpn_rate: float = 0.20, disabled_count=None,
                          income_share_participation=None, meets_social_sphere_conditions=None, year: int = 2026, status_args: tuple | None = None,
                          disabled_status=None):
    """Вариант npo_chapter32_tax с «неизвестно»: НК ст. 328, 330, 331. В основной функции по умолчанию условия организации социальной сферы не выполнены
    (ст. 330: налог по общей ставке), численность лиц с инвалидностью 0 и доля доходов с их участием 0 (ст. 331: уменьшения нет). Здесь признак ст. 15,
    статус организации лиц с инвалидностью (ст. 331 п. 1), численность (перебор 0, 3, 10) и доля (перебор 0 и 1) не подставляются: налог известен,
    только если он одинаков при всех значениях незаданных фактов. По ст. 329 этих фактов нет: результат основной функции."""
    from nk.core.tri import UNKNOWN, by_cases3
    if _unk337(total_income) or _unk337(total_expenses):
        return UNKNOWN
    if chosen_article not in (329, 330, 331):
        raise ValueError(chosen_article)
    if status_args is not None:
        disabled_status = disabled_org_status(*status_args)
    tf = (True, False)
    return by_cases3(npo_chapter32_tax, {'meets_social_sphere_conditions': tf, 'disabled_status': tf, 'disabled_count': (0, 3, 10),
                                         'income_share_participation': (0.0, 1.0)},
                     chosen_article=chosen_article, total_income=total_income, total_expenses=total_expenses, excluded=excluded, kpn_rate=kpn_rate,
                     disabled_count=disabled_count, income_share_participation=income_share_participation,
                     meets_social_sphere_conditions=meets_social_sphere_conditions, year=year, disabled_status=disabled_status)
