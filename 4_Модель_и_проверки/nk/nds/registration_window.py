"""Развилка Р3.5-12 (Н3.5-40): оборот между превышением порога и датой подачи заявления о постановке на учёт по НДС.
НК ст. 101 п. 3 (заявление не позднее пяти рабочих дней), ст. 99 п. 5 (постановка с даты представления заявления), ст. 101 п. 6 (оборот до даты постановки облагаемый для ответственности);
КоАП ст. 275 ч. 5 (штраф 15% суммы оборота за период непостановки)."""
VAT_RATE = 0.16
FINE_RATE = 0.15   # КоАП ст. 275 ч. 5


def turnover_before_registration(turnover: float, filed_in_time: bool = True, reading: str = 'A') -> dict:
    """Вариант 'A' (буква, по умолчанию): оборот до даты подачи штрафуется, НДС по нему не начисляется.
    Вариант 'B': при подаче в срок (пять рабочих дней) оборот включается в НДС с даты превышения порога, штрафа нет
    (довод: КоАП ст. 25 п. 1 и ст. 11 п. 1, оборот в разрешённый срок не противоправен).
    Подача с опозданием: штраф по обоим вариантам, НДС нет."""
    if reading == 'B' and filed_in_time:
        return {'vat': VAT_RATE * turnover, 'fine': 0.0}
    return {'vat': 0.0, 'fine': FINE_RATE * turnover}


def turnover_before_registration_3vl(turnover: float, filed_in_time=None, reading: str = 'A'):
    """М-1, часть 50 (исполнитель 16), НК ст. 101 п. 3, 6, ст. 99 п. 5: как turnover_before_registration, но факт «заявление подано в срок, не позднее пяти
    рабочих дней со дня превышения порога» (ст. 101 п. 3) не подставляется: None или UNKNOWN значит не задан. reading это переключатель развилки Р3.5-12, не факт.
    Вариант 'A': срок подачи на ответ не влияет, результат известен. Вариант 'B': без факта о сроке результат UNKNOWN (НДС либо штраф), кроме нулевого оборота.
    Возвращает словарь {'vat', 'fine'} или UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    res = by_cases3(lambda **kw: tuple(sorted(turnover_before_registration(**kw).items())), {'filed_in_time': (True, False)},
                    turnover=turnover, filed_in_time=filed_in_time, reading=reading)
    return UNKNOWN if res is UNKNOWN else dict(res)
