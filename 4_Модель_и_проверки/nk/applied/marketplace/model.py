"""12.6а: продавец товаров физлицам: резидент (самозанятый, ИП на упрощёнке, ИП и ТОО на общем режиме) и иностранная интернет-компания (НК раздел 21).
Покупатель физлицо платит цену P за год; сравнивается, сколько уходит в бюджет Казахстана на 100 тг цены. Без затрат (допущение, как в nk/compare.py): вся выручка продавца это прибыль;
входного НДС нет. Налоги резидентов считает ядро nk/compare.py, НДС ядро nk/nds/core.py.

Иностранная компания (НК ст. 826 п. 1, 2; ст. 827 п. 1): платит только НДС по ставке ст. 503 п. 1 с первой копейки (порога постановки на учёт ст. 100-101 нет), КПН и ИПН не платит
(постоянного учреждения нет: ст. 226-231; доход из источника в РК по ст. 682 к реализации товаров и услуг физлицам не относится: допущение модуля). Развилка Р4.6-1 о стоимости по ст. 827 п. 1:
А: ставка применяется к полной цене, уплаченной покупателем (НДС = 16% x P); Б: цена включает НДС, как у резидентов (НДС = P x 16 / 116)."""
from nk import compare
from nk.nds.core import RATE_STD, must_register
from nk.ipn.params import Params

MRP = Params().mrp
SELLERS = ('foreign_A', 'foreign_B', 'self_employed', 'ip_simpl', 'ip_gen', 'too_gen', 'too_simpl')
LABEL = {'foreign_A': 'иностранная компания, вариант А (16% от цены)', 'foreign_B': 'иностранная компания, вариант Б (16/116 цены)',
         'self_employed': 'самозанятый', 'ip_simpl': 'ИП на упрощёнке', 'ip_gen': 'ИП на общем режиме', 'too_gen': 'ТОО на общем режиме',
         'too_simpl': 'ТОО на упрощённой декларации'}


def burden(seller: str, P: float) -> dict:
    """Налоги в бюджет РК с годовых продаж на сумму P (цена для покупателя): None, если форма недоступна. Возвращает tax (всего), vat, income, share (доля цены)."""
    if seller == 'foreign_A':
        vat = P * RATE_STD
        return dict(tax=vat, vat=vat, income=0.0, share=vat / P, payer=True)
    if seller == 'foreign_B':
        vat = P * RATE_STD / (1 + RATE_STD)
        return dict(tax=vat, vat=vat, income=0.0, share=vat / P, payer=True)
    fn = {'self_employed': compare.self_form, 'ip_simpl': compare.ip_simpl, 'ip_gen': compare.ip_gen, 'too_gen': compare.too, 'too_simpl': compare.too_simpl}[seller]
    vat_payer = seller in ('ip_gen', 'too_gen') and must_register(P)   # НК ст. 99 п. 4, ст. 101: оборот выше 10 000 МРП; ниже порога НДС нет
    if vat_payer:
        # цена включает НДС (допущение модуля, как в арендной модели): выручка без НДС P / 1,16, НДС P x 16 / 116; входного НДС нет
        R = P / (1 + RATE_STD)
        vat = P - R
    else:
        R, vat = P, 0.0
    r = fn(R)
    if r is None:
        return None
    return dict(tax=r['tax'] + vat, vat=vat, income=r['tax'], share=(r['tax'] + vat) / P, payer=vat_payer)
