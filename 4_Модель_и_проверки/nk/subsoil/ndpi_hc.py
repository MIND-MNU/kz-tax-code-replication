"""НДПИ на углеводороды (НК ст. 771-778, параграф 1 главы 89)."""
from datetime import date
from typing import Optional
from nk.subsoil.ndpi_tables import PRICES, ROWS

RATES_2026 = [(250_000, 5.0), (500_000, 7.0), (1_000_000, 8.0), (2_000_000, 9.0), (3_000_000, 10.0), (4_000_000, 11.0), (5_000_000, 12.0),
              (7_000_000, 13.0), (10_000_000, 15.0), (None, 18.0)]   # ст. 778 п. 1 пп. 1), проценты
DOMESTIC_COEF_2026 = 0.5
GAS_RATE = 0.10
DOMESTIC_GAS = [(1.0e9, 0.005), (2.0e9, 0.010), (None, 0.015)]   # ст. 778 п. 1: до 1,0, до 2,0 млрд куб. м включительно, свыше
OIL_CATEGORIES = ('refinery_sale', 'tolling', 'own_needs', 'in_kind')              # ст. 774 п. 2 пп. 1)-4)
GAS_CATEGORIES = ('gas_domestic_or_own', 'lpg_gas', 'industrial_innovative', 'flare')   # пп. 5)-8) (5: два вида)
COST_UPLIFT = 1.20      # ст. 776 п. 1 пп. 2) (давальческое сырьё и собственные нужды), п. 5 пп. 2), 3) (газ)
GAS_PER_OIL_TONNE = 0.857   # т нефти на 1000 м3 попутного газа


def is_payer(year: int, ndpi_not_paid: bool = True, royalty_paid: bool = False, only_artisan_license: bool = False, royalty_regime_art791: bool = False,
             license_date: Optional[date] = None, territory_granted_before_2027: bool = False) -> bool:
    """НК ст. 773 (приостановлена до 1.1.2027, ст. 845): в 2026 году плательщик - недропользователь по добыче, по которой не уплачен НДПИ и (или) роялти
    (оговорка «если иное не установлено п. 1 ст. 791» в 2026 году не действует); с 2027 года - по которой не уплачен НДПИ, при этом исключение по п. 1 ст. 791
    (роялти). Исключены лица только по лицензии на старательство. Параметр royalty_paid: по добыче уплачено роялти (действует только в 2026 году).
    С 2027 года оговорка «если иное не установлено пунктом 1 статьи 791» исключает плательщиков роялти по ст. 791 п. 1 (лицензия на разведку или добычу ТПИ выдана после 31.12.2026, территория
    до 31.12.2026 не предоставлялась): royalty_regime_art791=True или license_date и territory_granted_before_2027 (признак вычисляется через nk/subsoil/royalty.py::is_payer)."""
    if only_artisan_license:
        return False
    if year >= 2027:
        regime = royalty_regime_art791
        if license_date is not None:
            from nk.subsoil.royalty import is_payer as royalty_is_payer
            regime = regime or royalty_is_payer(license_date, territory_granted_before_2027, year=year)
        if regime:
            return False
    if year < 2027:
        return bool(ndpi_not_paid and not royalty_paid)
    return bool(ndpi_not_paid)


def excluded_test_volume(total: float, test_volume: float, standard_min_mass: float, sold_or_processed: bool = False) -> float:
    """НК ст. 771 п. 3: из общего объёма добычи исключается объём, переданный для технологического опробования и исследований, не более минимальной массы проб
    по национальным стандартам; не исключается при реализации, в том числе после первичной переработки, и при переработке. Возвращает облагаемый объём."""
    ex = 0.0 if sold_or_processed else min(max(test_volume, 0.0), max(standard_min_mass, 0.0))
    return max(total - ex, 0.0)


def oil_rate_2026(annual_tonnes: float) -> float:
    """НК ст. 778 п. 1 пп. 1): ставка на нефть в 2026 году по годовой добыче (до N тонн включительно), доля."""
    for lim, r in RATES_2026:
        if lim is None or annual_tonnes <= lim:
            return r / 100.0


def oil_rate_2027(annual_tonnes: float, price_usd_bbl: float, mode: str = 'ceil') -> float:
    """НК ст. 778 п. 1 пп. 2): ставка на нефть с 2027 года по годовой добыче и стоимости нефти за баррель (таблица 10 x 19, ст. 778). Цена между столбцами
    таблицы не определена нормой (Р2-4-11): ceil (по умолчанию) - столбец «до N» (ближайший столбец не ниже цены); floor - ближайший не выше; interp - линейная
    интерполяция между соседними столбцами. Цена ниже 20 - столбец 20, выше 200 - столбец 200."""
    row = next(v for lim, v in ROWS if lim is None or annual_tonnes <= lim)
    p = min(max(price_usd_bbl, PRICES[0]), PRICES[-1])
    if mode == 'interp':
        for k in range(len(PRICES) - 1):
            if PRICES[k] <= p <= PRICES[k + 1]:
                w = (p - PRICES[k]) / (PRICES[k + 1] - PRICES[k])
                return (row[k] * (1 - w) + row[k + 1] * w) / 100.0
    if mode == 'floor':
        k = max(i for i, x in enumerate(PRICES) if x <= p)
    else:
        k = min(i for i, x in enumerate(PRICES) if x >= p)
    return row[k] / 100.0


def gas_rate_domestic(annual_m3: float) -> float:
    """НК ст. 778 п. 1: сырой газ, реализуемый на внутреннем рынке: до 1,0 млрд куб. м включительно 0,5%, до 2,0 млрд 1,0%, свыше 1,5% (по годовой добыче)."""
    for lim, r in DOMESTIC_GAS:
        if lim is None or annual_m3 <= lim:
            return r


def split_volume(total: float, refinery_sale: float = 0.0, tolling: float = 0.0, own_needs: float = 0.0, in_kind: float = 0.0,
                 documents_ok: bool = True, gas_domestic_or_own: float = 0.0, lpg_gas: float = 0.0, industrial_innovative: float = 0.0, flare: float = 0.0,
                 reinjected_for_recovery: float = 0.0, price_documents_ok: bool = True, gas_own_needs: Optional[float] = None,
                 gas_own_documents_ok: bool = True, gas_own_approved: Optional[float] = None, lpg_approved: Optional[float] = None,
                 flare_lawful: bool = True, flare_permitted: Optional[float] = None, flare_exploration_period: bool = True,
                 reinjection_project: Optional[float] = None, refinery_sale_later: float = 0.0, reading_a121: str = 'A',
                 industrial_innovative_subject: bool = False, reading_a120: str = 'A') -> dict:
    """НК ст. 774 п. 2, 5, 6: разбиение общего объёма добытых углеводородов: пп. 1)-4) нефть (реализация на НПЗ, давальческое сырьё, свои нужды, натуральная уплата),
    пп. 5)-8) газ (внутренний рынок и свои нужды, ГПЗ для СУГ, промышленно-инновационная деятельность, факелы), пп. 9) остальное - товарные углеводороды.
    п. 5: без оригиналов документов (или нотариальных копий) объёмы пп. 1), 2) переходят в товарные углеводороды. п. 6: газ, закачанный в недра для увеличения
    коэффициента извлечения нефти по проекту, налогом не облагается (вычитается из объёма газа). Объёмы нефти в тоннах, газа в куб. м (не смешивать в одном
    вызове: общий объём передаётся отдельно по нефти и по газу).
    Части пп. 1)-8) и закачка п. 6 делят общий объём («подразделяется на», sources/nk/st_0774.txt:3): их сумма больше общего объёма: ValueError.
    Условия категорий (по умолчанию выполнены, прежнее поведение; объём, не попавший в категорию, остаётся в товарных углеводородах пп. 9)):
    - price_documents_ok: для пп. 1) нужны также документы о фактической покупной цене НПЗ (п. 5, st_0774.txt:25-26); False: пп. 1) в товарные, пп. 2) остаётся.
    - gas_own_needs: часть gas_domestic_or_own, использованная на собственные нужды (None: весь gas_domestic_or_own). gas_own_documents_ok: использование по
      утверждённым уполномоченным органом документам (пп. 5) ч. 3, строка 10); False: эта часть в товарные. gas_own_approved и lpg_approved: объёмы в
      утверждённых документах (п. 3, строка 23): сверх них в товарные.
    - flare_lawful: сжигание в случаях, предусмотренных законодательством о недрах (пп. 8), строка 21); flare_exploration_period: сжигание в период разведки;
      flare_permitted: объём, разрешённый к сжиганию (п. 4, строка 24); иначе или сверх в товарные.
    - reinjection_project: объём закачки по утверждённым проектным документам (п. 6, строка 27): сверх него закачанный газ облагается (в товарных).
    - Развилка Р3.9-A121 (docs/razvilki.md:374): refinery_sale_later: часть refinery_sale, реализованная на НПЗ в следующем периоде; reading_a121='A'
      (по умолчанию) категория по периоду добычи, 'B' эта часть остаётся в товарных. Пример: добыто 10 000 т, на НПЗ 4 000 т сразу и 6 000 т позже: А 0, Б 6 000 т товарных.
    - Развилка Р3.9-A120 (docs/razvilki.md:729): industrial_innovative_subject: недропользователь - субъект промышленно-инновационной деятельности;
      reading_a120='A' (по умолчанию) его газ на собственные нужды (gas_own_needs) переходит в пп. 7), 'B' остаётся в пп. 5).
    Пример: общий 1 000, собственные нужды 300 при утверждённых 200: товарных 800; факел 40 при разрешённых 30: товарных 970."""
    for nm, v in (('reading_a121', reading_a121), ('reading_a120', reading_a120)):
        if v not in ('A', 'B'):
            raise ValueError(f"{nm}: допустимо 'A' или 'B', получено {v!r}")
    claimed = refinery_sale + tolling + own_needs + in_kind + gas_domestic_or_own + lpg_gas + industrial_innovative + flare + reinjected_for_recovery
    if claimed > total + 1e-9 * max(abs(total), 1.0):
        raise ValueError(f"части пп. 1)-8) и закачка п. 6 ({claimed}) больше общего объёма добычи ({total}): ст. 774 п. 2 делит общий объём")
    ref, toll = (refinery_sale, tolling) if documents_ok else (0.0, 0.0)
    if not price_documents_ok:
        ref = 0.0
    if reading_a121 == 'B':
        ref = max(ref - refinery_sale_later, 0.0)
    own = gas_domestic_or_own if gas_own_needs is None else min(max(gas_own_needs, 0.0), gas_domestic_or_own)
    domestic = gas_domestic_or_own - own
    if not gas_own_documents_ok:
        own = 0.0
    if gas_own_approved is not None:
        own = min(own, max(gas_own_approved, 0.0))
    ii = industrial_innovative
    if industrial_innovative_subject and reading_a120 == 'A':
        ii, own = ii + own, 0.0
    lpg = lpg_gas if lpg_approved is None else min(lpg_gas, max(lpg_approved, 0.0))
    fl = flare if (flare_lawful and flare_exploration_period) else 0.0
    if flare_permitted is not None:
        fl = min(fl, max(flare_permitted, 0.0))
    reinj = reinjected_for_recovery if reinjection_project is None else min(reinjected_for_recovery, max(reinjection_project, 0.0))
    parts = {'refinery_sale': ref, 'tolling': toll, 'own_needs': own_needs, 'in_kind': in_kind, 'gas_domestic_or_own': domestic + own,
             'lpg_gas': lpg, 'industrial_innovative': ii, 'flare': fl}
    commodity = total - reinj - sum(parts.values())
    parts['commodity'] = max(commodity, 0.0)
    parts['reinjected_not_taxed'] = reinj
    return parts


def weighted_barrel_k(batches: list) -> float:
    """НК ст. 776 п. 3: средневзвешенный коэффициент баррелизации К = сумма(V партии x К партии) / V всего, с точностью до четырёх знаков после запятой (batches: [(тонн, К по паспорту качества)]).
    Пример: 600 т x 7,3 и 400 т x 7,5: 7,38."""
    total = sum(v for v, _ in batches)
    if total <= 0:
        return 0.0
    return round(sum(v * k for v, k in batches) / total + 1e-12, 4)


def world_price(daily_quotes: list, fx_avg: float, barrel_k: float = 1.0) -> float:
    """НК ст. 776 п. 3: мировая цена нефти за налоговый период S = (среднее арифметическое ежедневных среднеарифметических котировок Pn) x Е (средний официальный курс).
    Pn = (Cn1 + Cn2)/2 (min и max котировки за день), только дни публикации. daily_quotes: [(min, max), ...] в долларах за баррель; barrel_k переводит баррели в тонны
    (средневзвешенный коэффициент баррелизации, баррелей в тонне, 4 знака). Возвращает цену за баррель в тенге при barrel_k=1 или за тонну при barrel_k>1."""
    if not daily_quotes:
        raise ValueError('нет котировок')
    p = sum((lo + hi) / 2.0 for lo, hi in daily_quotes) / len(daily_quotes)
    return p * fx_avg * barrel_k


def choose_grade(contract_grade: str, urals_kebco_world: float, brent_world: float, max_all: Optional[float] = None) -> float:
    """НК ст. 776 п. 3 часть последняя: по договору указан сорт Urals или Kebco - берётся котировка (из Urals Med и Kebco), мировая цена по которой за период
    максимальна; Brent - котировка Brent Dtd; иной сорт - тот из стандартных, мировая цена по которому максимальна."""
    if contract_grade in ('urals', 'kebco'):
        return urals_kebco_world
    if contract_grade == 'brent':
        return brent_world
    return max(urals_kebco_world, brent_world) if max_all is None else max_all


def gas_cost_from_oil(oil_cost_per_tonne: float) -> float:
    """НК ст. 776 п. 5 пп. 2) последняя часть: попутный газ: себестоимость 1000 м3 = себестоимость нефти (тг за тонну) x 0,857."""
    return oil_cost_per_tonne * GAS_PER_OIL_TONNE


def value_of_parts(parts: dict, world_price_per_unit: float, refinery_price: float = 0.0, cost_per_unit: float = 0.0, transfer_price: float = 0.0,
                   gas_domestic_avg_price: float = 0.0, flare_max_wholesale_price: float = 0.0, gas_cost: float = 0.0, gas_own_volume: float = 0.0,
                   flare_price_set_in_period: bool = True, flare_last_set_price: float = 0.0, oil_cost_per_tonne: Optional[float] = None) -> dict:
    """НК ст. 775, 776 п. 1, 2, 5: налоговая база - стоимость добытых углеводородов: пп. 1) объём x покупная цена НПЗ; пп. 2) давальческое сырьё и свои нужды: объём x производственная
    себестоимость добычи, увеличенная на 20% (COST_UPLIFT); пп. 3) натуральная уплата: объём x цена передачи; товарные: объём x мировая цена (п. 3); газ: внутренний рынок - объём x средневзвешенная цена реализации
    (п. 7 ст. 780); свои нужды и СУГ и промышленно-инновационное - объём x себестоимость газа x 1,2; факелы - объём x максимальная предельная цена оптовой
    реализации товарного газа.
    Средневзвешенная цена внутреннего рынка определяется по ст. 780 п. 7 (отсылка ст. 776 п. 5 пп. 1), sources/nk/st_0776.txt:52): если она ниже
    себестоимости, увеличенной на 20%, берётся себестоимость x 1,2 (sources/nk/st_0780.txt:78; так же nk/subsoil/ndpi_min.py::weighted_sale_price);
    граница применяется, когда gas_cost задана (> 0). Пример: цена 20 000, себестоимость 20 000: цена 24 000.
    gas_own_volume: часть parts['gas_domestic_or_own'], использованная на собственные нужды: оценивается по себестоимости x 1,2 (ст. 776 п. 5 пп. 2) абз. 3,
    st_0776.txt:55), остаток по цене внутреннего рынка. Пример: 1 000 на собственные нужды, себестоимость 20 000: 24 000 000.
    flare_price_set_in_period=False: предельная цена в периоде не установлена, применяется цена последнего периода, где она была установлена
    (flare_last_set_price; st_0776.txt:57).
    oil_cost_per_tonne: газ добыт попутно с нефтью: себестоимость газа для пп. 2) (СУГ и собственные нужды) = себестоимость тонны нефти x 0,857
    (st_0776.txt:58-59, gas_cost_from_oil). Пример: нефть 30 000: газ 25 710; СУГ 10 x 25 710 x 1,2 = 308 520."""
    p = parts
    cost_p2 = gas_cost_from_oil(oil_cost_per_tonne) if oil_cost_per_tonne is not None else gas_cost
    dom_price = max(gas_domestic_avg_price, gas_cost * COST_UPLIFT) if gas_cost > 0 else gas_domestic_avg_price
    own = min(max(gas_own_volume, 0.0), p['gas_domestic_or_own'])
    flare_price = flare_max_wholesale_price if flare_price_set_in_period else flare_last_set_price
    return {'refinery_sale': p['refinery_sale'] * refinery_price, 'tolling': p['tolling'] * cost_per_unit * COST_UPLIFT, 'own_needs': p['own_needs'] * cost_per_unit * COST_UPLIFT,
            'in_kind': p['in_kind'] * transfer_price, 'commodity': p['commodity'] * world_price_per_unit,
            'gas_domestic_or_own': (p['gas_domestic_or_own'] - own) * dom_price + own * cost_p2 * COST_UPLIFT,
            'lpg_gas': p['lpg_gas'] * cost_p2 * COST_UPLIFT, 'industrial_innovative': p['industrial_innovative'] * gas_cost * COST_UPLIFT,
            'flare': p['flare'] * flare_price}


def ndpi_oil(values: dict, annual_tonnes: float, year: int, price_usd_bbl: float = 0.0, equalizing_coef: float = 1.0, mode: str = 'ceil') -> float:
    """НК ст. 777 п. 1, ст. 778 п. 1: налог = стоимость x ставка. Нефть: 2026 - ставка по годовой добыче, для объёмов пп. 1)-4) п. 2 ст. 774 (внутренний рынок
    и свои нужды) понижающий коэффициент 0,5; с 2027 - по таблице (добыча x цена), для тех же объёмов выравнивающий коэффициент (порядок утверждается уполномоченным
    органом, акта нет в sources: equalizing_coef входом). Товарные углеводороды без коэффициента."""
    rate = oil_rate_2026(annual_tonnes) if year < 2027 else oil_rate_2027(annual_tonnes, price_usd_bbl, mode)
    coef = DOMESTIC_COEF_2026 if year < 2027 else equalizing_coef
    domestic = sum(values[k] for k in OIL_CATEGORIES)
    return rate * (values['commodity'] + coef * domestic)


def ndpi_gas(values: dict, annual_m3: float, own_needs_reading: str = 'A', own_needs_value: float = 0.0) -> float:
    """НК ст. 778 п. 1: сырой газ 10%; реализуемый на внутреннем рынке: ставка по годовому объёму (0,5% / 1,0% / 1,5%). Здесь вид `gas_domestic_or_own` берётся по
    ставке внутреннего рынка (пп. 5) объединяет внутренний рынок и свои нужды, Р2-4-12: вариант А считает всё пп. 5) по ставке внутреннего рынка; остальные виды и товарный газ 10%).
    Явный переключатель Р2-4-12: own_needs_reading='B' облагает по 10% часть собственных нужд own_needs_value (она входит в values['gas_domestic_or_own']),
    остаток по ставке внутреннего рынка; 'A' (по умолчанию): всё по ставке внутреннего рынка. Значение вне ('A', 'B'): ValueError."""
    if own_needs_reading not in ('A', 'B'):
        raise ValueError(f"own_needs_reading: допустимо 'A' или 'B' (развилка Р2-4-12), получено {own_needs_reading!r}")
    own = min(max(own_needs_value, 0.0), values['gas_domestic_or_own']) if own_needs_reading == 'B' else 0.0
    return gas_rate_domestic(annual_m3) * (values['gas_domestic_or_own'] - own) + GAS_RATE * own + GAS_RATE * (values['lpg_gas'] + values['industrial_innovative'] + values['flare'] + values.get('commodity_gas', values.get('commodity', 0.0)))


def plan_rate_adjustment(base_q1_q3: float, base_q4: float, planned_tonnes: float, actual_tonnes: float, year: int = 2026, price_usd_bbl: float = 0.0) -> dict:
    """НК ст. 777 п. 2, 3: в течение года применяется ставка по плановому объёму добычи; если по итогам года факт даёт другую ставку, налог за год корректируется в декларации
    за последний налоговый период: ставка факта применяется к базе за I-III кварталы (пересчёт), результат - обязательство за IV квартал.
    Возвращает налог по плановой ставке за I-III и IV кварталы, налог по ставке факта и корректировку. Пример (2026): план 900 тыс. т (8%), факт 1,1 млн т (9%),
    база I-III 600 млн, IV 200 млн: по плану 48 млн + 16 млн; по факту к базе I-III 54 млн, IV 18 млн: корректировка I-III +6 млн."""
    rate = (lambda v: oil_rate_2026(v)) if year < 2027 else (lambda v: oil_rate_2027(v, price_usd_bbl))
    r_plan, r_fact = rate(planned_tonnes), rate(actual_tonnes)
    paid = base_q1_q3 * r_plan
    return {'rate_plan': r_plan, 'rate_fact': r_fact, 'tax_q1_q3_planned': paid, 'tax_q1_q3_fact': base_q1_q3 * r_fact,
            'correction': base_q1_q3 * (r_fact - r_plan), 'tax_q4': base_q4 * r_fact}


def in_kind_allowed(government_decision: bool, additional_agreement: bool) -> bool:
    """НК ст. 772: НДПИ платится деньгами; по решению Правительства денежная форма заменяется натуральной по дополнительному соглашению."""
    return bool(government_decision and additional_agreement)
