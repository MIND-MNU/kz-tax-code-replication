"""Пункт 11.26 PLAN3.md: индексация. Суммы в тенге без привязки к МРП и МЗП и «ползучее» изменение нагрузки за 5 лет.
Допущения (не из норм): инфляция 8, 9, 10% в год; МРП и МЗП растут как задано сценарием; зарплата растёт как задано сценарием.
Числа норм: НК ст. 600 п. 2, 7, 12; ст. 602 п. 1; Соцкодекс ст. 249, 245; ОСМС ст. 28; НК ст. 363, 403 (через nk.ipn.params.Params)."""
import pathlib
import pandas as pd
from nk import total
from nk.ipn.params import Params
from nk.property.individual import progressive_tax, LIMIT_VALUE

ROOT = pathlib.Path(__file__).resolve().parents[2]
MRP0, MZP0 = 4325, 85000
MRP_PREV = 3932      # МРП 2025: для К изм. мрп 2026 (НК ст. 600 п. 7); подтверждение в пояснении формы 250.00, sources/forms, строка 3947; закона о бюджете 2025 в sources нет (NEED_SOURCES.md)
YEARS = 6            # 2026 ... 2031: базовый год и 5 лет


def params(t: int, g_mrp) -> Params:
    """Params на год t при росте МРП и МЗП g_mrp (число или список по годам)."""
    f = 1.0
    for i in range(t):
        f *= 1 + (g_mrp[i] if isinstance(g_mrp, (list, tuple)) else g_mrp)
    return Params(mrp=round(MRP0 * f), mzp=round(MZP0 * f))


def worker_rates(wage_year0: float, g_wage, g_mrp) -> list:
    """Полная нагрузка работника (работник и работодатель, nk.total.worker) по годам, доля от начисленной зарплаты."""
    out, w = [], wage_year0
    for t in range(YEARS):
        if t:
            w *= 1 + (g_wage[t - 1] if isinstance(g_wage, (list, tuple)) else g_wage)
        out.append(total.worker(w, p=params(t, g_mrp))['rate'])
    return out


def housing_paths(v0: float, g) -> pd.DataFrame:
    """Налог на жильё по ст. 602 п. 1 (шкала в теңге) при двух прочтениях ст. 600 п. 2, 7:
    A (буквально): Сб в теңге фиксирован, К изм. мрп = МРП_т / МРП_(т-1) за ОДИН год, стоимость не накапливается;
    B: К изм. мрп накапливается (Сб индексируется вместе с МРП). v0: стоимость 2026 года (включает К изм. мрп 2026 = 4325/3932)."""
    k26 = MRP0 / MRP_PREV
    vb = v0 / k26
    rows, vb_b, mrp = [], v0, MRP0
    for t in range(YEARS):
        gt = (g[t - 1] if isinstance(g, (list, tuple)) else g) if t else None
        if t:
            mrp_new = mrp * (1 + gt)
            k = mrp_new / mrp
            mrp = mrp_new
            va = vb * k
            vb_b = vb_b * k
        else:
            va = v0
        rows.append({'year': 2026 + t, 'mrp': mrp, 'value_A': va, 'tax_A': progressive_tax(va), 'value_B': vb_b, 'tax_B': progressive_tax(vb_b)})
    return pd.DataFrame(rows)


# Суммы в теңге в тексте НК без привязки к МРП (поиск по sources/nk/st_*.txt, 05.12.2026)
FIXED_TENGE = [
    ('НК ст. 600 п. 2', 'базовая стоимость 1 кв. м жилища (60 000 / 36 000 / 12 000 / 6 000 / 4 200 / 2 700)', 'индексируется К изм. мрп п. 7 (за один год)'),
    ('НК ст. 600 п. 12', 'предельный размер стоимости 450 000 000 теңге (порог совокупной стоимости)', 'нет'),
    ('НК ст. 602 п. 1', 'шкала налога на жильё: 16 интервалов от 2 000 000 до 450 000 000 теңге, фиксированные суммы 1 000 ... 2 946 600', 'нет'),
    ('НК ст. 576-578, 582 (таблицы)', 'базовые ставки земельного налога, теңге за га или кв. м', 'нет (но ст. 574: коэффициенты местных органов)'),
    ('НК ст. 565 п. 4', 'надбавка на легковые автомобили свыше 1500 куб. см: 7 теңге за единицу', 'нет'),
    ('НК ст. 537', 'акцизы в теңге за единицу (литр, 1000 штук, кг)', 'нет'),
    ('НК ст. 659', 'плата за майнинг 1-2 теңге за кВт-ч', 'нет'),
]


def run():
    rows = []
    for pi in (0.08, 0.09, 0.10):
        for v0 in (1.5e6, 3e6, 6e6, 15e6, 40e6, 300e6):
            h = housing_paths(v0, pi)
            for r in h.itertuples():
                rows.append({'block': 'housing', 'scenario': f'g_mrp={pi:.0%}', 'key': f'v0={v0:.0f}', 'year': r.year, 'a': r.tax_A, 'b': r.tax_B, 'c': r.value_A, 'd': r.value_B})
    scen = {
        'зарплата=МРП (индексация полная)': (0.09, 0.09),
        'зарплата на 3 п. п. выше МРП (реальный рост)': (0.12, 0.09),
        'МРП отстаёт от зарплаты на 5 п. п.': (0.09, 0.04),
        'МРП растёт быстрее зарплаты на 3 п. п.': (0.06, 0.09),
    }
    for name, (gw, gm) in scen.items():
        for w0 in (150_000, 300_000, 600_000, 1_500_000, 5_000_000):
            rr = worker_rates(w0, gw, gm)
            for t, r in enumerate(rr):
                rows.append({'block': 'worker', 'scenario': name, 'key': f'w0={w0}', 'year': 2026 + t, 'a': r, 'b': None, 'c': None, 'd': None})
    df = pd.DataFrame(rows).rename(columns={'a': 'tax_A_or_rate', 'b': 'tax_B', 'c': 'value_A', 'd': 'value_B'})
    out = ROOT / 'data/results/v3_indexaciya.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    return df


if __name__ == '__main__':
    run()
