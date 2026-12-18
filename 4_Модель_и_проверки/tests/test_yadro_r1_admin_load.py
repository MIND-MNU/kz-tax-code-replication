"""R1 (docs/v5/yadro/r1_peresborka.md): знаменатель административной нагрузки КФХ без двойного счёта взносов главы за себя.

После W1-D (docs/v5/yadro/w1d_kfh.md, раздел 2) poisk.v_farm считает ОПВ, СО и ВОСМС главы КФХ за себя, и они уже входят в
baseline_without_vat из data/results/v3_poisk.csv. nk/analysis/admin_load.py прибавлял к этому числу ещё СО 51 000 и ВОСМС 71 400
(«в базе poisk.py v_farm их нет»): двойной счёт.
"""
import pandas as pd

from nk.analysis import admin_load as A
from nk.analysis import poisk


def test_v_farm_uzhe_so_vznosami_glavy():
    # Оборот 12 000 000, прибыль 12 000 000, ФОТ 0, база Р-7 'full' (умолчание poisk.IP_BASE):
    # ИПН КФХ 0,5 % (НК ст. 730): 0,005 x 12 000 000 = 60 000;
    # ОПВ 10 % дохода (Соцкодекс ст. 249 п. 1 пп. 2)): 0,10 x 1 000 000 x 12 = 1 200 000;
    # СО 5 % (Соцкодекс ст. 244 п. 1), объект не выше 7 МЗП (ст. 245 п. 2): 0,05 x 7 x 85 000 x 12 = 357 000;
    # ВОСМС 5 % от 1,4 МЗП (закон об ОСМС ст. 28 п. 3): 0,05 x 1,4 x 85 000 x 12 = 71 400. Итого 1 688 400.
    assert poisk.IP_BASE == 'full'
    total, _ = poisk.v_farm(12_000_000, 12_000_000, 0.0, 0)
    assert round(total) == 1_688_400
    # СО и ВОСМС главы уже в числе: прибавка admin_load по минимуму (51 000 + 71 400) была бы вторым счётом
    assert round(total) == 60_000 + 1_200_000 + 357_000 + 71_400


def test_admin_load_znamenatel_kfh_bez_pribavki():
    d = A.run()
    f = d[d.type == 'farm']
    assert len(f) > 0
    # было (R1): tax_denominator = tax_denominator_with_opv = tax_without_vat (вся нагрузка без НДС из v3_poisk.csv, полная база Р-7).
    # I11a (Д3-6, Д3-11): база взносов за себя минимальная, ОПВ за себя только в with_opv: 10 % x 85 000 x 12 = 102 000 (Соцкодекс ст. 249 п. 1 пп. 2))
    assert ((f.tax_denominator_with_opv - f.tax_denominator) - 102_000).abs().max() < 1e-6
    p = pd.read_csv(A.ROOT / 'data/results/v3_poisk.csv').set_index('subject_id')
    # прежняя мерка (полная база) осталась отдельным столбцом
    assert (f.set_index('subject_id').burden_without_vat_full_base - p.baseline_without_vat.reindex(f.subject_id)).abs().max() < 1e-6
