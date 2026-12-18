"""Пункт 11.15, углубление по Г3-24: срок владения долями и ценными бумагами. Вариант для владельцев ТОО: накопленная прибыль выводится не дивидендами, а продажей доли
через три года. Нормы: НК ст. 400 п. 1 пп. 4) (прирост стоимости при реализации акций и долей резидента уменьшает доход, если на день реализации владение более трёх лет и эмитент
не недропользователь, имущество недропользователей не более 50%), пп. 5), 6); ст. 363 пп. 3) (дивиденды 5% до 230 000 МРП, 15% свыше); ст. 13 п. 2 пп. 5) (выкуп юрлицом доли
или её части у участника это дивиденд), ст. 13 п. 3 (конструктивный дивиденд), ст. 30 п. 2 абз. 2.
Допущения: один учредитель (числа участников в выборке нет); КПН 20% от прибыли до налога (nk.kpn: ставка по умолчанию, отраслевые ставки не учтены); цена доли равна накопленной
чистой прибыли (нулевой прирост от других причин); покупатель третье лицо или новая компания учредителя; эмитент не недропользователь. Экономия = налог на дивиденды, который не платится."""
import pathlib
import numpy as np
import pandas as pd
from nk.analysis.masshtab import type_weights, boot_sum
from nk.ipn.other import ipn_dividends
from nk.ipn.worker import ipn_scale

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOO = ('too_general_small', 'too_general_medium', 'too_general_large')
KPN_RATE = 0.20


def dividend_vs_sale(pbt: float, years_held: float = 4.0, subsoil_share: float = 0.0, redeemed_by_company: bool = False,
                     reading: str = 'A', buyer: str = 'third', years_accumulated: float = 1.0) -> dict:
    """Один год накопленной прибыли pbt. Дивиденд: ipn_dividends(pbt - КПН). Продажа доли: 0, если владение более трёх лет (строго), доля имущества недропользователей не более 50%
    и продажа не выкупом самим юрлицом (ст. 13 п. 2 пп. 5): тогда дивиденд); иначе доход от прироста облагается по шкале ст. 363 пп. 1) (10% до 8 500 МРП = 36 762 500, 15% выше)."""
    # Р3.6-3 (НК ст. 13 п. 3 пп. 2) абз. 3): А доля участия товар, исключение действует; Б доля не товар, цена доли учредителю от юрлица,
    # участником которого он является (своя компания, холдинг) это конструктивный дивиденд; открыта только продажа третьему лицу.
    # years_accumulated: сколько лет накопленной прибыли выводится одной продажей (1 = годовая модель, 3 = однократная после трёх лет).
    net = max(pbt, 0.0) * (1 - KPN_RATE) * years_accumulated
    if reading == 'B' and buyer in ('own', 'holding'):
        redeemed_by_company = True
    # порог 230 000 МРП годовой (ст. 363 пп. 3): без продажи дивиденды платились бы ежегодно, поэтому сравнение с years_accumulated x ipn_dividends(годовая чистая прибыль)
    div_tax = years_accumulated * ipn_dividends(net / years_accumulated) if years_accumulated > 0 else ipn_dividends(net)
    exempt = years_held > 3 and subsoil_share <= 0.5
    if redeemed_by_company:
        sale_tax = div_tax
    else:
        sale_tax = 0.0 if exempt else ipn_scale(net)
    return {'pbt': pbt, 'net': net, 'div_tax': div_tax, 'sale_tax': sale_tax, 'saving': div_tax - sale_tax}


def run():
    s = pd.read_csv(ROOT / 'data/population/subjects.csv')
    s['w'] = type_weights(s.type)        # веса по полной выборке (группа «малые юрлица» включает ТОО на упрощёнке)
    s = s[s.type.isin(TOO)].copy()
    rows = [{'subject_id': r.subject_id, 'type': r.type, 'pbt': r.profit_before_tax, **dividend_vs_sale(r.profit_before_tax)} for r in s.itertuples()]
    df = pd.DataFrame(rows)
    df['w'] = s['w'].to_numpy()
    df.to_csv(ROOT / 'data/results/v3_poisk_doli.csv', index=False)
    return df


def summary_once():
    """Однократная продажа после трёх лет: накопленная прибыль трёх лет (допущение: прибыль постоянна) против дивидендов с неё, без ежегодного повтора."""
    s = pd.read_csv(ROOT / 'data/population/subjects.csv')
    s['w'] = type_weights(s.type)
    s = s[s.type.isin(TOO)]
    sav = np.array([dividend_vs_sale(r.profit_before_tax, years_accumulated=3.0)['saving'] for r in s.itertuples()])
    tot, lo, hi = boot_sum(sav, s['w'].to_numpy(), types=s.type, seed=2026)
    return {'once_bn': tot / 1e9, 'lo_bn': lo / 1e9, 'hi_bn': hi / 1e9}


def summary_readings():
    """Годовая цепочка по прочтениям А и Б (покупатель: своя компания или холдинг) и третье лицо."""
    s = pd.read_csv(ROOT / 'data/population/subjects.csv')
    s['w'] = type_weights(s.type)
    s = s[s.type.isin(TOO)]
    out = {}
    for name, kw in (('A_own', dict(reading='A', buyer='own')), ('B_own', dict(reading='B', buyer='own')), ('B_third', dict(reading='B', buyer='third'))):
        sav = np.array([dividend_vs_sale(r.profit_before_tax, **kw)['saving'] for r in s.itertuples()])
        out[name] = boot_sum(sav, s['w'].to_numpy(), types=s.type)[0] / 1e9
    return out


def summary():
    df = run()
    pos = df[df.pbt > 0]
    tot, lo, hi = boot_sum(df.saving.to_numpy(), df.w.to_numpy(), types=df.type, seed=2026)
    return {'n_sample': len(df), 'n_pos': len(pos), 'saving_sample': float(df.saving.sum()), 'saving_country_bn': tot / 1e9, 'lo_bn': lo / 1e9, 'hi_bn': hi / 1e9,
            'share_of_div_tax': float(df.saving.sum() / df.div_tax.sum()) if df.div_tax.sum() else 0.0, 'max_saving': float(df.saving.max())}


if __name__ == '__main__':
    print(summary())
    print(summary_once())
    print(summary_readings())
