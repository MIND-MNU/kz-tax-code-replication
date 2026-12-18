"""Этап 11, п. 11.18б: санкции против суммы нарушения. КоАП (sources/koap/koap_rus.txt) ст. 272 ч. 2, ст. 269 ч. 3, ст. 278 ч. 1 и пени НК ст. 5 пп. 2), ст. 85.
Размер субъекта по КоАП: малое предпринимательство (ИП, малые ТОО, КФХ), среднее, крупное (по типу популяции).
Допущение: текст КоАП взят как есть (приведение к НК 2025 не проверялось); ставка пени k x базовая ставка Нацбанка (значения ставки в sources нет, пробегается 10-20%)."""
import pathlib
import numpy as np
import pandas as pd
from nk.nds.core import reg_threshold

ROOT = pathlib.Path(__file__).resolve().parents[2]
MRP = 4325
# самозанятый налоговой отчётности не представляет (НК ст. 720 п. 2: расчёт в специальном мобильном приложении): КоАП ст. 272 к нему не применяется, класса нет
CLASS = {'ip_general': 'малое', 'ip_simplified': 'малое', 'farm': 'малое', 'too_general_small': 'малое',
         'too_simplified': 'малое', 'too_general_medium': 'среднее', 'too_general_large': 'крупное'}
FINE_272_2 = {'физлицо': 15, 'малое': 30, 'среднее': 45, 'крупное': 70}        # КоАП ст. 272 ч. 2, МРП, повторное непредставление в течение года
FINE_269_3 = 50                                                               # КоАП ст. 269 ч. 3, МРП, просрочка постановки на учёт по НДС
FINE_278_1_FIZ_MRP = 10                                                       # КоАП ст. 278 ч. 1: физлицо 10 МРП (не процент; единицы для остальных классов: развилка Р3.8-1)
FINE_278_1_PCT = {'малое': 0.20, 'среднее': 0.50, 'крупное': 0.80}   # КоАП ст. 278 ч. 1, доля начисленной суммы (вариант А Р3.8-1)


def penalty_share(days: int, base_rate: float, k: float = 1.25, days_in_year: int = 365) -> float:
    """Доля неуплаченной суммы: пеня за days дней (НК ст. 5 пп. 2), ст. 85): k x годовая базовая ставка / 365 x days."""
    return k * base_rate * days / days_in_year


def vat_year(near: pd.DataFrame, vat_export: str | None = None, vat_excess: str | None = None) -> pd.Series:
    """НДС субъекта за год для доли штрафа ст. 269 ч. 3 (11.18б): закупки = оборот - прибыль - фонд оплаты труда, зачёт 16 % закупок, через nk.vat_pop.subject_vat.
    W1-A: экспорт export_turnover по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4 ч. 1) при vat_export='confirmed', 'unconfirmed' 16 % на весь оборот (ст. 503 п. 4 ч. 2);
    превышение зачёта: vat_excess 'carry' переносится (ст. 510 п. 1), в нагрузку 0; 'refund' возврат (ст. 125 п. 2 пп. 1), ст. 126 п. 1) уменьшает нагрузку года.
    I7: None = константа модуля nk.vat_pop (VAT_EXPORT, VAT_EXCESS), как в nk/analysis/nagruzka.py::subject_row; вне перечня ValueError. Умолчание = прежний расчёт."""
    from nk import vat_pop
    vat_export, vat_excess = vat_export or vat_pop.VAT_EXPORT, vat_excess or vat_pop.VAT_EXCESS
    if vat_export not in vat_pop.EXPORT_MODES or vat_excess not in vat_pop.EXCESS_MODES:
        raise ValueError(f'vat_export={vat_export!r}, vat_excess={vat_excess!r}')
    pur = (near.turnover - near.profit_before_tax - near.wage_bill).clip(lower=0)      # закупки; добавленная стоимость = оборот - закупки
    return pd.Series([vat_pop.subject_vat(float(t), float(x), 0.16 * float(c), export_mode=vat_export, excess_mode=vat_excess)['burden']
                      for t, x, c in zip(near.turnover, near.export_turnover.fillna(0.0), pur)], index=near.index, dtype=float)


def run():
    d = pd.read_csv(ROOT / 'data/results/v3_admin.csv')
    d['class'] = d.type.map(CLASS)
    d['fine_272_2'] = d['class'].map(FINE_272_2) * MRP
    # знаменатель tax_denominator (admin_load.denominators, Д3-6, Д3-11, I11a): обязательная нагрузка без НДС, взносы за себя по минимальной базе, без ОПВ за себя,
    # с платежами работодателя (НК ст. 731 п. 2); fine_to_tax_no_employer: тот же знаменатель без платежей работодателя (прежняя мерка находки Н3.4-10)
    d['fine_to_tax'] = d.fine_272_2 / d.tax_denominator.where(d.tax_denominator > 0)
    d['fine_to_tax_no_employer'] = d.fine_272_2 / d.tax_denominator_no_employer.where(d.tax_denominator_no_employer > 0)
    return d


if __name__ == '__main__':
    d = run()
    d.to_csv(ROOT / 'data/results/v3_sanctions.csv', index=False)
    g = d.groupby('type').agg(n=('fine_to_tax', 'size'), fine=('fine_272_2', 'first'), med=('fine_to_tax', 'median'), p90=('fine_to_tax', lambda x: x.quantile(.9)),
                              over100=('fine_to_tax', lambda x: (x > 1).mean()), over10=('fine_to_tax', lambda x: (x > 0.1).mean()))
    print(g.round(3).to_string())
    thr = reg_threshold()
    from nk.population.generator import subjects
    pop = pd.concat([subjects(), pd.read_csv(ROOT / 'data/population/awkward_subjects.csv')], ignore_index=True)
    s = d.merge(pop[['subject_id', 'profit_before_tax', 'wage_bill', 'export_turnover']], on='subject_id')
    near = s[(s.turnover > thr) & (s.turnover < 1.25 * thr) & s.type.isin(['ip_general', 'too_general_small'])].copy()
    near['vat_year'] = vat_year(near)      # W1-A, I7: экспорт и превышение зачёта по переключателям nk.vat_pop
    near['fine_269_3'] = FINE_269_3 * MRP
    near['fine_to_vat_year'] = near.fine_269_3 / near.vat_year.where(near.vat_year > 0)
    print(len(near), near.fine_to_vat_year.describe().round(3).to_dict())
