"""Виды дохода физического лица (НК ст. 371-380): перечень и особые правила.

Перечень видов (ст. 371 п. 2) нужен, чтобы каждый поступивший доход попал в один из видов и обложился по
правилам вида. В модели доход собирается в `personal.Person` (самостоятельно и у агента) и в `worker.py`."""
from typing import Optional

from .params import Params
from nk.core.tri import UNKNOWN

P = Params()
LABOR_IMMIGRANT_MIN_MRP = 40     # НК ст. 373 п. 2 пп. 1): минимальный облагаемый доход 40 МРП за месяц

INCOME_KINDS = {                  # ст. 371 п. 2: номер подпункта -> (вид, кто облагает по ст. 371 п. 3)
    1: ('доход работника, включая домашнего работника', 'агент'),
    2: ('доход трудового иммигранта - резидента', 'сам'),
    3: ('безвозмездно полученное имущество', 'агент или сам'),
    4: ('единовременные пенсионные выплаты', 'агент'),
    5: ('пенсионные выплаты', 'агент'),
    6: ('дивиденды', 'агент или сам'),
    7: ('вознаграждения', 'агент или сам'),
    8: ('выигрыши', 'агент'),
    9: ('стипендия', 'агент'),
    10: ('доход по договорам страхования', 'агент'),
    11: ('доход от реализации товаров, работ, услуг', 'агент или сам'),
    12: ('имущественный доход', 'сам'),          # ст. 371 п. 3 пп. 2): агент не облагает пп. 12)-14)
    13: ('доход индивидуального предпринимателя', 'сам'),
    14: ('доход лица, занимающегося частной практикой', 'сам'),
    15: ('доходы от личного подсобного хозяйства', 'агент или сам'),
    16: ('другие доходы', 'агент или сам'),
    17: ('прибыль контролируемых иностранных компаний (ст. 399)', 'сам'),
}


def taxed_by_agent(sub: int) -> bool:
    """НК ст. 371 п. 3 пп. 2): агент облагает все виды, кроме пп. 12)-14) п. 2. Работник-иммигрант: сам (ст. 373 п. 2)."""
    return sub not in (2, 12, 13, 14, 17)


def labor_immigrant_income(contract_income: float, months: int, p: Params = P,
                           months_next_year: int = 0, mrp_next_year: Optional[float] = None,
                           is_labor_immigrant: bool = True) -> float:
    """НК ст. 373 п. 2: минимальный облагаемый доход 40 МРП за каждый месяц (пп. 1)) плюс превышение дохода
    по трудовому договору над этим минимумом (пп. 2)). Итог: не меньше 40 МРП x месяцев и не меньше дохода по договору.
    НК ст. 373 п. 2 пп. 1) (sources/nk/st_0373.txt, строка 4): МРП «действующего на 1 января соответствующего финансового года»:
    если период из заявления переходит через 1 января, месяцы следующего года (months_next_year, входят в months) считаются по МРП
    на 1 января следующего года (mrp_next_year: из закона о республиканском бюджете на тот год, в sources его нет; передаёт вызывающий,
    без него ValueError).
    НК ст. 373 п. 1 (строка 2): трудовой иммигрант - резидент только по трудовому договору «у работодателя - физического лица в домашнем
    хозяйстве ... на основании разрешения трудовому иммигранту»; иначе (is_labor_immigrant=False) правила ст. 373 п. 2 не применяются,
    доходом остаётся доход по договору (contract_income)."""
    if not is_labor_immigrant:
        return contract_income
    if not 0 <= months_next_year <= months:
        raise ValueError(f'months_next_year от 0 до months, получено {months_next_year!r}')
    if months_next_year and mrp_next_year is None:
        raise ValueError('ст. 373 п. 2 пп. 1): для месяцев следующего года нужен МРП на 1 января этого года (mrp_next_year)')
    minimum = LABOR_IMMIGRANT_MIN_MRP * p.mrp * (months - months_next_year)
    if months_next_year:
        minimum += LABOR_IMMIGRANT_MIN_MRP * mrp_next_year * months_next_year
    return minimum + max(contract_income - minimum, 0.0)


# --- НК ст. 361: налоговые агенты ---
AGENTS = {'ip', 'private_practice', 'legal_resident', 'nonresident_permanent_establishment',
          'nonresident_branch', 'internet_platform_operator', 'lottery_operator'}      # п. 1
NOT_AGENTS = {'individual', 'ip_outside_business', 'diplomatic', 'international_org'}   # п. 2


def is_tax_agent(payer: str) -> bool:
    """НК ст. 361: п. 1 перечень агентов (ИП, ЧП, ЮЛ-резидент, нерезидент через постоянное учреждение или
    структурное подразделение, оператор интернет-платформы, оператор лотереи); п. 2 не агенты (физлицо без
    регистрации, ИП вне деятельности, дипломатические и консульские, международные организации по договорам)."""
    if payer in NOT_AGENTS:
        return False
    if payer in AGENTS:
        return True
    raise ValueError(payer)



def is_tax_agent_3vl(payer=UNKNOWN):
    """Вариант is_tax_agent с «неизвестно» (М-1 часть 15): НК ст. 361 п. 1-2. Вид плательщика не задан: UNKNOWN (по умолчанию
    «агент» или «не агент» принять нельзя, от этого зависит, кто удерживает налог). Задан неизвестный код: ValueError, как у is_tax_agent."""
    if payer is UNKNOWN or payer is None:
        return UNKNOWN
    return is_tax_agent(payer)


# --- НК ст. 372: доход работника в натуральной форме ---
def worker_noncash_income(property_received: float = 0.0, works_received: float = 0.0,
                          goods_sold_price: float = 0.0, goods_book_value: float = 0.0,
                          services_price: float = 0.0, services_cost: float = 0.0,
                          debt_forgiven: float = 0.0, receivable_created: bool = False,
                          vat_rate: float = 0.16, vat_applies: bool = True, excise: float = 0.0, services_text: str = 'rus',
                          money_received: float = 0.0, debt_forgiven_by_employer: bool = True) -> float:
    """Развилка Р3.4-7 (Б3-45, Н3.4-26): services_text='rus' (по умолчанию) пп. 5) касается услуг на возмездной основе (цена меньше расходов), 'kaz' (sources/nk2025_kaz.txt строка 6677 «өтеусіз негізде») только безвозмездных (services_price = 0: доход равен расходам работодателя; при цене больше 0 пп. 5) не применяется).
    НК ст. 372 п. 3: пп. 2)-3) стоимость имущества, работ, услуг от работодателя или третьих лиц, оплаченных
    работодателем (п. 4: с учётом НДС, передан товар по балансовой стоимости или стоимости расходов); пп. 4)
    отрицательная разница балансовой стоимости и цены продажи работнику; пп. 5) то же для работ и услуг (цена
    меньше расходов); пп. 6) прощённый долг. Абзац последний п. 3: если у работника возникла дебиторская
    задолженность, пп. 1)-3) не применяются.
    vat_applies: НДС включается только если передающее лицо плательщик НДС и передача облагается (ст. 372 п. 4:
    «соответствующая сумма»); работодатель на упрощёнке или передача без НДС: False (НДС 0).
    excise: сумма акциза, если он не включён в стоимость (ст. 372 п. 4: «с учетом соответствующей суммы налога на добавленную стоимость и акцизов»).
    Пример: подакцизный товар 100 000 тг с акцизом 20 000: 100 000 + 16 000 НДС + 20 000 = 136 000.
    НК ст. 372 п. 3 пп. 1) (sources/nk/st_0372.txt, строка 12): «деньги, полученные работником в собственность от работодателя на невозвратной
    основе» (money_received; как пп. 2)-3), не применяется при дебиторской задолженности работника).
    НК ст. 372 п. 3 пп. 6) (строка 23): долг, «списанного, прекращенного, прощенного по решению работодателя»; прекращён по иному основанию
    (срок давности, решение суда): debt_forgiven_by_employer=False, по пп. 6) не доход.
    НК ст. 372 п. 3 пп. 5) (строка 22), вариант 'rus': только работы, услуги «на возмездной основе» (цена больше 0); безвозмездная услуга
    по пп. 5) не доход (она доход по пп. 3), works_received, по расходам работодателя с НДС, п. 4 пп. 2))."""
    total = 0.0
    if not receivable_created:
        total += money_received
        total += (property_received + works_received) * (1 + (vat_rate if vat_applies else 0.0)) + max(excise, 0.0)
    total += max(goods_book_value - goods_sold_price, 0.0)
    if services_text not in ('rus', 'kaz'):
        raise ValueError(services_text)
    if (services_text == 'rus' and services_price > 0) or (services_text == 'kaz' and services_price == 0):
        total += max(services_cost - services_price, 0.0)
    if debt_forgiven_by_employer:
        total += debt_forgiven
    return total


def worker_noncash_income_3vl(property_received: float = 0.0, works_received: float = 0.0,
                              goods_sold_price: float = 0.0, goods_book_value: float = 0.0,
                              services_price: float = 0.0, services_cost: float = 0.0,
                              debt_forgiven: float = 0.0, receivable_created=UNKNOWN,
                              vat_rate: float = 0.16, vat_applies=UNKNOWN, excise: float = 0.0, services_text: str = 'rus'):
    """Вариант worker_noncash_income с «неизвестно» (М-1 часть 15): НК ст. 372 п. 3 последний абзац (дебиторская задолженность
    работника исключает пп. 1)-3)) и п. 4 (НДС входит, если передача облагается). receivable_created и vat_applies не заданы
    (UNKNOWN): исход известен, только если он одинаков при обоих значениях факта (нет имущества и работ и нет акциза; либо НДС 0%)."""
    def f(rc, va):
        return worker_noncash_income(property_received, works_received, goods_sold_price, goods_book_value, services_price,
                                     services_cost, debt_forgiven, rc, vat_rate, va, excise, services_text)
    rcs = [True, False] if receivable_created is UNKNOWN else [receivable_created]
    vas = [True, False] if vat_applies is UNKNOWN else [vat_applies]
    outs = {f(rc, va) for rc in rcs for va in vas}
    return outs.pop() if len(outs) == 1 else UNKNOWN


# --- НК ст. 371 п. 2, ст. 374-381: виды дохода, включаемые в доход полностью ---
FULL_INCLUSION = {3, 4, 5, 7, 8, 9, 10, 16}


def included_income(sub: int, amount: float, bond_discount: float = 0.0) -> float:
    """НК ст. 374-376, 378-381: безвозмездное получение, пенсии, вознаграждения (кроме дисконта по долговым бумагам, ст. 378),
    выигрыши, стипендии, страховые выплаты включаются в доход в полной сумме. Освобождения: ст. 399-400."""
    if sub not in FULL_INCLUSION:
        raise ValueError(sub)
    return max(amount - (bond_discount if sub == 7 else 0.0), 0.0)


def currency_gain_tenge(price_fc: float, cost_fc: float, avg_annual_rate: float) -> float:
    """НК ст. 382 п. 7: прирост определяется в валюте стоимости и пересчитывается по среднеарифметическому
    официальному курсу за календарный год наступления случая."""
    return max(price_fc - cost_fc, 0.0) * avg_annual_rate
