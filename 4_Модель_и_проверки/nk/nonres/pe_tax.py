"""Нерезидент через постоянное учреждение в РК (НК ст. 688-691): совокупный годовой доход, вычеты, налог на чистый доход, налог у источника при наличии ПУ,
налог при нарушении регистрации."""
from datetime import date, timedelta
from typing import Optional
from nk.kpn.core import rate as activity_rate
from nk.nonres.rates import tax_at_source
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

RATE_NET_INCOME = 0.15          # ст. 689 п. 1 (и ст. 357 п. 1 пп. 4))
RATE_AGENT_PE = 0.20            # ст. 690 п. 1, ст. 691 п. 1


# --- ст. 688 ---
def pe_gross_income(kz_source_679: float = 0.0, other_237_p1: float = 0.0, abroad_via_pe_staff: float = 0.0, head_office_similar_activity: float = 0.0,
                    related_to_pe_activity: bool = True, received_after_start: bool = True, fx_gain_excess_over_loss_internal: float = 0.0) -> float:
    """НК ст. 688 п. 2: совокупный годовой доход ПУ: 1) доходы из источников в РК (п. 1 ст. 679); 2) доходы по п. 1 ст. 237, не включённые в пп. 1); 3) доходы из-за пределов РК,
    в т. ч. через работников или иной персонал; 4) доходы нерезидента и его подразделений в других государствах от деятельности в РК, идентичной или аналогичной деятельности ПУ.
    Включаются только доходы, связанные с деятельностью ПУ и полученные (подлежащие получению) с даты начала деятельности в РК (часть вторая). Положительное превышение
    курсовой разницы над отрицательной по обязательствам перед нерезидентом и другим его подразделением не включается (fx_gain_excess_over_loss_internal)."""
    if not (related_to_pe_activity and received_after_start):
        return 0.0
    total = kz_source_679 + other_237_p1 + abroad_via_pe_staff + head_office_similar_activity
    return max(total - max(fx_gain_excess_over_loss_internal, 0.0), 0.0)


def pe_arm_length_income(actual_income: float, separate_entity_income: float, joint_project_or_goods_sale_to_foreign_branch: bool) -> float:
    """НК ст. 688 п. 3, 4, 5: доход ПУ при совместной деятельности нерезидента и ПУ по одному проекту (или связанным), а также при реализации товаров ПУ другим подразделением за
    пределами РК: доход, который ПУ мог бы получить как отдельное юридическое лицо на таких же или аналогичных условиях (с учётом законодательства о трансфертном ценообразовании)."""
    return separate_entity_income if joint_project_or_goods_sale_to_foreign_branch else actual_income


def pe_deductible_expense(amount: float, kind: str, directly_related: bool = True, documented: bool = True, deductible_under_code: bool = True,
                          mgmt_admin_related_to_pe_activity: bool = False) -> float:
    """НК ст. 688 п. 6, 7: на вычеты относятся расходы, непосредственно связанные с получением доходов ПУ, где бы ни были понесены (если не исключены Кодексом). Не вычитаются:
    внутренние платежи нерезидента ПУ: роялти, гонорары, сборы и иные платежи за пользование собственностью или ИС нерезидента ('royalty'); доходы за услуги нерезидента ПУ ('services');
    вознаграждения по займам от нерезидента ПУ ('loan_interest'); не связанные с доходами; недокументированные; управленческие и общеадминистративные расходы нерезидента, не связанные
    с деятельностью ПУ (п. 2 ст. 708) ('mgmt_admin' при mgmt_admin_related_to_pe_activity=False). kind: 'royalty', 'services', 'loan_interest', 'mgmt_admin', 'other'."""
    if not (directly_related and documented and deductible_under_code):
        return 0.0
    if kind in ('royalty', 'services', 'loan_interest'):
        return 0.0
    if kind == 'mgmt_admin' and not mgmt_admin_related_to_pe_activity:
        return 0.0
    return max(amount, 0.0)


def pe_fx_loss_not_deductible(negative_diff: float, positive_diff: float) -> float:
    """НК ст. 688 п. 8: превышение суммы отрицательной курсовой разницы над суммой положительной по обязательствам ПУ перед нерезидентом и другим его подразделением на вычеты
    не относится. Возвращает невычитаемую сумму: max(отрицательная - положительная, 0). Пример: отрицательная 50, положительная 20: не вычитается 30."""
    return max(negative_diff - positive_diff, 0.0)


# --- ст. 689 ---
def pe_net_income(taxable_income_adjusted: float, activity: str = 'other', year: int = 2026) -> float:
    """НК ст. 689 п. 1: чистый доход = налогооблагаемый доход (после уменьшений доходов и расходов гл. 24 и убытков гл. 35) минус КПН, исчисленный по ставке ст. 357 п. 2 от
    этого же дохода. Пример: 100 000 000 тг, ставка 20%: КПН 20 000 000, чистый доход 80 000 000."""
    ti = max(taxable_income_adjusted, 0.0)
    return ti - ti * activity_rate(activity, year)


def pe_tax_on_net_income(taxable_income_adjusted: float, activity: str = 'other', year: int = 2026) -> float:
    """НК ст. 689 п. 1: налог на чистый доход 15%. Итог на 100 000 000 тг дохода при ставке 20%: 12 000 000 (эффективная нагрузка на ПУ: 0,2 + 0,15 × 0,8 = 32% всего: см. Н2.3-6)."""
    return pe_net_income(taxable_income_adjusted, activity, year) * RATE_NET_INCOME


def pe_total_burden(taxable_income_adjusted: float, activity: str = 'other', year: int = 2026, shares: Optional[dict] = None,
                    treaty_net_rate: Optional[float] = None, art330_net_reading: str = 'A', **rate_kw) -> float:
    """НК ст. 357 п. 2, 689: КПН по ставке вида деятельности плюс налог на чистый доход.
    shares {вид деятельности: доля налогооблагаемого дохода} (сумма долей 1; по умолчанию {activity: 1}): ставки ст. 357 п. 2 применяются к доходу по каждому виду
    (sources/nk/st_0357.txt строки 8-17; ст. 345 п. 1: сложение по видам деятельности). Пример: с/х производитель, половина дохода от иной деятельности: {'agri': 0.5, 'other': 0.5}.
    rate_kw передаются в nk.kpn.core.rate: agri_own_production, coop_meets_pp1, npo_art330 (ст. 357 п. 2 пп. 3) «кроме применяющих статью 330»: 20%),
    social_reading и social_share (развилка Р3.2-11), bank_second_tier, bank_sme_lending (пп. 4): доход от кредитования субъектов предпринимательства 20%).
    npo_art330=True: исчисленный КПН уменьшается на 100% (ст. 330, sources/nk/st_0330.txt строка 2), к уплате КПН 0. Чистый доход (ст. 689 п. 1, sources/nk/st_0689.txt строка 6)
    минус КПН, «исчисленного путем произведения ставки, установленной статьей 357»: art330_net_reading 'A' (по умолчанию): вычитается КПН по ставке ст. 357 до уменьшения
    (100 000 000: 0 + 80 000 000 x 15% = 12 000 000); 'B': вычитается КПН после уменьшения (0): 100 000 000 x 15% = 15 000 000.
    treaty_net_rate: сниженная ставка налога на чистый доход по международному договору (ст. 713 п. 1, при документе о резидентстве на дату декларации); по умолчанию 15%."""
    if art330_net_reading not in ('A', 'B'):
        raise ValueError(f"art330_net_reading: 'A' или 'B', получено {art330_net_reading!r}")
    if shares is None:
        shares = {activity: 1.0}
    if abs(sum(shares.values()) - 1.0) > 1e-9 or any(v < 0 for v in shares.values()):
        raise ValueError(f'shares: неотрицательные доли с суммой 1, получено {shares!r}')
    ti = max(taxable_income_adjusted, 0.0)
    kpn_computed = sum(ti * v * activity_rate(a, year, **rate_kw) for a, v in shares.items())
    kpn_paid = 0.0 if rate_kw.get('npo_art330', False) else kpn_computed
    net = ti - (kpn_computed if art330_net_reading == 'A' else kpn_paid)
    return kpn_paid + net * (RATE_NET_INCOME if treaty_net_rate is None else treaty_net_rate)


def pe_net_income_tax_deadline(declaration_deadline: date, reading_64: str = 'B') -> date:
    """НК ст. 689 п. 3: уплата налога на чистый доход по месту нахождения ПУ в течение десяти календарных дней после срока сдачи декларации по КПН.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(declaration_deadline + timedelta(days=10), reading_64)


# --- ст. 690 ---
def agent_pe_withholding_applies(payment_kind: str, contract_with_branch_or_pe: bool, invoice_from_branch_or_pe: bool) -> bool:
    """НК ст. 690 п. 1: агент удерживает КПН 20% без вычетов при выплате нерезиденту, имеющему зарегистрированное ПУ, дохода: 1) от работ, услуг на территории РК; 2) получаемого нерезидентом
    и его подразделениями в других государствах от деятельности в РК, идентичной или аналогичной деятельности ПУ; 3) от совместной с ПУ деятельности по одному проекту. Только при
    одновременном отсутствии контракта с подразделением или ПУ без филиала/представительства и счёта-фактуры, выписанного филиалом, представительством или ПУ. payment_kind: 'work_service_kz',
    'same_activity', 'joint_project'."""
    if payment_kind not in ('work_service_kz', 'same_activity', 'joint_project'):
        return False
    return not contract_with_branch_or_pe and not invoice_from_branch_or_pe


def agent_pe_withholding(income: float) -> float:
    """НК ст. 690 п. 1: 20% без вычетов."""
    return max(income, 0.0) * RATE_AGENT_PE


def pe_credit_for_withheld(pe_tax_computed: float, withheld: float, documents_present: bool, carry_forward_in: float = 0.0,
                           carry_forwards_by_year: Optional[dict] = None, current_year: Optional[int] = None, limitation_years: int = 3,
                           income_related_to_pe: bool = True, carry_forward_in_year: Optional[int] = None, limitation_start: str = 'A',
                           withholding_dates: Optional[dict] = None, agreement_end_year: Optional[int] = None, agreement_reading: str = 'A',
                           extended_years: Optional[set] = None) -> dict:
    """НК ст. 690 п. 2 пп. 4): исчисленный ПУ налог уменьшается на удержанный у источника КПН (при наличии подтверждающих документов); положительная разница между удержанным и
    исчисленным переносится на последующие периоды в пределах срока исковой давности (ст. 65 п. 2: nk/admin/obligation.py::limitation_years). Возвращает (к уплате, перенос).
    Пример: исчислено 12 000 000, удержано 20 000 000: к уплате 0, перенос 8 000 000.
    income_related_to_pe (ст. 690 п. 2 пп. 1), 4), п. 3; sources/nk/st_0690.txt строки 10, 13-15): зачитывается налог, удержанный с доходов п. 1, включённых в доход ПУ;
    False: удержанное в зачёт и перенос не идёт (возврат по международному договору, п. 3, treaty_refund_not_related). По умолчанию True.
    Переносы по годам возникновения (carry_forwards_by_year {год: сумма}, current_year, limitation_years): перенос вне срока исковой давности не зачитывается и отсекается.
    Срок для разницы года y (ст. 65 п. 3, sources/nk/st_0065.txt строка 15, «после окончания соответствующего налогового периода»): действует, если current_year - y <= limitation_years.
    Развилка Р-29 (docs/razvilki.md): limitation_start 'A' (по умолчанию): от конца периода возникновения; 'B': срок идёт до подачи декларации за год использования, ещё один год.
    Развилка Р2-4-15 (docs/v2/razvilki.md), вариант Б: withholding_dates {год: дата удержания}: для этих лет срок limitation_years лет со дня удержания; перенос зачитывается
    в периоде current_year, если срок не истёк к 31 декабря current_year (без withholding_dates: вариант А, от конца года).
    ст. 65 п. 4 пп. 2) (строка 18), развилка Р2-1-3: agreement_end_year (год окончания соглашения с преференциями раздела 17, по умолчанию None): при agreement_reading 'A'
    срок период соглашения и пять лет: перенос действует, если current_year <= agreement_end_year + 5; 'B': п. 4 к переносу не применяется (срок по п. 3).
    ст. 65 п. 8 пп. 3), 4) (строки 33-34): extended_years: годы, по которым срок продлён до исполнения решения по заявлению нерезидента на возврат налога по международному договору
    или по процедуре взаимного согласования (ст. 232): перенос этих лет действует при любом возрасте.
    carry_forward_in (сумма без года): без current_year принимается как действующий (совместимость); при заданном current_year давность без года не проверить, поэтому
    зачитывается только с carry_forward_in_year (иначе не зачитывается). При заданном current_year результат содержит carry_forward_by_year: остаток переноса по годам
    возникновения (зачёт начиная со старших лет, затем удержанное текущего года), чтобы при передаче в следующий год год не терялся."""
    if limitation_start not in ('A', 'B'):
        raise ValueError(f"limitation_start: 'A' или 'B', получено {limitation_start!r}")
    if agreement_reading not in ('A', 'B'):
        raise ValueError(f"agreement_reading: 'A' или 'B', получено {agreement_reading!r}")
    current = (withheld if documents_present else 0.0) if income_related_to_pe else 0.0
    if current_year is None:
        if carry_forwards_by_year:
            raise ValueError('нужен current_year')
        credit = current + max(carry_forward_in, 0.0)
        return {'to_pay': max(pe_tax_computed - credit, 0.0), 'carry_forward': max(credit - pe_tax_computed, 0.0)}
    from datetime import date as _date
    extra = 1 if limitation_start == 'B' else 0

    def _alive(y: int) -> bool:
        if extended_years and y in extended_years:
            return True
        if agreement_end_year is not None and agreement_reading == 'A' and current_year <= agreement_end_year + 5:
            return True
        if withholding_dates and y in withholding_dates:
            d = withholding_dates[y]
            try:
                end = d.replace(year=d.year + limitation_years + extra)
            except ValueError:    # 29 февраля
                end = d.replace(year=d.year + limitation_years + extra, day=28)
            return end >= _date(current_year, 12, 31)
        return current_year - y <= limitation_years + extra

    by_year = {}
    for y, v in (carry_forwards_by_year or {}).items():
        by_year[y] = by_year.get(y, 0.0) + max(v, 0.0)
    if carry_forward_in_year is not None:
        by_year[carry_forward_in_year] = by_year.get(carry_forward_in_year, 0.0) + max(carry_forward_in, 0.0)
    alive = sorted((y, v) for y, v in by_year.items() if _alive(y))
    if current > 0:
        alive.append((current_year, current))
    credit = sum(v for _, v in alive)
    need = max(pe_tax_computed, 0.0)
    left = {}
    for y, v in alive:
        use = min(v, need)
        need -= use
        if v - use > 0:
            left[y] = left.get(y, 0.0) + v - use
    return {'to_pay': max(pe_tax_computed - credit, 0.0), 'carry_forward': max(credit - pe_tax_computed, 0.0), 'carry_forward_by_year': left}


def treaty_refund_not_related(withheld: float, income_related_to_pe: bool, treaty_allows: bool = True) -> float:
    """НК ст. 690 п. 3: доходы по п. 1 не связаны с деятельностью ПУ: нерезидент вправе применить международный договор в части возврата удержанного КПН из бюджета."""
    return max(withheld, 0.0) if (not income_related_to_pe and treaty_allows) else 0.0


# --- ст. 691 ---
def unregistered_pe_withholding(income: float) -> float:
    """НК ст. 691 п. 1: доходы нерезидента от деятельности через ПУ, не вставшее на учёт: КПН у источника 20% без вычетов."""
    return max(income, 0.0) * RATE_AGENT_PE


def late_registration_tax(pe_tax_computed_retro: float, withheld_at_source: float, documents_present: bool) -> float:
    """НК ст. 691 п. 2: ПУ, вставшее на учёт с нарушением сроков, ретроспективно с даты начала деятельности исчисляет налоги (кроме обязательств налогового агента) и отражает объекты
    в первоначально представляемых декларациях; исчисленный КПН уменьшается на удержанный у источника налог при наличии документов. Возвращает сумму к уплате (без пени и штрафов,
    они в общей части)."""
    return max(pe_tax_computed_retro - (withheld_at_source if documents_present else 0.0), 0.0)
