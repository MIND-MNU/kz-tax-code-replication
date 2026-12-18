"""ИПН у источника выплаты (НК ст. 425-446): уменьшение дохода, облагаемый доход по видам, вычеты у агента, сроки."""
from datetime import date, timedelta
from typing import Optional
from .params import Params
from nk.core.tri import UNKNOWN
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

P = Params()
LPH_LIMIT_MRP = 282          # НК ст. 436 пп. 2): ЛПХ в пределах 282 МРП за год
LPH_EXCESS_REDUCTION = 0.80  # там же: сверх предела уменьшается на 80% превышения
FUNERAL_LIMIT_MRP = 94       # НК ст. 436 пп. 3)
LOTTERY_LIMIT_MRP = 6        # НК ст. 436 пп. 12): по одной лотерее
VOCATIONAL_MRP = 12          # НК ст. 432 пп. 13)

# Безусловные уменьшения (полностью освобождаются при выполнении условий вида выплаты, которых популяция не имеет):
# ключ (статья, подпункт) -> описание
UNCONDITIONAL = {(429, i): 'уменьшение дохода работника' for i in range(1, 10)}
UNCONDITIONAL.update({(430, i): 'вознаграждения' for i in range(1, 5)})
UNCONDITIONAL.update({(431, i): 'пенсионные выплаты' for i in range(1, 5)})
UNCONDITIONAL.update({(432, i): 'выплаты за счёт бюджета' for i in range(1, 16) if i != 13})
UNCONDITIONAL.update({(433, i): 'безвозмездное имущество' for i in (1, 2)})
UNCONDITIONAL.update({(434, i): 'стипендии и компенсации обучения' for i in range(1, 7)})
UNCONDITIONAL.update({(435, i): 'страховые выплаты' for i in range(1, 6)})
UNCONDITIONAL.update({(436, i): 'другие доходы' for i in (1, 4, 5, 6, 7, 8, 9, 10, 11)})

# Подпункты, где уменьшение ограничено размером (порядком и размером), установленным иным законодательством
# («в размерах, установленных законодательством», «в порядке и размерах»): размер передаёт вызывающий (legal_limit),
# актов о размерах в sources нет.
LEGAL_SIZE_SUBS = {(431, 4), (432, 3), (432, 8), (432, 9), (432, 10), (432, 12), (432, 14), (432, 15),
                   (434, 1), (434, 2), (434, 3), (434, 4), (434, 5), (435, 5)}
ASTANA_HUB_429_3_UNTIL = 2029   # НК ст. 848 п. 2 пп. 3): подпункт 3) статьи 429 действует до 1 января 2029 года


def reduction_unconditional(article: int, sub: int, amount: float, moral_damage: float = 0.0, customs_officer: bool = False,
                            conditions_met: bool = True, is_wages: bool = False, child_age: Optional[int] = None,
                            excluded_payer: bool = False, social_support: bool = False, social_support_already: float = 0.0,
                            mrp: float = 4325.0, annuity_not_prepension: bool = False, text: str = 'rus',
                            sub_conditions_met: bool = True, legal_limit: Optional[float] = None, social_payment: float = 0.0,
                            year: Optional[int] = None, bank_second_tier: bool = True, reading_97: str = 'A') -> float:
    """Развилка Р3.4-8 (Б3-45, Н3.4-27): ст. 435 пп. 3) по договору аннуитетного страхования, не предпенсионного (annuity_not_prepension): text='rus' (по умолчанию) уменьшение полное («и договорам аннуитетного страхования, а также ... предпенсионного ... в соответствии с законодательством ... об обязательном страховании работника от несчастных случаев»: аннуитет по этому закону, не любой аннуитет), text='kaz' (sources/nk2025_kaz.txt, 435-бап пп. 3) только «зейнеткерлік алдындағы аннуитеттік»: уменьшения нет, выплата облагается у источника.
    НК ст. 429-436: уменьшение на всю сумму выплаты вида (article, sub), если вид выплаты установлен. Оговорки внутри подпунктов:
    ст. 429 пп. 1), 2): кроме сотрудника таможенных органов (customs_officer: 0);
    ст. 429 пп. 4) ч. 2, пп. 8) ч. 2: нужны заявление, документы, расходы по договору или акту (conditions_met);
    ст. 436 пп. 5): кроме НКО в форме АО, учреждения, потребкооператива, лица в трудовых отношениях (excluded_payer: 0);
    ст. 436 пп. 8): кроме оплаты труда (is_wages: 0); ст. 436 пп. 9): за исключением морального вреда (moral_damage);
    ст. 436 пп. 11): дети до 16 лет (child_age >= 16: 0).
    Ст. 433 пп. 1): если благотворительная помощь это социальная поддержка физлица (social_support, ст. 9 пп. 4)), уменьшение только в пределах 647 МРП за год от этого агента
    (social_support_already: уже учтено за год); остаток облагается. Пример: 3 000 000 тг: уменьшение 2 798 275, облагается 201 725, ИПН 10% = 20 172,50.
    Признаки вида выплаты, которые задаёт вызывающий (их нет в данных популяции):
    sub_conditions_met (по умолчанию True): выплата отвечает всем условиям своего подпункта (в связи с исполнением служебных обязанностей
    в ст. 429 пп. 1), 2); работодатель участник «Астана Хаб» в пп. 3); выплата по названным законам в пп. 4); не гражданин РК в пп. 5);
    доход облагается в иностранном государстве в пп. 6); в иностранной валюте и за счёт бюджета в пп. 7); обязательное страхование в пп. 9);
    банк (организация) зарегистрирован в РК в ст. 430 пп. 1); эмитент по законодательству РК в пп. 2); бумага в официальном списке на дату
    начисления в пп. 3); инвестиционный депозит в исламском банке в пп. 4); источник, основание и получатель выплаты по ст. 431-436 и т. п.);
    False: уменьшения нет (0).
    legal_limit: размер, установленный законодательством, для подпунктов LEGAL_SIZE_SUBS (ст. 431 пп. 4), ст. 432 пп. 3), 8), 9), 10), 12),
    14), 15), ст. 434 пп. 1)-5), ст. 435 пп. 5)): уменьшение не больше этого размера, превышение облагается; None: выплата в пределах размера.
    Ст. 429 пп. 8): расходы работодателя за вычетом социальной выплаты (social_payment) в пределах 12 МРП (mrp): считает reduction_maternity.
    Ст. 429 пп. 3): year (год дохода) не раньше 2029: подпункт утратил силу (ст. 848 п. 2 пп. 3)), уменьшения нет; None: до 2029 года.
    Ст. 430 пп. 1), развилка Р3.9-97: bank_second_tier=False (банк, зарегистрированный в РК, не второго уровня и не организация с лицензией
    на отдельные банковские операции): reading_97='A' (по умолчанию, русский текст «в банках второго уровня») уменьшения нет;
    'B' (sources/nk2025_kaz.txt строка 7509 «Қазақстан Республикасының аумағында тіркелген банктердегі») уменьшение полное."""
    if (article, sub) not in UNCONDITIONAL:
        raise KeyError((article, sub))
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    if reading_97 not in ('A', 'B'):
        raise ValueError(f"reading_97={reading_97!r}: допустимо 'A' или 'B'")
    key = (article, sub)
    if legal_limit is not None and key not in LEGAL_SIZE_SUBS:
        raise ValueError(f'legal_limit задан для {key}: размер по законодательству есть только в {sorted(LEGAL_SIZE_SUBS)}')
    if not sub_conditions_met:
        return 0.0
    if key == (429, 3) and year is not None and year >= ASTANA_HUB_429_3_UNTIL:
        return 0.0
    if key == (430, 1) and not bank_second_tier and reading_97 == 'A':
        return 0.0
    if key == (429, 8):
        # НК ст. 429 пп. 8) (sources/nk/st_0429.txt строка 15): за вычетом социальной выплаты, «в пределах 12-кратного размера МРП»
        return reduction_maternity(amount, social_payment, mrp) if conditions_met else 0.0
    if legal_limit is not None:
        return min(amount, max(legal_limit, 0.0))
    if (article, sub) == (435, 3) and annuity_not_prepension and text == 'kaz':
        return 0.0
    if (article, sub) in ((429, 1), (429, 2)) and customs_officer:
        return 0.0
    if (article, sub) in ((429, 4), (429, 8)) and not conditions_met:
        return 0.0
    if (article, sub) == (433, 1) and social_support:
        from nk.regimes.core import SOCIAL_SUPPORT_LIMIT_MRP
        return min(amount, max(SOCIAL_SUPPORT_LIMIT_MRP * mrp - social_support_already, 0.0))
    if (article, sub) == (436, 5) and excluded_payer:
        return 0.0
    if (article, sub) == (436, 8) and is_wages:
        return 0.0
    if (article, sub) == (436, 11) and child_age is not None and child_age >= 16:
        return 0.0
    if (article, sub) == (436, 9):
        return max(amount - moral_damage, 0.0)
    return amount


def base_deduction_carryover(unapplied: float, agent_changed: bool, reorganized: bool = False) -> float:
    """НК ст. 437 п. 3 ч. 3: при смене агента в течение года не применённый базовый вычет предыдущего агента у другого не
    учитывается, за исключением случаев реорганизации агента."""
    return unapplied if (not agent_changed or reorganized) else 0.0


def reduction_lph(income: float, mrp: int = 4325, documents: bool = True) -> float:
    """НК ст. 436 пп. 2): доход ЛПХ за год: в пределах 282 МРП уменьшается полностью, сверх предела на 80% превышения.
    Условие: заявление, справка и подтверждение местного органа (documents), один агент."""
    if not documents:
        return 0.0
    limit = LPH_LIMIT_MRP * mrp
    return min(income, limit) + max(income - limit, 0.0) * LPH_EXCESS_REDUCTION


def reduction_funeral(paid: float, mrp: int = 4325) -> float:
    """НК ст. 436 пп. 3): выплаты на погребение в пределах 94 МРП за календарный год."""
    return min(paid, FUNERAL_LIMIT_MRP * mrp)


def reduction_lottery(win: float, mrp: int = 4325) -> float:
    """НК ст. 436 пп. 12): выигрыш по одной лотерее в пределах 6 МРП."""
    return min(win, LOTTERY_LIMIT_MRP * mrp)


def reduction_vocational(paid: float, mrp: int = 4325, reading_98: str = 'B', from_state_budget: bool = True) -> float:
    """НК ст. 432 пп. 13): выплаты в связи с профессиональным обучением, «осуществляемые в 12-кратном размере» МРП (развилка Р3.9-98):
    'B' (по умолчанию) 12 МРП предел уменьшения: min(выплата, 12 МРП); 'A' 12 МРП размер самой выплаты: уменьшается только выплата ровно 12 МРП.
    Пример: выплата 80 000 тг: Б 51 900, А 0; выплата 51 900: оба 51 900.
    НК ст. 432 вводная часть (sources/nk/st_0432.txt строка 2): уменьшается «доход в виде выплат за счет средств государственного бюджета»:
    from_state_budget=False (например выплата работодателя на обучение из собственных средств): уменьшения нет, 0."""
    if reading_98 not in ('A', 'B'):
        raise ValueError(reading_98)
    if not from_state_budget:
        return 0.0
    if reading_98 == 'A':
        return paid if paid == VOCATIONAL_MRP * mrp else 0.0
    if reading_98 != 'B':
        raise ValueError(reading_98)
    return min(paid, VOCATIONAL_MRP * mrp)


def reduction_listed_dividends(div: float, traded_on_exchange: bool) -> float:
    """НК ст. 436 пп. 13): дивиденды по бумагам из официального списка биржи РК, если за год были торги по критериям Правительства."""
    return div if traded_on_exchange else 0.0


def reduction_maternity(employer_paid: float, social_payment: float, mrp: int = 4325) -> float:
    """НК ст. 429 пп. 8): расходы работодателя на оплату отпуска по беременности, родам, усыновлению за вычетом суммы
    социальной выплаты на случай потери дохода (при наличии условия в трудовом или коллективном договоре), в пределах
    12 МРП на 1 января соответствующего финансового года (mrp)."""
    return min(max(employer_paid - social_payment, 0.0), 12 * mrp)


def taxable_at_source(kind: str, income: float, reductions: float = 0.0, social_payments: float = 0.0,
                      social_deduction: float = 0.0, base_deduction: float = 0.0) -> float:
    """НК ст. 439 п. 1-5: облагаемый доход у источника. kind: 'worker': доход - уменьшение - все вычеты по ст. 401 п. 1
    (платежи, базовый, социальные); 'gph': доход - уменьшение - платежи - социальные - базовый (остаток по ст. 437 п. 3);
    'pension': доход - уменьшение (ст. 431); 'insurance' и 'other' (вознаграждения, дивиденды, выигрыши, стипендии и др.):
    доход - уменьшение - социальные вычеты (ст. 404)."""
    if kind in ('worker', 'gph'):
        base = income - reductions - social_payments - social_deduction - base_deduction
    elif kind == 'pension':
        base = income - reductions
    elif kind in ('insurance', 'other'):
        base = income - reductions - social_deduction
    else:
        raise ValueError(kind)
    return max(base, 0.0)


def base_deduction_split(worker_income_month: float, gph_income_month: float, p: Params = P) -> tuple[float, float]:
    """НК ст. 437 п. 3: базовый вычет за месяц у одного агента: сначала к доходу работника в пределах его суммы, остаток
    к доходу от реализации товаров, работ, услуг (ГПХ). Возвращает (к работнику, к ГПХ)."""
    full = p.base_deduction_month_mrp * p.mrp
    to_worker = min(worker_income_month, full)
    to_gph = min(max(full - to_worker, 0.0), gph_income_month)
    return to_worker, to_gph


def transfer_deadline(payment_month_end: date, reading_64: str = 'B') -> date:
    """НК ст. 440 п. 4: перечисление не позднее 25 календарных дней после окончания месяца выплаты.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(payment_month_end + timedelta(days=25), reading_64)


def agent_return_deadline(quarter_end: date, reading_64: str = 'B') -> date:
    """НК ст. 445 п. 1: декларация по ИПН и социальному налогу не позднее 15 числа второго месяца после отчётного периода (квартала).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    y, m = quarter_end.year, quarter_end.month + 2
    if m > 12:
        y, m = y + 1, m - 12
    return shift_64(date(y, m, 15), reading_64)


def agent_paid_from_own_funds_fulfills() -> bool:
    """НК ст. 440 п. 8: уплата ИПН за счёт собственных средств агента без удержания считается исполнением обязанности
    (сумма такого налога не является доходом физлица: ст. 370 пп. 5))."""
    return True


RESIDENT_P1_RATE = 0.10          # НК ст. 363 пп. 1), первая ступень (до 8500 МРП); на ст. 354 п. 1 ссылается буква нормы
NONRESIDENT_DIV_RATE = 0.15      # НК ст. 682 п. 1 пп. 5): дивиденды нерезиденту, если не пп. 6)
RESIDENT_DIV_RATE_LOW = 0.05     # НК ст. 363 пп. 3): дивиденды резидента-физлица до 230 000 МРП


DIV_SCALE_P1_MRP = 8500          # НК ст. 363 пп. 1): первая ступень до 8500 МРП включительно, сверх 15%
DIV_SCALE_P3_MRP = 230_000       # НК ст. 363 пп. 3), ст. 682 п. 1 пп. 6): первая ступень до 230 000 МРП включительно, сверх 15%
SCALE_HIGH_RATE = 0.15
NONRESIDENT_PREFERENTIAL_RATE = 0.20   # НК ст. 682 п. 2: лицо, зарегистрированное в государстве с льготным налогообложением
ASTANA_HUB_DIV_RATE = 0.05             # НК ст. 682 п. 3 ч. 1: дивиденды от юрлиц ст. 17 (участники «Астана Хаб»)
ASTANA_HUB_682_3_UNTIL = 2029          # НК ст. 848 п. 2 пп. 3): часть первая п. 3 ст. 682 действует до 1 января 2029 года


def _scale_tax(prior: float, div: float, threshold: float, low_rate: float) -> float:
    """Налог с div по двухступенчатой шкале (low_rate до threshold включительно, 15% сверх), если до div за год по той же шкале
    уже обложено prior: налог(prior + div) - налог(prior)."""
    def tax(x):
        x = max(x, 0.0)
        return min(x, threshold) * low_rate + max(x - threshold, 0.0) * SCALE_HIGH_RATE
    return tax(prior + div) - tax(prior)


def dr_dividend_withheld(div: float, agent_applies_p1: bool, applies_as_duty: bool = False, exempt: bool = False, rate_variant: str = 'p1',
                         mrp: float = 4325.0, prior_div_year: float = 0.0, p1_conditions_met: bool = True, holds_25pct: bool = False,
                         preferential_state: bool = False, issuer_astana_hub: bool = False, year: Optional[int] = None) -> float:
    """НК ст. 354 п. 1, 3: дивиденды по акциям, базовым для депозитарных расписок, резиденту через номинального держателя.
    П. 1: агент «имеет право не облагать ... в случаях и порядке, которые предусмотрены настоящим Кодексом» (освобождение только там,
    где оно названо, например ст. 436 пп. 13)) «или применить ставку, предусмотренную подпунктом 1) статьи 363» при списке держателей и
    документе о резидентстве; п. 3: при неприменении п. 1 агент обязан удержать по ст. 682 (15%, пп. 5)).
    Р3.5-8 (Н3.5-26): applies_as_duty False (А): агент вправе выбрать; True (Б): применение п. 1 обязательно при документах.
    p1_conditions_met (по умолчанию True): условия п. 1 выполнены одновременно: список держателей депозитарных расписок, составленный
    депозитарной организацией, или документ о праве собственности от лица из перечня части четвёртой п. 1 (пп. 1)); документ о резидентстве
    (пп. 2)), представленный не позднее даты п. 3 ст. 705. False: п. 1 неприменим ни по выбору агента, ни при обязанности (Р3.5-8 Б): п. 3.
    Если п. 1 применён: exempt=True даёт 0 (случай освобождения по Кодексу); иначе ставка по rate_variant: 'p1' (буква п. 1: ст. 363 пп. 1),
    шкала: 10% до 8500 МРП включительно, 15% сверх) или 'p3' (по смыслу: ст. 363 пп. 3), шкала: 5% до 230 000 МРП, 15% сверх); Р3.5-9;
    иное значение rate_variant: ValueError. Шкала «за календарный год»: prior_div_year (дивиденды, уже обложенные агентом по той же шкале
    за год, по умолчанию 0) сдвигает ступень; mrp: МРП на 1 января финансового года.
    Не применён (п. 3): ставка ст. 682: п. 3 ч. 1 (issuer_astana_hub: эмитент юрлицо ст. 17, участник «Астана Хаб»; year до 2029 по ст. 848
    п. 2 пп. 3)) 5%; иначе п. 2 (preferential_state: лицо, доход которого облагается, зарегистрировано в государстве с льготным
    налогообложением; чьё это лицо при выплате через номинального держателя-нерезидента, норма не говорит: факт задаёт вызывающий) 20%;
    иначе п. 1 пп. 6) (holds_25pct: получатель прямо или косвенно владеет не менее 25% капитала эмитента) шкала 5% до 230 000 МРП, 15% сверх;
    иначе п. 1 пп. 5) 15%. preferential_state вместе с действующим issuer_astana_hub: ValueError (соотношение п. 2 и п. 3 ст. 682 норма не задаёт)."""
    if rate_variant not in ('p1', 'p3'):
        raise ValueError(f"rate_variant={rate_variant!r}: допустимо 'p1' или 'p3' (Р3.5-9)")
    if (agent_applies_p1 or applies_as_duty) and p1_conditions_met:
        if exempt:
            return 0.0
        if rate_variant == 'p3':
            return _scale_tax(prior_div_year, div, DIV_SCALE_P3_MRP * mrp, RESIDENT_DIV_RATE_LOW)
        return _scale_tax(prior_div_year, div, DIV_SCALE_P1_MRP * mrp, RESIDENT_P1_RATE)
    hub = issuer_astana_hub and (year is None or year < ASTANA_HUB_682_3_UNTIL)
    if hub and preferential_state:
        raise ValueError('ст. 682 п. 2 (20%) и п. 3 (5%) одновременно: соотношение норма не задаёт, выберите вызывающим')
    if hub:
        return div * ASTANA_HUB_DIV_RATE
    if preferential_state:
        return div * NONRESIDENT_PREFERENTIAL_RATE
    if holds_25pct:
        return _scale_tax(prior_div_year, div, DIV_SCALE_P3_MRP * mrp, RESIDENT_DIV_RATE_LOW)
    return div * NONRESIDENT_DIV_RATE


def dr_remit_deadline(pay_date, reading: str = 'A'):
    """НК ст. 354 п. 3 ч. 2: срок перечисления налога, удержанного с дивидендов по акциям, базовым для депозитарных расписок.
    Р3.5-14 (Н3.5-51): 'A' (буква): срок пп. 1) п. 1 ст. 683, не позднее дня выплаты; 'B' (по смыслу): ст. 684 п. 1 пп. 1),
    не позднее 25 календарных дней после окончания месяца выплаты. В обоих вариантах последний день срока, пришедшийся
    на нерабочий день, переносится на ближайший следующий рабочий день по НК ст. 64 п. 2 ч. 2; нерабочие дни по закону о праздниках (nk/core/calendar.py)."""
    import datetime as dt
    if reading not in ('A', 'B'):
        raise ValueError(f"reading={reading!r}: допустимо 'A' или 'B' (Р3.5-14)")
    if reading == 'A':
        d = pay_date
    else:
        y, m = (pay_date.year + (pay_date.month == 12), pay_date.month % 12 + 1)
        d = dt.date(y, m, 1) - dt.timedelta(days=1) + dt.timedelta(days=25)
    from nk.core.calendar import next_workday
    return next_workday(d)


def _both(a, b):
    """Два исхода при двух значениях неизвестного факта: одинаковы: исход известен, иначе UNKNOWN."""
    return a if a == b else UNKNOWN


def reduction_lph_3vl(income: float, mrp: int = 4325, documents=UNKNOWN):
    """Вариант reduction_lph с «неизвестно» (М-1 часть 13): НК ст. 436 пп. 2), заявление, справка и подтверждение местного органа
    не заданы (UNKNOWN или None): при нулевом доходе 0, иначе UNKNOWN (с документами уменьшение есть, без них нет)."""
    if documents is False:
        return 0.0
    if documents is True:
        return reduction_lph(income, mrp, True)
    return _both(reduction_lph(income, mrp, True), 0.0)


def reduction_listed_dividends_3vl(div: float, traded_on_exchange=UNKNOWN):
    """Вариант reduction_listed_dividends с «неизвестно» (М-1 часть 13): НК ст. 436 пп. 13), торги за год по критериям
    Правительства не заданы: при нулевых дивидендах 0, иначе UNKNOWN."""
    if traded_on_exchange is True:
        return div
    if traded_on_exchange is False:
        return 0.0
    return _both(div, 0.0)


def base_deduction_carryover_3vl(unapplied: float, agent_changed=UNKNOWN, reorganized=UNKNOWN):
    """Вариант base_deduction_carryover с «неизвестно» (М-1 часть 13): НК ст. 437 п. 3 ч. 3. Не применён вычет 0: 0.
    Агент не менялся или реорганизован: остаток переходит; агент сменился и реорганизации не было: 0; иначе UNKNOWN."""
    if unapplied == 0:
        return 0.0
    if agent_changed is False or reorganized is True:
        return unapplied
    if agent_changed is True and reorganized is False:
        return 0.0
    return UNKNOWN


def reduction_unconditional_3vl(article: int, sub: int, amount: float, moral_damage=UNKNOWN, customs_officer=UNKNOWN,
                                conditions_met=UNKNOWN, is_wages=UNKNOWN, child_age=UNKNOWN, excluded_payer=UNKNOWN,
                                social_support=UNKNOWN, social_support_already: float = 0.0, mrp: float = 4325.0,
                                annuity_not_prepension=UNKNOWN, text: str = 'rus'):
    """Вариант reduction_unconditional с «неизвестно» (М-1 часть 13): оговорки ст. 429 пп. 1), 2), 4), 8), ст. 433 пп. 1),
    ст. 435 пп. 3) (только text='kaz'), ст. 436 пп. 5), 8), 9), 11) берутся только для своего (статья, подпункт); неизвестная оговорка
    даёт UNKNOWN, если исходы при её значениях различаются (нулевая сумма и совпадающие исходы дают известный результат)."""
    if (article, sub) not in UNCONDITIONAL:
        raise KeyError((article, sub))
    if text not in ('rus', 'kaz'):
        raise ValueError(text)
    def unk(x):
        return x is UNKNOWN or x is None
    key = (article, sub)
    if key == (435, 3) and text == 'kaz':
        outs = [reduction_unconditional(article, sub, amount, annuity_not_prepension=v, text=text) for v in ((True, False) if unk(annuity_not_prepension) else (annuity_not_prepension,))]
    elif key in ((429, 1), (429, 2)):
        outs = [reduction_unconditional(article, sub, amount, customs_officer=v) for v in ((True, False) if unk(customs_officer) else (customs_officer,))]
    elif key in ((429, 4), (429, 8)):
        outs = [reduction_unconditional(article, sub, amount, conditions_met=v) for v in ((True, False) if unk(conditions_met) else (conditions_met,))]
    elif key == (433, 1):
        outs = [reduction_unconditional(article, sub, amount, social_support=v, social_support_already=social_support_already, mrp=mrp) for v in ((True, False) if unk(social_support) else (social_support,))]
    elif key == (436, 5):
        outs = [reduction_unconditional(article, sub, amount, excluded_payer=v) for v in ((True, False) if unk(excluded_payer) else (excluded_payer,))]
    elif key == (436, 8):
        outs = [reduction_unconditional(article, sub, amount, is_wages=v) for v in ((True, False) if unk(is_wages) else (is_wages,))]
    elif key == (436, 11):
        outs = [reduction_unconditional(article, sub, amount, child_age=v) for v in ((16, 0) if unk(child_age) else (child_age,))]
    elif key == (436, 9):
        if unk(moral_damage):
            return UNKNOWN if amount != 0 else 0.0
        outs = [reduction_unconditional(article, sub, amount, moral_damage=moral_damage)]
    else:
        outs = [amount]
    return outs[0] if all(o == outs[0] for o in outs) else UNKNOWN


def dr_dividend_withheld_3vl(div: float, agent_applies_p1=UNKNOWN, applies_as_duty: bool = False, exempt=UNKNOWN, rate_variant: str = 'p1'):
    """Вариант dr_dividend_withheld с «неизвестно» (М-1 часть 60, НК ст. 354 п. 1, 3): случай освобождения по Кодексу (exempt, «в случаях и порядке,
    которые предусмотрены настоящим Кодексом», например ст. 436 пп. 13)) и применение п. 1 агентом (agent_applies_p1) по умолчанию не заданы
    (True, False, None или UNKNOWN). Перебор доопределений в dr_dividend_withheld: исход известен, если он один. Нулевые дивиденды: 0.0; п. 1 не применён
    (и не обязателен, Р3.5-8 вариант А): 15% по ст. 682 при любом ответе об освобождении; п. 1 применён, освобождение не установлено: UNKNOWN (0 или ставка ст. 363).
    Пример: дивиденды 1 000 000, п. 1 применён, освобождение не задано: UNKNOWN (исходная функция дала бы 100 000)."""
    from nk.core.tri import by_cases3
    return by_cases3(dr_dividend_withheld, {'agent_applies_p1': (True, False), 'exempt': (True, False)}, div=div,
                     agent_applies_p1=agent_applies_p1, applies_as_duty=applies_as_duty, exempt=exempt, rate_variant=rate_variant)
