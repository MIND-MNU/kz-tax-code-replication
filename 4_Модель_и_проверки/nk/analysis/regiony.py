"""Пункт 11.27 PLAN3.md: регионы. Одинаковые субъекты в разных регионах: что различается по тексту НК (таблицы по городам, права маслихатов).
Нормы: НК ст. 600 п. 2, 8 (Сб по городам, К роск до +50%); ст. 602 п. 3, 6 (придомовый участок, жилая земля, местные корректировки); ст. 577 (ставки по строкам);
ст. 582 п. 1 (земельные ставки +-50%); ст. 726 ч. 2 (упрощёнка: 4% +-50% по виду деятельности и месту). Деньги: теңге в год, 2026.
Допущения: площадь, К физ, К функц, К зон принимаются 1 (различие только от региона); К изм. мрп 2026 = 4325/3932 (МРП 2025 в sources нет)."""
import pathlib
import pandas as pd
from nk.property.individual import BASE_COST, housing_value, progressive_tax, yard_plot_tax, housing_land_rate, k_mrp, MRP_2026
from nk.regimes.core import simplified_year

ROOT = pathlib.Path(__file__).resolve().parents[2]
K26 = k_mrp(MRP_2026, 3932)
CITY_ROWS = {'Алматы (стр. 1)': 1, 'Астана (стр. 3)': 3, 'областной центр (стр. 4-20)': 10, 'город областного значения (стр. 21)': 21, 'город районного значения (стр. 22)': 22, 'поселок (стр. 23)': 23, 'село (стр. 24)': 24}


def flat_by_row(area=60.0):
    rows = []
    for name, r in CITY_ROWS.items():
        v = housing_value(r, area, 1.0, 1.0, 1.0, K26)
        rows.append({'block': 'flat60', 'region': name, 'sb': BASE_COST[r], 'value': v, 'tax': progressive_tax(v), 'tax_luxury50': progressive_tax(v * 1.5)})
    return rows


def yard_rows():
    rows = []
    for area in (600, 1000, 1500, 3000, 6000):
        for big, nm in ((True, 'столица, города респ. и обл. значения'), (False, 'прочие населённые пункты')):
            rows.append({'block': 'yard', 'region': nm, 'area': area, 'tax': yard_plot_tax(area, big), 'tax_local_cut': yard_plot_tax(area, big, reduced_above=True)})
    return rows


def housing_land_rows(footprint=100.0):
    rows = []
    for nm, r in (('Алматы', 1), ('Астана', 3), ('областной центр', 10), ('Туркестан', 20), ('город обл. значения (стр. 22)', 22), ('посёлок (стр. 29)', 29), ('село (стр. 30)', 30)):
        rows.append({'block': 'housing_land', 'region': nm, 'rate': housing_land_rate(r), 'tax_100m2': round(housing_land_rate(r) * footprint, 2),
                     'rate_min': housing_land_rate(r, -0.5), 'rate_max': housing_land_rate(r, 0.5)})
    return rows


def simplified_rows(year_income=30_000_000.0):
    rows = []
    for nm, k in (('ставка снижена на 50%', 0.5), ('базовая 4%', 1.0), ('ставка повышена на 50%', 1.5)):
        t = simplified_year([year_income / 12] * 12, [0.0] * 12, rate=0.04 * k)['tax']
        rows.append({'block': 'simplified', 'region': nm, 'rate': 0.04 * k, 'tax': t})
    return rows


def run():
    df = pd.DataFrame(flat_by_row() + yard_rows() + housing_land_rows() + simplified_rows())
    out = ROOT / 'data/results/v3_regiony.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    return df


if __name__ == '__main__':
    print(run().to_string())
