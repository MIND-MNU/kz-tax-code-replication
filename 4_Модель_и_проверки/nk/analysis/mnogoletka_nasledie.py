"""Этап 11, п. 11.16, углубление по Г3-23: две семьи, которых не было в mnogoletka.py.
Семья 5: жильё получено по наследству или в дар и продаётся через 0,5-3 года. Нормы: НК ст. 370 пп. 9) (полученное безвозмездно от физлица, в том числе дарение и наследование, не доход),
ст. 383 п. 1 пп. 1) (доход при владении менее двух лет с даты регистрации права, ст. 842: два года для права после 01.01.2026), п. 2 пп. 1), п. 5 пп. 2), 3), 5) (первоначальная стоимость:
наследование рыночная, дарение объекта налога на имущество оценочная, иначе нулевая), ст. 363 пп. 1).
Семья 6: работник 10 лет копит ОПВ. Нормы: НК ст. 402 пп. 1) (ОПВ вычитается), ст. 400 п. 1 пп. 19), ст. 431 пп. 1), 3), ст. 425 п. 1 пп. 4), 5) (пенсионные выплаты не облагаются), ст. 405 п. 1 пп. 6).
Допущения: цена жилья растёт 10% в год (как в fam3_housing); оценочная стоимость при дарении 60% рыночной на дату регистрации (данных нет, параметр); ОПВ без доходности (инвестиционный доход ЕНПФ вне модели)."""
import datetime as dt
import pathlib
import pandas as pd
from nk import total
from nk.ipn.worker import ipn_scale
from nk.ipn.params import Params
from nk.transition import real_estate_gain_taxable

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = Params()


def fam5_inheritance_gift(value0=30_000_000.0, growth=0.10, assessed_share=0.6, reg=dt.date(2026, 3, 1)):
    """Жильё стоимостью value0 на дату регистрации права reg. Продажа через t лет. Наследование: первоначальная стоимость рыночная value0 (ст. 383 п. 5 пп. 2));
    дарение: оценочная assessed_share x value0 (п. 5 пп. 3)), если объект налога на имущество. Доход возникает, если права меньше двух лет (ст. 842: после 01.01.2026 два года)."""
    rows = []
    for t, sale in ((0.5, dt.date(2026, 8, 31)), (1.0, dt.date(2027, 3, 1)), (1.99, dt.date(2028, 2, 28)), (2.0, dt.date(2028, 3, 1)), (3.0, dt.date(2029, 3, 1))):
        price = value0 * (1 + growth) ** t
        taxable = real_estate_gain_taxable(reg, sale)
        row = {'t_years': t, 'sale': sale.isoformat(), 'price': round(price, 2), 'taxable': taxable}
        for kind, basis in (('inherit', value0), ('gift', value0 * assessed_share)):
            gain = max(price - basis, 0.0) if taxable else 0.0
            row[f'gain_{kind}'] = round(gain, 2)
            row[f'tax_{kind}'] = round(ipn_scale(gain), 2)
        row['diff_gift_minus_inherit'] = round(row['tax_gift'] - row['tax_inherit'], 2)
        rows.append(row)
    return rows


def fam6_pension(wage_month=600_000.0, years=10):
    """Работник с постоянной зарплатой: ОПВ 10% вычитается из базы ИПН при взносе (ст. 402 пп. 1)), выплата из ЕНПФ не облагается (ст. 431 пп. 1)). Выигрыш на входе: ИПН с вычетом ОПВ против
    ИПН без вычета (на ставке шкалы). Налог на выходе: 0 при выплате накоплений (без доходности допущение). Налог на выходе при условном обложении как зарплаты: 10% от выплаты."""
    r = total.worker(wage_month)
    opv_year = r['taxes']['ОПВ']
    ipn = r['taxes']['ИПН']
    # облагаемая база по обратной шкале ст. 363 пп. 1)
    thr = P.scale_threshold
    base = ipn / P.rate_low if ipn <= thr * P.rate_low else thr + (ipn - thr * P.rate_low) / P.rate_high
    ipn_no_deduction = ipn_scale(base + opv_year)
    entry_gain = ipn_no_deduction - ipn
    payout = opv_year * years
    return {'wage_month': wage_month, 'years': years, 'opv_year': round(opv_year, 2), 'ipn_with_deduction': round(ipn, 2), 'ipn_without_deduction': round(ipn_no_deduction, 2),
            'entry_gain_year': round(entry_gain, 2), 'entry_gain_total': round(entry_gain * years, 2), 'payout': round(payout, 2), 'exit_tax': 0.0,
            'exit_tax_if_salary_rate': round(ipn_scale(payout), 2)}


def run():
    rows = [{'block': 'fam5', **r} for r in fam5_inheritance_gift()]
    rows += [{'block': 'fam6', **fam6_pension(w)} for w in (200_000.0, 600_000.0, 3_000_000.0, 6_000_000.0)]
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / 'data/results/v3_mnogoletka_nasledie.csv', index=False)
    return df


if __name__ == '__main__':
    pd.set_option('display.width', 250, 'display.max_columns', 30)
    print(run().to_string())
