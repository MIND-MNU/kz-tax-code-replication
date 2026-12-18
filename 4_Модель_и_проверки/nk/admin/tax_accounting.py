"""Налоговый учёт: учётная политика и правила (НК ст. 202-204, глава 20)."""
import calendar
from datetime import date
from typing import Optional

POLICY_MIN_YEARS = {'separate_accounting': 1, 'cit_deduction_methods': 1, 'vat_credit_methods': 1}   # ст. 203 п. 4
VAT_CREDIT_RULE_PERIODS = 'не менее одного налогового периода по НДС в случае пп. 5) п. 2 ст. 487; иначе не менее одного календарного года'


def accounting_documents(mandatory_accounting: bool, saf_voluntary: bool = False, simplified_ip_without_accounting: bool = False) -> list:
    """НК ст. 202 п. 2, 4: состав учётной документации: бухгалтерская (для обязанных по закону о бухучёте), стандартный файл проверки (для добровольно представляющих), первичные учётные
    документы (для ИП на упрощённой декларации без обязанности ведения бухучёта), счёт-фактура, налоговые регистры, налоговые формы, налоговая учётная политика, иные документы."""
    out = []
    if mandatory_accounting:
        out.append('бухгалтерская документация')
    if saf_voluntary:
        out.append('стандартный файл проверки')
    if simplified_ip_without_accounting:
        out.append('первичные учётные документы')
    return out + ['счёт-фактура', 'налоговые регистры', 'налоговые формы', 'налоговая учётная политика', 'иные документы']


def policy_clauses_required(has_accounting_duty: bool) -> int:
    """НК ст. 203 п. 1: в налоговой учётной политике 10 положений (регистры, должности ответственных, раздельный учёт, раздельный учёт недропользования, методы вычетов и зачёта НДС,
    хеджирование, исламские ценные бумаги, нормы амортизации, код структурных подразделений, максимум цифр в номере счёта-фактуры); пп. 4), 8), 9), 10) не обязательны для лиц без
    обязанности ведения бухучёта: остаётся 6."""
    return 10 if has_accounting_duty else 6


def policy_min_term_years(kind: str, vat_credit_per_period_case: bool = False) -> Optional[int]:
    """НК ст. 203 п. 4: порядок раздельного учёта и методы отнесения на вычеты по КПН действуют не менее одного календарного года; методы зачёта НДС - не менее одного налогового
    периода по НДС (случай пп. 5) п. 2 ст. 487) и не менее одного календарного года в остальных случаях. Возвращает срок в годах (None: один налоговый период)."""
    if kind == 'vat_credit_methods' and vat_credit_per_period_case:
        return None
    return POLICY_MIN_YEARS[kind]


def policy_change_allowed(period_under_complex_or_thematic_audit: bool = False, period_under_appeal: bool = False, period_audited: bool = False) -> bool:
    """НК ст. 203 п. 6: нельзя менять налоговую учётную политику: проверяемого периода (в период комплексной и тематической проверок); обжалуемого периода (в срок подачи и рассмотрения
    жалобы на уведомление о результатах проверки с учётом восстановленного срока); по налоговым периодам, по которым произведена налоговая проверка."""
    return not (period_under_complex_or_thematic_audit or period_under_appeal or period_audited)


def policy_change_effective_early(change_date: date, period_start: date, kind: str) -> bool:
    """НК ст. 203 п. 4: изменения порядка раздельного учёта и методов вычетов не могут действовать менее одного календарного года: изменение допустимо с начала следующего календарного года."""
    return change_date <= period_start and kind in POLICY_MIN_YEARS


def accrual_recognition_date(performed_or_shipped: Optional[date], cash_date: Optional[date]) -> Optional[date]:
    """НК ст. 204 п. 1, 2: метод начисления: результаты операций признаются по факту совершения (выполнения работ, оказания услуг, отгрузки и передачи товаров покупателю или его доверенному
    лицу, оприходования имущества), а не со дня получения или выплаты денег. Возвращает дату признания (cash_date игнорируется)."""
    return performed_or_shipped


def inventory_tax_value(carrying_value: float, nrv_writedown: float = 0.0, nrv_reversal: float = 0.0) -> float:
    """НК ст. 204 п. 5 часть первая: учёт запасов по МСФО, но в целях налогообложения стоимость запасов определяется без учёта списания до чистой возможной цены продажи и без восстановления
    ранее проведённого списания. Налоговая стоимость = балансовая + списание до ЧВЦП - восстановление. Пример: балансовая 80, списание 20: налоговая стоимость 100."""
    return carrying_value + nrv_writedown - nrv_reversal


def inventory_method_change_start(change_date: date, year: int) -> date:
    """НК ст. 204 п. 5 часть вторая: переход на другой метод оценки запасов производится с начала налогового периода."""
    return date(year, 1, 1)


def fx_adjustment_treatment(general_ifrs: bool, art237_p4: bool = False, art256: bool = False, art257_p7: bool = False, art288: bool = False) -> str:
    """НК ст. 204 п. 4, 6: курсовая разница и корректировка (индексация) обязательства (требования) в тенге из-за курса: по МСФО и бухгалтерскому законодательству, кроме случаев п. 4 ст. 237,
    ст. 256, п. 7 ст. 257 и ст. 288 (там специальные правила налогового кодекса)."""
    return 'специальные правила НК' if (art237_p4 or art256 or art257_p7 or art288) else 'по МСФО'


def tax_currency() -> str:
    """НК ст. 204 п. 1: налоговый учёт ведётся в теңге."""
    return 'KZT'


def _end_of_year_plus(year: int, years: int) -> date:
    return date(year + years, 12, 31)


def retention_end(obligation_period_year: int, limitation_years: int, kind: str = 'general', last_depreciation_year: Optional[int] = None,
                  inclusion_year: Optional[int] = None, disposal_year: Optional[int] = None, agreement_end_year: Optional[int] = None,
                  obligation_quarter: Optional[int] = None, limitation_expiry_date: Optional[date] = None, agreement_end_date: Optional[date] = None,
                  agreement_other_termination: bool = False) -> date:
    """НК ст. 206 п. 3-5: срок хранения учётной документации. Общий (п. 3): до истечения срока исковой давности по ст. 65 (3 или 5 лет, nk/admin/obligation.py limitation_years), но не менее пяти
    лет, начиная с налогового периода, следующего за периодом исчисления обязательства. Актив I группы и отдельные группы ст. 303-313 (п. 4 ч. 1): пять лет с периода, следующего за последним
    периодом начисления амортизации (last_depreciation_year). Актив II, III, IV групп (п. 4 ч. 2): срок давности, не менее пяти лет, с периода, следующего за периодом включения в стоимостный баланс
    (inclusion_year). Неамортизируемый актив (п. 4 ч. 3): пять лет с периода, следующего за периодом выбытия (disposal_year). Налоговые преференции раздела 17 (п. 5): срок давности
    по ст. 65, но не короче общего срока п. 3 (как в п. 4: берётся более длинный); для договорных преференций срок давности по ст. 65 п. 4 пп. 2): срок действия договора (agreement_end_year)
    и пять лет (Н2-4-39 снята). Если срок по п. 4 больше срока п. 3, действует более длинный. Возвращает последний день хранения (конец года).
    obligation_quarter (1-4): налоговый период квартал (НДС): хранение с квартала, следующего за кварталом исчисления, срок давности после окончания квартала (ст. 65 п. 3):
    последний день хранения - последний день того же квартала через max(limitation_years, 5) лет (I квартал 2026: 31.03.2031).
    limitation_expiry_date: последний день срока исковой давности по ст. 65 для данного вида налога (ст. 206 п. 3 «для каждого вида налога»), если он отличен от
    limitation_years лет после периода: п. 4 пп. 1) (признание объекта преференций), п. 5 (контракт на недропользование), п. 6 (начало течения после иного периода),
    п. 8 (продление), п. 9 (приостановление). Считает вызывающий функциями nk/admin/obligation.py: limitation_end_special, limitation_start_end, limitation_expiry,
    limitation_suspension_days; хранение не короче этого срока и не короче пяти лет.
    agreement_end_date (ст. 65 п. 4 пп. 2), kind='preference'): дата истечения срока соглашения: пять лет «с даты истечения» (30.06.2030: 30.06.2035);
    agreement_other_termination=True: иное прекращение, пять лет с 1 января следующего года (nk.admin.obligation.limitation_end_special('agreement'))."""
    base_years = max(limitation_years, 5)
    if obligation_quarter is not None:
        if obligation_quarter not in (1, 2, 3, 4):
            raise ValueError(f'obligation_quarter: {obligation_quarter!r}, допустимо 1-4')
        qm = 3 * obligation_quarter       # ст. 206 п. 3 ч. 2, ст. 65 п. 3: от окончания квартала исчисления
        general = date(obligation_period_year + base_years, qm, calendar.monthrange(obligation_period_year + base_years, qm)[1])
    else:
        general = _end_of_year_plus(obligation_period_year + 1, base_years - 1)     # период, следующий за периодом исчисления
    if limitation_expiry_date is not None:
        general = max(general, limitation_expiry_date)   # ст. 206 п. 3: «до истечения срока исковой давности, установленного статьей 65 ... но не менее пяти лет»
    if kind == 'general':
        return general
    if kind == 'preference':
        pref = _end_of_year_plus(obligation_period_year + 1, limitation_years - 1)
        if agreement_end_year is not None:    # ст. 65 п. 4 пп. 2): срок договора и пять лет
            pref = max(pref, _end_of_year_plus(agreement_end_year + 1, 4))
        if agreement_end_date is not None:    # ст. 65 п. 4 пп. 2): «с даты истечения срока действия» или с 1 января года, следующего за годом иного прекращения
            from nk.admin.obligation import limitation_end_special
            pref = max(pref, limitation_end_special('agreement', agreement_end_date, agreement_other_termination))
        return max(general, pref)
    if kind == 'asset_group_1' and last_depreciation_year is not None:
        return max(general, _end_of_year_plus(last_depreciation_year + 1, 4))
    if kind == 'asset_group_2_4' and inclusion_year is not None:
        return max(general, _end_of_year_plus(inclusion_year + 1, base_years - 1))
    if kind == 'non_depreciable' and disposal_year is not None:
        return max(general, _end_of_year_plus(disposal_year + 1, 4))
    raise ValueError(kind)


def retention_duty_after_reorganization(successors: list) -> list:
    """НК ст. 206 п. 6: при реорганизации обязанность хранения учётной документации реорганизованного лица переходит к правопреемнику (правопреемникам)."""
    return list(successors)


def documentation_language_ok(languages: list) -> bool:
    """НК ст. 206 п. 1: учётная документация составляется на казахском и (или) русском языках; налоговый орган вправе потребовать перевод документов на иностранном языке."""
    return all(l in ('kk', 'ru') for l in languages)


# --- ст. 210, 211: раздельный налоговый учёт (общие правила; для недропользователей см. nk/subsoil/accounting.py, ст. 757) ---
SEPARATE_CATEGORIES = ('activity', 'subsoil_contract', 'low_profit_field', 'trust_management', 'joint_activity', 'turnover', 'income_kind', 'construction_object', 'tax_rate')


def separate_accounting_duty(category: str, special_conditions: bool) -> bool:
    """НК ст. 210 п. 1, 2: раздельный налоговый учёт по категориям (вид деятельности, контракт на недропользование, низкорентабельное и т. п. месторождение, доверительное управление, совместная
    деятельность, оборот по реализации, вид дохода, объект строительства, ставка налога), для которых кодекс предусматривает иные условия налогообложения (в том числе уменьшение налога, освобождение,
    специальный налоговый режим). Учёт обязаны вести уполномоченный представитель по совместной деятельности, учредитель доверительного управления или доверительный управляющий."""
    return category in SEPARATE_CATEGORIES and special_conditions


def simplified_regime_split(income_special_regime: float, income_general_order: float) -> dict:
    """НК ст. 210 п. 3: налогоплательщик на упрощённой декларации обязан вести раздельный учёт доходов, облагаемых в общеустановленном порядке, отдельно от спецрежима; налогообложение каждой части по
    своим правилам, объединять нельзя (п. 1 часть последняя)."""
    return {'special_regime_base': income_special_regime, 'general_order_base': income_general_order}


def declarations_required(has_simplified_regime_income: bool = False, has_farm_regime_income: bool = False, has_other_income: bool = False, vat_art_490_activity: bool = False,
                          vat_other_activity: bool = False, categories_with_separate_accounting: int = 0) -> list:
    """НК ст. 210 п. 8: отчётность - в целом по всей деятельности, кроме: декларации КПН, декларации ИПН по предпринимательской деятельности и декларации по НДС при раздельной деятельности по ст. 490.
    Отдельно: декларация по упрощённому спецрежиму по видам доходов спецрежима; по спецрежиму КФХ по доходам режима; КПН или ИПН по прочим доходам; единая декларация КПН или ИПН по всей
    деятельности с приложениями по каждой выделяемой категории (если нет случаев п. 8 пп. 4)); НДС отдельно по деятельности ст. 490 и по иной."""
    out = []
    if has_simplified_regime_income:
        out.append('декларация по упрощённому режиму')
    if has_farm_regime_income:
        out.append('декларация по режиму КФХ')
    if has_other_income and (has_simplified_regime_income or has_farm_regime_income):
        out.append('декларация КПН или ИПН по прочим доходам')
    elif categories_with_separate_accounting:
        out.append(f'единая декларация КПН или ИПН с {categories_with_separate_accounting} приложениями')
    if vat_art_490_activity:
        out.append('декларация по НДС по деятельности ст. 490')
    if vat_other_activity:
        out.append('декларация по НДС по иной деятельности')
    return out


def default_allocation_method(policy_method: Optional[str], kind: str = 'common', reading: str = 'A', tax_audit: bool = True) -> Optional[str]:
    """НК ст. 211 п. 4 последняя часть: если в налоговой учётной политике метод распределения общих доходов и расходов не установлен, налоговые органы при проверке распределяют по методу пп. 1)
    (по удельному весу прямых доходов). Для косвенных доходов и расходов (kind='indirect', распределяются только между выделяемыми категориями, п. 2 ч. 4)
    такого правила нет: развилка Р2-3-30. reading='A' (по умолчанию): метод пп. 1) и для косвенных; reading='B': метод Кодексом не задан (None).
    tax_audit (по умолчанию True): распределение налоговым органом «в ходе проведения налоговой проверки» (sources/nk/st_0211.txt строка 26); False (налогоплательщик
    сам, вне проверки): метод нормой не задан, None. kind вне ('common', 'indirect') (прямые доходы и расходы, п. 2 ч. 3, не распределяются) и reading вне ('A', 'B'): ValueError."""
    if kind not in ('common', 'indirect'):
        raise ValueError(f"kind: {kind!r}, допустимо 'common', 'indirect' (прямые доходы и расходы по ст. 211 п. 2 ч. 3 не распределяются)")
    if reading not in ('A', 'B'):
        raise ValueError(f"reading: {reading!r}, допустимо 'A', 'B'")
    if policy_method:
        return policy_method
    if not tax_audit:
        return None       # ст. 211 п. 4 последняя часть: правило метода пп. 1) только для налоговых органов при проверке
    if kind == 'indirect' and reading == 'B':
        return None
    return 'direct_income'


def derivative_ops_are_subsoil() -> bool:
    """НК ст. 210 п. 6: операции с ПФИ не относятся к операциям по недропользованию (контрактной деятельности)."""
    return False


def allocate_common_art211_p3(shares: dict, fixed_asset_expenses: float = 0.0, interest_deduction_art263: float = 0.0, positive_fx: float = 0.0, negative_fx: float = 0.0,
                              direct_fx: dict | None = None, taxes: float = 0.0) -> dict:
    """НК ст. 211 п. 3: распределение общих и косвенных расходов между выделяемой категорией и прочей деятельностью (shares: деятельность -> доля, сумма 1, метод п. 4):
    - по фиксированным активам распределяются расходы по ним, включая амортизацию и последующие расходы (fixed_asset_expenses);
    - по вознаграждениям распределяется общая сумма вычета по ст. 263 (interest_deduction_art263), а не начисленные суммы;
    - курсовая разница: если не относится к категории по прямой причинно-следственной связи (direct_fx: деятельность -> сумма), распределяется итоговое сальдо за период
      (положительная минус отрицательная, positive_fx - negative_fx; параметры задают только не отнесённую прямо часть), а не каждая операция;
    - налоги, подлежащие вычету как общие или косвенные, распределяются по п. 4 без распределения объектов налогообложения (taxes).
    Пример: курсовая разница +100 и -70 при долях 80/20: сальдо 30 -> 24 и 6; при direct_fx {'A': 10} и тех же долях A 10 + 24 = 34, B 6. Возвращает деятельность -> {'assets', 'interest', 'fx', 'taxes'}."""
    total = sum(shares.values())
    out = {k: {'assets': fixed_asset_expenses * v / total, 'interest': interest_deduction_art263 * v / total, 'fx': (direct_fx or {}).get(k, 0.0), 'taxes': taxes * v / total}
           for k, v in shares.items()}
    # сальдо курсовой разницы, не отнесённой прямо (положительная минус отрицательная), распределяется по долям и при заданной direct_fx
    net = positive_fx - negative_fx
    for k, v in shares.items():
        out[k]['fx'] += net * v / total
    return out
