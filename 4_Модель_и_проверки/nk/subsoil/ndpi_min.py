"""НДПИ на минеральное сырьё, общераспространённые ПИ, подземные воды и лечебные грязи (НК ст. 779-789, параграфы 2 и 3 главы 89)."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

MRP = 4325.0     # на 1 января 2026 года (sources/budget2026_rus.txt, ст. 7 пп. 4))
# ст. 781 п. 1 пп. 1): ставки в процентах по видам; ключ: короткое имя вида (см. docs/v2/ndpi_vidy.md в журнале)
RATES = {
    'chrome_ore': 21.06, 'manganese_ore': 3.25, 'iron_ore': 3.64,
    'copper': 8.55, 'zinc': 10.5, 'lead': 10.4, 'platinum_palladium': 6.5, 'aluminium': 0.38, 'tin': 3.9, 'nickel': 7.8,
    'vanadium': 5.2, 'other_metals': 7.8,
    'niobium_lanthanum_cerium_zirconium': 7.7, 'gallium': 1.0,
    'selenium_tellurium_molybdenum': 7.0, 'scandium_germanium_etc': 6.0, 'radium_thorium': 5.0,
    'lithium_beryllium_tantalum_strontium': 7.7, 'rare_earth': 6.0,
    'coking_coal_anthracite': 4.05, 'coal_brown_shale': 2.7, 'phosphorite': 4.0, 'borates': 3.5, 'potash': 6.0, 'barite': 4.5, 'talc': 2.0,
    'gypsum': 5.6, 'sulfur': 6.0, 'fluorite': 3.0, 'wollastonite': 3.5, 'shungite': 2.0, 'graphite_etc': 3.5,
    'gem_stones': 12.0, 'ornamental_stones': 3.5, 'technical_stones': 2.0, 'other_nonmetal': 4.7,
}
OTHER_NONMETAL_MIN_MRP_PER_UNIT = 0.02   # строка 13: не менее 0,02 МРП за единицу объёма
URANIUM_VOLUME_RATES = [(500, 4.0), (1000, 6.0), (2000, 9.0), (3000, 12.0), (4000, 15.0), (None, 18.0)]   # тонн в год
URANIUM_PRICE_ADD = [(110, 2.5), (100, 2.0), (90, 1.5), (80, 1.0), (70, 0.5)]   # свыше N долларов за фунт: прибавка п. п.
GOLD = [(2800, 7.5), (3000, 8.0), (3200, 8.5), (3400, 9.0), (3600, 9.5), (3800, 10.0), (None, 11.0)]
SILVER = [(28, 7.5), (30, 8.0), (32, 8.5), (34, 9.0), (36, 9.5), (38, 10.0), (None, 11.0)]
COAL_COEF = 0.01
TECHNOGENIC_COEF = 0.1
COMMON_MRP = {'metamorphic': 0.02, 'igneous': 0.02, 'sedimentary': 0.015, 'therapeutic_mud': 0.02}   # ст. 786 п. 1
WATER_MRP = {'general': 0.003, 'natural_monopoly': 0.001, 'mineral_for_food_alcohol': 0.250, 'monopoly_loss_over_norm': 0.005, 'other_loss': 1.000}   # п. 2
COST_UPLIFT = 1.2
URANIUM_K = 2.59978


def taxable_volume(extracted: float, losses_actual: float, losses_norm: float, uranium_returned: float = 0.0) -> float:
    """НК ст. 779: объект - физический объём добытых за период минерального сырья или ТПИ с учётом фактических потерь в недрах, превышающих нормируемые техническим проектом
    (облагаемый объём = добыча + превышение потерь); объём урана, возвращённый в недра при подземном скважинном выщелачивании, не облагается. Сведения о добыче
    передаются в орган по изучению недр до 15 числа второго месяца после квартала (процедура)."""
    return max(extracted - max(uranium_returned, 0.0), 0.0) + max(losses_actual - losses_norm, 0.0)


def daily_average(c1: float, c2: float) -> float:
    """НК ст. 780 п. 3 пп. 1): ежедневная усреднённая котировка = (Cash + Cash Settlement)/2 (металлы LME); для золота, платины, палладия (a.m. + p.m.)/2;
    для серебра - ежедневная котировка (ст. 780: формула для серебра по одной котировке, здесь c2 = c1)."""
    return (c1 + c2) / 2.0


def exchange_price(daily_prices: list, fx_avg: float) -> float:
    """НК ст. 780 п. 3 пп. 1): средняя биржевая цена S = среднее ежедневных усреднённых котировок за дни публикации x средний официальный курс периода. Формулы в sources
    изображениями, принято по расшифровке показателей (NEED_SOURCES.md)."""
    if not daily_prices:
        raise ValueError('нет котировок')
    return sum(daily_prices) / len(daily_prices) * fx_avg


def uranium_price_kg(monthly_ux: list, monthly_tt: list, fx_avg: float, k: float = URANIUM_K) -> float:
    """НК ст. 780 п. 6 пп. 4): уран из продуктивных растворов: S = среднее месячных Pn x K x E; Pn = (Cn + Dn)/2 (Ux Weekly и Exchange Value TradeTech; при
    отсутствии одного источника - второй); K = 2,59978. Если один из источников не публикует, передаётся только он (список None заменяется вторым)."""
    p = []
    for c, d in zip(monthly_ux, monthly_tt):
        vals = [x for x in (c, d) if x is not None]
        p.append(sum(vals) / len(vals))
    return sum(p) / len(p) * k * fx_avg


def weighted_sale_price(parties: list, cost_per_unit: Optional[float] = None) -> float:
    """НК ст. 780 п. 7: Ц ср = сумма (Vi x Цi) / V общ.; если ниже производственной себестоимости, увеличенной на 20%, берётся себестоимость x 1,2.
    parties: [(объём, цена в тенге)]; цена в валюте пересчитывается по курсу на дату перехода права собственности (п. 8: вход уже в тенге)."""
    v = sum(p[0] for p in parties)
    if v <= 0:
        raise ValueError('нет реализации')
    c = sum(p[0] * p[1] for p in parties) / v
    if cost_per_unit is not None:
        c = max(c, cost_per_unit * COST_UPLIFT)
    return c


def value(kind: str, volume: float, price: Optional[float] = None, last_sale_price: Optional[float] = None, cost_per_unit: Optional[float] = None,
          exchange_listed: bool = False, never_sold: bool = False) -> float:
    """НК ст. 780 п. 2-6: стоимость облагаемого объёма. kind: 'listed_only' (пп. 1) п. 2: только ПИ с котировками LME/LBMA): объём x средняя биржевая цена (price);
    'mixed' (пп. 2): котируемые - по бирже, прочие - по средневзвешенной цене реализации или, при передаче внутри лица, по себестоимости x 1,2 (price - как указано);
    'other' (пп. 3): по средневзвешенной цене реализации (price). п. 5: нет реализации за период - цена последнего периода реализации (не для котируемых);
    п. 6: нет реализации с начала контракта - себестоимость x 1,2 (с последующей корректировкой по первой реализации за 12 месяцев)."""
    if kind == 'listed_only' or exchange_listed:
        if price is None:
            raise ValueError('нужна биржевая цена')
        return volume * price
    if price is not None:
        return volume * price
    if last_sale_price is not None:
        return volume * last_sale_price
    if never_sold and cost_per_unit is not None:
        return volume * cost_per_unit * COST_UPLIFT
    raise ValueError('нет цены')


def first_sale_correction(tax_paid_on_cost_basis: float, tax_at_actual_price: float) -> float:
    """НК ст. 780 п. 6 пп. 3), 4) последние части: после первой реализации корректировка налога за 12 месяцев, предшествующих периоду реализации; сумма корректировки -
    обязательство текущего периода. Возвращает доплату (может быть отрицательной)."""
    return tax_at_actual_price - tax_paid_on_cost_basis


def _zero_rate_applies(zero_rate_60: Optional[dict]) -> bool:
    """НК ст. 781 п. 3 (вводная п. 1 «Если иное не предусмотрено настоящей статьей»): zero_rate_60 - аргументы zero_rate_60_months (industrial_start, month,
    started_after_2022, irr_pct, right_not_alienated и прочие по имени); None: п. 3 не проверяется (прежнее поведение)."""
    if zero_rate_60 is None:
        return False
    return zero_rate_60_months(**zero_rate_60)


def uranium_rate(annual_tonnes: float, price_usd_lb: float, surcharge: str = 'highest', offbalance: bool = False, offbalance_sold: bool = False,
                 zero_rate_60: Optional[dict] = None) -> float:
    """НК ст. 781 п. 1 пп. 2): уран (продуктивные растворы, шахтный метод): ставка по годовой добыче 4/6/9/12/15/18% плюс прибавка при цене концентрата U3O8 свыше 70 / 80 /
    90 / 100 / 110 долларов за фунт: 0,5 / 1,0 / 1,5 / 2,0 / 2,5 п. п. Развилка Р3.9-A125 (docs/razvilki.md): surcharge='highest' (вариант А, по умолчанию): берётся прибавка
    наивысшей достигнутой ступени; surcharge='sum' (вариант Б): складываются прибавки всех ступеней, цена которых превышена (при цене свыше 110: 7,5 п. п.). Доля.
    Забалансовые запасы (sources/nk/st_0781.txt:212, 216): offbalance=True без реализации (offbalance_sold=False) ставка 0%, при реализации ставка по шкале.
    п. 3 (st_0781.txt:220-223): zero_rate_60 - аргументы zero_rate_60_months; условия соблюдены: ставка 0%. Применимость п. 3 к урану из продуктивных растворов
    (ч. 7 п. 3 говорит об этапе добычи твёрдых полезных ископаемых) решает вызывающий: передаёт zero_rate_60 или нет."""
    if surcharge not in ('highest', 'sum'):
        raise ValueError(surcharge)
    if offbalance and not offbalance_sold:
        return 0.0
    if _zero_rate_applies(zero_rate_60):
        return 0.0
    base = next(r for lim, r in URANIUM_VOLUME_RATES if lim is None or annual_tonnes <= lim)
    if surcharge == 'sum':
        add = sum(a for lim, a in URANIUM_PRICE_ADD if price_usd_lb > lim)
    else:
        add = next((a for lim, a in URANIUM_PRICE_ADD if price_usd_lb > lim), 0.0)
    return (base + add) / 100.0


def uranium_plan_adjustment(base_q1_q3: float, base_q4: float, planned_tonnes: float, actual_tonnes: float, price_usd_lb: float) -> dict:
    """НК ст. 780 п. 6 пп. 4) части четвёртая-шестая: если по итогам года фактический объём урана, извлечённого из продуктивных растворов, по контракту не соответствует запланированному и
    это меняет ставку НДПИ, недропользователь корректирует налог за год в декларации за последний налоговый период: ставка по факту (ст. 781, uranium_rate) применяется к базе, исчисленной
    в декларациях за предыдущие периоды (I-III кварталы); итог (с корректировкой) - обязательство за последний период (IV квартал). В течение года применяется ставка по плановому объёму.
    Пример: план 900 т (6%), факт 1 100 т (9%), цена 60 долларов за фунт, база I-III 3 000 000 000: корректировка +90 000 000."""
    r_plan = uranium_rate(planned_tonnes, price_usd_lb)
    r_fact = uranium_rate(actual_tonnes, price_usd_lb)
    correction = base_q1_q3 * (r_fact - r_plan)
    return {'rate_plan': r_plan, 'rate_fact': r_fact, 'tax_q1_q3_planned': base_q1_q3 * r_plan, 'tax_q1_q3_fact': base_q1_q3 * r_fact,
            'correction': correction, 'tax_q4': base_q4 * r_fact + correction}


def gold_rate(price_usd_oz: float, offbalance: bool = False, offbalance_sold: bool = False, zero_rate_60: Optional[dict] = None) -> float:
    """НК ст. 781 п. 1 пп. 3): золото: до 2 800 долларов включительно за тройскую унцию 7,5%, до 3 000 8%, ... свыше 3 800 11%.
    Забалансовые запасы (sources/nk/st_0781.txt:212, 216): offbalance=True без реализации (offbalance_sold=False) ставка 0%, при реализации ставка по таблице.
    п. 3 (st_0781.txt:220-223): zero_rate_60 - аргументы zero_rate_60_months (начало промышленной добычи после 31.12.2022, ВНР не выше 15%, право
    не отчуждено, кроме взаимосвязанной стороны); условия соблюдены: ставка 0%; None (по умолчанию): п. 3 не проверяется."""
    if offbalance and not offbalance_sold:
        return 0.0
    if _zero_rate_applies(zero_rate_60):
        return 0.0
    return next(r for lim, r in GOLD if lim is None or price_usd_oz <= lim) / 100.0


def silver_rate(price_usd_oz: float) -> float:
    """НК ст. 781 п. 1 пп. 4): серебро: до 28 долларов включительно 7,5% ... строка 7 «свыше 38 долларов включительно» пересекается со строкой 6 «до 38 включительно»
    (Н2-4-19): при цене ровно 38 применена строка 6 (10%)."""
    return next(r for lim, r in SILVER if lim is None or price_usd_oz <= lim) / 100.0


def coal_coefficient(case: bool, case_no: Optional[int] = None, party_natural_monopoly: bool = True, party_regulated_services: bool = True,
                     party_energy_producer: bool = True, for_energy_production: bool = True, processing_in_rk: bool = True) -> float:
    """НК ст. 781 часть после таблиц, пп. 1)-8): к ставке на каменный (кроме коксующегося и антрацита) и бурый уголь, горючие сланцы применяется коэффициент 0,01 в восьми
    случаях (естественные монополии, реализация им, организации образования и здравоохранения, получатели адресной помощи, переработка и собственные нужды,
    энергопроизводящие организации и реализация им, переработчики в РК). case: хотя бы один случай.
    case_no (1-8, None: признаки не проверяются, прежнее поведение): номер случая, на который ссылается case; признаки случая (sources/nk/st_0781.txt:204-211),
    по умолчанию True (соблюдены):
    1) недропользователь - субъект естественной монополии (party_natural_monopoly) и использует уголь для услуг по передаче электроэнергии, тепло-, водоснабжению,
       водоотведению (party_regulated_services);
    2) покупатель - субъект естественных монополий (party_natural_monopoly), оказывающий услуги пп. 1) (party_regulated_services);
    6) недропользователь - энергопроизводящая организация (party_energy_producer) и использует уголь для производства электрической и (или) тепловой энергии
       (for_energy_production);
    7) покупатель - энергопроизводящая организация (party_energy_producer), покупает уголь для производства энергии, а не для перепродажи (for_energy_production);
    8) покупатель перерабатывает или использует уголь при производстве товаров на территории РК (processing_in_rk).
    Случаи 3)-5) признаков сверх case не имеют. Признак не соблюдён: случая нет, коэффициент 1,0."""
    if case_no is not None and case_no not in range(1, 9):
        raise ValueError(f'case_no: допустимо 1-8 (ст. 781, пп. 1)-8) части о коэффициенте 0,01), получено {case_no!r}')
    if not case:
        return 1.0
    if case_no in (1, 2) and not (party_natural_monopoly and party_regulated_services):
        return 1.0
    if case_no in (6, 7) and not (party_energy_producer and for_energy_production):
        return 1.0
    if case_no == 8 and not processing_in_rk:
        return 1.0
    return COAL_COEF


def rate(kind: str, offbalance: bool = False, offbalance_sold: bool = False, technogenic_extracted: bool = False, coal_case: bool = False,
         zero_rate_60: Optional[dict] = None) -> float:
    """НК ст. 781 п. 1, ст. 783 п. 1: ставка по виду (доля). Забалансовые запасы: 0%, кроме случая реализации (тогда ставка по таблице). Техногенные минеральные образования
    (извлечённые ТПИ): коэффициент 0,1. Уголь по п. 8 случаев: 0,01.
    п. 3 (sources/nk/st_0781.txt:220-223; вводная п. 1 «Если иное не предусмотрено настоящей статьей»): zero_rate_60 - аргументы zero_rate_60_months;
    условия соблюдены: ставка 0%; None (по умолчанию): п. 3 не проверяется."""
    if offbalance and not offbalance_sold:
        return 0.0
    if _zero_rate_applies(zero_rate_60):
        return 0.0
    r = RATES[kind] / 100.0
    if kind == 'coal_brown_shale':
        r *= coal_coefficient(coal_case)
    if technogenic_extracted:
        r *= TECHNOGENIC_COEF
    return r


def other_nonmetal_tax(volume: float, value_: float, mrp: float = MRP) -> float:
    """НК ст. 781 п. 1 пп. 1) строка 13: прочее нерудное: 4,7% от стоимости, но не менее 0,02 МРП за единицу объёма. Пример: 1000 т по 100 тг: 4,7% = 4 700; минимум 0,02 x 4 325 x 1000 = 86 500."""
    return max(value_ * RATES['other_nonmetal'] / 100.0, OTHER_NONMETAL_MIN_MRP_PER_UNIT * mrp * volume)


def zero_rate_60_months(industrial_start: date, month: date, started_after_2022: bool, irr_pct: float, right_not_alienated: bool,
                        in_government_list: bool = False, split_from_contract: bool = False, irr_exceeded_year: int | None = None,
                        article: int = 781, notice_date: Optional[date] = None, government_conditions_met: bool = True,
                        alienated_to_related: bool = False, separate_accounting: bool = True, irr_after_recalc: str = 'letter') -> bool:
    """НК ст. 781 п. 3, ст. 782 п. 1: ставка 0% в течение 60 месяцев с начала промышленной добычи при условиях: добыча начата после 31.12.2022; внутренняя норма
    рентабельности не выше 15%; право недропользования не отчуждается (кроме отчуждения взаимосвязанному лицу). По месторождению, выделенному из контракта в период добычи,
    не применяется (п. 3 последняя часть). ст. 782: то же для групп месторождений и частей месторождений из перечня Правительства (in_government_list; для ст. 781 п. 3 не требуется).
    Часть пятая п. 3: если после перерасчёта налоговых обязательств за год, в котором ВНР превысила 15% (irr_exceeded_year), ВНР в последующие периоды снижается ниже 15%, право применять
    ставку 0% для этих последующих периодов не возвращается.
    К-3.2: article=781 (по умолчанию): ст. 781 п. 3, перечень не нужен, in_government_list не читается; article=782: ст. 782 п. 1, ставка 0% только для группы месторождений
    или части месторождения, «включенным в перечень, утвержденный Правительством Республики Казахстан»: без in_government_list=True ответ False.
    Пачка p40 (карточка docs/v5/pereprogon/5/nk.subsoil.ndpi_min__zero_rate_60_months.csv):
    - пп. 1) «начата после 31 декабря 2022 года» (sources/nk/st_0781.txt:221, st_0782.txt:3): industrial_start не позднее 31.12.2022 даёт False, даже если
      started_after_2022=True; government_conditions_met=False (условия Правительства для начала промышленной добычи не соблюдены, акта в sources нет): False.
    - ч. 7 п. 3 (st_0781.txt:228, действует и для ст. 782): промышленная добыча - этап, переход на который объявлен уведомлением «не позднее пятнадцати рабочих
      дней до такого перехода»; notice_date (дата уведомления; None: не проверяется, прежнее поведение): если от notice_date до industrial_start меньше 15
      рабочих дней (nk/core/calendar.py::add_workdays(notice_date, 15) позже industrial_start), этап не объявлен в срок: False.
    - пп. 3) «за исключением отчуждения в пользу взаимосвязанной стороны» (st_0781.txt:223, st_0782.txt:6): right_not_alienated=False при
      alienated_to_related=True ставку 0% сохраняет.
    - ст. 782 частей третьей-пятой и последней части п. 3 ст. 781 не содержит: для article=782 irr_exceeded_year и split_from_contract не читаются;
      ст. 782 п. 3 (st_0782.txt:8): без раздельного налогового учёта (separate_accounting=False) ставка 0% не применяется.
    - часть пятая п. 3 (st_0781.txt:227) «снижается ниже 15 процентов»: irr_after_recalc='letter' (по умолчанию): в году превышения (ч. 4) ставки 0% нет,
      в последующих годах запрет действует при ВНР ниже 15%, при ВНР ровно 15% (пп. 2) соблюдён) ставка 0% есть (обрыв 15,0 / 14,9, находка Н3.9-781-1);
      'any' (прежнее поведение): с года превышения ставка 0% не применяется при любой ВНР."""
    if article not in (781, 782):
        raise ValueError(article)
    if irr_after_recalc not in ('letter', 'any'):
        raise ValueError(f"irr_after_recalc: допустимо 'letter' или 'any', получено {irr_after_recalc!r}")
    if article == 782 and not in_government_list:
        return False     # ст. 782 п. 1: группа месторождений или часть месторождения не включена в перечень Правительства
    if article == 782 and not separate_accounting:
        return False     # ст. 782 п. 3: раздельный налоговый учёт обязателен в целях применения ставки
    if not started_after_2022 or industrial_start <= date(2022, 12, 31) or not government_conditions_met:
        return False     # ст. 781 п. 3 пп. 1), ст. 782 п. 1 пп. 1)
    if notice_date is not None:
        from nk.core.calendar import add_workdays
        if add_workdays(notice_date, 15) > industrial_start:
            return False     # ст. 781 п. 3 ч. 7: переход не объявлен за 15 рабочих дней
    if article == 781 and irr_exceeded_year is not None:
        if month.year == irr_exceeded_year:
            return False     # часть четвёртая п. 3: год, в котором критерий не соблюдён, пересчитывается по общим ставкам
        if month.year > irr_exceeded_year and (irr_after_recalc == 'any' or irr_pct < 15):
            return False     # часть пятая п. 3: после перерасчёта ВНР «снижается ниже 15 процентов»
    if article == 781 and split_from_contract:
        return False     # ст. 781 п. 3 последняя часть
    if irr_pct > 15:
        return False     # пп. 2)
    if not right_not_alienated and not alienated_to_related:
        return False     # пп. 3)
    months = (month.year - industrial_start.year) * 12 + month.month - industrial_start.month
    return 0 <= months < 60


def zero_rate_arrears(general_tax_by_month: dict, violation: str, violation_month: date, industrial_start: date) -> float:
    """НК ст. 781 п. 3 части третья и четвёртая: доначисление НДПИ при утрате ставки 0%.
    violation 'conditions_1_3' (начало добычи не отвечает пп. 1), отчуждение права недропользования не взаимосвязанному лицу, пп. 3)): налог уплачивается по общим ставкам (п. 1 или 2)
    за весь период применения ставки 0%, то есть за все месяцы льготы с начала промышленной добычи до месяца нарушения включительно (general_tax_by_month: месяц -> НДПИ по общим ставкам).
    violation 'irr' (внутренняя норма рентабельности выше 15%, пп. 2), часть четвёртая): недропользователь отражает значения в дополнительных декларациях за каждый налоговый период
    календарного года, в котором критерии не соблюдены: доначисляются месяцы льготы только этого календарного года. Пример: 24 месяца льготы по 300 млн в месяц, отчуждение третьему лицу: 7,2 млрд;
    ВНР выше 15% в течение года: 12 x 300 млн = 3,6 млрд. Месяц считается по первому числу."""
    total = 0.0
    for m, tax in general_tax_by_month.items():
        months = (m.year - industrial_start.year) * 12 + m.month - industrial_start.month
        if not (0 <= months < 60):
            continue
        if violation == 'conditions_1_3':
            if m <= violation_month:
                total += tax
        elif violation == 'irr':
            if m.year == violation_month.year:
                total += tax
        else:
            raise ValueError(violation)
    return total


def low_profit_option(profitability_pct: float, criteria_met: bool, criteria_met_actual: Optional[bool] = None) -> bool:
    """НК ст. 781 п. 2: если рентабельность месторождения, отвечающего критериям Правительства (ст. 753 п. 4 ч. 2), не более 5%, недропользователь вправе применять ставки
    по состоянию на 31 декабря 2022 года. Ставки на 31.12.2022 в sources нет (NEED_SOURCES.md): здесь только условие права; пересчёт при несоответствии - дополнительные
    декларации.
    п. 2 ч. 2 (sources/nk/st_0781.txt:218): «При фактическом несоответствии ... критериям низкорентабельности» недропользователь пересчитывает налог по ставкам п. 1
    за каждый период календарного года, в котором критерии не соблюдены: criteria_met_actual - фактическое соблюдение по итогам года (None: неизвестно,
    ответ по заявленному на момент вызова, прежнее поведение; False: права за периоды этого года нет)."""
    if criteria_met_actual is False:
        return False
    return bool(criteria_met and profitability_pct <= 5.0)


def technogenic_taxable(sold_volume: float) -> float:
    """НК ст. 783 п. 3: по ТПИ, извлечённым из техногенных образований, объект - объём реализованных ТПИ (а не добытых)."""
    return sold_volume


def technogenic_unextracted_tax(volume: float, mrp: float = MRP) -> float:
    """НК ст. 784: техногенные образования (вскрыша, вмещающая порода, зола, золошлаки), использованные без извлечения ТПИ на собственные нужды, для ликвидации последствий и
    реализации подрядчикам дорог, железных дорог и госгидросооружений: ставка метаморфических пород (0,02 МРП за единицу) по п. 1 ст. 786; объект - физический объём
    реализуемых или используемых на собственные нужды."""
    return volume * COMMON_MRP['metamorphic'] * mrp


def common_tax(kind: str, volume: float, mrp: float = MRP) -> float:
    """НК ст. 785, 786 п. 1: общераспространённые ПИ и лечебные грязи: объём (м3 или т) x ставка в МРП на 1 января года (метаморфические 0,02; магматические 0,02;
    осадочные 0,015; лечебные грязи 0,02)."""
    return volume * COMMON_MRP[kind] * mrp


def water_tax(volumes: dict, mrp: float = MRP, separate_accounting: bool = True, no_separate_reading: str = 'A', kinds_produced: list | None = None,
              reinjection: bool = False, utilization: bool = False, mine_discharge: bool = False, individual_own_plot: bool = False,
              state_body_own_needs: bool = False, business_use: bool = False) -> float:
    """НК ст. 786 п. 2, 3: подземные воды, за 1 м3 по МРП на 1 января: общая 0,003; для естественных монополий 0,001; минеральная и питьевая для алкоголя, спирта, напитков и пищи
    0,250; потери воды в тарифе монополии сверх нормы 0,005; прочие потери 1,000. Без раздельного учёта - наибольшая ставка ко всему объёму.
    Развилка Р2-4-23 (п. 3 «наибольший размер ставки»): вариант А (по умолчанию): наибольшая из таблицы п. 2 (1,000 МРП, потери); вариант Б (no_separate_reading='B'): наибольшая из ставок
    по видам вод, которые недропользователь добывает (kinds_produced). Пример: водоканал, 1 000 000 м3, виды 0,001 и 0,003: А 4 325 000 000, Б 12 975 000.
    К-3.7: вариант Б без перечня добываемых видов посчитать нельзя: при separate_accounting=False, no_separate_reading='B' и пустом kinds_produced ошибка ValueError
    (раньше расчёт молча шёл по варианту А); неизвестное значение переключателя тоже ошибка.
    НК ст. 785 части пятая-последняя пп. 1)-5) (sources/nk/st_0785.txt:5-10): налог не уплачивается при обратной закачке, утилизации, сбросе шахтных вод,
    добыче физлицом на своём участке без использования в предпринимательстве, добыче госучреждением для собственных хозяйственных нужд: признаки
    reinjection ... business_use (по умолчанию False) передаются в water_exempt и относятся ко всему объёму volumes; освобождение: налог 0."""
    if no_separate_reading not in ('A', 'B'):
        raise ValueError(no_separate_reading)
    if water_exempt(reinjection, utilization, mine_discharge, individual_own_plot, state_body_own_needs, business_use):
        return 0.0
    if not separate_accounting:
        if no_separate_reading == 'B':
            if not kinds_produced:
                raise ValueError("вариант Б развилки Р2-4-23 требует kinds_produced (виды добываемых вод)")
            return sum(volumes.values()) * max(WATER_MRP[k] for k in kinds_produced) * mrp
        return sum(volumes.values()) * max(WATER_MRP.values()) * mrp
    return sum(v * WATER_MRP[k] * mrp for k, v in volumes.items())


def water_exempt(reinjection=False, utilization=False, mine_discharge=False, individual_own_plot=False, state_body_own_needs=False, business_use=False) -> bool:
    """НК ст. 785 часть последняя пп. 1)-5): не уплачивается при: обратной закачке для поддержания пластового давления; утилизации вод, угрожающих здоровью и среде; сбросе
    шахтных, карьерных, рудничных вод; добыче физическим лицом на своём участке (если вода не используется в предпринимательстве); добыче госучреждениями для собственных
    хозяйственных нужд."""
    return bool(reinjection or utilization or mine_discharge or (individual_own_plot and not business_use) or state_body_own_needs)


def period_end(year: int, quarter: int, liquidation_report_date: Optional[date] = None) -> date:
    """НК ст. 787: налоговый период - календарный квартал.
    НК ст. 74 п. 2 (sources/nk/st_0074.txt:11): ликвидационная отчётность составляется «за период с начала налогового периода ... до даты представления
    в налоговый орган такой отчетности»: liquidation_report_date внутри квартала - конец периода (неполный период); вне квартала ошибка ValueError."""
    if quarter not in (1, 2, 3, 4):
        raise ValueError(f'quarter: допустимо 1, 2, 3, 4 (ст. 787: календарный квартал), получено {quarter!r}')
    end = {1: date(year, 3, 31), 2: date(year, 6, 30), 3: date(year, 9, 30), 4: date(year, 12, 31)}[quarter]
    if liquidation_report_date is None:
        return end
    if not (date(year, 3 * quarter - 2, 1) <= liquidation_report_date <= end):
        raise ValueError(f'liquidation_report_date {liquidation_report_date} вне квартала {quarter} {year} года')
    return liquidation_report_date


def payment_due(year: int, quarter: int, offbalance_sale: bool = False, reading_2421: str = 'B') -> date:
    """НК ст. 788: не позднее 25 числа второго месяца, следующего за периодом; при реализации минерального сырья и ТПИ из забалансовых запасов - не позднее 25 числа месяца,
    следующего за периодом реализации.
    Период - календарный квартал (ст. 787): quarter вне 1-4 ошибка ValueError (раньше квартал 5 молча давал 25.05 следующего года).
    Последний день срока, пришедшийся на нерабочий день, переносится на ближайший следующий рабочий (ст. 64 п. 2 ч. 2, sources/nk/st_0064.txt:7;
    nk/core/calendar.py::next_workday). Развилка Р2-4-21: reading_2421='B' (по умолчанию) перенос; 'A' без переноса (прежнее поведение).
    Пример: забалансовая реализация в I кв. 2026: 25.04.2026 суббота, срок 27.04.2026; IV кв. 2028: 25.02.2029 воскресенье, срок 26.02.2029."""
    if quarter not in (1, 2, 3, 4):
        raise ValueError(f'quarter: допустимо 1, 2, 3, 4 (ст. 787: календарный квартал), получено {quarter!r}')
    if reading_2421 not in ('A', 'B'):
        raise ValueError(f"reading_2421: допустимо 'A' или 'B' (развилка Р2-4-21), получено {reading_2421!r}")
    m = 3 * quarter + (1 if offbalance_sale else 2)
    d = date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 25)
    if reading_2421 == 'B':
        from nk.core.calendar import next_workday
        d = next_workday(d)          # НК ст. 64 п. 2 ч. 2
    return d


def return_due(year: int, quarter: int, reading_64: str = 'B') -> date:
    """НК ст. 789: декларация не позднее 15 числа второго месяца, следующего за налоговым периодом.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    m = 3 * quarter + 2
    return shift_64(date(year + (1 if m > 12 else 0), m - 12 if m > 12 else m, 15), reading_64)


def ndpi(kind: str, value_: float, volume: float = 0.0, mrp: float = MRP, **kw) -> float:
    """НК ст. 777 п. 1 (для ТПИ): налог = стоимость x ставка (rate); прочее нерудное не менее 0,02 МРП за единицу объёма (минимум стоит не в ст. 777, а в ст. 781 п. 1 пп. 1) строка 13)."""
    t = value_ * rate(kind, **kw)
    if kind == 'other_nonmetal' and not (kw.get('offbalance') and not kw.get('offbalance_sold')) and not _zero_rate_applies(kw.get('zero_rate_60')):
        t = max(t, OTHER_NONMETAL_MIN_MRP_PER_UNIT * mrp * volume)
    return t
