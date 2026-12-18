"""НК ст. 218-220: налоговый учёт ИП без бухгалтерского учёта: валюта, себестоимость запасов."""


def fx_to_tenge(amount: float, official_rate_on_operation_date: float) -> float:
    """НК ст. 220 п. 1: операции в иностранной валюте пересчитываются в теңге по официальному курсу на дату совершения операции; курсовая разница для налогообложения не учитывается
    (повторной переоценки нет)."""
    return amount * official_rate_on_operation_date


def inventory_unit_cost_total(purchase_price: float, import_duties: float = 0.0, non_refundable_taxes: float = 0.0, transport: float = 0.0, handling_and_other_direct: float = 0.0,
                              trade_discounts_and_returns: float = 0.0, processing_labor: float = 0.0, production_overheads: float = 0.0) -> float:
    """НК ст. 220 п. 2: себестоимость запасов = затраты на приобретение (цена, импортные пошлины, невозмещаемые налоги, транспортировка, обработка, прочие прямые расходы) минус торговые скидки
    и возвраты поставщика, плюс затраты на переработку (прямая оплата труда, производственные накладные расходы)."""
    return (purchase_price + import_duties + non_refundable_taxes + transport + handling_and_other_direct - abs(trade_discounts_and_returns) + processing_labor + production_overheads)


def weighted_average_unit_cost(opening_qty: float, opening_total_cost: float, purchases: list) -> float:
    """НК ст. 220 п. 2: метод средневзвешенной стоимости: себестоимость единицы = среднее значение себестоимости запасов на начало периода и аналогичных запасов, приобретённых (произведённых)
    в течение периода; закодировано как среднее, взвешенное количеством: (стоимость на начало + стоимость поступлений) / (количество на начало + количество поступлений).
    purchases: список (количество, общая себестоимость). Допущение: слово «средневзвешенной» понимается как взвешенное по количеству (Н2.1-6 не оформлена как развилка: иного чтения у нормы нет)."""
    qty = opening_qty + sum(q for q, _ in purchases)
    cost = opening_total_cost + sum(c for _, c in purchases)
    return cost / qty if qty else 0.0
