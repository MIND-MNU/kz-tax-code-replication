"""12.12: автоперевозчик (ТОО, плательщик НДС) на грузовике: международная перевозка по нулевой ставке и внутренняя перевозка по 16%.
Нормы: НК ст. 468 п. 1 (международная перевозка по нулевой ставке: экспорт, импорт, транзит), п. 2 (при нескольких перевозчиках международной считается перевозка перевозчиком до границы РК или тем,
чьим транспортом товары ввезены в РК), п. 4 пп. 1) (подтверждение: товарно-транспортная накладная), ст. 503 п. 1 (16%), ст. 481 п. 1 (зачёт по дате получения), ст. 565 п. 1 (транспортный налог).
Допущения (docs/v4/carrier/dopushcheniya.csv): цена перевозки фиксирована, затраты на топливо и обслуживание с НДС 16% (доля cost_vat_share выручки без НДС), прочее без НДС."""
from nk.nds.zero_rate import zero_rate_vat
from nk.nds.core import RATE_STD
from nk.transport.tax import Vehicle, annual_tax

LEGS = ('export_single', 'export_to_border', 'import_cross_border', 'import_after_border', 'domestic')
LABEL = {'export_single': 'экспорт, один перевозчик до места назначения за границей', 'export_to_border': 'экспорт, перевозчик РК до границы, дальше иностранный',
         'import_cross_border': 'импорт, перевозчик РК ввёз груз на территорию РК', 'import_after_border': 'импорт, перевозчик РК от границы по РК после перегруза',
         'domestic': 'перевозка внутри РК'}
ZERO = {'export_single': True, 'export_to_border': True, 'import_cross_border': True, 'import_after_border': False, 'domestic': False}


def is_international(leg: str) -> bool:
    """НК ст. 468 п. 1 (транспортировка товаров, экспортируемых или импортируемых), п. 2 (при нескольких перевозчиках: до границы или ввёзший на своём транспорте).
    Перевозка по РК после границы другим перевозчиком международной не признаётся."""
    return ZERO[leg]


def burden(leg: str, price_net: float = 1_000_000.0, cost_vat_share: float = 0.5, docs_ok: bool = True, trucks_per_million: float = 0.0) -> dict:
    """НДС перевозчика с рейса: price_net цена без НДС. Затраты cost_vat_share x price_net с входным НДС 16% (в зачёт при получении). Возвращает vat_out, vat_in, vat_net (отрицательный: превышение к возврату),
    price_buyer (цена для заказчика) и признак нулевой ставки (при docs_ok False: нулевая ставка не применяется, ст. 468 п. 4)."""
    zero = is_international(leg) and docs_ok
    vat_out = zero_rate_vat(price_net, zero, RATE_STD)
    vat_in = price_net * cost_vat_share * RATE_STD
    return dict(zero=zero, vat_out=vat_out, vat_in=vat_in, vat_net=vat_out - vat_in, price_buyer=price_net + vat_out)


def transport_tax(payload_t: float = 20.0, year: int = 2026) -> float:
    return annual_tax(Vehicle(kind='truck', payload_t=payload_t, year_made=year), year)


def truck_year(leg: str, revenue_net: float = 30_000_000.0, payload_t: float = 20.0, refund_delay_days: float = 0.0, cost_vat_share: float = 0.5, refund_share: float = 1.0) -> dict:
    """Год работы одного грузовика (допущение: выручка 30 млн тг без НДС): НДС нетто за год, транспортный налог, его доля выручки, сумма НДС, замороженная до возврата
    (превышение x срок возврата / 365: средний остаток денег, лежащий в бюджете).
    Возврат: НК ст. 126 п. 1 (при постоянной реализации по нулевой ставке всё превышение, иначе часть), п. 2 (постоянная: три квартала подряд и не менее 70%; для международных перевозок возврат
    по удельному весу физического объёма, refund_share), упрощённый порядок 15 рабочих дней после требования (ст. 127 п. 2-4), по тематической проверке 55 рабочих дней (ст. 128 п. 5);
    от оборота до возврата около 110 дней упрощённо, 165-170 по проверке (с датой декларации ст. 505). Сроки 0 и 60 дней по НК недостижимы."""
    b = burden(leg, revenue_net, cost_vat_share)
    tt = transport_tax(payload_t)
    refund = max(-b['vat_net'], 0.0) * refund_share
    return dict(vat_net=b['vat_net'], refund=refund, locked_avg=refund * refund_delay_days / 365.0, transport_tax=tt, tt_share=tt / revenue_net, price_buyer=b['price_buyer'])
