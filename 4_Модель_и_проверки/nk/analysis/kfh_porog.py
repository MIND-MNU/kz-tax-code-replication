"""А3-52 п. 4 (Н3.7-47): полное изменение нагрузки КФХ при +1 га сверх предела площади (НК ст. 728 п. 2 пп. 1), 4)).
До предела (спецрежим, ст. 730, 731 п. 1): ИПН 0,5% оборота + ОПВ, СО, ВОСМС главы (nk.compare.farm_special); земельный налог по участкам режима,
СН, НДС не платятся (ст. 731 п. 1 пп. 1), 4), 6)).
После (общий порядок, ст. 731 п. 2): ИПН по ст. 363 пп. 4) с уменьшением на 70% и взносы главы + СН за себя 0,6 МРП в месяц (ст. 557 п. 4)
(nk.compare.farm_oyr от прибыли), плюс НДС 16% (ст. 503 п. 1, постановка на учёт при обороте больше 10 000 МРП, ст. 99 п. 4 пп. 2))
по ст. 490 п. 4 (Б3-72): НДСобл = 16% оборота, НДСрз = 16% закупок с НДС (закупки = оборот - прибыль - фонд оплаты труда),
НДСдз = (НДСобл - НДСрз) x 80%, к уплате НДСобл - НДСрз - НДСдз = 20% (НДСобл - НДСрз). Доля закупок с НДС в данных не задана: параметр
vat_purchase_share от 0 до 1 (по умолчанию 1.0: все закупки с НДС, к уплате 3,2% добавленной стоимости; 0.0: закупки без НДС, к уплате 3,2% оборота),
при запуске модуль пишет оба края. Плюс земельный налог (ст. 576 п. 2) за 1 га по баллу бонитета на всю площадь
(допущение: степная зона, баллы 30, 50, 70; балл и зона в данных не заданы, цифры ориентировочные). Работники и их СН не учитываются (как в Б3-66)."""
import pathlib
import pandas as pd
from nk import compare
from nk.land.tax import bonitet_rate
from nk.nds.credit_methods import additional_credit

ROOT = pathlib.Path(__file__).resolve().parents[2]
MRP = 4325.0
VAT_RATE = 0.16
VAT_THRESHOLD = 10_000 * MRP
BALLS = (30, 50, 70)


def jump(row, ball, vat_purchase_share=1.0, vat_export: str | None = None, vat_excess: str | None = None):
    """vat_export, vat_excess (I7, переключатели W1-A как в nk/analysis/nagruzka.py::subject_row; None = nk.vat_pop.VAT_EXPORT, VAT_EXCESS): экспорт КФХ export_turnover
    (в популяции он есть у всех КФХ) после перехода на общий порядок облагается по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4 ч. 1, 'confirmed') или по 16 %
    (ст. 503 п. 4 ч. 2, 'unconfirmed', прежний расчёт); НДСобл ст. 490 п. 4 начисляется с облагаемого оборота, нулевая ставка даёт 0. Превышение зачёта: 'carry'
    переносится (ст. 510 п. 1), в нагрузку 0; 'refund' возврат (ст. 125 п. 2 пп. 1), ст. 126 п. 1). Расчёт через nk.vat_pop.subject_vat; при превышении НДСдз = 0
    (ст. 490 п. 4: «нулевое или отрицательное значение не учитывается»)."""
    if not 0.0 <= vat_purchase_share <= 1.0:
        raise ValueError(vat_purchase_share)
    from nk import vat_pop
    vat_export, vat_excess = vat_export or vat_pop.VAT_EXPORT, vat_excess or vat_pop.VAT_EXCESS
    if vat_export not in vat_pop.EXPORT_MODES or vat_excess not in vat_pop.EXCESS_MODES:
        raise ValueError(f'vat_export={vat_export!r}, vat_excess={vat_excess!r}')
    sp = compare.farm_special(row.turnover)['tax']
    oyr = compare.farm_oyr(row.profit_before_tax, vat_credit=False, income_received=row.turnover)['tax']      # Б3-80 п. 4: НДС с зачётом ст. 490 считается ниже по обороту, не дважды
    registered = row.turnover > VAT_THRESHOLD
    # НК ст. 490 п. 4 (sources/nk/st_0490.txt:39-45): НДСдз = (НДСобл - НДСрз - НДСпр) x 80%; НДСобл начислен с облагаемого оборота по реализации (строка 42),
    # НДСрз по полученным товарам, работам, услугам по ст. 488, 489 (строка 43), НДСпр = 0. Закупки = оборот - прибыль - ФОТ (допущение модели),
    # из них с НДС доля vat_purchase_share (в данных не задана): 1.0 к уплате 20% НДС с добавленной стоимости (прежняя формула), 0.0 к уплате 20% НДС с оборота
    vat_credit = VAT_RATE * vat_purchase_share * (row.turnover - row.profit_before_tax - row.wage_bill) if registered else 0.0
    x = float(getattr(row, 'export_turnover', 0.0) or 0.0)
    v = vat_pop.subject_vat(row.turnover, x, vat_credit, export_mode=vat_export, excess_mode=vat_excess) if registered else None
    vat_accrued = v['accrued'] if registered else 0.0
    vat = v['burden'] - additional_credit(vat_accrued, vat_credit) if registered else 0.0
    land = row.farm_land_ha * bonitet_rate('steppe', ball)
    return {'special': sp, 'oyr': oyr, 'vat_accrued': vat_accrued, 'vat_credit': vat_credit, 'vat': vat, 'land': land, 'delta': oyr + vat + land - sp}


def run(vat_purchase_share=1.0, vat_export: str | None = None, vat_excess: str | None = None):
    f = pd.read_csv(ROOT / 'data/population/awkward_subjects.csv')
    k = f[(f.type == 'farm') & (f.archetype == 'farm_land') & (f.farm_land_ha.isin([5000, 1000]))]
    rows = []
    for r in k.itertuples():
        for b in BALLS:
            rows.append({'subject_id': r.subject_id, 'farm_land_ha': r.farm_land_ha, 'ball': b, 'vat_purchase_share': vat_purchase_share, 'turnover': r.turnover,
                         **jump(r, b, vat_purchase_share, vat_export, vat_excess)})
    return pd.DataFrame(rows)


if __name__ == '__main__':
    d = pd.concat([run(1.0), run(0.0)], ignore_index=True)      # оба края доли закупок с НДС (ст. 490 п. 4)
    d.to_csv(ROOT / 'data/results/v3_kfh_porog.csv', index=False)
    for (sh, ha, b), g in d.groupby(['vat_purchase_share', 'farm_land_ha', 'ball']):
        print('доля закупок с НДС', sh, int(ha), b, len(g), 'вверх', int((g.delta > 0).sum()), 'вниз', int((g.delta < 0).sum()), 'сумма', round(g.delta.sum()), 'медиана', round(g.delta.median()), 'мин', round(g.delta.min()), 'макс', round(g.delta.max()),
              'ИПН+взн до', round(g.special.sum()), 'после', round(g.oyr.sum()), 'НДС', round(g.vat.sum()), 'земля', round(g.land.sum()))
