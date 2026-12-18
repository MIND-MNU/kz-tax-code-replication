"""12.10: IT-компания (ТОО) с иностранными заказчиками: участник «Астана Хаб» против общего режима и упрощённой декларации.
Продажи R в год иностранным заказчикам (цена для покупателя фиксирована и включает НДС, если он возникает), затраты работодателя на персонал p x R (ядро: nk.compare.worker_form*), прочих затрат нет.
НДС (НК ст. 459 п. 2 пп. 4), пп. 5)): техническое обслуживание и обновление ПО, передача прав на использование ИС, консультации и инжиниринг оказываются по месту деятельности покупателя
(иностранный заказчик: места реализации в РК нет, оборот не облагается). Разработка ПО под заказ в перечне пп. 4) прямо не названа: вариант А Р4.10-1 по пп. 5), по месту деятельности поставщика, то есть в РК
(Н4.10-1); варианты Б и В (передача прав на использование ИС; «инжиниринговые услуги» ст. 8 пп. 3): работы проектно-конструкторского, расчётно-аналитического характера) дают место по покупателю: dev_place='B'.
Уровень по КПН участника: доход от услуг информатизации по ст. 741 п. 1 пп. 1), 2) (ст. 739 п. 1 пп. 2)), 100% при условиях ст. 741 п. 2; доход от ИС ст. 740 уменьшается на долю K (нет данных, допущение: K = 1). Нулевая ставка (ст. 467-473) касается экспорта товаров, перевозок и др., экспорт работ и услуг в список не входит. Освобождение участника «Астана Хаб»: ст. 474 пп. 34), ст. 738 п. 1 пп. 3).
Плательщики упрощённой декларации плательщиками НДС не являются (ст. 722 п. 4 пп. 2))."""
from nk import compare
from nk.nds.core import RATE_STD, must_register

FORMS = ('hub', 'general', 'simplified')
SERVICES = ('maintenance', 'development')
LABEL = {'hub': 'участник «Астана Хаб»', 'general': 'ТОО на общем режиме', 'simplified': 'ТОО на упрощённой декларации'}


def burden(form: str, R: float, p: float = 0.6, service: str = 'maintenance', year: int = 2026, dev_place: str = 'A') -> dict | None:
    """Налоги и платежи в бюджет РК за год (None: форма недоступна). tax: всего; vat: НДС; payroll: налоги на персонал; profit_side: КПН (упрощёнка 4% с дохода) и ИПН с дивидендов; share: доля цены R."""
    vat = 0.0
    Rn = R
    if dev_place not in ('A', 'B', 'V'):
        raise ValueError(f'dev_place: допустимо A, B, V, получено {dev_place!r}')
    # dev_place: развилка Р4.10-1: 'A' разработка по пп. 5) (место в РК, НДС), 'B' и 'V' по пп. 4) (передача прав на использование ИС или «инжиниринговые» услуги по ст. 8 пп. 3): место по покупателю, оборот вне РК)
    if form == 'general' and service == 'development' and dev_place == 'A' and must_register(R):
        vat = R * RATE_STD / (1 + RATE_STD)             # цена включает НДС; поставка с местом реализации в РК (ст. 459 п. 2 пп. 5)), нулевой ставки для услуг нет
        Rn = R - vat
    payroll_cost = p * Rn
    if form == 'hub':
        w = compare.worker_form_hub(payroll_cost)
        prof = compare.too_hub(Rn - payroll_cost, year)
    elif form == 'general':
        w = compare.worker_form(payroll_cost)
        prof = compare.too(Rn - payroll_cost)
    elif form == 'simplified':
        w = compare.worker_form_simpl(payroll_cost)
        # упрощёнка: 4% с дохода Rn целиком (ст. 726 ч. 1), дивиденды с прибыли после налога и затрат на персонал
        prof = compare.too_simpl(Rn, expense=payroll_cost)
        if prof is None:
            return None
        prof = {'tax': prof['tax']}
    else:
        raise ValueError(form)
    if prof is None:
        return None
    payroll = w['tax']
    total = vat + payroll + prof['tax']
    return dict(tax=total, vat=vat, payroll=payroll, profit_side=prof['tax'], share=total / R)
