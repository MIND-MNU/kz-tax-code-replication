"""12.8: арендодатель жилья. Физлицо, ИП (упрощёнка и общий режим), ТОО (общий режим и упрощённая декларация).
Налоги считает ядро nk/ (ИПН, КПН, соцплатежи, имущество), здесь только сборка по схемам.
Допущения (docs/v4/dopushcheniya.csv): аренда без затрат, кроме налога на имущество; цена аренды включает НДС, если он начисляется;
налоговая стоимость объекта V (ст. 600, 602) задана входом; ТОО: балансовая стоимость = V (без амортизации)."""
from nk.ipn.params import Params
from nk.ipn.personal import Person, ipn_due
from nk.nds.core import RATE_STD, must_register
from nk.property import individual as pi, legal as pl
from nk import total

P = Params()
FORMS = ('fiz', 'ip_simpl', 'ip_gen', 'too_gen', 'too_simpl')


def property_tax(form: str, V: float, n: int, ip_property: str = 'A') -> float:
    """Налог на имущество по n одинаковым квартирам стоимостью V.
    fiz: НК ст. 602 п. 1 (шкала), ст. 597 п. 3 (льготы не действуют при найме). ip_*: вариант A: жильё с базой по ст. 600 остаётся у ИП по главе 65
    (ст. 597 п. 2 пп. 6) оговорка); вариант B: по главе 66, ст. 592 п. 2 (0,5%) от стоимости. too_gen: ст. 592 п. 1 (1,5%); too_simpl: ст. 592 п. 2 пп. 2) (0,5%)."""
    if form == 'fiz' or (form.startswith('ip') and ip_property == 'A'):
        return pi.total_tax([V] * n)
    if form.startswith('ip'):
        return pl.RATE_HALF * V * n
    if form == 'too_simpl':
        return pl.RATE_HALF * V * n          # НК ст. 592 п. 2 пп. 2): юрлица на упрощённой декларации, 0,5%
    return pl.RATE_GENERAL * V * n


def burden(form: str, V: float, rent: float, n: int = 1, ip_property: str = 'A', vat_reading: str = 'A') -> dict:
    """Налоги и соцплатежи за год по n квартирам, годовая аренда одной квартиры rent. vat_reading: A (по умолчанию) при обороте выше порога НДС (НК ст. 99 п. 4, ст. 101)
    плательщики общего режима начисляют НДС 16% с аренды жилья (ст. 476 п. 1 пп. 2) освобождает только старые договоры с правом выкупа), цена включает НДС;
    B: НДС не начисляется (освобождение толкуется шире)."""
    R = rent * n
    prop = property_tax(form, V, n, ip_property)
    vat = 0.0
    if form in ('ip_gen', 'too_gen') and vat_reading == 'A' and must_register(R, P):
        vat = R * RATE_STD / (1 + RATE_STD)
    inc = R - vat
    if form == 'fiz':
        t = ipn_due(Person(rent_gross=inc))
        other = t
    elif form == 'ip_simpl':
        other = total.ip_simplified([inc / 12] * 12)['total']
    elif form == 'ip_gen':
        other = total.ip_general(max(inc - prop, 0.0), year_income=inc)['total']
    elif form == 'too_gen':
        other = total.too_general(inc, prop)['total']
    elif form == 'too_simpl':
        from nk.compare import too_simpl
        r = too_simpl(inc, expense=prop)   # А4-2: налог на имущество уменьшает чистую прибыль, из которой платятся дивиденды
        other = r['tax'] if r else float('nan')
    else:
        raise ValueError(form)
    all_ = other + prop + vat
    return {'form': form, 'rent_total': R, 'income_tax_and_social': other, 'property': prop, 'vat': vat,
            'total': all_, 'share_of_rent': all_ / R if R else 0.0}
