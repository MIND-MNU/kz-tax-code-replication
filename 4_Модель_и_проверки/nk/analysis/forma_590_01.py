"""Форма 590.01, раздел «Исчисление НДПИ на природный газ», против НК ст. 774 п. 2 пп. 6)-8), ст. 776 п. 5 пп. 2), 3) (В3-70; Н3.5-33; вне волны).

Закон: газ для сжиженного газа (пп. 6)) оценивается по себестоимости, увеличенной на 20% (ст. 776 п. 5 пп. 2) абзац первый), газ субъекта промышленно-инновационной деятельности (пп. 7)) тоже по себестоимости +20% (ст. 776 п. 5 пп. 3)),
газ в факелах (пп. 8)) по максимальной предельной цене оптовой реализации товарного газа (ст. 776 п. 5 пп. 2) абзац третий); ставка по газу 10% (ст. 778 п. 1, nk/subsoil/ndpi_hc.py).
Форма (файл форм 7641-7656): строки только для внутреннего рынка (039-041), своих нужд (042-044) и товарного газа 045 = 038 - 039 - 042 по мировой цене (046-047),
051 = 050 + (044 + 047) x 048. Цены примера условные."""
from nk.subsoil.ndpi_hc import value_of_parts, ndpi_gas

KEYS = ['refinery_sale', 'tolling', 'own_needs', 'in_kind', 'commodity', 'gas_domestic_or_own', 'lpg_gas', 'industrial_innovative', 'flare']


def _parts(**kw):
    p = {k: 0.0 for k in KEYS}
    p.update(kw)
    return p


def flare_tax_law(flare_m3: float, max_wholesale_per_1000m3: float) -> float:
    v = value_of_parts(_parts(flare=flare_m3 / 1000.0), world_price_per_unit=0.0, flare_max_wholesale_price=max_wholesale_per_1000m3)
    return ndpi_gas(v, annual_m3=0.0)


def flare_tax_form(flare_m3: float, world_price_per_1000m3: float, rate: float = 0.10) -> float:
    """Факельный газ в форме: попадает в 038, не вычитается в 039 и 042, значит в 045 по мировой цене (046)."""
    return flare_m3 / 1000.0 * world_price_per_1000m3 * rate
