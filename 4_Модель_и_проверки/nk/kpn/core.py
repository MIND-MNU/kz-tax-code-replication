"""КПН: ставки (НК ст. 357), расчёт налога (ст. 345 п. 1-2), перенос убытков от предпринимательской деятельности на 10 периодов
(ст. 339 п. 1), КПН у источника 15% (ст. 357 п. 1 пп. 2)). Совокупный годовой доход, вычеты и уменьшения подаются агрегатами
(детальные вычеты и амортизация: пункт 2.3б)."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

RATES = {
    'agri': 0.03,        # ст. 357 п. 2 пп. 1)
    'agri_coop': 0.06,   # пп. 2)
    'bank': 0.25,        # пп. 4) абзац 1
    'casino': 0.25,      # пп. 4) абзац 2
    'other': 0.20,       # пп. 5)
}
SOURCE_RATE = 0.15       # ст. 357 п. 1 пп. 2)
PE_NET_RATE = 0.15       # ст. 357 п. 1 пп. 4), ст. 689 п. 1: чистый доход постоянного учреждения нерезидента
RATE_CFC = 0.20          # ст. 357 п. 1 пп. 5): облагаемый доход КИК


SOCIAL_READINGS = ('A', 'B')     # развилка Р3.2-11 (docs/v3/razvilki.md)


def rate(activity: str, year: int = 2026, agri_own_production: bool = True, coop_meets_pp1: bool = False, npo_art330: bool = False,
         social_reading: str = 'B', social_share: float = 1.0, bank_second_tier: bool = True, bank_sme_lending: bool = False) -> float:
    """Ставка по виду деятельности. Социальная сфера (пп. 3)): 5% за 2026, 10% с 2027.
    Условия НК ст. 357 п. 2 (sources/nk/st_0357.txt, строки 9-18), по умолчанию прежний результат:
    agri_own_production=False: пп. 1) только для дохода «от деятельности по производству сельскохозяйственной продукции ... а также переработке указанной
    продукции собственного производства», «полученному юридическими лицами - производителями»: переработка покупной продукции и перепродажа юрлицом,
    которое её не производит, идут по пп. 5) 20%. Пример: 'agri', покупное сырьё: 0,20 (было 0,03).
    coop_meets_pp1=True: кооператив, соответствующий пп. 1) (производитель), исключён из пп. 2) «кроме соответствующих подпункту 1)»: 3% (было 6%).
    npo_art330=True: пп. 3) «кроме применяющих статью 330»: НКО по ст. 330 облагается по пп. 5) 20%; уменьшение исчисленного налога на 100% (ст. 330)
    делает kpn_year(npo_art330=True) и nk.kpn.reduction_337.npo_social_kpn, ставка остаётся ставкой.
    social_reading='A' (Р3.2-11): ставка пп. 3) только с социальной доли налогооблагаемого дохода social_share, остальное по пп. 5) 20%, возвращается
    средняя ставка; 'B' (по умолчанию): ставка пп. 3) со всего дохода. Пример: доля 0,95, 2026: A 0,95 x 5% + 0,05 x 20% = 5,75%.
    bank_second_tier=False: пп. 4) только «банками второго уровня»: иной банк (банк развития) 20%. bank_sme_lending=True: доход от кредитования
    субъектов предпринимательства исключён из пп. 4): 20%.
    Неизвестное прочтение: ValueError, неизвестный вид деятельности: KeyError (как раньше), оба с перечнем допустимых значений."""
    if social_reading not in SOCIAL_READINGS:
        raise ValueError(f'social_reading={social_reading!r}: допустимо {SOCIAL_READINGS} (Р3.2-11)')
    if activity == 'social':
        if npo_art330:     # НК ст. 357 п. 2 пп. 3) «кроме применяющих статью 330»: пп. 5)
            return RATES['other']
        r = 0.05 if year <= 2026 else 0.10
        if social_reading == 'A':
            s = min(max(social_share, 0.0), 1.0)
            return s * r + (1.0 - s) * RATES['other']
        return r
    if activity not in RATES:
        raise KeyError(f'activity={activity!r}: допустимо {tuple(RATES) + ("social",)} (НК ст. 357 п. 2)')
    if activity == 'agri' and not agri_own_production:     # пп. 1): производство и переработка собственной продукции производителем
        return RATES['other']
    if activity == 'agri_coop' and coop_meets_pp1:          # пп. 2) «кроме соответствующих подпункту 1)»
        return RATES['agri']
    if activity == 'bank' and (not bank_second_tier or bank_sme_lending):   # пп. 4) абз. 1: БВУ, кроме кредитования субъектов предпринимательства
        return RATES['other']
    return RATES[activity]


@dataclass
class LossBook:
    """Убытки от предпринимательской деятельности: {год убытка: остаток}. Переносятся на 10 последующих периодов включительно."""
    losses: Dict[int, float] = field(default_factory=dict)

    def apply(self, year: int, income: float) -> Tuple[float, float]:
        """Возвращает (доход после зачёта убытков, использовано). Сначала старые убытки; убыток года Y доступен в годы Y+1 ... Y+10."""
        used = 0.0
        if income <= 0:
            return income, 0.0
        for y in sorted(self.losses):
            if year - y > 10 or year <= y:
                continue
            take = min(income - used, self.losses[y])
            self.losses[y] -= take
            used += take
            if used >= income:
                break
        return income - used, used

    def add(self, year: int, loss: float):
        if loss > 0:
            self.losses[year] = self.losses.get(year, 0.0) + loss


@dataclass
class KpnResult:
    taxable_before_losses: float
    loss_used: float
    taxable: float
    kpn: float
    carry: float = 0.0     # положительная разница удержанного у источника и исчисленного КПН, переносится (НК ст. 345 п. 4)
    credit_unused: float = 0.0   # остаток зачёта иностранного налога (ст. 346): переноса в ст. 345 п. 4 нет, в норме не урегулирован
    kpn_net_income: float = 0.0  # КПН на чистый доход постоянного учреждения нерезидента 15% (ст. 357 п. 1 пп. 4), ст. 689): в kpn не входит (ст. 345 п. 1)
    carry_until: Optional[int] = None   # последний год, в котором доступен перенос carry: срок исковой давности (ст. 345 п. 4, ст. 65 п. 2, 3)


COOP_READINGS = ('A', 'B')      # развилка Р3.9-6 (docs/razvilki.md): ст. 16 п. 2 ч. 2 «производство ..., а также переработка и реализация»
COOP_READING = 'B'             # единое умолчание Р3.9-6 для kpn_year и nk.kpn.rates.kpn_by_activity (решение владельца 10.12.2026: общим вариант Б, было 'A'): изъятие из требования о земле (ст. 16 п. 2 ч. 2) при любой из частей
CREDIT_READINGS = ('A', 'B')    # развилка Р3.7-1 (docs/v3/razvilki.md): исчисленный КПН ст. 345 п. 1 не ниже нуля (А) или формула без нуля (Б)
REDUCTION_337_KINDS = ('charity', 'disabled_wages', 'training_disabled', 'training_nonemployee', 'rnd', 'endowment', 'lease')


def _reduction_337_item(kind: str, kw: dict, base: float) -> float:
    """Один вид уменьшения НК ст. 337 с его пределом и условиями: расчёт в nk.kpn.reduction_337 (base: налогооблагаемый доход до уменьшения)."""
    from nk.kpn import reduction_337 as R
    kw = dict(kw)
    if kind == 'charity':               # п. 1 пп. 1), 2): не более 3% (мониторинг крупных) или 4% налогооблагаемого дохода
        return R.charity(kw.pop('actual'), base, **kw)
    if kind == 'disabled_wages':        # п. 1 пп. 3)
        return R.disabled_workers_reduction(**kw)
    if kind == 'training_disabled':     # п. 1 пп. 4): не более 120 МРП на одного работника, реестр социального предпринимательства
        return R.training_reduction(**kw)
    if kind == 'training_nonemployee':  # п. 1 пп. 5): «при условии заключения ... договора об обязательстве отработать ... не менее трех лет»
        contract = kw.pop('contract')
        return R.training_nonemployee_reduction(**kw) if contract else 0.0
    if kind == 'rnd':                   # п. 1 пп. 6) ч. 2: «в случае проведения указанных работ ... на территории Республики Казахстан»
        in_rk = kw.pop('in_rk')
        return R.rnd_reduction(**kw) if in_rk else 0.0
    if kind == 'endowment':             # п. 1 пп. 7): фонд целевого капитала, бессрочная и безотзывная передача, документы
        return R.endowment_reduction(**kw)
    if kind == 'lease':                 # п. 2 пп. 1): 50% вознаграждения, не более 50% налогооблагаемого дохода до уменьшения
        return R.lease_reduction(kw.pop('lease_remuneration'), base)
    raise ValueError(f'вид уменьшения {kind!r}: допустимо {REDUCTION_337_KINDS} (НК ст. 337)')


def kpn_year(cgd: float, deductions: float, reduction_337: float, book: LossBook, year: int = 2026,
             activity: str = 'other', credits: float = 0.0, withheld_at_source: float = 0.0, coop_has_land: bool = True,
             coop_beekeeping: bool = False, taxable_by_activity: Optional[Dict[str, float]] = None, withheld_documented: bool = True,
             cfc_taxable: float = 0.0, npo_art330: bool = False, social_reading: str = 'B', social_part: Optional[float] = None,
             social_gross: Optional[float] = None, bank_sme_lending_part: float = 0.0, nonresident_pe: bool = False,
             reductions_337: Optional[List[Tuple[str, dict]]] = None, credit_reading: str = 'A', coop_reading: str = COOP_READING,
             coop_bee_processing_only: bool = False, limitation_5y: bool = False, loss_carry_forward: bool = True,
             book_from_merger: bool = False, merger_by_government_decision: bool = False,
             restricted_losses: Optional[List[Tuple[LossBook, float]]] = None) -> KpnResult:
    """НК ст. 236, 345. Налогооблагаемый доход = СГД - вычеты (ст. 236 п. 1; корректировки входят в cgd);
    затем - уменьшение (ст. 337) - убытки прошлых лет. Отрицательный результат ст. 236 п. 1 пополняет убытки (ст. 339 п. 1).
    activity='agri_coop': ставка 6% (ст. 357 п. 2 пп. 2)) только при условиях ст. 16 п. 2 (земля или пчеловодство: coop_has_land, coop_beekeeping), иначе 20% (пп. 5));
    Г-14 п. 2. Пример: кооператив без земли и не пчеловодство, налогооблагаемый доход 10 000 000: КПН 2 000 000, а не 600 000.
    Условия пачки p17 (docs/v5/yadro/p17.md), все по умолчанию дают прежний результат:
    taxable_by_activity {вид: доход}: ст. 345 п. 2 «по каждому виду деятельности»: налогооблагаемый доход делится между видами пропорционально
      переданным суммам (допущение распределения: при суммах, равных налогооблагаемому доходу по видам, точно), налог по ставке каждого вида;
    withheld_documented=False: удержанное у источника вычитается только «при наличии документов, подтверждающих удержание» (ст. 345 п. 1);
    cfc_taxable: облагаемый доход КИК (после уменьшения на убытки по ст. 345 п. 3, считает вызывающий) x 20% (ст. 357 п. 1 пп. 5)) плюс к КПН (ст. 345 п. 1);
    npo_art330=True (activity='social'): НКО по ст. 330 уменьшает исчисленный по ставке пп. 5) КПН на 100%;
    social_reading, social_part, social_gross (activity='social'): через nk.kpn.rates.social_org_kpn: прочтение Р3.2-11, социальная доля налогооблагаемого
      дохода, доход видов ст. 15 п. 2 в СГД (СГД = cgd; ниже 90% ставка 20%, ст. 15 п. 1);
    bank_sme_lending_part (activity='bank'): доход от кредитования субъектов предпринимательства по 20% (ст. 357 п. 2 пп. 4), nk.kpn.rates.bank_kpn);
    nonresident_pe=True: КПН на чистый доход 15% (ст. 357 п. 1 пп. 4), ст. 689 п. 1) в поле kpn_net_income (ст. 345 п. 1 его в kpn не включает);
    reductions_337 [(вид, параметры)]: виды ст. 337 с пределами и условиями (nk.kpn.reduction_337), прибавляются к reduction_337;
    credit_reading 'A' (по умолчанию) или 'B' (Р3.7-1): при 'B' избыток зачёта ст. 346 даёт отрицательный kpn вместо credit_unused;
    coop_reading 'B' (по умолчанию, константа COOP_READING, общая с nk.kpn.rates.kpn_by_activity; решение владельца 10.12.2026) или 'A' (Р3.9-6) с coop_bee_processing_only=True
      (кооператив только перерабатывает и реализует собственный мёд): при 'B' это кооператив пчеловодства по ст. 16 п. 2, при 'A' нет (нужны обе части);
    limitation_5y: срок исковой давности 5 лет (ст. 65 п. 2 пп. 1)), иначе 3 года; carry_until = год + срок;
    loss_carry_forward=False: дочерняя организация банка по сомнительным и безнадёжным активам, убытки не переносятся (ст. 339 п. 2);
    book_from_merger=True: book содержит убытки присоединённого или слитого лица, у правопреемника не учитываются (ст. 344 п. 2),
      кроме решения Правительства (merger_by_government_decision, п. 3);
    restricted_losses [(книга, доход того же вида за год)]: убытки от выбытия инвестиционных активов (ст. 341 п. 6) и по ПФИ (ст. 342 п. 2)
      компенсируются только доходом того же вида, не больше налогооблагаемого дохода."""
    if coop_reading not in COOP_READINGS:
        raise ValueError(f'coop_reading={coop_reading!r}: допустимо {COOP_READINGS} (Р3.9-6)')
    if credit_reading not in CREDIT_READINGS:
        raise ValueError(f'credit_reading={credit_reading!r}: допустимо {CREDIT_READINGS} (Р3.7-1)')
    if social_reading not in SOCIAL_READINGS:
        raise ValueError(f'social_reading={social_reading!r}: допустимо {SOCIAL_READINGS} (Р3.2-11)')
    if coop_reading == 'B' and coop_bee_processing_only:   # Р3.9-6 вариант Б: достаточно переработки и реализации собственной продукции пчеловодства
        coop_beekeeping = True

    def act_rate(act: str) -> float:
        if act == 'agri_coop':
            from nk.kpn.status import agri_coop_provisions_apply
            if not agri_coop_provisions_apply(coop_has_land, coop_beekeeping):
                act = 'other'
        return rate(act, year)

    withheld = withheld_at_source if withheld_documented else 0.0   # ст. 345 п. 1: «при наличии документов, подтверждающих удержание налога»
    base = cgd - deductions
    if base < 0:
        if loss_carry_forward:          # ст. 339 п. 2: убытки дочерней организации банка по сомнительным активам не переносятся
            book.add(year, -base)
        # исчисленного КПН нет: удержанное у источника переносится целиком (ст. 345 п. 4), зачёт иностранного налога пропадает (В3-95)
        tax0 = cfc_taxable * RATE_CFC
        return _kpn_result(base, 0.0, 0.0, tax0, credits, withheld, credit_reading, 0.0, year, limitation_5y)
    red = reduction_337 + sum(_reduction_337_item(k, kw, base) for k, kw in (reductions_337 or []))
    apply_book = loss_carry_forward and not (book_from_merger and not merger_by_government_decision)   # ст. 339 п. 2, ст. 344 п. 2, 3
    if apply_book:
        after, used = book.apply(year, base - red)
    else:
        after, used = base - red, 0.0
    for rbook, kind_income in (restricted_losses or []):          # ст. 341 п. 6, ст. 342 п. 2: только за счёт дохода того же вида
        lim = min(max(kind_income, 0.0), max(after, 0.0))
        _, u = rbook.apply(year, lim)
        after -= u
        used += u
    taxable = max(after, 0.0)
    if taxable_by_activity:             # ст. 345 п. 2: налог по каждому виду деятельности
        tot = sum(taxable_by_activity.values())
        tax = sum(taxable * v / tot * act_rate(a) for a, v in taxable_by_activity.items()) if tot > 0 else 0.0
    elif activity == 'social' and npo_art330:
        tax = 0.0                       # ст. 330: исчисленный по ставке пп. 5) КПН уменьшается на 100%
    elif activity == 'social' and (social_reading == 'A' or social_part is not None or social_gross is not None):
        from nk.kpn.rates import social_org_kpn
        tax = social_org_kpn(taxable, taxable if social_part is None else social_part, year, social_reading,
                             gross_income=(cgd if social_gross is not None else None), social_gross=social_gross)
    elif activity == 'bank' and bank_sme_lending_part:
        from nk.kpn.rates import bank_kpn
        tax = bank_kpn(taxable, bank_sme_lending_part)
    else:
        tax = taxable * act_rate(activity)
    net_tax = (taxable - tax) * PE_NET_RATE if nonresident_pe else 0.0   # ст. 689 п. 1: чистый доход = налогооблагаемый минус КПН по ставке ст. 357
    tax += cfc_taxable * RATE_CFC       # ст. 345 п. 1 «плюс» КПН с облагаемого дохода КИК (п. 3)
    return _kpn_result(base, used, taxable, tax, credits, withheld, credit_reading, net_tax, year, limitation_5y)


def _kpn_result(base, used, taxable, tax, credits, withheld, credit_reading, net_tax, year, limitation_5y) -> KpnResult:
    raw = tax - credits - withheld
    # НК ст. 345 п. 4: положительная разница между удержанным у источника и исчисленным КПН переносится на следующие периоды,
    # отрицательного КПН к уплате не бывает (В3-93 п. 3). Переносится только удержанное у источника; остаток зачёта (ст. 346)
    # не переносится (порядок погашения как в nk.analysis.formy.kpn_due_form: сначала удержанное, В3-95)
    if raw >= 0:
        return KpnResult(base, used, taxable, raw, kpn_net_income=net_tax)
    over = -raw
    carry = min(over, withheld)
    until = year + (5 if limitation_5y else 3) if carry > 0 else None   # ст. 65 п. 2, 3: после окончания периода, 3 года (5 лет пп. 1))
    if credit_reading == 'B':           # Р3.7-1 вариант Б: формула ст. 345 п. 1 без нуля, избыток зачёта остаётся отрицательным КПН
        return KpnResult(base, used, taxable, -(over - carry), carry, 0.0, net_tax, until)
    return KpnResult(base, used, taxable, 0.0, carry, over - carry, net_tax, until)


def kpn_at_source(income: float) -> float:
    """КПН у источника выплаты 15% (НК ст. 357 п. 1 пп. 2))."""
    return max(income, 0.0) * SOURCE_RATE


# --- М-1 часть 30 (исполнитель 1): обязательный список аудитора 5, варианты с «неизвестно» через by_cases3 (nk/core/tri.py). ---
# Признак (bool) не задан (None или UNKNOWN): перебираются оба значения. Сумма, предел, год, вид: None значит то же, что в основной функции
# («предела нет», «основания нет», «не проверяется»), неизвестное значение передаётся как UNKNOWN (так стоит по умолчанию) и перебирается по
# крайним значениям. Исход известен, только если он один при всех доопределениях.
def kpn_year_3vl(cgd: float, deductions: float, reduction_337: float, book: LossBook, year: int = 2026, activity: str = 'other', credits: float = 0.0,
                 withheld_at_source: float = 0.0, coop_has_land=None, coop_beekeeping=None):
    """Вариант kpn_year с «неизвестно»: НК ст. 16 п. 2, ст. 357 п. 2 пп. 2), 5). В основной функции земля у сельскохозяйственного кооператива по
    умолчанию есть (ставка 6%), пчеловодство по умолчанию «нет». Здесь оба признака не подставляются: при activity='agri_coop' результат известен,
    если он одинаков при всех значениях незаданных признаков (один из двух признаков установлен «да»; оба «нет»; налогооблагаемого дохода нет).
    Иначе UNKNOWN, и книга убытков book не меняется (пробные расчёты идут на копиях). Для других видов деятельности признаки не нужны."""
    from copy import deepcopy
    from itertools import product
    from nk.core.tri import UNKNOWN
    if any(x is None or x is UNKNOWN for x in (cgd, deductions, reduction_337)):
        return UNKNOWN
    unk = [n for n, x in (('coop_has_land', coop_has_land), ('coop_beekeeping', coop_beekeeping)) if x is None or x is UNKNOWN]
    facts = {'coop_has_land': coop_has_land, 'coop_beekeeping': coop_beekeeping}
    if activity != 'agri_coop':
        facts, unk = {'coop_has_land': True, 'coop_beekeeping': False}, []       # признаки ст. 16 п. 2 на другие виды деятельности не влияют
    first = None
    for vals in product(*[(True, False)] * len(unk)):
        kw = dict(facts, **dict(zip(unk, vals)))
        r = kpn_year(cgd, deductions, reduction_337, deepcopy(book), year, activity, credits, withheld_at_source, **kw)
        if first is None:
            first = (r, kw)
        elif r != first[0]:
            return UNKNOWN
    return kpn_year(cgd, deductions, reduction_337, book, year, activity, credits, withheld_at_source, **first[1])
