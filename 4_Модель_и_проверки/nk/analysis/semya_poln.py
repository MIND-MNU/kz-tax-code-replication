"""Пункт 11.28, углубление по Г3-21: семейные нормы, не разобранные в semya.py. Для каждой нормы: нейтральна к браку и составу семьи или нет, цифра.
Нормы: НК ст. 563 п. 3 пп. 5), ст. 597 п. 2 пп. 5), ст. 667 п. 2 пп. 6), ст. 671 (многодетные матери); ст. 383 п. 1 ч. 3, п. 5 (супруги, дарение при разводе);
ст. 400 п. 1 пп. 13), ст. 436 пп. 1) (алименты); ст. 404 п. 1 пп. 3) (усыновители), ст. 429 пп. 8); ст. 667 п. 1 пп. 1), 3) (родственники).
Допущения: МРП 4 325; оценочная стоимость по ст. 383 п. 5 пп. 3) задана параметром (данных нет, в примере 60% цены покупки: допущение, не норма)."""
import pathlib
import pandas as pd
from nk.ipn.params import Params
from nk.ipn.reductions import social_deduction_full
from nk.property.individual import progressive_tax, tax_with_exemption
from nk.transport.tax import Vehicle, annual_tax, person_tax
from nk.fees.gosposhlina_667 import notary_real_estate_fee, notary_vehicle_sale_fee

ROOT = pathlib.Path(__file__).resolve().parents[2]
MRP = Params().mrp


def silver_vs_gold(dwelling: float = 15e6, car_cc: int = 2000, car_year: int = 2024) -> dict:
    """Многодетная мать: «Алтын алқа» (золотая) против «Күміс алқа» (серебряная). Транспорт ст. 563 п. 3 пп. 5): обе освобождены по одному средству;
    имущество ст. 597 п. 2 пп. 5): только золотая (и Мать-героиня); пошлина ст. 667 п. 2 пп. 6), ст. 671: обе."""
    v = Vehicle(kind='car', engine_cc=car_cc, year_made=car_year)
    transport_due = person_tax([v], 2026, True)
    transport_no = annual_tax(v, 2026)
    prop_gold = tax_with_exemption([dwelling], 'large_family_mother')
    prop_silver = progressive_tax(dwelling)
    return {'dwelling': dwelling, 'transport_no_benefit': transport_no, 'transport_both': transport_due,
            'property_gold': prop_gold, 'property_silver': prop_silver, 'diff_property': round(prop_silver - prop_gold, 2),
            'notary_both': 0.0}


def adopter_vs_birth_parent(wage_month: float = 600_000, reading: str = 'A') -> dict:
    """НК ст. 404 п. 1 пп. 3): усыновитель получает вычет 882 МРП за каждого усыновлённого до 18 лет (по тексту без условия инвалидности ребёнка), родной родитель только за ребёнка
    с инвалидностью. Выигрыш ИПН при ставке 10% (зарплата выше порога вычета): 10% x 882 x МРП = 381 465 в год на ребёнка (вариант А); вариант Б (только с инвалидностью): 0."""
    d_adopt = social_deduction_full(adopted_under_18=1, adoption_reading=reading, adopted_disabled=0)
    d_birth = social_deduction_full()
    return {'wage_month': wage_month, 'deduction_adopter': d_adopt, 'deduction_birth_parent': d_birth,
            'ipn_gain_adopter': round(0.10 * d_adopt, 2), 'reading': reading}


def divorce_gift_gain(price: float = 25e6, purchase: float = 20e6, assessed_share: float = 0.6, tax_rate: float = 0.10, gifted_share: float = 0.5) -> dict:
    """НК ст. 383 п. 1 ч. 3, п. 5 пп. 3): жильё в общей совместной собственности супругов продаёт один после развода. Продажа обоими: доход price - purchase. Одаряемый получил долю
    gifted_share дарением (первоначальная стоимость по п. 5 пп. 3) оценочная: assessed_share x purchase x gifted_share), свою долю (1 - gifted_share) приобрёл покупкой (п. 3 пп. 1): цена
    покупки x (1 - gifted_share)). Срок от даты общей собственности (ч. 3). Пример: 20 000 000, оценочная 12 000 000: 10 000 000 + 6 000 000 = 16 000 000, доход 9 000 000, ИПН 900 000
    против 500 000, разница 400 000 = 10% x доля x (цена покупки - оценочная). Для права после 01.01.2026 срок два года (ст. 842 пп. 1), абзац 3); часть 3 п. 1 ст. 383 приостановлением не затронута)."""
    assessed = purchase * assessed_share
    basis_gift = assessed * gifted_share + purchase * (1 - gifted_share)
    g_joint = max(price - purchase, 0.0)
    g_gift = max(price - basis_gift, 0.0)
    return {'price': price, 'purchase': purchase, 'assessed': assessed, 'basis_after_gift': basis_gift, 'gain_joint_sale': g_joint, 'gain_after_divorce_gift': g_gift,
            'tax_joint': g_joint * tax_rate, 'tax_gift': g_gift * tax_rate, 'diff': (g_gift - g_joint) * tax_rate}


def notary_relatives(value_mrp: float = 100) -> dict:
    """НК ст. 667 п. 1 пп. 1) (недвижимость, город, выше 30 МРП: родственникам 5 МРП, другим 7) и пп. 3) (транспорт: 2 МРП и 5 МРП)."""
    return {'real_estate_relative': notary_real_estate_fee(value_mrp, relative=True), 'real_estate_other': notary_real_estate_fee(value_mrp),
            'vehicle_relative': notary_vehicle_sale_fee(relative=True), 'vehicle_other': notary_vehicle_sale_fee(),
            'diff_real_estate': notary_real_estate_fee(value_mrp) - notary_real_estate_fee(value_mrp, relative=True),
            'diff_vehicle': notary_vehicle_sale_fee() - notary_vehicle_sale_fee(relative=True)}


def alimony_neutrality(wage_month: float = 400_000, share: float = 0.25) -> dict:
    """НК ст. 400 п. 1 пп. 13), ст. 436 пп. 1): полученные алименты не облагаются, уплаченные из дохода не вычитаются. ИПН плательщика не зависит от алиментов (нейтрально к разводу
    по ИПН плательщика): с алиментами и без одна и та же сумма; у получателя доход от алиментов 0. Доля 25% от зарплаты (семейное право, не НК: допущение примера)."""
    from nk import total
    w = total.worker(wage_month)
    return {'wage_month': wage_month, 'alimony_year': wage_month * 12 * share, 'ipn_payer': w['taxes']['ИПН'], 'ipn_payer_after_alimony': w['taxes']['ИПН'],
            'ipn_on_alimony_recipient': 0.0}


def run():
    rows = [{'block': 'silver_vs_gold', **silver_vs_gold()}, {'block': 'silver_vs_gold', **silver_vs_gold(40e6)}]
    rows += [{'block': 'adopter', **adopter_vs_birth_parent(reading=r)} for r in ('A', 'B')]
    rows += [{'block': 'divorce_gift', **divorce_gift_gain()}, {'block': 'divorce_gift', **divorce_gift_gain(assessed_share=1.0)}]
    rows += [{'block': 'notary', **notary_relatives()}, {'block': 'alimony', **alimony_neutrality()}]
    df = pd.DataFrame(rows)
    out = ROOT / 'data/results/v3_semya_poln.csv'
    df.to_csv(out, index=False)
    return df


if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 30)
    print(run().T)
