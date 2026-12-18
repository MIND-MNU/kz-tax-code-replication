"""ИПН: ставки по НК ст. 363 пп. 2)-4), облагаемая сумма дивидендов (ст. 411 п. 5), ИП на общем режиме (ст. 411 п. 2,
ст. 412), КФХ (ст. 363, уменьшение на 70%), частная практика. Облагаемый доход ИП принимается готовой суммой:
его расчёт по КПН-правилам (ст. 392, 393) войдёт в модуль КПН (пункт 2.3)."""
from .params import Params
from nk.core.tri import UNKNOWN

P = Params()
DIV_THRESHOLD_MRP = 230000      # НК ст. 363 пп. 3), пп. 4)
DIV_RATE_LOW, DIV_RATE_HIGH = 0.05, 0.15     # пп. 3)
IP_RATE_LOW, IP_RATE_HIGH = 0.10, 0.15       # пп. 4)
PRACTICE_RATE = 0.09                          # пп. 2)
FARM_REDUCTION = 0.70                         # НК ст. 363, абзац после таблиц


def _two_step(x, threshold, lo, hi):
    if x <= 0:
        return 0.0
    return min(x, threshold) * lo + max(x - threshold, 0.0) * hi


def dividends_taxable(at_source: float, self_declared: float, reduction_400: float = 0.0,
                      deductions_applied_by_agent: float = 0.0) -> float:
    """НК ст. 411 п. 5: дивиденды у источника + самостоятельные - уменьшение (ст. 400 п. 1) - вычеты агента."""
    return max(at_source + self_declared - reduction_400 - deductions_applied_by_agent, 0.0)


def distribution_dividend(book_value: float, paid_capital: float, kind: str = 'shares', extra_paid_capital: float = 0.0,
                          additional_contributions: float = 0.0, capital_increase: float = 0.0, original_cost: float | None = None,
                          advocate_transferred: float = 0.0, revaluation: float = 0.0, impairment: float = 0.0,
                          basis: int = 5, allow_negative: bool = False) -> float:
    """НК ст. 13 п. 4: доход от распределения имущества (п. 2 пп. 5): ликвидация, уменьшение уставного капитала, выкуп доли или акций, выход партнёра адвокатской конторы): Д = Сп - Су.
    Сп балансовая стоимость полученного имущества на дату передачи без переоценки и обесценения (book_value). Су: для акций (kind 'shares') оплаченный уставный капитал на эти акции
    плюс дополнительно оплаченный капитал (extra_paid_capital); для доли ('stake') оплаченный капитал на долю плюс дополнительные взносы и увеличение капитала за счёт собственного,
    но не более первоначальной стоимости доли (original_cost); для партнёра адвокатской конторы ('advocate') стоимость имущества, переданного адвокатом (advocate_transferred).
    Допущение: отрицательная разность дохода не даёт (0). Пример: имущество 10 000 000, капитал на акции 1 000 000: дивиденд 9 000 000; капитал на долю
    1 000 000, первоначальная стоимость доли 400 000: Су 400 000, дивиденд 9 600 000.
    К-1.10: для доли предел «но не более первоначальной стоимости такой доли участия» есть всегда, поэтому original_cost для kind 'stake' обязателен:
    без него (None) функция отвечает ValueError (раньше молча считала без предела: 10 000 000 и 1 000 000 давали 9 000 000 при любой первоначальной
    стоимости). Предел заведомо не связывает (первоначальная стоимость не ниже суммы капитала, взносов и увеличения): передать это число.
    НК ст. 13 п. 4 (sources/nk/st_0013.txt, строка 27): Сп «без учета переоценки и обесценения»: book_value - revaluation (переоценка в балансовой
    стоимости) + impairment (обесценение). НК ст. 13 п. 2 (строки 6-11): формула п. 4 только для пп. 5) (basis=5, по умолчанию); выплата по пп. 1)-4), 6)
    (чистый доход по акциям, участникам, паи и т. п.): дивиденд вся сумма book_value без вычета Су; иной basis: ValueError.
    Формула Д = Сп - Су нижнего предела не имеет, как учитывать отрицательный Д, норма не говорит: allow_negative=False (по умолчанию, прежнее
    допущение: 0) или True (Д отрицателен)."""
    if basis not in range(1, 7):
        raise ValueError(f'basis: подпункт ст. 13 п. 2 от 1 до 6, получено {basis!r}')
    if basis != 5:
        return max(book_value, 0.0)
    sp = book_value - revaluation + impairment
    if kind == 'shares':
        su = paid_capital + extra_paid_capital
    elif kind == 'stake':
        if original_cost is None:
            raise ValueError('НК ст. 13 п. 4: для доли участия нужна первоначальная стоимость доли (original_cost)')
        su = min(paid_capital + additional_contributions + capital_increase, original_cost)
    elif kind == 'advocate':
        su = advocate_transferred
    else:
        raise ValueError(kind)
    return sp - su if allow_negative else max(sp - su, 0.0)


def distribution_dividend_3vl(book_value: float, paid_capital: float, kind=UNKNOWN, extra_paid_capital: float = 0.0,
                              additional_contributions: float = 0.0, capital_increase: float = 0.0, original_cost=UNKNOWN,
                              advocate_transferred: float = 0.0):
    """Вариант distribution_dividend с «неизвестно» (М-1 часть 60, НК ст. 13 п. 4): вид участия (kind: 'shares', 'stake', 'advocate') по умолчанию не задан
    (None или UNKNOWN): три абзаца Су считаются все, исход известен, если он один. Первоначальная стоимость доли (original_cost, «но не более первоначальной
    стоимости такой доли участия»): число, None (установлено, что предел не ниже суммы капитала и не связывает; исходной функции с К-1.10 в этом случае
    передаётся бесконечность, сама она без первоначальной стоимости доли отвечает ValueError) или UNKNOWN (по умолчанию: не задана). При незаданной первоначальной стоимости доли Су лежит от 0 до суммы оплаченного капитала, взносов и увеличения, доход от
    Сп минус эта сумма до Сп: исход известен, только если границы совпали (Сп не больше 0 или сумма капитала 0).
    Пример: имущество 10 000 000, капитал на долю 1 000 000, kind='stake', первоначальная стоимость не задана: UNKNOWN (от 9 000 000 до 10 000 000); вид участия не задан, остальные суммы нулевые: UNKNOWN (акции и доля 9 000 000, адвокат 10 000 000)."""
    def one(k):
        if k == 'stake' and original_cost is UNKNOWN:
            s = paid_capital + additional_contributions + capital_increase
            lo, hi = max(book_value - s, 0.0), max(book_value - min(s, 0.0), 0.0)
            return lo if lo == hi else UNKNOWN
        return distribution_dividend(book_value, paid_capital, k, extra_paid_capital, additional_contributions, capital_increase,
                                     float('inf') if (original_cost is UNKNOWN or original_cost is None) else original_cost, advocate_transferred)
    outs = [one(k) for k in (('shares', 'stake', 'advocate') if kind is None or kind is UNKNOWN else (kind,))]
    if any(o is UNKNOWN for o in outs) or any(o != outs[0] for o in outs):
        return UNKNOWN
    return outs[0]


def ipn_dividends(taxable: float, p: Params = P) -> float:
    """НК ст. 363 пп. 3): 5% до 230 000 МРП включительно, свыше 15% с превышения."""
    return _two_step(taxable, DIV_THRESHOLD_MRP * p.mrp, DIV_RATE_LOW, DIV_RATE_HIGH)


def ipn_ip_general(taxable: float, p: Params = P, farm_agri_share: float = 0.0, is_farm: bool = False,
                   farm_mode: str = 'scale_agri') -> float:
    """НК ст. 363 пп. 4): ИП и КФХ на общем режиме, 10% до 230 000 МРП, свыше 15% с превышения.
    КФХ: налог, исчисленный с дохода от сельхозпродукции собственного производства, уменьшается на 70%
    (farm_agri_share: доля такого дохода в облагаемом доходе; ст. 411 п. 3 требует раздельного учёта; вне [0, 1]: ValueError).
    НК ст. 363 абзац после таблиц (sources/nk/st_0363.txt, строка 35): уменьшается «сумму индивидуального подоходного налога, исчисленную
    в порядке, установленном подпунктом 4) настоящей статьи, с доходов» от сельхозпродукции; при раздельном учёте (ст. 411 п. 3) облагаемая
    сумма сельхоздохода определяется отдельно. Переключатель farm_mode: 'scale_agri' (по умолчанию: уменьшение 70% от налога по шкале пп. 4)
    с облагаемой суммы сельхоздохода taxable x farm_agri_share) или 'proportional' (прежний счёт: 70% от доли общего налога). Ниже порога
    230 000 МРП оба дают одно. Пример: 2 000 000 000, доля 0,5: налог 250 262 500; 'scale_agri' уменьшение 0,7 x 100 262 500, налог 180 078 750;
    'proportional' 162 670 625."""
    if farm_mode not in ('scale_agri', 'proportional'):
        raise ValueError(f"farm_mode: 'scale_agri' или 'proportional', получено {farm_mode!r}")
    if not 0.0 <= farm_agri_share <= 1.0:
        raise ValueError(f'farm_agri_share: доля от 0 до 1, получено {farm_agri_share!r}')
    tax = _two_step(taxable, DIV_THRESHOLD_MRP * p.mrp, IP_RATE_LOW, IP_RATE_HIGH)
    if is_farm:
        if farm_mode == 'scale_agri':
            tax -= _two_step(taxable * farm_agri_share, DIV_THRESHOLD_MRP * p.mrp, IP_RATE_LOW, IP_RATE_HIGH) * FARM_REDUCTION
        else:
            tax -= tax * farm_agri_share * FARM_REDUCTION
    return tax


def ipn_ip_general_3vl(taxable: float, p: Params = P, farm_agri_share=UNKNOWN, is_farm=UNKNOWN):
    """Вариант ipn_ip_general с «неизвестно» (М-1 часть 15): НК ст. 363 пп. 4) и абзац о КФХ. is_farm не задан: исход известен, только
    если налог не зависит от статуса КФХ (налог 0 или доля сельхоходов 0). Для КФХ неизвестная доля сельхоходов даёт UNKNOWN при налоге > 0."""
    base = ipn_ip_general(taxable, p)
    if base == 0.0 or is_farm is False:
        return base
    if farm_agri_share is UNKNOWN:
        return UNKNOWN
    if farm_agri_share == 0.0:
        return base
    return UNKNOWN if is_farm is UNKNOWN else ipn_ip_general(taxable, p, farm_agri_share, True)


def ipn_private_practice(taxable: float, period: tuple[int, int] | None = None):
    """НК ст. 363 пп. 2): 9% облагаемой суммы дохода лица, занимающегося частной практикой (taxable уже после вычетов).
    НК ст. 394 п. 6 (sources/nk/st_0394.txt, строка 13): налог уплачивается «ежемесячно не позднее 5 числа месяца, следующего за месяцем, по
    доходам за который исчислен налог»; срок на нерабочий день переносится на ближайший рабочий (ст. 64 п. 2, nk/core/calendar.py::next_workday).
    period=(год, месяц дохода): возвращается пара (налог, срок уплаты); None (по умолчанию): только налог."""
    tax = max(taxable, 0.0) * PRACTICE_RATE
    if period is None:
        return tax
    import datetime as dt
    from nk.core.calendar import next_workday
    y, m = period
    if not 1 <= m <= 12:
        raise ValueError(f'месяц от 1 до 12, получено {m!r}')
    y2, m2 = (y + 1, 1) if m == 12 else (y, m + 1)
    return tax, next_workday(dt.date(y2, m2, 5))


def private_practice_taxable(gross_year: float, social_payments: float = 0.0, mrp: float = 4325.0,
                             agent_income: float = 0.0, abz: str = 'A', agent_excess: float = 0.0,
                             social_group: str | None = None, disabled_children: int = 0, guardian_by_employment: bool = False,
                             social_basis_in_year: bool = True, base_months_at_agent: int = 0,
                             base_mode: str = 'cumulative', months_with_income: int = 12) -> float:
    """Облагаемая сумма дохода частной практики: НК ст. 405 п. 1 пп. 3) (облагается самостоятельно), ст. 411 п. 1 (доходы минус вычеты ст. 401 п. 1:
    социальных платежей, базовый 30 МРП в месяц не более 360 МРП в год по ст. 403), ст. 412 п. 2 (ставка ст. 363 к облагаемой сумме).
    Развилка Р3.2-1 (частная практика) закрыта: прочтение «без вычетов» противоречит ст. 411 п. 1.
    НК ст. 411 п. 1 (sources/nk/st_0411.txt, строки 2-10): доходы у агента (agent_income, кроме дивидендов) прибавляются при совокупном доходе свыше
    8500 МРП; превышение вычетов у агента (ст. 409 п. 2, agent_excess) вычитается. Развилка Р-6 (docs/razvilki.md), переключатель abz как у
    personal.taxable_self: 'A' (по умолчанию, прежнее: вычеты всегда) или 'B' (вычеты только выше 8500 МРП); иное: ValueError.
    НК ст. 401 п. 2 пп. 2): базовый вычет самостоятельно только «при неприменении у налогового агента»: base_months_at_agent месяцев,
    применённых у агента, уменьшают базовый вычет на 30 МРП каждый. Развилка Р-1 (ст. 403 «за каждый календарный месяц»): base_mode
    'cumulative' (по умолчанию: 30 МРП x 12, не более 360 МРП) или 'monthly' (30 МРП x months_with_income, месяцы с доходом практики).
    НК ст. 404: социальные вычеты: social_group 'inv12' (5000 МРП, п. 1 пп. 1)) или 'other' (882 МРП, пп. 2)), как worker.social_deduction;
    disabled_children: число детей с инвалидностью у родителя, опекуна (пп. 3), 882 МРП за каждого), кроме опекуна в силу трудовых отношений
    (guardian_by_employment=True, абзац исключений пп. 3)); п. 2: основания в году нет (social_basis_in_year=False): социальных вычетов нет."""
    from .params import Params as _Params
    from .worker import social_deduction
    if abz not in ('A', 'B'):
        raise ValueError(f"abz: 'A' или 'B', получено {abz!r}")
    if base_mode not in ('cumulative', 'monthly'):
        raise ValueError(f"base_mode: 'cumulative' или 'monthly', получено {base_mode!r}")
    p = _Params(mrp=mrp)
    over = gross_year + agent_income > p.scale_threshold
    income = gross_year + (agent_income if over else 0.0)
    if abz == 'B' and not over:
        return max(income, 0.0)
    base = min(30 * mrp * (12 if base_mode == 'cumulative' else months_with_income), 360 * mrp)
    base = max(base - 30 * mrp * base_months_at_agent, 0.0)
    social = 0.0
    if social_basis_in_year:
        social = social_deduction(social_group, p)
        if not guardian_by_employment:
            social += p.social_deduction_other_mrp * mrp * disabled_children
    return max(income - social_payments - base - social - agent_excess, 0.0)
