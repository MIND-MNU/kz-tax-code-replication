"""НК ст. 66-73: доверительное управление, безвестно отсутствующие и умершие: кто исполняет обязательство, чистый доход, пределы погашения долга."""

FOUNDER_KINDS = ('shares', 'national_bank_property', 'establishment_act_property', 'bank_trust_income', 'declaration_duty')    # ст. 66 п. 1 пп. 1)


BANK_TRUST_RECIPIENTS = ('individual', 'nonresident_no_pe', 'entrepreneur', 'legal')   # получатель дохода по доверительным операциям банка (ст. 66 п. 1)


def trust_obligor(kind: str, other_cases: bool = False, bank_agent_case: bool = False, manager_nonresident_no_activity: bool = True,
                  founder_has_declaration_duty: bool = True, recipient: str | None = None, second_tier_bank: bool = True,
                  bank_is_tax_agent: bool = True, investment_fund_assets: bool = False) -> str | None:
    """НК ст. 66 п. 1: по КПН и ИПН обязательство исполняет учредитель доверительного управления по доле участия и акциям, имуществу, переданному Нацбанку (кроме активов Нацфонда),
    имуществу по акту об учреждении, доходу от банка второго уровня по доверительным операциям, декларации по закону о выборах и др. (kind из FOUNDER_KINDS); в иных случаях
    доверительный управляющий. Ст. 66 п. 1 пп. 2) ч. 2: по доходу физического лица (кроме ИП) и нерезидента без постоянного учреждения от доверительных операций банка второго
    уровня обязательство исполняет банк как налоговый агент (bank_agent_case=True: 'bank_agent'). Пп. 1) абз. 3: из имущества, переданного Национальному Банку, исключены активы
    Национального фонда (kind 'national_fund_assets' -> 'manager'). Возвращает 'founder', 'manager', 'bank_agent' или None.
    other_cases (доверительное управление возникло не по договору и не по акту): пп. 1) прямо относит к учредителю и «выгодоприобретателя в иных случаях возникновения»
    по тем же видам, поэтому виды FOUNDER_KINDS остаются за учредителем ('founder'); «иные случаи» пп. 2) это виды вне пп. 1) (флаг оставлен для совместимости, итог не меняет).
    Правило о банке-агенте стоит в пп. 2) и виды пп. 1) не затрагивает (кроме самого дохода по доверительным операциям банка 'bank_trust_income').
    manager_nonresident_no_activity (пп. 1) ч. 2): «актом об учреждении» считается документ, по которому управляющий - нерезидент без деятельности в РК; False при
    'establishment_act_property': не акт, управляющий. founder_has_declaration_duty (пп. 1) абз. 6): False при 'declaration_duty': управляющий.
    При bank_agent_case: recipient (BANK_TRUST_RECIPIENTS, None - прежнее: физлицо) 'entrepreneur', 'legal' - учредитель по пп. 1) абз. 5; second_tier_bank=False (операции
    не банка второго уровня) или bank_is_tax_agent=False: правило о банке не применяется, управляющий. investment_fund_assets (п. 5): активы инвестиционного фонда под
    управлением управляющей компании, параграф не применяется: None (обязанного определяют общие правила). Дату, с которой управляющий исполняет обязательство
    (п. 1 ч. 3: регистрация права или договор), функция не возвращает."""
    if recipient is not None and recipient not in BANK_TRUST_RECIPIENTS:
        raise ValueError(f'recipient: {recipient!r}, допустимо {BANK_TRUST_RECIPIENTS} или None')
    if investment_fund_assets:
        return None                    # ст. 66 п. 5: «Положения настоящего параграфа не применяются ...»
    if kind in FOUNDER_KINDS and kind != 'bank_trust_income':
        if kind == 'establishment_act_property' and not manager_nonresident_no_activity:
            return 'manager'           # ст. 66 п. 1 пп. 1) ч. 2: не акт об учреждении, иной случай (пп. 2))
        if kind == 'declaration_duty' and not founder_has_declaration_duty:
            return 'manager'
        return 'founder'               # ст. 66 п. 1 пп. 1): учредитель или выгодоприобретатель в иных случаях
    if bank_agent_case and second_tier_bank:
        if recipient in ('entrepreneur', 'legal'):
            return 'founder'           # ст. 66 п. 1 пп. 1) абз. 5: доход юрлица, ИП от банка второго уровня по доверительным операциям
        if bank_is_tax_agent:
            return 'bank_agent'        # ст. 66 п. 1 пп. 2) «банком второго уровня, являющимся налоговым агентом»
        return 'manager'
    if kind == 'bank_trust_income' and second_tier_bank:
        return 'founder'
    return 'manager'


def trust_net_income(income: float, costs: float, reward: float = 0.0, manager_report: bool = True) -> float | None:
    """НК ст. 68 п. 5: положительная разница между доходами и затратами от доверительного управления за период по отчёту управляющего это чистый доход учредителя.
    Ст. 69 п. 1 ч. 2, 3 (обязательство исполняет управляющий): вознаграждение включается в его совокупный годовой доход раздельно от доходов от управления и вычитается при определении
    объекта по доверительному управлению (reward уменьшает чистый доход). income и costs за один налоговый период. manager_report (ст. 68 п. 5 «определяемая на основании
    ... отчета доверительного управляющего»): False - отчёта нет, чистый доход по этой норме не определён: None."""
    if not manager_report:
        return None
    return max(income - costs - max(reward, 0.0), 0.0)


def founder_deducts_reward(manager_executes_obligation: bool) -> bool:
    """НК ст. 68 п. 6: если обязательство по КПН и ИПН исполняет управляющий (ст. 66 п. 1), учредитель не вправе относить на вычеты вознаграждение по договору (оно учтено у управляющего)."""
    return not manager_executes_obligation


def trust_transfer_is_sale(is_transfer_to_manager_or_return: bool = True) -> bool:
    """НК ст. 68 п. 3, 4: передача имущества управляющему, возврат или частичный возврат учредителю, передача новому недропользователю не реализация (и не доход управляющего)."""
    return not is_transfer_to_manager_or_return


KPN_RATE_ART357 = 0.20      # ст. 357 п. 1 пп. 1) (основная ставка КПН)


def manager_individual_options(founder_kind: str, reading: str = 'A', activity: str = 'other', year: int = 2026, income_at_source: bool = False,
                               **rate_kw) -> dict:
    """НК ст. 69 п. 4-6: управляющий-физлицо при учредителе юрлице (founder_kind 'legal') или физлице-резиденте ('resident_individual'): считает ИПН по деятельности без ст. 400 (уменьшений)
    и без специальных режимов; при нерезиденте-физлице ('nonresident_individual') ставка пп. 1) ч. 1 п. 1 ст. 682 (вне первой волны), без ст. 400 и режимов.
    П. 4 (учредитель юрлицо): ставка «указанная в статье 357» - это ставка КПН. Развилка Р2.1-4: вариант А (по умолчанию, reading='A') буквально ставка КПН 20% (rate_art357);
    вариант Б ('B') ставки ИПН ст. 363 (rate_art363). Пример: чистый доход 1 000 000: А ИПН 200 000, Б 100 000 (ст. 363, 10%).
    reading вне ('A', 'B'): ValueError. Вариант А: ставка ст. 357 по виду деятельности п. 2 (activity, year и прочие условия rate_kw передаются в nk.kpn.core.rate:
    'agri' 3%, 'agri_coop' 6%, 'social' 5% в 2026 и 10% с 2027, 'bank', 'casino' 25%, 'other' 20% по умолчанию); income_at_source=True: доход, облагаемый у источника
    выплаты, ставка п. 1 пп. 2) 15%."""
    if founder_kind not in ('legal', 'resident_individual', 'nonresident_individual'):
        raise ValueError(founder_kind)
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: {reading!r}, допустимо 'A', 'B' (Р2.1-4)")
    out = {'apply_art400': False, 'special_regime': False, 'rate_art682': founder_kind == 'nonresident_individual'}
    if founder_kind == 'legal':
        if reading == 'B':
            out['rate_art363'] = True
        elif income_at_source:
            from nk.kpn.core import SOURCE_RATE
            out['rate_art357'] = SOURCE_RATE          # ст. 357 п. 1 пп. 2): доходы, облагаемые у источника выплаты, 15%
        else:
            from nk.kpn.core import rate
            out['rate_art357'] = rate(activity, year, **rate_kw)   # ст. 357 п. 1 пп. 1), п. 2: ставка по виду деятельности
    return out


def manager_legal_options() -> dict:
    """НК ст. 69 п. 3: управляющий-юрлицо по деятельности по доверительному управлению применяет ставку п. 1 ст. 357, не применяет главу 34, раздел 17 и специальные режимы."""
    return {'rate_art357_p1': True, 'chapter_34': False, 'section_17': False, 'special_regime': False}


def heir_debt(debt: float, inheritance_value: float, orphan_heir_of_non_entrepreneur: bool = False, share: float = 1.0, debt_after_death: float = 0.0,
              heir_orphan: bool = False, deceased_ip: bool = False, deceased_private_practice: bool = False, orphan_reading: str = 'A',
              orphan_status_document: bool = True, court_recovery_act: bool = False) -> float:
    """НК ст. 73 п. 1, 2, 4: налоговая задолженность умершего (на день смерти или вступления в силу решения об объявлении умершим) погашается наследниками в пределах стоимости
    наследуемого имущества и пропорционально доле в наследстве на дату его принятия (share: доля наследника, 1 при единственном); наследник-сирота или ребёнок без попечения родителей
    умершего не ИП и не лица частной практики освобождается (0). Остаток списывается (п. 4). Пример: долг 1 000 000, два наследника по 1/2, наследство 3 000 000: каждый 500 000.
    Развилка Р3.9-A17 (п. 2 «не состоявшего на регистрационном учете индивидуального предпринимателя и (или) лица, занимавшегося частной практикой»): признак
    orphan_heir_of_non_entrepreneur подаёт вызывающий; по варианту А он истинен, только если умерший не состоял ни на одном из двух учётов, по варианту Б
    достаточно отсутствия одного из них. Функция вариант не выбирает: пример записи (долг 2 000 000, наследство 5 000 000) даёт 2 000 000 при False и 0 при True.
    debt_after_death: часть debt, начисленная после дня смерти (дня вступления в силу акта об объявлении умершим): п. 1 «образовавшаяся на день его смерти», наследник её
    не погашает. heir_orphan (наследник ребёнок-сирота или без попечения родителей) с deceased_ip, deceased_private_practice: функция сама выбирает п. 2 или п. 3 по
    развилке Р3.9-A17: orphan_reading 'A' (по умолчанию) п. 2 только если умерший не состоял ни на одном учёте; 'B' достаточно отсутствия одного; вне перечня ValueError.
    orphan_status_document (п. 2 ч. 2, п. 3 ч. 2): документ о статусе представлен; False: решения о списании и иска нет, долг по п. 1. court_recovery_act (п. 3): вступивший
    в силу судебный акт о взыскании; без него (акта нет или в иске отказано, п. 3 ч. 3) наследник-сирота умершего ИП (ЛЧП) не погашает: 0."""
    if orphan_reading not in ('A', 'B'):
        raise ValueError(f"orphan_reading: {orphan_reading!r}, допустимо 'A', 'B' (Р3.9-A17)")
    base = max(max(debt, 0.0) - max(debt_after_death, 0.0), 0.0)     # ст. 73 п. 1: задолженность на день смерти
    normal = min(base * share, max(inheritance_value, 0.0) * share)
    if not (orphan_heir_of_non_entrepreneur or heir_orphan):
        return normal
    if not orphan_status_document:
        return normal               # ст. 73 п. 2 ч. 2, п. 3 ч. 2: без документа о статусе ни списания, ни иска
    if orphan_heir_of_non_entrepreneur:
        p2 = True                   # признак подаёт вызывающий (прежний вход)
    elif orphan_reading == 'A':
        p2 = not (deceased_ip or deceased_private_practice)
    else:
        p2 = not (deceased_ip and deceased_private_practice)
    if p2:
        return 0.0                  # ст. 73 п. 2: освобождается, долг списывается
    return normal if court_recovery_act else 0.0    # ст. 73 п. 3: «только на основании вступившего в законную силу судебного акта о взыскании»


def debt_written_off(debt: float, paid_from_property: float) -> float:
    """НК ст. 72 п. 3, ст. 73 п. 4: недостаточность имущества (безвестно отсутствующий, умерший): непогашенная часть списывается решением налогового органа по судебному акту."""
    return max(debt - max(paid_from_property, 0.0), 0.0)


def missing_person_obligation(has_property: bool) -> str:
    """НК ст. 72 п. 1: налоговое обязательство лица, признанного безвестно отсутствующим: нет имущества-объекта: приостанавливается ('suspended'); есть: исполняется опекуном имущества ('guardian')."""
    return 'guardian' if has_property else 'suspended'


def founder_trust_income(income_from_trust: float, manager_costs_reimbursed: float, art: int = 70, manager_nonresident: bool = True,
                         reimbursement_documented: bool = True, income_kind: str = 'dividends', by_establishment_act: bool = True) -> float:
    """НК ст. 70 п. 1, ст. 71 п. 1: доход учредителя от доверительного управления (дивиденды по доле и акциям, ст. 70; иной доход по акту об учреждении, ст. 71) уменьшается на затраты
    управляющего, возмещаемые по договору (акту) и отчёту; эти затраты не учитываются как затраты учредителя (двойного вычета нет). По ст. 71 уменьшение только на затраты, произведённые
    управляющим-нерезидентом (art=71, manager_nonresident); по ст. 70 такого условия нет. Вознаграждение управляющего это затраты учредителя (ст. 70, 71).
    art вне (70, 71): ValueError. reimbursement_documented (ст. 70 п. 1 абз. 2, ст. 71 п. 1 абз. 2): возмещение основано на договоре (акте, ином случае) и отчёте управляющего;
    False: доход не уменьшается. income_kind (ст. 70 п. 1): уменьшается только доход 'dividends'; 'other' (например, прирост стоимости при реализации долей и акций) не
    уменьшается. by_establishment_act (ст. 71, заголовок «по актам об учреждении»): False при art=71 (управление по договору): ст. 71 не применяется, доход не уменьшается."""
    if art not in (70, 71):
        raise ValueError(f'art: {art!r}, допустимо 70, 71')
    if income_kind not in ('dividends', 'other'):
        raise ValueError(f"income_kind: {income_kind!r}, допустимо 'dividends', 'other'")
    if not reimbursement_documented:
        return max(income_from_trust, 0.0)    # ст. 70 п. 1, ст. 71 п. 1: «на основании ... и отчета доверительного управляющего»
    if art == 70 and income_kind != 'dividends':
        return max(income_from_trust, 0.0)    # ст. 70 п. 1: уменьшается «доход в виде дивидендов»
    if art == 71 and not by_establishment_act:
        return max(income_from_trust, 0.0)    # ст. 71 п. 1: «на основании акта об учреждении»
    if art == 71 and not manager_nonresident:
        return max(income_from_trust, 0.0)
    return max(income_from_trust - max(manager_costs_reimbursed, 0.0), 0.0)


def manager_trust_income(reward: float, reimbursed_costs: float) -> float:
    """НК ст. 70 п. 1, ст. 71 п. 1: в доход управляющего от управления долей и акциями (и иным имуществом по акту об учреждении) включаются вознаграждение и возмещаемые затраты по отчёту."""
    return max(reward, 0.0) + max(reimbursed_costs, 0.0)
