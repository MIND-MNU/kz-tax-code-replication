"""КПН: провизии (резервы) финансовых организаций: вычет (НК ст. 323) и доход от снижения (НК ст. 320)."""
from datetime import date
from typing import Optional
from nk.core.sunset import sunset_active

PROVISION_ASSETS_BANK = ('deposits', 'loans', 'documentary_guarantee_factoring_receivables', 'uncovered_letters_of_credit_guarantees')
HOLDING_ASSETS = ('deposits', 'loans', 'documentary_receivables', 'uncovered_letters_of_credit_guarantees')
FORGIVENESS_RATIO_BANK = 0.1     # ст. 320 п. 2 пп. 8), 9)
FORGIVENESS_RATIO_MFO = 0.2      # ст. 320 п. 2 пп. 10)
PP4_UNTIL = 2027                 # ст. 320 п. 2 пп. 4) действует до 01.01.2027 (ст. 848 п. 2 пп. 1))
PP10_UNTIL = 2027                # ст. 320 п. 2 пп. 10)
FORMER_BANK_UNTIL = 2030         # ст. 320 п. 3, 4, 5 до 01.01.2030 (ст. 848 п. 2 пп. 4))


# --- ст. 323 ---
def bank_provision_deduction(expense: float, asset: str, is_national_development_institute_with_holding_control: bool = False, to_related_party: bool = False,
                             bought_from_distressed_portfolio_agency: bool = False, year: int = 2026, ifrs_and_regulator_rules_followed: bool = True,
                             is_bank: bool = True, former_bank: bool = False, against_interest_accrued_before_2013: bool = False) -> float:
    """НК ст. 323 п. 1: банки (кроме национального института развития с контрольным пакетом у национального управляющего холдинга) вычитают расходы по провизиям против: депозитов (включая остатки на
    корсчетах) и вознаграждений по ним, начисленных после 31.12.2012; кредитов (кроме финансового лизинга) и вознаграждений после 31.12.2012; дебиторской задолженности по документарным расчётам, гарантиям
    и факторингу; условных обязательств по непокрытым аккредитивам и гарантиям. Не применяется к активам в пользу взаимосвязанных сторон или по их обязательствам. До 01.01.2029 (ч. 5 п. 1, ст. 848 п. 2 пп. 3)): нельзя вычитать провизии против
    активов, выкупленных у организации по улучшению качества кредитных портфелей (единственный акционер Правительство). Часть шестая п. 1: положения пункта применяются и юридическим лицом, ранее являвшимся банком (former_bank при is_bank=False), до 01.01.2030
    (ст. 848 п. 2 пп. 4)): с 2030 года бывший банк права на вычет по этому пункту не имеет.
    against_interest_accrued_before_2013: провизии против вознаграждения по депозиту или кредиту, начисленного до 01.01.2013: п. 1 пп. 1), 2) называют только вознаграждения,
    «начисленных после 31 декабря 2012 года» (sources/nk/st_0323.txt, строки 5-6): вычета нет. Пример: провизии 1 000 000 против вознаграждения 2012 года по кредиту: 0."""
    if against_interest_accrued_before_2013 and asset in ('deposits', 'loans'):
        return 0.0
    if not is_bank and not (former_bank and sunset_active('323/1/ч6', year)):
        return 0.0
    if is_national_development_institute_with_holding_control:
        return 0.0
    if asset not in PROVISION_ASSETS_BANK or to_related_party or not ifrs_and_regulator_rules_followed:
        return 0.0
    if bought_from_distressed_portfolio_agency and sunset_active('323/1/ч5', year):     # часть пятая п. 1 действует до 01.01.2029 (ст. 848 п. 2 пп. 3))
        return 0.0
    return max(expense, 0.0)


def mfo_provision_deduction(expense: float, doubtful_or_hopeless_microloan: bool, to_related_party: bool = False, credit_partnership_member_loan: bool = False,
                            special_fund_guarantee_in_period: float = 0.0, pawnshop: bool = False) -> float:
    """НК ст. 323 п. 2: МФО (кроме ломбарда) вычитают расходы по провизиям против сомнительных и безнадёжных активов по микрокредитам и вознаграждению по ним, кроме активов взаимосвязанной стороне (исключение
    не распространяется на микрокредиты кредитных товариществ своим участникам); уменьшают расходы по провизиям на сумму гарантии специального фонда по обязательствам субъектов частного предпринимательства
    за период."""
    if pawnshop or not doubtful_or_hopeless_microloan:
        return 0.0
    if to_related_party and not credit_partnership_member_loan:
        return 0.0
    return max(expense - max(special_fund_guarantee_in_period, 0.0), 0.0)


def lender_org_provision_deduction(expense: float, is_finance_lease: bool = False, to_related_party: bool = False, special_fund_guarantee_in_period: float = 0.0,
                                   doubtful_or_hopeless: bool = True) -> float:
    """НК ст. 323 п. 3: организации с лицензией на банковские заёмные операции вычитают расходы по провизиям против сомнительных и безнадёжных активов (кредитов, займов) по МСФО и правилам регулятора, кроме
    финансового лизинга и займов взаимосвязанным сторонам (или по их обязательствам); уменьшают расходы на гарантию специального фонда за период; стоимость залога учитывается правилами создания провизий."""
    if is_finance_lease or to_related_party or not doubtful_or_hopeless:
        return 0.0
    return max(expense - max(special_fund_guarantee_in_period, 0.0), 0.0)


def holding_provision_deduction(expense: float, asset: str, provisions_created_by_government_procedure: float, is_listed_entity: bool = True, to_related_party: bool = False,
                                credit_partnership_asset: bool = False, special_fund_guarantee_in_period: float = 0.0, doubtful_or_hopeless: bool = True,
                                is_national_holding: bool = False, main_activity_lending_or_claims: Optional[bool] = None, holding_owns_100_percent: Optional[bool] = None,
                                in_government_list: Optional[bool] = None, limit_order: str = 'A') -> float:
    """НК ст. 323 п. 4: национальный управляющий холдинг и юрлица (основной вид деятельности заёмные операции или выкуп прав требования, 100% голосующих акций у холдинга, по перечню Правительства) вычитают
    расходы по провизиям против сомнительных и безнадёжных депозитов, кредитов (кроме финансового лизинга), дебиторской задолженности по документарным расчётам и гарантиям, условных обязательств по непокрытым
    аккредитивам и гарантиям, кроме активов взаимосвязанным сторонам (кроме кредитных товариществ); уменьшают на гарантию специального фонда за период; в пределах суммы провизий, созданных в порядке,
    определённом Правительством. К-1.11: вычет только «против следующих сомнительных и безнадежных активов, условных обязательств» (doubtful_or_hopeless, как в п. 3; умолчание True: актив отнесён к ним); False: 0.
    Признаки лица по отдельности (sources/nk/st_0323.txt, строки 25, 32; все None: берётся общий флаг is_listed_entity, задан хотя бы один: общий флаг не читается): main_activity_lending_or_claims «основным видом
    деятельности которых является осуществление заемных операций или выкуп прав требования»; holding_owns_100_percent «100 процентов голосующих акций (долей) которых принадлежат
    национальному управляющему холдингу»; in_government_list включено в перечень, утверждённый Правительством (постановления Правительства в sources нет: факт передаёт
    вызывающий). Признак, равный False, лишает вычета. is_national_holding: сам национальный управляющий холдинг, признаки дочернего лица к нему не применяются.
    limit_order (порядок частей «уменьшают ... на сумму гарантии» и «в пределах суммы провизий, созданных в порядке, определенном Правительством», строки 30-31):
    'A' (по умолчанию): сначала уменьшение на гарантию, затем предел; 'B': сначала предел, затем уменьшение. Пример: расходы 1 000 000, предел 800 000, гарантия 300 000:
    А 700 000, Б 500 000."""
    if limit_order not in ('A', 'B'):
        raise ValueError("limit_order: 'A' или 'B'")
    if not is_national_holding and any(x is False for x in (main_activity_lending_or_claims, holding_owns_100_percent, in_government_list)):
        return 0.0
    explicit = any(x is not None for x in (main_activity_lending_or_claims, holding_owns_100_percent, in_government_list))
    if is_national_holding or explicit:
        is_listed_entity = True
    if not is_listed_entity or asset not in HOLDING_ASSETS or not doubtful_or_hopeless:
        return 0.0
    if to_related_party and not credit_partnership_asset:
        return 0.0
    guarantee, cap = max(special_fund_guarantee_in_period, 0.0), max(provisions_created_by_government_procedure, 0.0)
    if limit_order == 'B':
        return max(min(max(expense, 0.0), cap) - guarantee, 0.0)
    base = max(expense - guarantee, 0.0)
    return min(base, cap)


# --- ст. 320 ---
def release_income(kind: str, deducted_provisions: float, performed_share: float = 1.0, reduced_claim_share: float = 1.0, ecl_reassessment_decrease_deducted: float = 0.0) -> float:
    """НК ст. 320 п. 1: доход от снижения провизий (при праве на вычет по ст. 323): 1) при исполнении должником требования: суммы провизий, отнесённые на вычеты, пропорционально сумме исполнения
    ('performance', performed_share); 2) при уменьшении требований (отступное, новация, цессия, иные основания) пропорционально уменьшению ('claim_reduction', reduced_claim_share); 3) суммы уменьшения
    провизий, отнесённые на вычеты, при изменении оценки ожидаемых кредитных убытков ('ecl_reassessment')."""
    base = max(deducted_provisions, 0.0)
    if kind == 'performance':
        return base * min(max(performed_share, 0.0), 1.0)
    if kind == 'claim_reduction':
        return base * min(max(reduced_claim_share, 0.0), 1.0)
    if kind == 'ecl_reassessment':
        return max(ecl_reassessment_decrease_deducted, 0.0)
    raise ValueError(kind)


def not_income_case(case: str, year: int = 2026, art323_para: Optional[int] = None) -> bool:
    """НК ст. 320 п. 2: не признаются доходом от снижения провизий суммы, отнесённые на вычеты, при уменьшении требований к должнику в случаях: 1) исключение должника-юрлица из реестра БИН по судебному акту
    ('liquidated_debtor'); 2) признание физлица безвестно отсутствующим, недееспособным, ограниченно дееспособным, умершим по решению суда ('court_declared'); 3) инвалидность I, II группы или смерть физлица
    ('disability_or_death'); 4) возврат исполнительного документа судебным исполнителем при отсутствии имущества у должника и поручителей, до 01.01.2027 ('enforcement_returned'); 5) снятие ИП с учёта в связи
    с банкротством ('ip_bankrupt'); 6) уступка прав требования банком, ипотечной организацией, МФО в части отрицательной разницы между ценой уступки и стоимостью требования к получению на дату уступки
    ('assignment_negative_difference'); 7) уменьшение в бухучёте неоплаченного просроченного кредита и вознаграждения, дебиторской задолженности по документарным расчётам и гарантиям, при отсутствии в периоде
    прекращения права требования ('accounting_writeoff'); 8)-10) прощение безнадёжной задолженности в пределах соотношения: см. forgiveness_not_income."""
    if case == 'enforcement_returned':
        return year < PP4_UNTIL
    if case == 'accounting_writeoff' and art323_para is not None:
        return art323_para in (1, 4)      # пп. 7): только лица с вычетом по п. 1 и 4 ст. 323, срока нет (после 2026 для банка заменяет пп. 4), если право требования не прекращено)
    return case in ('liquidated_debtor', 'court_declared', 'disability_or_death', 'ip_bankrupt', 'assignment_negative_difference', 'accounting_writeoff')


def forgiveness_not_income(forgiven_total_in_period: float, base_principal_and_interest_at_period_start: float, kind: str = 'bank', year: int = 2026) -> dict:
    """НК ст. 320 п. 2 пп. 8)-10): прощение безнадёжной задолженности (и вознаграждения) не создаёт дохода от снижения провизий в пределах максимального соотношения общей суммы прощённого за период к сумме
    основного долга и вознаграждений на начало периода: 0,1 для банков (пп. 8), ипотечных займов по программе рефинансирования Нацбанка (пп. 9)), 0,2 для микрокредитов МФО (пп. 10), действует до 01.01.2027).
    Сверх предела остаётся доход по п. 1. Возвращает {'not_income', 'excess'}. kind: 'bank', 'mortgage_refinancing', 'mfo'."""
    ratio = {'bank': FORGIVENESS_RATIO_BANK, 'mortgage_refinancing': FORGIVENESS_RATIO_BANK, 'mfo': FORGIVENESS_RATIO_MFO}[kind]
    if kind == 'mfo' and year >= PP10_UNTIL:
        ratio = 0.0
    limit = ratio * max(base_principal_and_interest_at_period_start, 0.0)
    ni = min(max(forgiven_total_in_period, 0.0), limit)
    return {'not_income': ni, 'excess': max(forgiven_total_in_period, 0.0) - ni}


def forgiveness_pp8_pp9(forgiven_pp8: float, forgiven_pp9: float, base_pp8: float, base_pp9: float, reading: str = 'A') -> dict:
    """НК ст. 320 п. 2 пп. 8) и пп. 9): прощение безнадёжной задолженности в пределах 0,1 к основному долгу и вознаграждениям на начало периода. Развилка Р2-3-13, Н2.3-17.
    А (по умолчанию): пределы раздельные (по пп. 8) и пп. 9) каждый 0,1 от своей базы), необлагаемое суммируется. Б ('B'): единый предел 0,1 от базы пп. 8) на всё прощённое.
    Пп. 8) относится к налогоплательщикам с вычетом провизий по п. 1 и 3 ст. 323 (банки и организации п. 3), пп. 9) только к имеющим вычет по п. 3 ст. 323: банку пп. 9) по тексту недоступен,
    у банка рефинансируемая ипотека идёт в общий лимит пп. 8). Пример (организация п. 3 ст. 323): база 100 000 млн, прощено по пп. 8) 8 000 и по пп. 9) 7 000: А необлагаемо 15 000, доход 0;
    Б необлагаемо 10 000, доход 5 000 (КПН 20% = 1 000). Возвращает {'not_income', 'excess'}."""
    f8, f9 = max(forgiven_pp8, 0.0), max(forgiven_pp9, 0.0)
    if reading == 'A':
        ni = min(f8, FORGIVENESS_RATIO_BANK * max(base_pp8, 0.0)) + min(f9, FORGIVENESS_RATIO_BANK * max(base_pp9, 0.0))
    else:
        ni = min(f8 + f9, FORGIVENESS_RATIO_BANK * max(base_pp8, 0.0))
    return {'not_income': ni, 'excess': f8 + f9 - ni}


FORMER_BANK_DEBT_KINDS = ('principal', 'interest_after_2012', 'related')
DOCS_NONRESIDENT = ('foreign_police_application', 'lawsuit', 'enforcement_returned', 'foreign_court_refusal', 'foreign_bankruptcy', 'foreign_registry_exclusion')   # ст. 320 п. 4 пп. 4)
DOCS_RESIDENT = ('kz_police_application', 'kz_police_measures')
NO_DOCS_NONRESIDENT = ('nonres_collateral_fully_secured_sold_below_principal', 'nonres_assignment_at_market_value', 'nonres_impossibility_confirmed',
                       'nonres_partial_forgiveness_remainder_conditions')


def _former_bank_document_ok(conditions: dict) -> bool:
    """НК ст. 320 п. 4 пп. 4) (sources/nk/st_0320.txt, строки 37-61): документ по кредиту нерезиденту или резиденту либо исключение без документов для нерезидента.
    Без ключей 'documents' и исключений: прежний флаг 'has_required_document'."""
    resident = conditions.get('borrower_resident')
    docs = conditions.get('documents')
    if docs is not None:
        bad = [x for x in docs if x not in DOCS_NONRESIDENT + DOCS_RESIDENT]
        if bad:
            raise ValueError(f'documents: {bad}; допустимо {DOCS_NONRESIDENT + DOCS_RESIDENT}')
        if resident is None:
            raise ValueError('при documents нужен borrower_resident (ст. 320 п. 4 пп. 4): перечни документов разные)')
        ok = any(x in (DOCS_RESIDENT if resident else DOCS_NONRESIDENT) for x in docs)
    else:
        ok = bool(conditions.get('has_required_document'))
    if not ok and resident is False:
        ok = any(bool(conditions.get(k)) for k in NO_DOCS_NONRESIDENT)
    return ok


def former_bank_forgiveness_not_income(conditions: dict, year: int = 2026, reading: str = 'B', debt_kind: str = 'principal', is_former_bank: bool = True) -> bool:
    """НК ст. 320 п. 4: юрлицо, ранее бывшее банком, не признаёт доходом от снижения провизий суммы при прощении долга по кредиту (займу) (основной долг, вознаграждение, начисленное после 31.12.2012, связанная
    задолженность) при одновременном выполнении условий: 1) кредит выдан до 1.10.2009 ('issued_before_2009_10_01'); 2) должник в перечне, утверждённом до 1.07.2019 и представленном не позднее 1.08.2019
    ('in_list_2019'); 3) прощение в пределах суммы перечня ('within_list_amount'); 4) есть документ по кредиту (иск, заявление в правоохранительный орган, исполнительный документ и т. д., либо исключения для
    нерезидентов) ('has_required_document'); 5) информация в кредитном бюро ('credit_bureau'); 6) первичный документ создания провизий ('primary_doc'); 7) информация в кредитном регистре ('credit_register');
    не распространяется на кредиты работникам банка, их супругам и близким родственникам ('not_insider'). Действует до 01.01.2030.
    Развилка Р2-3-19 (часть первая п. 4 условий не содержит, часть вторая освобождает «при одновременном выполнении» условий 1)-7)): вариант Б (по умолчанию, reading='B'): нужны все условия
    (как раньше); вариант А ('A'): часть первая самостоятельное освобождение для долга из основного долга ('principal'), вознаграждения после 31.12.2012 ('interest_after_2012'),
    связанной задолженности ('related'). Пример: бывший банк прощает 1 000 000 основного долга по кредиту 2015 года: А дохода нет, Б доход 1 000 000, КПН 200 000.
    reading вне ('A', 'B') и debt_kind вне FORMER_BANK_DEBT_KINDS: ValueError (иной долг пунктом 4 не охвачен), кроме 'interest_before_2013'
    (вознаграждение, начисленное до 01.01.2013, I11b): в варианте А False (часть первая его не называет), в варианте Б по условиям части второй, как
    весь «долг по кредиту (займу)» (часть вторая состав долга не ограничивает).
    Исключение «Положения настоящего пункта не распространяются на кредиты (займы), выданные работнику банка ...» (sources/nk/st_0320.txt, строка 69) стоит в конце пункта
    и относится к обеим частям: в варианте А тоже нужен not_insider (в варианте А отсутствие ключа значит «не работник»; в варианте Б, как раньше, условие должно быть названо).
    is_former_bank (по умолчанию True): освобождение только у «юридического лица, ранее являвшегося банком»; False (действующий банк или иное лицо): False.
    Отдельные факты вместо сводных флагов (ключи conditions, умолчание: прежние флаги): 'list_approved_on' (date) перечень «утвержденном ... до 1 июля 2019 года»,
    'list_submitted_on' (date) «представленном ... не позднее 1 августа 2019 года» (строка 36); 'borrower_resident' и 'documents' (виды из DOCS_NONRESIDENT для кредита
    нерезиденту, DOCS_RESIDENT для резидента: резиденту иск в суд не годится, строки 37-48); исключения без документов только для нерезидента (borrower_resident False),
    ключи NO_DOCS_NONRESIDENT, каждый значит, что выполнены все условия своего абзаца (строки 49-61): залог полностью обеспечивал основной долг и продан с торгов ниже долга;
    уступка нерезиденту по рыночной стоимости из отчёта оценщика; невозможность обращения подтверждена органом управления банка; прощение части долга нерезиденту
    с изменением договора и признанием дохода на остаток. Суммы (предел перечня, часть сверх рыночной стоимости): former_bank_forgiveness_amounts."""
    if reading not in ('A', 'B'):
        raise ValueError("reading: 'A' или 'B'")
    if debt_kind not in FORMER_BANK_DEBT_KINDS and debt_kind != 'interest_before_2013':
        raise ValueError(f"debt_kind: {FORMER_BANK_DEBT_KINDS + ('interest_before_2013',)}")
    if not is_former_bank or year >= FORMER_BANK_UNTIL:
        return False
    if reading == 'A':
        if debt_kind == 'interest_before_2013':
            # I11b (возврат аудитора): часть первая п. 4 называет «задолженности по вознаграждению, начисленному после 31 декабря 2012 года»
            # (sources/nk/st_0320.txt:31); вознаграждение, начисленное до 01.01.2013, ею не освобождено: ответ нормы False (было ValueError)
            return False
        return bool(conditions.get('not_insider', True))
    approved, submitted = conditions.get('list_approved_on'), conditions.get('list_submitted_on')
    if approved is not None and not approved < date(2019, 7, 1):
        return False
    if submitted is not None and not submitted <= date(2019, 8, 1):
        return False
    keys = ('issued_before_2009_10_01', 'in_list_2019', 'within_list_amount', 'credit_bureau', 'primary_doc', 'credit_register', 'not_insider')
    return all(bool(conditions.get(k)) for k in keys) and _former_bank_document_ok(conditions)


def former_bank_forgiveness_amounts(conditions: dict, forgiven: float, year: int = 2026, reading: str = 'B', debt_kind: str = 'principal', is_former_bank: bool = True,
                                    list_amount: Optional[float] = None, debt_total: Optional[float] = None, claim_market_value: Optional[float] = None) -> dict:
    """НК ст. 320 п. 4 суммами: {'not_income': часть прощённого, по которой провизии не признаются доходом, 'income': остальное по общим правилам}.
    пп. 3) (sources/nk/st_0320.txt, строка 36): «производится в пределах суммы, указанной в перечне»: при заданном list_amount условие within_list_amount считается выполненным
    для части в пределах перечня, сверх перечня доход. Пример: прощено 1 000 000, в перечне 600 000: не доход 600 000, доход 400 000.
    пп. 4) последний абзац (строки 56-61): прощение части долга нерезиденту без документов охватывает только часть, «которая определяется как разница между суммой долга
    по кредиту (займу) и рыночной стоимостью права требования банка»: при ключе 'nonres_partial_forgiveness_remainder_conditions' без иного документа и заданных
    debt_total, claim_market_value не доход не больше debt_total - claim_market_value. Пример: долг 1 000 000, рыночная стоимость 300 000: не доход 700 000, доход 300 000.
    Вариант А развилки Р2-3-19: часть первая без условий, пределы не применяются."""
    f = max(forgiven, 0.0)
    cond = dict(conditions)
    if list_amount is not None:
        cond['within_list_amount'] = True
    if not former_bank_forgiveness_not_income(cond, year, reading, debt_kind, is_former_bank):
        return {'not_income': 0.0, 'income': f}
    cap = f
    if reading == 'B':
        if list_amount is not None:
            cap = min(cap, max(list_amount, 0.0))
        only_partial = (cond.get('borrower_resident') is False and bool(cond.get('nonres_partial_forgiveness_remainder_conditions'))
                        and not _former_bank_document_ok({k: v for k, v in cond.items() if k != 'nonres_partial_forgiveness_remainder_conditions'}))
        if only_partial and debt_total is not None and claim_market_value is not None:
            cap = min(cap, max(debt_total - claim_market_value, 0.0))
    return {'not_income': cap, 'income': f - cap}


def former_bank_income_2029(provisions_at_end_2029_ifrs: float, deducted_provisions: float, year: int = 2029) -> float:
    """НК ст. 320 п. 3 пп. 3), п. 5: юрлицо, ранее бывшее банком, за налоговый период 2029 года признаёт доход от снижения провизий, отражённых в бухучёте на 31.12.2029 по МСФО и отнесённых на вычеты в отчётном
    и (или) предыдущих периодах, и включает его в совокупный годовой доход 2029 года. Возвращает min(остаток провизий, вычтенные провизии) в 2029 году, в иные годы 0."""
    return min(max(provisions_at_end_2029_ifrs, 0.0), max(deducted_provisions, 0.0)) if year == 2029 else 0.0
