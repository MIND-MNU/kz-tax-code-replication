"""ИПН работника по найму у налогового агента (источник выплаты).

Месячный расчёт нарастающим итогом: НК ст. 441, облагаемый доход: НК ст. 439 п. 1.
Все суммы в тенге, округление до целого тенге вниз-вверх не применяется (нет нормы): хранится Decimal-подобно как float
с округлением до копеек не делается, тесты сравнивают с допуском 0.01.
"""
from dataclasses import dataclass, field
from typing import List, Optional
from .params import Params
from nk.core.tri import UNKNOWN

P = Params()


OPV_PAYERS = ('employee', 'ip', 'self')
OPV_EXEMPT = (None, 'pension_age', 'inv12_permanent', 'military', 'service_pension')


def opv(gross: float, p: Params = P, payer: str = 'employee', tax_income: Optional[float] = None, non_opv_income: float = 0.0,
        min_mzp: bool = False, exempt: Optional[str] = None, inv12_statement: bool = False, foreigner: bool = False,
        foreigner_reading: str = 'A') -> float:
    """ОПВ работника за месяц. Соцкодекс ст. 249 п. 1 пп. 1): 10% от дохода, не более 50 МЗП.
    payer (вид плательщика, Соцкодекс ст. 249 п. 1, sources/social/st_0249.txt:3-11): 'employee' (по умолчанию: работник и лицо по ГПХ
    с налоговым агентом, ст. 248 п. 2, пп. 1) ст. 249); 'ip' (ИП, глава и члены КФХ, частная практика, ст. 248 п. 4 пп. 1), пп. 2) ст. 249);
    'self' (ГПХ с не агентом, работники представительств, ст. 248 п. 4 пп. 2), 3), пп. 3) ст. 249). Для 'ip' и 'self' gross это доход,
    определённый лицом самостоятельно: база = gross минус non_opv_income («за исключением доходов, с которых не уплачиваются ОПВ»), «но не
    более дохода, определяемого для целей налогообложения» (tax_income, если задан), не более 50 МЗП. min_mzp (только 'ip', пп. 2) ч. 4):
    при доходе меньше 1 МЗП лицо «вправе» платить с 1 МЗП: True: право использовано (база 1 МЗП), по умолчанию False (с дохода).
    exempt (Соцкодекс ст. 248 п. 3, sources/social/st_0248.txt:9-13): 'pension_age' (пп. 1)), 'inv12_permanent' (пп. 2), бессрочная
    инвалидность 1, 2 группы; платит только по заявлению: inv12_statement=True), 'military' (пп. 3): военнослужащие кроме срочной службы,
    сотрудники спецгосорганов, правоохранительных органов, гражданской защиты, фельдъегерской службы), 'service_pension' (пп. 4)): ОПВ 0.
    foreigner: работник-иностранец (лицо без гражданства) без постоянного проживания в РК; развилка Р3.6-4 (docs/v3/razvilki.md):
    foreigner_reading 'A' (по умолчанию, буква ст. 248 п. 2 пп. 1): платит), 'B' (не платит, по аналогии со ст. 243 ч. 3)."""
    if payer not in OPV_PAYERS:
        raise ValueError(f'payer: {payer!r}, допустимо {OPV_PAYERS}')
    if exempt not in OPV_EXEMPT:
        raise ValueError(f'exempt: {exempt!r}, допустимо {OPV_EXEMPT}')
    if foreigner_reading not in ('A', 'B'):
        raise ValueError(f"foreigner_reading: {foreigner_reading!r}, допустимо ('A', 'B')")
    if payer == 'employee' and (tax_income is not None or non_opv_income or min_mzp):
        raise ValueError("tax_income, non_opv_income, min_mzp относятся к payer 'ip' и 'self' (Соцкодекс ст. 249 п. 1 пп. 2), 3))")
    if payer == 'self' and min_mzp:
        raise ValueError("min_mzp: право платить с 1 МЗП есть только у payer 'ip' (Соцкодекс ст. 249 п. 1 пп. 2) ч. 4)")
    if exempt is not None and not (exempt == 'inv12_permanent' and inv12_statement):
        return 0.0                                          # Соцкодекс ст. 248 п. 3 пп. 1)-4)
    if foreigner and foreigner_reading == 'B':
        return 0.0                                          # Р3.6-4, вариант Б
    if payer == 'employee':
        return p.opv_rate * min(gross, p.opv_cap_mzp * p.mzp)
    base = max(gross - non_opv_income, 0.0)                 # Соцкодекс ст. 249 п. 1 пп. 2) ч. 2, пп. 3) ч. 2
    if tax_income is not None:
        base = min(base, max(tax_income, 0.0))
    if min_mzp and base < p.mzp:
        base = p.mzp                                        # ст. 249 п. 1 пп. 2) ч. 4
    return p.opv_rate * min(base, p.opv_cap_mzp * p.mzp)


VOSMS_PAYERS = ('employee', 'self')
VOSMS_EXEMPT = (None, 'st26', 'military', 'special', 'law_enforcement', 'civil_protection')
# Закон об ОСМС ст. 28 п. 1-1 (sources/osms/st_0028.txt:5-11): взнос работника плательщика ЕП в долях от ставки единого платежа
VOSMS_EP_SHARE = {2023: 0.100, 2024: 0.093, 2025: 0.084, 2026: 0.081, 2027: 0.078, 2028: 0.076}


def vosms(gross: float, p: Params = P, year: int = 2026, payer: str = 'employee', other_paid_base: float = 0.0,
          ep_employer: bool = False, reduction: float = 0.0, non_income: float = 0.0, diplomat_kz_income: Optional[float] = None,
          exempt: Optional[str] = None, foreigner: bool = False, ep_variant: str | None = None) -> float:
    """Взносы работника на ОСМС за месяц. Закон об ОСМС ст. 28 п. 1 и п. 5-2: 2%, доход не более 20 МЗП.
    year (ст. 28 п. 1, sources/osms/st_0028.txt:2-4): с 2020 года 1 %, с 2021 года 2 % (p.vosms_rate); до 2020 года нормы в sources нет: ValueError.
    payer: 'employee' (по умолчанию) или 'self' (самостоятельный плательщик: 5 % от 1 МЗП, ст. 28 п. 4, п. 6, без связи с доходом).
    other_paid_base (ст. 28 п. 5-2 ч. 1-3): доход, с которого взносы уже уплачены у другого работодателя (агента) за этот месяц и подтверждены
    справкой; доход «по сумме всех видов начисленных доходов» не больше 20 МЗП, поэтому здесь объект не больше 20 МЗП минус other_paid_base.
    Справки нет: вызывающий оставляет 0.
    ep_employer (ст. 14 п. 2 пп. 2-1), ст. 28 п. 1-1, п. 5-1): работник субъекта микро- и малого предпринимательства на едином платеже
    (НК ст. 820): взнос = доля VOSMS_EP_SHARE[year] от ставки ЕП (НК ст. 822 п. 1, nk/regimes/core.py::UNIFIED_RATE) с дохода по НК ст. 426;
    reduction и non_income к нему не применяются (ст. 29 п. 4 ч. 2). В 2026 году 8,1 % x 24,8 %.
    ep_variant: развилка Р-11 (потолки внутри ЕП), как variant у nk/regimes/core.py::unified_payment (I11a: было всегда с потолком 20 МЗП,
    а unified_payment по умолчанию без потолков): 'A' (по умолчанию) доля от всего дохода; 'B', 'C' доход не больше 20 МЗП (ст. 28 п. 5-2);
    'D' (вариант Г) доля не больше 20 МЗП x 2 %. Применяется только при ep_employer=True; иное значение: ValueError.
    Объект работника по ст. 29 п. 1 (sources/osms/st_0029.txt:34-38): доход минус reduction (уменьшения по НК ст. 400 п. 1, кроме доходов
    ст. 429 пп. 2), 4)); для персонала дипломатической службы в загранучреждении diplomat_kz_income: «доходы, начисленные работодателем на
    территории Республики Казахстан в национальной валюте»; non_income (ст. 29 п. 4): выплаты, не являющиеся доходом в целях налогообложения.
    exempt (ст. 28 п. 7): 'st26' (пп. 1): лица ст. 26 п. 1 и ст. 26-1 п. 1: дети, получатели пенсионных выплат, многодетные матери с подвесками,
    лица с инвалидностью, обучающиеся очно и др.), 'military' (пп. 2), кроме резервистов на сборах по приказу: им exempt=None), 'special'
    (пп. 3)), 'law_enforcement' (пп. 4)), 'civil_protection' (пп. 5)): взнос 0.
    foreigner (ст. 14 п. 2 ч. посл., sources/osms/st_0014.txt:21): иностранец или лицо без гражданства без постоянного проживания в РК и не кандас
    (если иное не предусмотрено международным договором: факт передаёт вызывающий): не плательщик, 0."""
    if payer not in VOSMS_PAYERS:
        raise ValueError(f'payer: {payer!r}, допустимо {VOSMS_PAYERS}')
    if exempt not in VOSMS_EXEMPT:
        raise ValueError(f'exempt: {exempt!r}, допустимо {VOSMS_EXEMPT}')
    if year < 2020:
        raise ValueError(f'year: ставки до 2020 года в законе об ОСМС ст. 28 п. 1 нет ({year})')
    if exempt is not None or foreigner:
        return 0.0
    if payer == 'self':
        return 0.05 * p.mzp                                  # ст. 28 п. 4, п. 6; п. 5-2 ч. 4 к ним не применяется
    if ep_employer:
        from nk.regimes.core import UNIFIED_RATE
        if year not in UNIFIED_RATE or year not in VOSMS_EP_SHARE:
            raise ValueError(f'year: ставки ЕП (НК ст. 822 п. 1) и доли ВОСМС (ст. 28 п. 1-1) на {year} год нет')
        rate = VOSMS_EP_SHARE[year] * UNIFIED_RATE[year]
        obj = gross                                          # ст. 28 п. 5-1: доход по НК ст. 426
        if ep_variant is None:                               # I11a: умолчание Р-11 nk.regimes.core.UNIFIED_VARIANT ('B'), было 'A'
            from nk.regimes.core import UNIFIED_VARIANT
            ep_variant = UNIFIED_VARIANT
        if ep_variant not in ('A', 'B', 'C', 'D'):
            raise ValueError(f"ep_variant: {ep_variant!r}, допустимо 'A', 'B', 'C', 'D' (Р-11)")
        if ep_variant == 'A':
            return rate * max(obj, 0.0)                      # Р-11 А: ЕП от всего дохода, как unified_payment(variant='A')
        if ep_variant == 'D':
            return min(rate * max(obj, 0.0), p.vosms_cap_mzp * p.mzp * 0.02)   # Р-11 Г: доля не больше 20 МЗП x 2 %
    else:
        rate = 0.01 if year == 2020 else p.vosms_rate        # ст. 28 п. 1
        obj = (gross if diplomat_kz_income is None else diplomat_kz_income) - reduction - non_income   # ст. 29 п. 1, п. 4
    cap = max(p.vosms_cap_mzp * p.mzp - max(other_paid_base, 0.0), 0.0)                              # ст. 28 п. 5-2
    return rate * min(max(obj, 0.0), cap)


def base_deduction_cum(month: int, p: Params = P, applied: bool = True, first_month: int = 1) -> float:
    """Базовый вычет нарастающим итогом за месяцы 1..month. НК ст. 403: 30 МРП за месяц, за год не более 360 МРП.
    НК ст. 437 п. 2 пп. 1): применяется по заявлению работника (параметр applied).
    first_month (НК ст. 437 п. 3 ч. 3, sources/nk/st_0437.txt:10): месяц года, с которого работник у этого налогового агента
    после смены агента; «непримененная сумма базового налогового вычета, образовавшаяся у предыдущего налогового агента,
    не учитывается у другого налогового агента», поэтому месяцы до first_month не дают вычета. По умолчанию 1 (агент с начала
    года или смена при реорганизации). Пример: month=7, first_month=7: 30 x 4 325 = 129 750 вместо 7 x 129 750."""
    if month < 0:
        raise ValueError(f'month: число месяцев не может быть отрицательным ({month})')
    if first_month < 1:
        raise ValueError(f'first_month: месяц года от 1 ({first_month})')
    if not applied:
        return 0.0
    months = max(month - first_month + 1, 0)
    return min(p.base_deduction_month_mrp * p.mrp * months, p.base_deduction_year_mrp * p.mrp)


SOCIAL_GROUPS = ('inv12', 'inv3', 'other', None)   # 'inv3' (I11a): лицо с инвалидностью 3 группы, основание НК ст. 404 п. 1 пп. 2), 882 МРП


def social_deduction(group: Optional[str], p: Params = P, ww2_work_months: Optional[int] = None,
                     disabled_children_under_18: Optional[int] = None, disabled_from_childhood_wards: int = 0,
                     adopted_under_18: int = 0, foster_children: int = 0, guardian_excluded: bool = False,
                     adoption_reading: str = 'A', adopted_disabled: int = 0, foster_disabled: int = 0, pp2: bool = False) -> float:
    """Социальный вычет за год. НК ст. 404 п. 1: group = 'inv12' (инвалидность 1, 2 группы: 5000 МРП),
    'other' (882 МРП: пп. 2) и 3)), 'inv3' (882 МРП: пп. 2) абз. 2 «лицом с инвалидностью третьей группы», sources/nk/st_0404.txt:5; I11a, было
    ValueError), None. Применяется в году возникновения основания (п. 2), здесь с первого месяца. Другие значения group: ValueError.
    ww2_work_months (пп. 2) абз. 6, sources/nk/st_0404.txt:9): основание «проработавшим (прослужившим) не менее шести месяцев с 22 июня 1941
    года по 9 мая 1945 года»: если задано и меньше 6, это основание пп. 2) не возникает.
    Подробный расчёт по пп. 3) (sources/nk/st_0404.txt:10-17) «за каждого такого ребенка», «за каждое такое лицо» и исключения: задан хотя бы
    один из параметров disabled_children_under_18 (дети с инвалидностью до 18 лет), disabled_from_childhood_wards (лица с инвалидностью с детства
    на попечении, без предела возраста), adopted_under_18 (усыновлённые до 18 лет), foster_children (приёмные дети в период действия договора),
    guardian_excluded (опекун по службе в организации образования, медицины, соцзащиты или вступающий в брак с родителем усыновляемого: пп. 3)
    не применяется), pp2 (у лица есть ещё и своё основание пп. 2)). Тогда сумма считается nk/ipn/reductions.py::social_deduction_full:
    5000 МРП за 'inv12' + 882 МРП за пп. 2) (pp2, с учётом ww2_work_months) + 882 МРП за каждое лицо пп. 3); 'other' в этом режиме означает
    основание пп. 3) по числам. adoption_reading (Р3.6-2): 'A' (за каждого усыновлённого и приёмного) или 'B' (только с инвалидностью:
    adopted_disabled, foster_disabled). Без этих параметров прежний расчёт: одно основание на group."""
    if group not in SOCIAL_GROUPS:
        raise ValueError(f"group: {group!r}, допустимо {SOCIAL_GROUPS} (инвалидность 3 группы: 'other', НК ст. 404 п. 1 пп. 2))")
    if adoption_reading not in ('A', 'B'):
        raise ValueError(f"adoption_reading: {adoption_reading!r}, допустимо ('A', 'B')")
    pp2_ok = ww2_work_months is None or ww2_work_months >= 6          # НК ст. 404 п. 1 пп. 2): «не менее шести месяцев»
    if group == 'inv3':                 # пп. 2) абз. 2: основание по инвалидности 3 группы, условие о шести месяцах тыла к нему не относится
        group, pp2, pp2_ok = 'other', True, True
    detailed = (disabled_children_under_18 is not None or disabled_from_childhood_wards or adopted_under_18 or foster_children
                or adopted_disabled or foster_disabled or guardian_excluded or pp2)
    if detailed:
        from .reductions import social_deduction_full
        return social_deduction_full(p.mrp, inv12=group == 'inv12', category_882=pp2 and pp2_ok,
                                     disabled_children_under_18=disabled_children_under_18 or 0,
                                     disabled_from_childhood_wards=disabled_from_childhood_wards, adopted_under_18=adopted_under_18,
                                     foster_children=foster_children, guardian_excluded=guardian_excluded,
                                     adoption_reading=adoption_reading, adopted_disabled=adopted_disabled, foster_disabled=foster_disabled)
    if group == 'inv12':
        return p.social_deduction_disability12_mrp * p.mrp
    if group == 'other':
        return p.social_deduction_other_mrp * p.mrp if pp2_ok else 0.0
    return 0.0


IPN_KINDS = ('p1', 'p2', 'p3', 'p4')


def ipn_scale(taxable: float, p: Params = P, kind: str = 'p1') -> float:
    """Шкала НК ст. 363 пп. 1): 10% до 8500 МРП включительно + 15% с превышения.
    kind (вид дохода по НК ст. 363, sources/nk/st_0363.txt:3-33): 'p1' (по умолчанию, пп. 1) «доходы, кроме указанных в подпунктах 2) - 4)»);
    'p2' (пп. 2) доходы лица частной практики: 9 %); 'p3' (пп. 3) дивиденды: 5 % до 230 000 МРП включительно, 15 % с превышения);
    'p4' (пп. 4) облагаемый доход ИП, КФХ на общеустановленном режиме: 10 % до 230 000 МРП, 15 % с превышения). Ставки пп. 2)-4)
    считают nk/ipn/other.py::ipn_private_practice, ipn_dividends, ipn_ip_general (без уменьшения КФХ на 70 %). Какой пп. применять при
    отсылке ст. 354 п. 1 (Р3.5-9) или к прибыли КИК (Р3.2-7), решает вызывающий."""
    if kind not in IPN_KINDS:
        raise ValueError(f'kind: {kind!r}, допустимо {IPN_KINDS}')
    if kind != 'p1':
        from .other import ipn_private_practice, ipn_dividends, ipn_ip_general
        if taxable <= 0:
            return 0.0
        if kind == 'p2':
            return ipn_private_practice(taxable)
        if kind == 'p3':
            return ipn_dividends(taxable, p)
        return ipn_ip_general(taxable, p)
    if taxable <= 0:
        return 0.0
    lo = min(taxable, p.scale_threshold)
    hi = max(taxable - p.scale_threshold, 0.0)
    return lo * p.rate_low + hi * p.rate_high


@dataclass
class MonthResult:
    month: int
    gross: float
    opv: float
    vosms: float
    deductions_cum: float
    taxable_cum: float
    ipn_cum: float
    ipn_withheld: float       # удержано в этом месяце
    net: float                # на руки: gross - опв - восмс - ипн


def withhold_year(monthly_gross: List[float], p: Params = P, base_applied: bool = True,
                  social_group: Optional[str] = None, base_mode: str = 'cumulative',
                  monthly_reductions: Optional[List[float]] = None, opv_exempt: Optional[str] = None,
                  vosms_exempt: Optional[str] = 'auto', social_docs: bool = True, social_applied_elsewhere: float = 0.0,
                  social_amount: Optional[float] = None, agent_change_month: Optional[int] = None,
                  monthly_reduction_items: Optional[List[List[dict]]] = None, negative_reading: str = 'floor') -> List[MonthResult]:
    """Удержание ИПН налоговым агентом по месяцам.
    НК ст. 439 п. 1: облагаемый доход = доходы нарастающим итогом минус вычеты (ст. 401 п. 1: ОПВ+ВОСМС (ст. 402, 438),
    затем базовый (ст. 403), затем социальные (ст. 404)). НК ст. 441: налог нарастающим итогом минус исчисленный ранее.
    НК ст. 441 со ссылкой на ст. 439 п. 1: доходы минус суммы, на которые доход уменьшается по ст. 400 п. 1 (monthly_reductions
    по месяцам, например ст. 400 п. 1 пп. 17) для работника участника «Астана Хаб»: уменьшение на весь доход месяца).
    НК ст. 441 (sources/nk/st_0441.txt:10-11): вычитается «сумма индивидуального подоходного налога, исчисленного налоговым агентом за
    предыдущие налоговые периоды». Что делает агент, если результат отрицательный (вычет нарастающим итогом растёт быстрее дохода,
    например месяц без дохода при base_mode='cumulative'), норма не говорит (пробел, находка Н3.7-1), поэтому переключатель
    negative_reading: 'floor' (по умолчанию, прежнее правило модели из Н3.7-1): налог месяца не меньше 0, ранее исчисленным считается
    удержанное, переплата не возвращается; 'formula': буква формулы, налог месяца = налог нарастающим итогом минус налог нарастающим
    итогом прошлого месяца, может быть отрицательным (перерасчёт, возврат или зачёт агентом), сумма за год равна годовому налогу;
    'no_refund' (вариант В Р3.9-К441, I11a): удержано max(исчисленный нарастающим итогом - исчисленный за прошлые периоды, 0): отрицательное значение не
    возвращается и не зачитывается, а вычитается по букве исчисленный налог; за год удержано больше годового налога (переплата до ст. 121-122).
    base_mode: только 'cumulative' или 'monthly' (Р-1), иначе ValueError.
    Вычет социальных платежей (ст. 402: «исчисленные в соответствии с законодательством») включает только исчисленные взносы:
    opv_exempt передаётся в opv(exempt=...) (Соцкодекс ст. 248 п. 3: 'pension_age', 'inv12_permanent', 'military', 'service_pension');
    vosms_exempt передаётся в vosms(exempt=...) (закон об ОСМС ст. 28 п. 7); по умолчанию 'auto': при social_group='inv12' или 'inv3' лицо с
    инвалидностью освобождено от ВОСМС (ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12) «лица с инвалидностью», любая группа; 'inv3' с I11a), иначе
    взнос исчисляется ('other' объединяет разные основания пп. 2), 3), инвалидность из него не следует); None: исчисляется всегда.
    social_docs (НК ст. 437 п. 2 пп. 2)): без копий подтверждающих документов агент социальный вычет не применяет.
    social_applied_elsewhere (НК ст. 437 п. 4): социальный вычет, уже применённый в этом году другим агентом (по справке ст. 446):
    у этого агента только остаток. social_amount: годовая сумма социального вычета, посчитанная вызывающим через social_deduction с
    подробными параметрами (число детей, исключения пп. 3), сумма оснований); None: social_deduction(social_group).
    agent_change_month (НК ст. 437 п. 3 ч. 3): номер элемента списка (месяца, от 1), с которого работник у нового агента (кроме
    реорганизации: тогда не задавать). Месяцы до него считаются у прежнего агента, с него у нового агента заново с его первого месяца:
    непримененный базовый вычет прежнего агента не переносится; социальный вычет переносится остатком (п. 4, справка предполагается).
    monthly_reduction_items (НК ст. 400 п. 1): по месяцам списки словарей с аргументами nk/ipn/reductions.py::reduction_400 (sub, amount
    и факты условий: hold_years, issuer_is_subsoil, subsoil_share, preferential_resident, moral_damage ...); для пп. 16) ключ
    child_age: путёвка ребёнку 16 лет и старше доход не уменьшает. Суммы складываются с monthly_reductions."""
    if base_mode not in ('cumulative', 'monthly'):
        raise ValueError(f"base_mode: {base_mode!r}, допустимо ('cumulative', 'monthly')")
    if negative_reading not in ('floor', 'formula', 'no_refund'):
        raise ValueError(f"negative_reading: {negative_reading!r}, допустимо ('floor', 'formula', 'no_refund')")
    if agent_change_month is not None and not 1 <= agent_change_month <= len(monthly_gross) + 1:
        raise ValueError(f'agent_change_month: от 1 до {len(monthly_gross) + 1} ({agent_change_month})')
    kw = dict(p=p, base_applied=base_applied, social_group=social_group, base_mode=base_mode, opv_exempt=opv_exempt,
              vosms_exempt=vosms_exempt, social_docs=social_docs, social_amount=social_amount, negative_reading=negative_reading)
    if agent_change_month is None or agent_change_month == 1:
        return _withhold(monthly_gross, monthly_reductions, monthly_reduction_items, social_applied_elsewhere, **kw)[0]
    k = agent_change_month - 1

    def cut(lst, a, b):
        return None if lst is None else lst[a:b]
    first, applied = _withhold(monthly_gross[:k], cut(monthly_reductions, 0, k), cut(monthly_reduction_items, 0, k),
                               social_applied_elsewhere, **kw)
    second, _ = _withhold(monthly_gross[k:], cut(monthly_reductions, k, None), cut(monthly_reduction_items, k, None),
                          social_applied_elsewhere + applied, **kw)
    for r in second:
        r.month += k
    return first + second


def _reduction_item(item: dict) -> float:
    """Одна сумма уменьшения по НК ст. 400 п. 1 с проверкой условий подпункта (nk/ipn/reductions.py::reduction_400).
    пп. 16) (sources/nk/st_0400.txt:29): «для детей, не достигших шестнадцатилетнего возраста»: child_age 16 и больше даёт 0."""
    from .reductions import reduction_400
    item = dict(item)
    age = item.pop('child_age', None)
    if item.get('sub') == 16 and age is not None and age >= 16:
        return 0.0
    return reduction_400(**item)


def _withhold(monthly_gross, monthly_reductions, monthly_reduction_items, social_applied_elsewhere, p, base_applied, social_group,
              base_mode, opv_exempt, vosms_exempt, social_docs, social_amount, negative_reading='floor'):
    """Расчёт withhold_year у одного агента. Возвращает (строки по месяцам, применённый социальный вычет на конец периода)."""
    res, cum_red, cum_gross, cum_soc, prev_tax = [], 0.0, 0.0, 0.0, 0.0
    soc_full = social_deduction(social_group, p) if social_amount is None else social_amount
    soc = 0.0 if not social_docs else max(soc_full - max(social_applied_elsewhere, 0.0), 0.0)   # НК ст. 437 п. 2 пп. 2), п. 4
    if vosms_exempt == 'auto':
        vosms_exempt = 'st26' if social_group in ('inv12', 'inv3') else None    # закон об ОСМС ст. 28 п. 7 пп. 1), ст. 26 п. 1 пп. 12) (sources/osms/st_0026.txt:16)
    # Развилка Р-1 (docs/razvilki.md): base_mode 'cumulative': неиспользованная часть базового вычета месяца
    # переносится в нарастающий итог; 'monthly': вычет применяется «за каждый календарный месяц» (ст. 403)
    # в пределах дохода месяца, остаток не переносится.
    base_used, soc_applied = 0.0, 0.0
    for i, g in enumerate(monthly_gross, start=1):
        o, v = opv(g, p, exempt=opv_exempt), vosms(g, p, exempt=vosms_exempt)
        cum_gross += g
        red = 0.0
        if monthly_reductions is not None and i <= len(monthly_reductions):
            red += max(monthly_reductions[i - 1], 0.0)
        if monthly_reduction_items is not None and i <= len(monthly_reduction_items):
            red += sum(_reduction_item(it) for it in (monthly_reduction_items[i - 1] or []))
        cum_red += min(red, g)
        cum_soc += o + v
        if base_mode == 'monthly':
            if base_applied:
                base_used = min(base_used + min(p.base_deduction_month_mrp * p.mrp, max(g - o - v, 0.0)),
                                p.base_deduction_year_mrp * p.mrp)
            base = base_used
        else:
            base = base_deduction_cum(i, p, base_applied)
        ded = cum_soc + base + soc
        taxable = max(cum_gross - cum_red - ded, 0.0)
        soc_applied = min(soc, max(cum_gross - cum_red - cum_soc - base, 0.0))
        tax = ipn_scale(taxable, p)
        if negative_reading == 'formula':
            w = tax - prev_tax                 # НК ст. 441: минус налог, исчисленный за предыдущие периоды (может быть < 0)
            prev_tax = tax
        elif negative_reading == 'no_refund':
            w = max(tax - prev_tax, 0.0)       # Р3.9-К441 В: отрицательное не возвращается и не зачитывается, вычитается исчисленный (ст. 441)
            prev_tax = tax
        else:
            w = max(tax - prev_tax, 0.0)       # Н3.7-1: правило модели, переплата не возвращается
            prev_tax = prev_tax + w
        res.append(MonthResult(i, g, o, v, ded, taxable, tax, w, g - o - v - w))
    return res, soc_applied


def base_deduction_cum_3vl(month, p: Params = P, applied=True):
    """НК ст. 403, ст. 437 п. 2 пп. 1) (М-1): как base_deduction_cum, но заявление работника о применении вычета (applied)
    и число месяцев могут быть UNKNOWN. Установленное «не применён» или ноль месяцев даёт 0.0 при любом неизвестном втором факте."""
    from nk.core.tri import UNKNOWN
    if applied is False or month is not UNKNOWN and month is not None and month <= 0:
        return 0.0
    if applied is UNKNOWN or applied is None or month is UNKNOWN or month is None:
        return UNKNOWN
    return base_deduction_cum(month, p, applied)


def social_deduction_3vl(group, p: Params = P):
    """НК ст. 404 п. 1 (М-1): как social_deduction, но основание (группа) может быть UNKNOWN: не известно, есть ли основание.
    None означает «основания нет» (установлено)."""
    from nk.core.tri import UNKNOWN
    if group is UNKNOWN:
        return UNKNOWN
    return social_deduction(group, p)


def ipn_scale_3vl(taxable, p: Params = P):
    """НК ст. 363 пп. 1) (М-1): шкала, облагаемая сумма может быть UNKNOWN."""
    from nk.core.tri import UNKNOWN
    if taxable is UNKNOWN or taxable is None:
        return UNKNOWN
    return ipn_scale(taxable, p)


def withhold_year_3vl(monthly_gross: List[float], p: Params = P, base_applied=UNKNOWN, social_group=UNKNOWN, base_mode: str = 'cumulative',
                      monthly_reductions: Optional[List[float]] = None) -> List[MonthResult]:
    """Вариант withhold_year с «неизвестно» (М-1 часть 61, НК ст. 403, 404, 437 п. 2 пп. 1), ст. 439 п. 1, ст. 441): заявление работника о применении
    базового вычета (base_applied: True, False; None или UNKNOWN: не задано, по умолчанию) и основание социального вычета (social_group: 'inv12', 'other',
    None: установлено, что основания нет; UNKNOWN: не задано, по умолчанию) не подставляются. Перебор доопределений в withhold_year (заявление: да, нет;
    основание: нет, 882 МРП, 5000 МРП). Возвращает список MonthResult по месяцам: поле равно общему значению, если оно одно при всех доопределениях,
    иначе UNKNOWN. Доход, ОПВ и ВОСМС месяца от этих фактов не зависят и известны всегда; налог известен, если облагаемый доход нулевой при любом ответе.
    monthly_reductions=None это нулевая сумма уменьшений по ст. 400 п. 1 (не факт), как в исходной функции.
    Пример: 400 000 в месяц, год, заявление не задано, основания социального вычета нет: удержанный налог каждого месяца UNKNOWN (за год 266 700 с
    вычетом или 422 400 без него; исходная функция дала бы 266 700)."""
    from dataclasses import fields
    applied = (True, False) if base_applied is None or base_applied is UNKNOWN else (base_applied,)
    groups = (None, 'other', 'inv12') if social_group is UNKNOWN else (social_group,)
    runs = [withhold_year(monthly_gross, p, a, g, base_mode, monthly_reductions) for a in applied for g in groups]
    out = []
    for rows in zip(*runs):
        vals = {}
        for f in fields(MonthResult):
            seen = {getattr(r, f.name) for r in rows}
            vals[f.name] = seen.pop() if len(seen) == 1 else UNKNOWN
        out.append(MonthResult(**vals))
    return out
