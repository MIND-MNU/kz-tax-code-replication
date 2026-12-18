"""Этап 11, п. 11.37б: цифровые обязанности самозанятого и КФХ, порог безубыточности вместо выдуманных цен.
Данных о стоимости ККМ, обслуживания и числе сделок в sources нет (NEED_SOURCES.md). Поэтому считается не стоимость, а предельная годовая сумма затрат (или число ЭСФ),
при которой затраты достигают доли налога q (по умолчанию 10% и 100%): если реальные затраты выше порога, нагрузка несоразмерна (раздел «Критерии», административная нагрузка).
Час оплачивается по МЗП/168 (нижняя оценка, как в admin_load.HOUR_COST), верхняя оценка x3. ЭСФ: 5 минут на документ (допущение п. 11.18в).
Нормы: НК ст. 110 п. 1 (ККМ при денежных расчётах), п. 2 пп. 8) (освобождены: расчёты через специальное мобильное приложение, то есть самозанятый), п. 2 пп. 1) (физлицо);
ст. 208 п. 1 (ЭСФ неплательщика НДС только в перечисленных случаях; КФХ в перечне не назван, пп. 7) упрощённая декларация к КФХ не относится)."""
import pathlib
import pandas as pd
from nk.analysis.admin_load import HOUR_COST

ROOT = pathlib.Path(__file__).resolve().parents[2]
ESF_MIN = 5 / 60


def breakeven(tax: float, q: float = 0.10) -> dict:
    """Порог затрат: годовая сумма в тг и число ЭСФ в год, при которых затраты равны q x налога (нижняя и верхняя оценка часа)."""
    cap = q * tax
    return {'cap_tg': cap, 'esf_low': cap / (ESF_MIN * HOUR_COST), 'esf_high': cap / (ESF_MIN * HOUR_COST * 3)}


def run():
    d = pd.read_csv(ROOT / 'data/results/v3_admin.csv')
    out = []
    for t in ('self_employed', 'farm'):
        x = d[d.type == t].tax_denominator           # I11a: обязательная нагрузка без НДС (admin_load.denominators), было: tax_without_vat (полная база Р-7)
        x = x[x > 0]
        for lab, tax in (('10-й процентиль', x.quantile(.1)), ('медиана', x.median()), ('90-й процентиль', x.quantile(.9))):
            for q in (0.10, 1.0):
                b = breakeven(tax, q)
                out.append(dict(type=t, n=len(x), tax_level=lab, tax=tax, q=q, **b))
    return pd.DataFrame(out)


DEALS = (50_000, 100_000, 500_000)
SHARES = (0.10, 0.30, 1.0)


def esf_time_range() -> pd.DataFrame:
    """Упрощённый режим (ИП и ТОО): время на ЭСФ против налога при диапазоне допущений, не точке.
    Средняя сделка DEALS тг (диапазон допущения, данных в sources нет), доля сделок с ЭСФ SHARES (НК ст. 208 п. 1 пп. 7),
    5 минут на документ, час по МЗП/168 (нижняя оценка). Только время; цены ЭЦП, портала и ККМ в sources нет."""
    d = pd.read_csv(ROOT / 'data/results/v3_admin.csv')
    d = d[d.type.isin(['ip_simplified', 'too_simplified']) & (d.tax_denominator > 0)]   # I11a: было tax_without_vat
    out = []
    for deal in DEALS:
        for share in SHARES:
            cost = d.turnover / deal * share * ESF_MIN * HOUR_COST
            r = cost / d.tax_denominator
            out.append(dict(n=len(d), deal_tg=deal, esf_share=share, median_cost_tg=cost.median(), max_cost_tg=cost.max(),
                            median_ratio=r.median(), max_ratio=r.max(), share_above_10pct=(r > .1).mean(), share_above_100pct=(r > 1).mean()))
    return pd.DataFrame(out)


if __name__ == '__main__':
    esf_time_range().to_csv(ROOT / 'data/results/v3_cifra_esf_vremya.csv', index=False)
    r = run()
    r.to_csv(ROOT / 'data/results/v3_cifra.csv', index=False)
    print(r.round(1).to_string())
