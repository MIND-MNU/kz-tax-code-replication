"""КПН: доход от прироста стоимости (НК ст. 250-254), уменьшение СГД (ст. 255), корректировка доходов (ст. 256)."""
from datetime import date
from typing import Optional

NON_AMORTIZABLE = ('земельные участки', 'объекты незавершённого строительства', 'неустановленные машины и оборудование',
                   'активы со сроком службы более года вне фиксированных активов, запасов, цифровых', 'инвестиционное золото',
                   'ценные бумаги', 'доля участия', 'активы, стоимость которых полностью отнесена на вычеты')   # ст. 250 п. 2


DEBT_KINDS = ('debt', 'debt_security')     # kind долговой ценной бумаги (НК ст. 252 п. 2); любой другой kind: доля участия, недолговая бумага, иной актив


DISPOSAL_KINDS = DEBT_KINDS + ('share', 'security', 'land', 'construction', 'equipment', 'long_asset', 'gold', 'ip')
# kind: доля участия (ст. 251), недолговая бумага (ст. 252 п. 1), долговая (ст. 252 п. 2), прочие активы ст. 254 п. 1 пп. 1)-5) (земля, незавершённое
# строительство, неустановленное оборудование, актив со сроком службы более года вне ФА и запасов, инвестиционное золото), объект ИС (ст. 254 п. 3)


def disposal_result(kind: str, value: float, cost: float, debt_reorganization: bool = False, reading: str = 'B',
                    paid_for_value: Optional[float] = None, paid_for_cost: Optional[float] = None, share_fraction: float = 1.0,
                    revaluation_in_cost: float = 0.0, excluded_costs_in_cost: float = 0.0, depreciation_in_cost: float = 0.0,
                    coupon_in_value: float = 0.0, discount_premium_amortization: float = 0.0, fifo_lots: Optional[list] = None,
                    units_sold: float = 0.0, astana_hub_ip: bool = False, year: int = 2026) -> float:
    """НК ст. 251 п. 1, 252 п. 1, 254 п. 2: результат по операции выбытия = стоимость реализации (или передачи в уставный капитал, или по
    передаточному акту при реорганизации) минус первоначальная стоимость; может быть отрицательным.
    Развилка Р-16 (ст. 252 п. 2 пп. 3)): для долговых ценных бумаг при реорганизации (debt_reorganization=True) вариант А: учитывается только
    положительная разница (убыток 0); вариант Б (по умолчанию, прежнее поведение): результат со знаком.
    К-1.6: правило пп. 3) п. 2 ст. 252 относится только к долговым ценным бумагам (kind из DEBT_KINDS: 'debt', 'debt_security'). Для иного kind
    (например 'share') признак debt_reorganization результата не меняет: по ст. 252 п. 1 пп. 3) результат недолговой бумаги при реорганизации
    это разница со знаком. Раньше kind не читался: disposal_result('share', 800 000, 1 000 000, debt_reorganization=True, reading='A') давала 0,
    теперь -200 000.
    kind вне DISPOSAL_KINDS и reading вне ('A', 'B'): ValueError (облигация под другим именем не должна молча считаться недолговой).
    Стоимость выбытия: ст. 250 п. 5 (sources/nk/st_0250.txt:25): передача вклада «не более суммы, в счет оплаты которой передан этот актив» (paid_for_value);
    ст. 252 п. 2 (st_0252.txt:34-36): у долговой бумаги разница «без учета купона» (coupon_in_value вычитается из стоимости).
    Первоначальная стоимость (cost: затраты или стоимость по документу, как в учёте):
    - вклад в уставный капитал «не более суммы, в счет оплаты» (paid_for_cost): ст. 251 п. 3 пп. 2)-4) (st_0251.txt:15-19), ст. 252 п. 5 пп. 1) (st_0252.txt:46),
      ст. 254 п. 5 пп. 1) (st_0254.txt:75); считает contribution_cost_cap;
    - без переоценки (revaluation_in_cost вычитается): ст. 251 п. 3 пп. 6), ст. 254 п. 6 (st_0254.txt:86);
    - кроме затрат по ст. 286 пп. 2), 13), 16), ст. 287 (excluded_costs_in_cost) и амортизационных отчислений (depreciation_in_cost): ст. 252 п. 5 пп. 2),
      ст. 254 п. 5 пп. 2), п. 6;
    - долговая бумага «с учетом амортизации дисконта и (или) премии» (discount_premium_amortization: дисконт со знаком плюс, премия минус): ст. 252 п. 2;
    - ФИФО (ст. 252 п. 5 ч. 2, st_0252.txt:54): при fifo_lots (пары (штук, стоимость лота)) первоначальная стоимость units_sold штук считается fifo_cost_kpn,
      cost тогда означает другие затраты пп. 2);
    - доля участия: «пропорционально приходящиеся на размер выбывающей доли участия» (ст. 251 п. 3, st_0251.txt:12): share_fraction (доля выбывающей части).
    Ст. 254 п. 3 (st_0254.txt:68, до 01.01.2029): отрицательный результат по объекту ИС (kind 'ip') участника «Астана Хаб» в приоритетной деятельности
    (astana_hub_ip) не учитывается: считает ip_loss_counted (год year).
    Новые параметры по умолчанию не меняют прежний результат. Пример: доля по акту 10 000 000, получена вкладом по 8 000 000, в оплату зачтено 6 000 000:
    результат 4 000 000."""
    if kind not in DISPOSAL_KINDS:
        raise ValueError(f"kind={kind!r}: допустимо {DISPOSAL_KINDS} (НК ст. 250 п. 2, ст. 251, 252, 254)")
    if reading not in ('A', 'B'):
        raise ValueError(f"reading={reading!r}: допустимо 'A' или 'B' (развилка Р-16)")
    debt = kind in DEBT_KINDS
    if paid_for_value is not None:                       # ст. 250 п. 5
        value = contribution_cost_cap(value, paid_for_value)
    if debt:                                             # ст. 252 п. 2: без учёта купона
        value -= coupon_in_value
    if fifo_lots is not None:                            # ст. 252 п. 5 ч. 2, пп. 2)
        cost = fifo_cost_kpn(fifo_lots, units_sold, cost, excluded_costs_in_cost, depreciation_in_cost)
    else:
        if paid_for_cost is not None:                    # ст. 251 п. 3 пп. 2)-4), 252 п. 5 пп. 1), 254 п. 5 пп. 1)
            cost = contribution_cost_cap(cost, paid_for_cost)
        cost -= excluded_costs_in_cost + depreciation_in_cost
    cost -= revaluation_in_cost                          # ст. 251 п. 3 пп. 6), ст. 254 п. 6: без переоценки
    if debt:                                             # ст. 252 п. 2: с учётом амортизации дисконта (премии)
        cost += discount_premium_amortization
    cost *= share_fraction                               # ст. 251 п. 3: пропорционально выбывающей доле
    r = value - cost
    if debt_reorganization and reading == 'A' and debt:
        return max(r, 0.0)
    if kind == 'ip' and astana_hub_ip:                   # ст. 254 п. 3
        return ip_loss_counted(r, True, year)
    return r


def contribution_cost_cap(asset_value: float, paid_for: float) -> float:
    """НК ст. 250 п. 5, 251 п. 3 пп. 2)-4), 252 п. 5 пп. 1), 254 п. 5 пп. 1): стоимость вклада в уставный капитал (актива) «не более суммы, в счет
    оплаты которой передан этот актив». Пример: земля по акту 10 000 000, передана в оплату доли 6 000 000: стоимость для прироста 6 000 000."""
    return min(asset_value, paid_for)


def currency_result_kpn(price_fc: float, cost_fc: float, rate_on_day: float) -> tuple[float, float]:
    """НК ст. 250 п. 8: для КПН результат в валюте пересчитывается по курсу «на соответствующий день, указанный в пункте 4» (день реализации и т. д.),
    а не по среднегодовому (как ИПН, ст. 382 п. 7); убыток в валюте сохраняется. Возвращает (прирост в тенге, убыток в тенге).
    Пример: земля продана за 100 000 долл., стоимость 80 000 долл., курс дня 520: прирост 10 400 000 тг."""
    d = (price_fc - cost_fc) * rate_on_day
    return (d, 0.0) if d >= 0 else (0.0, -d)


def fifo_cost_kpn(lots: list, units_sold: float, other_costs: float = 0.0, excluded_costs: float = 0.0, depreciation: float = 0.0) -> float:
    """НК ст. 252 п. 5 ч. 2: первоначальная стоимость единицы бумаг определяется по первым по времени поступления (ФИФО) также для КПН. lots: пары
    (штук, стоимость лота), как в ИПН (`nk/ipn/gains.py::fifo_cost`). Пп. 2), ст. 254 п. 5 пп. 2), п. 6: другие затраты принимаются кроме указанных в пп. 2), 13), 16) ст. 286 и ст. 287
    (excluded_costs вычитаются) и без амортизации (depreciation)."""
    from nk.ipn.gains import fifo_cost
    return fifo_cost(lots, units_sold) + max(other_costs - excluded_costs, 0.0) - depreciation


def fixed_asset_initial_cost_254(book_value_at_exit_from_fa: float, extra_costs: float = 0.0, excluded_costs: float = 0.0, depreciation: float = 0.0) -> float:
    """НК ст. 254 п. 6: первоначальная стоимость актива, ранее учтённого в фиксированных активах: балансовая стоимость на дату выбытия из ФА без
    переоценки и обесценения плюс другие затраты, увеличивающие стоимость, КРОМЕ затрат (расходов) по пп. 2), 13), 16) ст. 286 и ст. 287 (excluded_costs)
    и амортизационных отчислений (depreciation). extra_costs: все другие затраты, в том числе те, что исключаются; исключаемые части в excluded_costs и depreciation
    вычитаются из них. Пример: балансовая 3 000 000, затраты 500 000, из них амортизация 200 000: 3 300 000."""
    return book_value_at_exit_from_fa + max(extra_costs - excluded_costs - depreciation, 0.0)


CATEGORY_OTHER = 'other'      # операция по активу вне ст. 250 п. 2 (фиксированный актив, запас, золото в запасах): в сумму вида не входит


def category_total(results: list, privileged: list = None, kinds: Optional[list] = None, kind=None, astana_hub_ip: Optional[list] = None,
                   year: int = 2026) -> tuple[float, float]:
    """НК ст. 251 п. 1, 252 п. 3, 254 п. 4: общая сумма результатов всех операций за период по категории: положительная доход от прироста
    стоимости, отрицательная убыток от выбытия (учитывается по ст. 338, 340, 341, 343, 344). Возвращает (доход, убыток).
    НК ст. 252 п. 3: по ценным бумагам «кроме льготируемых ценных бумаг»: privileged (список флагов той же длины) помечает льготируемые бумаги, их результаты
    в общую сумму не входят (считаются отдельно, privileged_totals). Длина privileged не равна числу операций: ValueError (раньше лишние операции молча
    отбрасывались: [500 000, -200 000] при [False] давало (500 000, 0) вместо (300 000, 0)).
    НК ст. 254 п. 1, 4 (sources/nk/st_0254.txt:56-61, 69): общая сумма «по каждому виду активов»: kinds (вид каждой операции: из DISPOSAL_KINDS или 'other' для
    актива вне ст. 250 п. 2, например здание в составе фиксированных активов или запас) и kind (вид или кортеж видов, сумма которых считается): в сумму входят
    только операции этого вида. Для ст. 252 п. 3 (все ценные бумаги) kind=('security', 'debt', 'debt_security'). Без kinds прежнее поведение: все операции
    одного вида (деление по видам делает вызывающий). kinds без kind, вид вне перечня или длина не равна числу операций: ValueError.
    НК ст. 254 п. 3, 4 (st_0254.txt:68-69, до 01.01.2029): отрицательный результат по объекту ИС участника «Астана Хаб» (astana_hub_ip, флаг по операции)
    в сумму не входит (ip_loss_counted, год year). Пример: +1 000 000 и -400 000 по ИС «Астана Хаб»: (1 000 000, 0), в 2029 (600 000, 0)."""
    n = len(results)
    for name, flags in (('privileged', privileged), ('kinds', kinds), ('astana_hub_ip', astana_hub_ip)):
        if flags is not None and len(flags) != n:
            raise ValueError(f"{name}: {len(flags)} значений на {n} операций")
    keep = [True] * n
    if kinds is not None:
        if kind is None:
            raise ValueError("kinds задан без kind: вид, сумма которого считается (НК ст. 254 п. 4)")
        sel = (kind,) if isinstance(kind, str) else tuple(kind)
        bad = (set(kinds) | set(sel)) - set(DISPOSAL_KINDS) - {CATEGORY_OTHER}
        if bad:
            raise ValueError(f"виды вне перечня {sorted(bad)}: допустимо {DISPOSAL_KINDS} или {CATEGORY_OTHER!r}")
        keep = [k in sel for k in kinds]
    if privileged is not None:
        keep = [k and not p for k, p in zip(keep, privileged)]
    if astana_hub_ip is not None:
        results = [ip_loss_counted(r, bool(a), year) for r, a in zip(results, astana_hub_ip)]
    results = [r for r, k in zip(results, keep) if k]
    t = sum(results)
    return (t, 0.0) if t > 0 else (0.0, -t)


def privileged_totals(results_by_kind: dict) -> dict:
    """НК ст. 251 п. 2, 252 п. 4: льготируемые доли и бумаги: суммы считаются отдельно по каждому виду; положительная сумма доход,
    отрицательная сумма «не учитывается при исчислении корпоративного подоходного налога»: убыток вида равен 0 (вычесть его нельзя)."""
    return {k: (category_total(v)[0], 0.0) for k, v in results_by_kind.items()}


def fully_deducted_asset_income(value: float) -> float:
    """НК ст. 253 п. 2: по активам, стоимость которых полностью отнесена на вычеты, доход по каждому активу равен стоимости реализации (вклада,
    передаточного акта): первоначальная стоимость в расчёт не идёт."""
    return value


def ip_loss_counted(result: float, loss_disregarded: bool, year: int = 2026) -> float:
    """НК ст. 254 п. 3: отрицательное значение результата от выбытия объекта интеллектуальной собственности при осуществлении приоритетных видов
    деятельности участниками "Астана Хаб" (loss_disregarded=True) не учитывается: результат 0. Норма действует до 01.01.2029 (ст. 848 п. 2 пп. 3), ключ '254/3'):
    с 2029 года убыток учитывается. Пример: убыток 5 000 000 тг: в 2028 результат 0, в 2029 -5 000 000."""
    from nk.core.sunset import sunset_active
    return 0.0 if (result < 0 and loss_disregarded and sunset_active('254/3', year)) else result


def gain_period(kind: str, sale: Optional[date] = None, contribution: Optional[date] = None, liquidation_return: Optional[date] = None,
                separation_balance: Optional[date] = None) -> Optional[date]:
    """НК ст. 250 п. 4: период признания: реализация, передача в уставный капитал, ликвидационная отчётность при слиянии, присоединении,
    разделении; разделительный баланс при выделении."""
    return {'sale': sale, 'contribution': contribution, 'merge': liquidation_return, 'spin_off': separation_balance}[kind]


NONPROFIT_329_KINDS = ('gratuitous', 'membership_fees', 'advocate_contributions', 'state_social_order', 'deposit_interest', 'deposit_fx_gain',
                       'housing_fees')     # НК ст. 329 п. 1 ч. 2 (sources/nk/st_0329.txt:6-12), перечень закрыт
NONPROFIT_OTHER = 'other'                  # НК ст. 329 п. 2: доходы НКО вне перечня (например, выручка от реализации) облагаются в общеустановленном порядке


def reduce_sgd(sgd: float, dividends: float = 0.0, mining: float = 0.0, trust_income: float = 0.0, nonprofit: float = 0.0,
               agri_support: float = 0.0, others: float = 0.0, improvement_org_income: float = 0.0, claim_assignment_income: float = 0.0,
               year: int = 2026, dividends_pe_not_681_7: bool = False, mining_325_1: bool = True, trust_founder: bool = True,
               agri_npp_budget: bool = True, is_improvement_org: bool = True, bank_buyback_from_improvement_org: bool = True,
               public_interest: bool = True, no_profit_purpose: bool = True, no_distribution: bool = True, nonprofit_form: str = 'fund',
               nonprofit_kinds: Optional[dict] = None) -> float:
    """НК ст. 255 п. 1-2: СГД уменьшается на дивиденды (по условиям), доход от майнинга, чистый доход от доверительного управления учредителя,
    доходы НКО (ст. 329 п. 1), стоимость государственной нефинансовой поддержки АПК.
    Временные нормы п. 2 действуют до 01.01.2029 (ст. 848 п. 2 пп. 3), ключи '255/2/1', '255/2/2'): пп. 1) доходы организации по улучшению качества кредитных
    портфелей (improvement_org_income), пп. 2) доходы банка от уступки права требования (claim_assignment_income); с 2029 года (year) не уменьшают СГД.
    Пример: СГД 1 000 000 000, доход по пп. 1) 300 000 000: в 2028 налогооблагаемый доход 700 000 000, в 2029 1 000 000 000.
    Условия видов (факты передаёт вызывающий; по умолчанию условие выполнено, прежнее поведение), sources/nk/st_0255.txt:
    пп. 1) (строка 3): дивиденды постоянного учреждения нерезидента, не соответствующие условиям ст. 681 пп. 7) (dividends_pe_not_681_7=True), не уменьшают;
    пп. 2) (строка 4): только по цифровым активам, доход майнинга по которым определён по ст. 325 п. 1 (mining_325_1);
    пп. 3) (строка 5): только доход, полученный учредителем доверительного управления (trust_founder);
    пп. 5) (строка 7): только услуги за счёт бюджетных средств по программе, оператор которой НПП (agri_npp_budget);
    п. 2 пп. 1) (строка 11): только организация по улучшению качества кредитных портфелей с единственным акционером Правительство (is_improvement_org);
    п. 2 пп. 2) (строка 14): только банк второго уровня при выкупе у такой организации ранее уступленных ей прав требований (bank_buyback_from_improvement_org).
    пп. 4) и ст. 329 п. 1, 3 (sources/nk/st_0329.txt:2-13, 18): исключение доходов НКО только при условиях ч. 1 (public_interest, no_profit_purpose,
    no_distribution) и не для форм АО, учреждения, потребительского кооператива (nonprofit_form 'joint_stock', 'institution', 'consumer_coop'); условия
    проверяет nk/kpn/reduction_337.py::nonprofit_income_split. nonprofit: сумма доходов из перечня ч. 2 п. 1 (вызывающий отвечает за вид); nonprofit_kinds:
    суммы по видам, ключи из NONPROFIT_329_KINDS (исключаются) или 'other' (ст. 329 п. 2: облагается, СГД не уменьшает); иной ключ: ValueError.
    others: перечень ст. 255 п. 1, 2 закрыт, «иные доходы» СГД не уменьшают; параметр оставлен для совместимости вызовов и в расчёт не входит
    (было: вычитался; пример СГД 1 000 000, others 100 000: было 900 000, стало 1 000 000)."""
    from nk.core.sunset import sunset_active
    from nk.kpn.reduction_337 import nonprofit_income_split
    npo = nonprofit
    if nonprofit_kinds:
        bad = set(nonprofit_kinds) - set(NONPROFIT_329_KINDS) - {NONPROFIT_OTHER}
        if bad:
            raise ValueError(f"nonprofit_kinds: неизвестные виды {sorted(bad)}; допустимо {NONPROFIT_329_KINDS} или {NONPROFIT_OTHER!r} (НК ст. 329 п. 1 ч. 2, п. 2)")
        npo += sum(v for k, v in nonprofit_kinds.items() if k != NONPROFIT_OTHER)
    if npo:                                               # ст. 329 п. 1 ч. 1, 3, п. 3: при несоблюдении условий исключения нет
        npo = npo - nonprofit_income_split(npo, npo, public_interest, no_profit_purpose, no_distribution, nonprofit_form)[0]
    temp = ((improvement_org_income if (is_improvement_org and sunset_active('255/2/1', year)) else 0.0)
            + (claim_assignment_income if (bank_buyback_from_improvement_org and sunset_active('255/2/2', year)) else 0.0))
    return (sgd - (0.0 if dividends_pe_not_681_7 else dividends) - (mining if mining_325_1 else 0.0) - (trust_income if trust_founder else 0.0)
            - npo - (agri_support if agri_npp_budget else 0.0) - temp)


def income_adjustment(previously_recognized: float, change: float) -> float:
    """НК ст. 256 п. 1: корректировка дохода: увеличение или уменьшение в пределах суммы ранее признанного дохода; уменьшение (change<0)
    не больше ранее признанного. Возвращает допустимую корректировку."""
    if change >= 0:
        return change
    return max(change, -previously_recognized)


# --- М-1 часть 40 (обязательный список аудитора 5, № 47-48): варианты с «неизвестно» (nk/core/tri.py) ---
from nk.core.tri import UNKNOWN, by_cases3


def _unk_g(x) -> bool:
    return x is None or x is UNKNOWN


def disposal_result_3vl(kind: str, value, cost, debt_reorganization=UNKNOWN, reading: str = 'B'):
    """Вариант disposal_result с «неизвестно» (М-1): НК ст. 252 п. 2 пп. 3): при выбытии долговой ценной бумаги в результате реорганизации результат:
    «положительная разница» (развилка Р-16, вариант А: убыток 0). Факт debt_reorganization (долговая бумага выбыла при реорганизации; в основной функции по
    умолчанию «нет») не подставляется: True, False, None или UNKNOWN. reading: переключатель развилки, не факт. Исход известен, если он один при обоих
    ответах: вариант Б (результат со знаком при любом ответе), разница неотрицательна или kind не долговая бумага (К-1.6: к ней пп. 3) п. 2 ст. 252
    не относится); иначе UNKNOWN. Стоимость реализации или первоначальная стоимость не заданы: UNKNOWN. Пример (вариант А): реализация 800 000, первоначальная стоимость 1 000 000: реорганизация «нет» -200 000, «да» 0, не задано UNKNOWN."""
    if _unk_g(value) or _unk_g(cost):
        return UNKNOWN
    return by_cases3(disposal_result, {'debt_reorganization': (True, False)}, kind=kind, value=value, cost=cost,
                     debt_reorganization=debt_reorganization, reading=reading)


def category_total_3vl(results: list, privileged=UNKNOWN):
    """Вариант category_total с «неизвестно» (М-1): НК ст. 252 п. 3 («кроме льготируемых ценных бумаг»), ст. 251 п. 1 ч. 2 («кроме льготируемых долей
    участия»). В основной функции privileged=None значит «льготируемых нет». Здесь privileged: список той же длины из True, False, None или UNKNOWN по каждой
    операции; None или UNKNOWN вместо списка: признак не установлен ни по одной операции; «льготируемых нет» задаётся списком из False.
    Операция с нулевым результатом общую сумму не меняет при любом ответе; операция с ненулевым результатом и неустановленным признаком меняет сумму
    (она входит в неё или нет): UNKNOWN. Возвращает (доход, убыток) или UNKNOWN.
    Пример: результаты +500 000 и -200 000, признак второй операции не установлен: UNKNOWN (доход 300 000 или 500 000)."""
    flags = [UNKNOWN] * len(results) if _unk_g(privileged) else list(privileged)
    fixed = [False if (_unk_g(p) and r == 0) else p for r, p in zip(results, flags)]
    if any(_unk_g(p) for p in fixed):
        return UNKNOWN
    return category_total(results, fixed)
