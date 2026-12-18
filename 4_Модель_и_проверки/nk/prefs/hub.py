"""Участники «Астана Хаб» (НК ст. 738-741). Глава 82 действует до 01.01.2029 (ст. 848 п. 2 пп. 3))."""

SUNSET_YEAR = 2029
START_YEAR = 2026     # НК ст. 848 п. 1: Кодекс вводится в действие с 1 января 2026 года
INFO_SERVICES = ('research_design_adapt', 'tech_support', 'testing', 'training')
CONDITIONS = ('contract_lawful', 'labor_contracts_ok', 'staff_sufficient', 'staff_qualified', 'expenses_match')


def chapter_active(year: int) -> bool:
    """Примечание к главе 82: действует до 01.01.2029 (ст. 848 п. 2 пп. 3)): последний год 2028. Начало: ст. 848 п. 1 (sources/nk/st_0848.txt строка 2) «Настоящий Кодекс
    вводится в действие с 1 января 2026 года»: до 2026 года глава 82 не действует (действовал прежний кодекс)."""
    return START_YEAR <= year < SUNSET_YEAR


def link_coefficient(r_part: float, r_outsource_unrelated: float, r_outsource_related_abroad: float, r_acquisition: float,
                     uplift: float = 1.0) -> float:
    """НК ст. 740 п. 3: коэффициент взаимосвязи K, не более 1 (часть последняя). Сама формула в тексте sources приведена изображением и не извлечена
    (Р2-4-2): принято K = (Руч + Раутсорсинг1) * uplift / (Руч + Раутсорсинг1 + Раутсорсинг2 + Рприобр), uplift по умолчанию 1 (множитель
    не в тексте). При нулевом знаменателе K = 0."""
    num = (r_part + r_outsource_unrelated) * uplift
    den = r_part + r_outsource_unrelated + r_outsource_related_abroad + r_acquisition
    return 0.0 if den <= 0 else min(num / den, 1.0)


def ip_income(sale_ip: float, sale_goods_with_ip: float, royalty: float, damages: float, other_ip_income: float, exclusive_rights: bool = True) -> float:
    """НК ст. 740 п. 1 пп. 1)-5): доход от объектов ИС определяется только при исключительных имущественных правах правообладателя."""
    return (sale_ip + sale_goods_with_ip + royalty + damages + other_ip_income) if exclusive_rights else 0.0


def ip_reduction(ip_income_: float, k: float, rate: float = 0.20, literal: bool = False, exclusive_rights: bool = True,
                 tp_income: float | None = None) -> float:
    """НК ст. 740 п. 2: «сумма уменьшения КПН = произведение суммы дохода от ИС и коэффициента взаимосвязи». Буквально результат в тенге дохода, а не налога
    (Р2-4-2, вариант А, literal=True: уменьшение = доход * K, и оно не более исчисленного налога по этому доходу). Вариант Б (по умолчанию): уменьшается налог
    на долю дохода K: доход * K * ставка.
    exclusive_rights: ст. 740 п. 1 (sources/nk/st_0740.txt строка 11) «определяется при наличии исключительных имущественных прав правообладателя»: без них дохода от ИС
    нет, уменьшения 0. tp_income: ст. 740 п. 1 ч. 2 (строка 17): по международным деловым операциям доход определяется с учётом Закона «О трансфертном ценообразовании»
    (акта в sources нет): скорректированный доход передаёт вызывающий; если задан, берётся вместо ip_income_."""
    if not exclusive_rights:
        return 0.0
    if tp_income is not None:
        ip_income_ = tp_income
    k = min(k, 1.0)
    if literal:
        return min(max(ip_income_, 0.0) * k, max(ip_income_, 0.0) * rate)
    return max(ip_income_, 0.0) * k * rate


def info_services_reduction(income_by_kind: dict, conditions: dict, rate: float = 0.20, compliance_established: bool = True) -> float:
    """НК ст. 741 п. 1, 2: уменьшение КПН на 100% по доходам от услуг пп. 1)-4) п. 1 (исследование, анализ, проектирование, адаптация и настройка ПО;
    техподдержка; тестирование ПО; обучение пользователей ПО) при всех пяти условиях п. 2. Условия пп. 3)-5) устанавливаются порядком уполномоченного
    органа (часть вторая п. 2): здесь признаки на входе. compliance_established: соответствие условиям пп. 3)-5) установлено в порядке, определённом уполномоченным
    органом в сфере информатизации (ст. 741 п. 2 ч. 2, sources/nk/st_0741.txt строка 39; акта порядка в sources нет, факт передаёт вызывающий): False -> уменьшения нет."""
    if not compliance_established:
        return 0.0
    if not all(conditions.get(k, False) for k in CONDITIONS):
        return 0.0
    return sum(v for k, v in income_by_kind.items() if k in INFO_SERVICES) * rate


def hub_kpn(taxable_ip: float, k: float, taxable_info_by_kind: dict, conditions: dict, taxable_rest: float, year: int, conforms: bool = True,
            rate: float = 0.20, literal: bool = False, other_100pct: bool = False, ip_base: str = 'B', ip_gross: float | None = None,
            credits: float = 0.0, ip_object_qualifies: bool = True, exclusive_rights: bool = True, participant_facts: dict | None = None) -> dict:
    """НК ст. 739 п. 1, 4, 5: КПН участника «Астана Хаб»: уменьшение по ИС (ст. 740), по услугам информатизации (ст. 741), по прочим доходам (пп. 3): в сумме
    исчисленного налога, то есть полностью). п. 4: несоответствие ст. 17 - общий порядок с начала периода нарушения. После 2028 года глава не действует.
    п. 5: другие 100% уменьшения не применяются (other_100pct игнорируется).
    Г2-6, развилка Р2-4-19 (база уменьшения по ИС, ст. 740 п. 2): ip_base 'B' (по умолчанию): облагаемый доход по ИС (taxable_ip); 'A': валовой доход ip_gross (ip_income), уменьшение не больше налога по taxable_ip.
    Пример: валовой доход 1 000 000, расходы 400 000 (taxable_ip 600 000), K = 0,5: B уменьшение 60 000, A 100 000.
    credits: ст. 345 п. 1: исчисленный КПН = налог по видам деятельности минус зачёт иностранного налога (ст. 346) и КПН, удержанный у источника; уменьшается исчисленный
    после этих вычитаемых (assessed = max(налог - credits, 0)).
    ip_object_qualifies: объект подпадает под ст. 739 п. 2 (ПО под охраной авторского права, изобретение, полезная модель, промышленный образец в области информатизации,
    результат приоритетной деятельности); exclusive_rights: ст. 740 п. 1 исключительные права. Иначе доход не «доход от объектов ИС» пп. 1), а доход пп. 3) п. 1 ст. 739.
    ст. 739 п. 3, ст. 343 п. 1, 2: убыток по объекту ИС определяется по каждому объекту и переносится на последующие периоды по этому объекту: отрицательный taxable_ip
    в базу периода не входит (перенос убытка вызывающий учитывает в taxable_ip следующих периодов). Уменьшение каждого вида не меньше 0, всего не больше исчисленного
    налога («на 100 процентов»), к уплате не меньше 0.
    participant_facts: если задан, ст. 17 п. 1 пп. 1)-3) проверяется через nk.kpn.status.astana_hub_participant(year=year, **participant_facts) (регистрация в фонде,
    доля приоритетных ИКТ-доходов не менее 90% СГД с учётом связанных доходов, собственное производство); несоответствие -> ст. 739 п. 4, общий порядок."""
    if ip_base not in ('A', 'B'):
        raise ValueError(ip_base)
    if ip_base == 'A' and ip_gross is None:
        raise ValueError("вариант А развилки Р2-4-19 требует ip_gross (валовой доход по ИС)")     # К-3.14: раньше молча считалось как вариант Б
    # ст. 741 п. 1 перечень закрытый: доход иного вида не относится к услугам информатизации и попадает в пп. 3) п. 1 ст. 739 (уменьшение в сумме исчисленного налога)
    info = sum(v for k, v in taxable_info_by_kind.items() if k in INFO_SERVICES)
    other_kinds = sum(v for k, v in taxable_info_by_kind.items() if k not in INFO_SERVICES)
    taxable_rest = taxable_rest + other_kinds
    if not (ip_object_qualifies and exclusive_rights):
        # ст. 739 п. 2, ст. 740 п. 1: не доход от объектов ИС, а доход пп. 3)
        taxable_rest, taxable_ip, ip_gross = taxable_rest + taxable_ip, 0.0, (0.0 if ip_base == 'A' else ip_gross)
    taxable_ip = max(taxable_ip, 0.0)      # ст. 343: убыток по объекту ИС переносится по объекту, с прочим доходом периода не складывается
    assessed = max((taxable_ip + info + taxable_rest) * rate - max(credits, 0.0), 0.0)
    if participant_facts is not None:
        from nk.kpn.status import astana_hub_participant
        conforms = conforms and astana_hub_participant(year=year, **participant_facts)
    if not conforms or not chapter_active(year):
        return {'assessed': assessed, 'reduction': 0.0, 'to_pay': assessed}
    if ip_base == 'A':
        ip_red = min(ip_reduction(ip_gross, k, rate, literal), taxable_ip * rate)
    else:
        ip_red = ip_reduction(taxable_ip, k, rate, literal)
    red = ip_red + max(info_services_reduction(taxable_info_by_kind, conditions, rate), 0.0) + max(taxable_rest, 0.0) * rate
    red = min(red, assessed)
    return {'assessed': assessed, 'reduction': red, 'to_pay': assessed - red}


def vat_exemptions() -> tuple:
    """НК ст. 738 п. 1 пп. 2)-5): освобождения от НДС (ст. 474 пп. 33), 34), ст. 479 п. 1 пп. 11)) и исключение из объекта СН (ст. 556 п. 2 пп. 3)) -
    реализованы в nk/nds/exempt_list.py и nk/social/sn.py по признаку astana_hub; здесь только перечень ссылок."""
    return ('474-33', '474-34', '479-1-11', '556-2-3')
