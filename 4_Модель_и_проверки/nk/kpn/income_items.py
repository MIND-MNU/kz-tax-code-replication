"""КПН: виды доходов совокупного годового дохода (НК ст. 239-249)."""
from datetime import date, timedelta
from typing import Optional

DOUBTFUL_YEARS = 3          # НК ст. 241 п. 1: не удовлетворены в течение трёхлетнего периода


REVENUE_SERVICES_239_4 = ('loan_interest', 'repo', 'lease_interest', 'royalty', 'rent')   # НК ст. 239 п. 4 пп. 1)-4)
REVENUE_KINDS_239 = ('sale',) + REVENUE_SERVICES_239_4 + ('other_237',)
REVENUE_SECTIONS_239 = ('kpn', 'other')


def revenue(value_with_taxes: float, vat: float = 0.0, excise: float = 0.0, kind: str = 'sale', section: str = 'kpn',
            pre_production_expenses_305: Optional[float] = None) -> float:
    """НК ст. 239 п. 2: доход от реализации без НДС и акциза.
    Пачка p19 (sources/nk/st_0239.txt:2-3, 6-10). kind (по умолчанию 'sale', прежнее поведение): 'sale' реализация товаров, работ, услуг;
    п. 4 пп. 1)-4) («к доходу от оказания услуг относятся также»): 'loan_interest' (вознаграждение по кредиту, займу, микрокредиту), 'repo',
    'lease_interest' (вознаграждение по лизингу), 'royalty', 'rent' (имущественный наем, кроме лизинга); 'other_237': доходы пп. 2)-31) п. 2 ст. 237
    (выбытие фиксированных активов, дивиденды, вознаграждение по депозиту, долговой ценной бумаге, векселю, безвозмездно полученное имущество и
    др.): п. 1 «кроме доходов, включаемых ... в соответствии с подпунктами 2) – 31) пункта 2 статьи 237»: 0. Иное значение: ValueError.
    section ('kpn' по умолчанию, 'other'): п. 4 действует «в целях настоящего раздела»; вне раздела КПН виды п. 4 по ст. 239 не доход от
    реализации (0; как их считает другой раздел, решает его норма у вызывающего).
    pre_production_expenses_305 (по умолчанию None: нет): сумма относится к доходам ст. 310 п. 1, задано: расходы ст. 305 п. 1; п. 1 ч. 2: не доход
    от реализации в части, не превышающей этих расходов. Пример: реализация до начала добычи 1 000 000, расходы 800 000: 200 000."""
    if kind not in REVENUE_KINDS_239:
        raise ValueError(f'kind={kind!r}: допустимо {REVENUE_KINDS_239} (НК ст. 239 п. 1, п. 4)')
    if section not in REVENUE_SECTIONS_239:
        raise ValueError(f'section={section!r}: допустимо {REVENUE_SECTIONS_239} (НК ст. 239 п. 4)')
    if kind == 'other_237':
        return 0.0                                         # НК ст. 239 п. 1: доходы пп. 2)-31) п. 2 ст. 237 не доход от реализации
    if kind in REVENUE_SERVICES_239_4 and section != 'kpn':
        return 0.0                                         # НК ст. 239 п. 4: «В целях настоящего раздела»
    base = value_with_taxes - vat - excise
    if pre_production_expenses_305 is not None:
        base = max(base - max(pre_production_expenses_305, 0.0), 0.0)   # НК ст. 239 п. 1 ч. 2 (ст. 310 п. 1, ст. 305 п. 1)
    return base


def penalty_income(awarded_or_recognized: float, wrongly_withheld_refunded_not_deducted: float = 0.0,
                   wrongly_withheld_refunded_deducted: float = 0.0) -> float:
    """НК ст. 240: присужденные или признанные должником неустойки доход. Ч. 2: необоснованно удержанные штрафы, возвращённые из бюджета,
    не доход, если эти суммы ранее не были отнесены на вычеты (wrongly_withheld_refunded_not_deducted: в доход не входит); возвращённые
    суммы, ранее отнесённые на вычеты (wrongly_withheld_refunded_deducted), доход."""
    return awarded_or_recognized + max(wrongly_withheld_refunded_deducted, 0.0)


def doubtful_start(kind: str, due_date: Optional[date], accrual_date: Optional[date] = None, delivery_date: Optional[date] = None) -> date:
    """НК ст. 241 п. 2 пп. 1)-4): с какого дня считается трёхлетний срок. kind: 'loan' (кредит, заём: день, следующий за сроком уплаты вознаграждения),
    'lease' (лизинг: день после срока платежа), 'wages' (доходы работников: день начисления, нужен accrual_date), 'other' (день после срока исполнения;
    если срок не определён, со дня передачи товара, выполнения работ, оказания услуг: delivery_date)."""
    if kind in ('loan', 'lease'):
        return due_date + timedelta(days=1)
    if kind == 'wages':
        if accrual_date is None:
            raise ValueError('accrual_date')
        return accrual_date
    if kind == 'other':
        if due_date is None:
            if delivery_date is None:
                raise ValueError('delivery_date')
            return delivery_date
        return due_date + timedelta(days=1)
    raise ValueError(kind)


DOUBTFUL_KINDS_241 = ('other', 'wages', 'loan', 'lease')     # НК ст. 241 п. 2 пп. 4), 3), 1), 2)
DOUBTFUL_SCOPES_241 = ('p2', 'p1')                           # переключатель снятой развилки Р3.5-6 (оставлен для совместимости вызовов)


def doubtful_expiry_year(start: date) -> int:
    """НК ст. 241 п. 2: налоговый период, в котором истёк трёхлетний период, исчисляемый со дня start (start первый день срока; последний день
    start + 3 года - 1 день). Пример: с 01.01.2023 срок истекает 31.12.2025 (2025 год), с 11.03.2022: 10.03.2025 (2025 год)."""
    return start.year + 2 if (start.month, start.day) == (1, 1) else start.year + 3


def doubtful_income(amount: float, years_elapsed: float, loan_principal: float = 0.0, vat: float = 0.0,
                    loan_interest_not_deducted: float = 0.0, kind: str = 'other', scope: str = 'p2',
                    period_year: Optional[int] = None, due_date: Optional[date] = None, accrual_date: Optional[date] = None,
                    delivery_date: Optional[date] = None) -> float:
    """НК ст. 241 п. 1-2: обязательства, не удовлетворённые три года, включаются в СГД (кроме суммы кредита, займа и НДС); признание в периоде,
    в котором истёк трёхлетний срок. П. 3: не распространяется на вознаграждения по кредитам, не относимые на вычеты по ст. 263 п. 3
    (loan_interest_not_deducted).
    kind: 'other', 'wages', 'loan', 'lease' (п. 2 пп. 4), 3), 1), 2)); иное значение: ValueError (раньше считалось как 'other').
    Развилка Р3.5-6 (Н3.5-24) СНЯТА по А3-52 (docs/v3/razvilki.md:87): п. 2 пп. 2) исчисляет срок «по сомнительным обязательствам, возникшим по
    договорам лизинга», пп. 4) «не указанным в подпунктах 1) – 3)» (sources/nk/st_0241.txt:8, 10): кредит и лизинг входят в п. 1. scope 'p2' и 'p1'
    теперь дают одно и то же (раньше 'p1' обнулял кредит и лизинг, вариант без опоры в тексте); иное значение: ValueError.
    П. 2 (период признания, sources/nk/st_0241.txt:6-12): period_year задан: доход только в том периоде, в котором истёк трёхлетний период,
    исчисляемый от дня по виду обязательства (doubtful_start: due_date, accrual_date, delivery_date); в другом периоде 0, years_elapsed
    не используется. Не задан (по умолчанию): прежнее поведение, years_elapsed не меньше 3 (вызывающий сам отвечает за день начала и период).
    Пример: срок исполнения 10.03.2022, period_year=2026: 0 (доход 2025 года); period_year=2025: вся сумма."""
    if kind not in DOUBTFUL_KINDS_241:
        raise ValueError(f'kind={kind!r}: допустимо {DOUBTFUL_KINDS_241} (НК ст. 241 п. 2 пп. 1)-4))')
    if scope not in DOUBTFUL_SCOPES_241:
        raise ValueError(f'scope={scope!r}: допустимо {DOUBTFUL_SCOPES_241}')
    if period_year is not None:
        start = doubtful_start(kind, due_date, accrual_date, delivery_date)      # НК ст. 241 п. 2 пп. 1)-4)
        if doubtful_expiry_year(start) != period_year:
            return 0.0
    elif years_elapsed < DOUBTFUL_YEARS:
        return 0.0
    return max(amount - loan_principal - vat - loan_interest_not_deducted, 0.0)


def writeoff_income(amount: float, vat: float = 0.0, limitation_expired: bool = False, creditor_released: bool = False,
                    unclaimed_at_liquidation: bool = False, court_no_claim: bool = False, to_be_satisfied: float = 0.0,
                    doubtful: bool = False, transferred_with_enterprise: bool = False, liquidation_check: bool = True,
                    reading_242: str = 'A', limitation_in_period: bool = True, primary_documents: bool = True) -> float:
    """НК ст. 242 п. 1: доход от списания обязательств: прекращённое кредитором, невостребованное при ликвидации (за вычетом обязательств,
    удовлетворяемых до завершения проверки), с истёкшей исковой давностью, не подлежащее исполнению по судебному акту; без НДС.
    П. 3: к обязательствам, признанным сомнительными по ст. 241, пункты 1 и 2 не применяются (doubtful=True: 0, иначе двойной учёт);
    п. 4: уменьшение обязательств при передаче по договору купли-продажи предприятия как имущественного комплекса не доход (transferred_with_enterprise=True).
    Пример: долг 1 000 000 признан сомнительным по ст. 241, в тот же период истекла исковая давность: по ст. 242 доход 0.
    К-1.5, развилка Р3.9-К242 (п. 1 пп. 2)). liquidation_check: при ликвидации предусмотрены ликвидационная налоговая проверка или заключение по
    камеральному контролю (True, по умолчанию, прежнее поведение: формула ч. 2 пп. 2): сумма без НДС минус to_be_satisfied). False: случай ч. 1 пп. 2)
    («размер не востребованного кредитором обязательства на дату представления ликвидационной налоговой отчетности»): to_be_satisfied не вычитается
    (вычитание есть только в формуле ч. 2), а про НДС в ч. 1 слов нет. reading_242: 'A' (по умолчанию, прежнее поведение): НДС исключается и здесь
    (общее правило п. 2: «Сумма дохода от списания обязательств равна сумме обязательств (за исключением суммы налога на добавленную стоимость)»);
    'B' (буквально): слова об исключении НДС стоят только в ч. 2 пп. 2) и в п. 2, перечень которого называет прекращение требования, истечение исковой
    давности и судебный акт; по ч. 1 пп. 2) размер обязательства берётся с НДС, если нет другого основания из перечня п. 2.
    Пример: обязательство 1 160 000 с НДС 160 000, не востребовано при ликвидации без проверки: А 1 000 000, Б 1 160 000 (КПН 20%: 200 000 и 232 000).
    Пачка p19 (sources/nk/st_0242.txt:11, 13). limitation_in_period (по умолчанию True, прежнее поведение): п. 1 пп. 3) «по которому в налоговом
    периоде истек срок исковой давности»; False: давность истекла в другом периоде, в этом периоде основание пп. 3) не действует.
    primary_documents (по умолчанию True): п. 2 «подлежавших выплате в соответствии с первичными документами налогоплательщика» (так же ч. 2 пп. 2));
    False: сумма по первичным документам 0, основания п. 2 и ликвидация с проверкой дохода не дают; ликвидация без проверки (ч. 1 пп. 2), слов о
    первичных документах нет) остаётся. Пример: требование прекращено, 1 160 000 с НДС 160 000: 1 000 000; без первичных документов 0."""
    if reading_242 not in ('A', 'B'):
        raise ValueError(reading_242)
    if doubtful or transferred_with_enterprise:
        return 0.0
    limitation = limitation_expired and limitation_in_period            # п. 1 пп. 3): истечение давности в этом налоговом периоде
    p2_ground = (limitation or creditor_released or court_no_claim) and primary_documents   # основания, названные в п. 2 (сумма без НДС)
    liquidation = unclaimed_at_liquidation and (primary_documents or not liquidation_check)  # ч. 2 пп. 2) тоже по первичным документам
    if not (p2_ground or liquidation):
        return 0.0
    part1 = unclaimed_at_liquidation and not liquidation_check          # п. 1 пп. 2) ч. 1: ликвидация без проверки и без камерального контроля
    base = amount if (part1 and reading_242 == 'B' and not p2_ground) else amount - vat
    if unclaimed_at_liquidation and liquidation_check:
        base -= to_be_satisfied
    return max(base, 0.0)


def claim_assignment_income(role: str, price: float, claim_value: float) -> float:
    """НК ст. 243: приобретатель права требования: положительная разница между суммой, подлежащей получению от должника, и ценой приобретения
    (price = цена приобретения, claim_value = сумма к получению); уступивший: положительная разница между стоимостью уступки (price) и
    стоимостью требования (claim_value) на дату уступки."""
    if role == 'buyer':
        return max(claim_value - price, 0.0)
    if role == 'seller':
        return max(price - claim_value, 0.0)
    raise ValueError(role)


def fixed_assets_group1(disposals: list, subsequent_costs: float = 0.0) -> tuple[float, float]:
    """НК ст. 244 п. 1: для группы I результат по объекту = стоимость выбывшего - стоимостный баланс на начало - последующие расходы.
    disposals: [(стоимость выбывшего, баланс на начало, последующие расходы)]. Сумма результатов положительна: доход, отрицательна: убыток.
    Возвращает (доход, убыток)."""
    total = sum(v - b - c for v, b, c in disposals)
    return (total, 0.0) if total > 0 else (0.0, -total)


def fixed_assets_group(disposed_total: float, balance_start: float, added_total: float, subsequent_costs: float) -> float:
    """НК ст. 244 п. 2: для групп II, III, IV доходом признаётся положительное значение: стоимость выбывших - баланс на начало - поступившие -
    последующие расходы."""
    return max(disposed_total - balance_start - added_total - subsequent_costs, 0.0)


COMPENSATION_DEDUCTED_245 = (1, 4, 5, 6)     # НК ст. 245 п. 1: подпункты с условием о ранее сделанном вычете (пп. 5): уменьшении налогооблагаемого дохода)


def compensation_income(amount: float, deducted_before: bool = True, insurance_for_fixed_assets: bool = False, subitem: Optional[int] = None,
                        recognized_doubtful: bool = True, for_costs: bool = True, insured_fixed_asset: bool = True,
                        loss_or_damage: bool = True, non_accumulative: bool = True, deducted_in_prior_period: bool = True,
                        received_date: Optional[date] = None, period_year: Optional[int] = None) -> float:
    """НК ст. 245: компенсации (возмещение сомнительных требований, бюджетные средства, возмещение ущерба, возврат страховых премий, возмещение расходов на
    обучение и иные ранее отнесённые на вычеты) включаются в доход в сумме; признание в периоде получения. Оговорки п. 1: пп. 1), 4)-6) только если ранее отнесены на вычеты (deducted_before:
    для сомнительных требований также «признанных сомнительными и отнесенных на вычеты»); пп. 3) за исключением страховых выплат при утрате, порче
    застрахованных фиксированных активов (insurance_for_fixed_assets=True: не доход здесь, см. ст. 238 п. 1 пп. 10)). По умолчанию deducted_before=True
    (прежнее поведение).
    К-1.4: subitem это номер подпункта п. 1 (1-6). Задан: условие о вычете применяется только в пп. 1), 4), 5), 6) (в пп. 2) «суммы, полученные из
    средств государственного бюджета, на покрытие затрат (расходов)» и в пп. 3) его нет: доход при любом deducted_before), а исключение страховых
    выплат по фиксированным активам только в пп. 3). Не задан (None, по умолчанию): прежнее поведение, оба признака действуют вместе, выбор подпункта
    на вызывающем. Пример: 1 000 000 из бюджета на покрытие затрат, на вычеты затраты не относились: subitem=2 даёт 1 000 000.
    Пачка p19 (sources/nk/st_0245.txt:2-9). subitem=None: если исход зависит от подпункта (не было вычета, страховая выплата или любой признак ниже
    False), ValueError (раньше 0 молча, хотя по пп. 2), 3) это доход); при умолчаниях всех признаков вся сумма, как было. Признаки подпунктов (по
    умолчанию выполнены, прежнее поведение): recognized_doubtful (пп. 1): требование «ранее признанных сомнительными»); for_costs (пп. 2): средства
    бюджета «на покрытие затрат (расходов)»; False: 0 по этой статье); insured_fixed_asset и loss_or_damage (пп. 3): исключение только для страховых
    выплат «при утрате, порче» застрахованных «фиксированных активов»; insurance_for_fixed_assets=True означает страховую выплату, исключение действует
    при обоих признаках); non_accumulative (пп. 4): «по договорам ненакопительного страхования»); deducted_in_prior_period (пп. 5): уменьшение
    налогооблагаемого дохода «в предыдущих налоговых периодах»). П. 2: received_date и period_year заданы и год получения не равен period_year: 0
    (доход периода получения). Пример: страховая выплата 1 000 000 при порче застрахованных запасов (пп. 3)): insured_fixed_asset=False, доход 1 000 000.
    I11b: insurance_for_fixed_assets=True (страховая выплата в возмещение ущерба) сама называет пп. 3): без subitem считается по пп. 3) (при утрате,
    порче застрахованного фиксированного актива 0; было ValueError), с subitem не 3 ValueError (было: вся сумма, признак молча не учитывался)."""
    if received_date is not None and period_year is not None and received_date.year != period_year:
        return 0.0                                     # НК ст. 245 п. 2: «признается в том налоговом периоде, в котором такая компенсация получена»
    if insurance_for_fixed_assets:
        # I11b (возврат аудитора): страховая выплата в возмещение ущерба названа в тексте пп. 3) и из него исключена при утрате, порче застрахованных
        # фиксированных активов (НК ст. 245 п. 1 пп. 3), sources/nk/st_0245.txt:5); «другие компенсации» пп. 6) её не захватывают. Без subitem: пп. 3)
        # (было ValueError); с subitem не 3: противоречивый вход, ValueError (было: вся сумма молча)
        if subitem is None:
            subitem = 3
        elif subitem != 3:
            raise ValueError('НК ст. 245 п. 1 пп. 3): страховая выплата в возмещение ущерба относится к пп. 3), а указан subitem=%r' % (subitem,))
    if subitem is None:
        if (insurance_for_fixed_assets or not deducted_before or not recognized_doubtful or not for_costs or not non_accumulative
                or not deducted_in_prior_period):
            raise ValueError('НК ст. 245 п. 1: исход зависит от подпункта (условие о вычете только в пп. 1), 4)-6), исключение страховых выплат '
                             'только в пп. 3)): укажите subitem 1-6')
        return amount
    if subitem not in (1, 2, 3, 4, 5, 6):
        raise ValueError(subitem)
    if subitem == 1:
        return amount if (deducted_before and recognized_doubtful) else 0.0
    if subitem == 2:
        return amount if for_costs else 0.0
    if subitem == 4:
        return amount if (deducted_before and non_accumulative) else 0.0
    if subitem == 5:
        return amount if (deducted_before and deducted_in_prior_period) else 0.0
    if subitem in COMPENSATION_DEDUCTED_245:      # пп. 6)
        return amount if deducted_before else 0.0
    if subitem == 3 and insurance_for_fixed_assets and insured_fixed_asset and loss_or_damage:
        return 0.0
    return amount


def free_property_income(value: float, accounting_value: Optional[float] = None, document_value_with_vat: Optional[float] = None) -> float:
    """НК ст. 246: стоимость безвозмездно полученного имущества, работ, услуг по данным бухучёта (accounting_value), иначе value; период получения.
    П. 3: «но не ниже стоимости, указанной в документе ... с учетом налога на добавленную стоимость» (document_value_with_vat). Пример: бухучёт 800 000,
    договор 1 000 000 + НДС 160 000: доход 1 160 000."""
    base = accounting_value if accounting_value is not None else value
    return max(base, document_value_with_vat) if document_value_with_vat is not None else base


def business_sale_result(price: float, assets_book: float, liabilities_book: float) -> tuple[float, float]:
    """НК ст. 247: результат = цена продажи - балансовая стоимость передаваемых активов + балансовая стоимость передаваемых обязательств.
    Положительный доход; отрицательный результат вычитается по ст. 258 п. 11. Возвращает (доход, вычет)."""
    r = price - assets_book + liabilities_book
    return (r, 0.0) if r > 0 else (0.0, -r)


def inventory_method_change_income(positive_difference: float) -> float:
    """НК ст. 248: положительная разница при переходе на иной метод оценки запасов признаётся доходом."""
    return max(positive_difference, 0.0)


def landfill_fund_misuse_income(amount_set_by_authority: float) -> float:
    """НК ст. 249: сумма нецелевого использования средств ликвидационного фонда полигонов, установленная уполномоченным органом, доход."""
    return amount_set_by_authority


# --- М-1 часть 40 (обязательный список аудитора 5, № 49-51): варианты с «неизвестно» (nk/core/tri.py) ---
from nk.core.tri import UNKNOWN, by_cases3


def _unk_i(x) -> bool:
    return x is None or x is UNKNOWN


def writeoff_income_3vl(amount, vat: float = 0.0, limitation_expired=UNKNOWN, creditor_released=UNKNOWN, unclaimed_at_liquidation=UNKNOWN,
                        court_no_claim=UNKNOWN, to_be_satisfied: float = 0.0, doubtful=UNKNOWN, transferred_with_enterprise=UNKNOWN,
                        liquidation_check=UNKNOWN, reading_242: str = 'A'):
    """Вариант writeoff_income с «неизвестно» (М-1): НК ст. 242 п. 1 пп. 1)-4), п. 3, п. 4. Семь фактов не подставляются: прекращение требования
    кредитором (пп. 1)), невостребованность при ликвидации (пп. 2)), истечение исковой давности (пп. 3)), судебный акт (пп. 4)), признание обязательства
    сомнительным (п. 3), передача при продаже предприятия как имущественного комплекса (п. 4) (в основной функции эти шесть по умолчанию «нет»: дохода нет)
    и liquidation_check (К-1.5: при ликвидации предусмотрены ликвидационная проверка или камеральный контроль, ч. 2 пп. 2); в основной функции по
    умолчанию «да»). reading_242: переключатель развилки Р3.9-К242, не факт.
    Факт: True, False, None или UNKNOWN. Исход известен, если он один при всех значениях незаданных фактов: установлено п. 3 или п. 4: 0; установлено, что ни
    одного основания п. 1 нет: 0; сумма без НДС не больше 0 (вариант А): 0; основание установлено, п. 3 и п. 4 установлены как «нет» и сумма
    to_be_satisfied (вычитается только по ч. 2 пп. 2)) равна 0 либо ответы о пп. 2) и о проверке заданы: сумма (в варианте Б при ненулевом НДС нужны
    ещё ответы о пп. 2) и о проверке либо установленное основание из перечня п. 2). Размер обязательства не задан: UNKNOWN.
    Пример: 1 160 000 с НДС 160 000, истёк срок исковой давности, остальное не задано: UNKNOWN (0, если обязательство признано сомнительным; иначе 1 000 000)."""
    if _unk_i(amount) or _unk_i(vat) or _unk_i(to_be_satisfied):
        return UNKNOWN
    tf = (True, False)
    return by_cases3(writeoff_income, {'limitation_expired': tf, 'creditor_released': tf, 'unclaimed_at_liquidation': tf, 'court_no_claim': tf,
                                       'doubtful': tf, 'transferred_with_enterprise': tf, 'liquidation_check': tf},
                     amount=amount, vat=vat, limitation_expired=limitation_expired, creditor_released=creditor_released,
                     unclaimed_at_liquidation=unclaimed_at_liquidation, court_no_claim=court_no_claim, to_be_satisfied=to_be_satisfied,
                     doubtful=doubtful, transferred_with_enterprise=transferred_with_enterprise, liquidation_check=liquidation_check,
                     reading_242=reading_242)


def compensation_income_3vl(amount, deducted_before=UNKNOWN, insurance_for_fixed_assets=UNKNOWN, subitem: Optional[int] = None):
    """Вариант compensation_income с «неизвестно» (М-1): НК ст. 245 п. 1. Не подставляются: deducted_before (пп. 1): «ранее признанных сомнительными и
    отнесенных на вычеты», пп. 4): «ранее отнесенных на вычеты страхователем», пп. 5): «произвел на сумму таких расходов уменьшение налогооблагаемого дохода»,
    пп. 6): «которые ранее были отнесены на вычеты»; в основной функции по умолчанию «да») и insurance_for_fixed_assets (пп. 3): «за исключением страховых выплат
    при утрате, порче застрахованных фиксированных активов»; по умолчанию «нет»). subitem (К-1.4): номер подпункта п. 1, не факт, а вид выплаты, названный
    вызывающим: при заданном подпункте факт, которого в его тексте нет, результата не меняет (пп. 2): оба; пп. 3): вычет; пп. 1), 4)-6): страховая выплата).
    Без subitem (None или UNKNOWN) подпункт тоже не установлен: перебор 1-6 (пачка p19; раньше оба факта действовали вместе для всех видов).
    Исход известен, если он один при всех значениях незаданных фактов (нулевая сумма; вычет «да» и страховой выплаты по фиксированным активам нет: сумма).
    Пример: 1 000 000, вычет «да», страховой признак не задан: UNKNOWN (0 или 1 000 000); вычет «нет», подпункт не задан: UNKNOWN (пп. 2), 3) доход,
    пп. 1), 4)-6) 0); subitem=2 (бюджетные средства), факты не заданы: 1 000 000."""
    if _unk_i(amount):
        return UNKNOWN
    cases = {'deducted_before': (True, False), 'insurance_for_fixed_assets': (True, False)}
    if _unk_i(subitem):
        # пачка p19: основная функция без подпункта при зависимом от него исходе даёт ValueError; здесь подпункт не задан: перебор 1-6
        cases['subitem'] = (1, 2, 3, 4, 5, 6)
    if not _unk_i(subitem) and subitem != 3 and _unk_i(insurance_for_fixed_assets):
        insurance_for_fixed_assets = False      # I11b: признак страховой выплаты в подпунктах кроме 3) не действует (основная функция: ValueError при True)

    def _case(amount, deducted_before, insurance_for_fixed_assets, subitem):
        # I11b: страховая выплата в возмещение ущерба это пп. 3) (ст. 245 п. 1 пп. 3)): при переборе подпунктов она сводится к пп. 3)
        if insurance_for_fixed_assets and subitem is not None and subitem != 3 and subitem not in given_sub:
            subitem = 3
        return compensation_income(amount, deducted_before, insurance_for_fixed_assets, subitem)
    given_sub = () if _unk_i(subitem) else (subitem,)
    return by_cases3(_case, cases, amount=amount,
                     deducted_before=deducted_before, insurance_for_fixed_assets=insurance_for_fixed_assets, subitem=subitem)


def free_property_income_3vl(value, accounting_value=UNKNOWN, document_value_with_vat=UNKNOWN):
    """Вариант free_property_income с «неизвестно» (М-1): НК ст. 246 п. 3: размер дохода «определяется по данным бухгалтерского учета ..., но не ниже стоимости,
    указанной в документе, оформленном в связи с передачей такого имущества, с учетом налога на добавленную стоимость». В основной функции None в обоих
    параметрах значит «такого основания нет» (берётся value; нижняя граница не применяется). Здесь каждый из двух параметров: число (установленная сумма),
    False (установлено, что отдельной суммы нет: по бухучёту берётся value, документа со стоимостью нет), None или UNKNOWN (не установлено).
    Не установлена стоимость по бухучёту или стоимость по документу: UNKNOWN (доход может быть любым не ниже известной из двух сумм).
    Пример: бухучёт 800 000, документ не задан: UNKNOWN; документ 1 160 000: 1 160 000; документа нет (False): 800 000."""
    if _unk_i(accounting_value) or _unk_i(document_value_with_vat):
        return UNKNOWN
    if accounting_value is False and _unk_i(value):
        return UNKNOWN
    return free_property_income(value, None if accounting_value is False else accounting_value,
                                None if document_value_with_vat is False else document_value_with_vat)
