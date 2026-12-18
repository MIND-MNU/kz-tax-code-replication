"""12.1.3б: таблица узлов за рубежом. Запуск: python3 -m nk.applied.zerno.run_zagranica"""
import csv, pathlib
from dataclasses import replace
from .zagranica import NODES, npv, payback_years, breakeven_flow

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/zerno"


def rows():
    out = []
    for n in NODES:
        be = {o: breakeven_flow(n, o) for o in ('build', 'buy')}
        out.append({'узел': n.name, 'страна': n.country, 'вид': n.kind, 'капитал_строительство_USD': round(n.capex_build_usd), 'покупка_доля_стоимости': n.buy_factor,
                    'поток_т': round(n.flow_t), 'мощность_т': round(n.capacity_t), 'экономия_USD_т': n.saving_usd_t, 'аренда_USD_т': n.lease_usd_t, 'ставка': round(0.10 + n.risk_pp, 3),
                    'NPV_аренда': round(npv(n, 'lease')), 'NPV_покупка': round(npv(n, 'buy')), 'NPV_строительство': round(npv(n, 'build')),
                    'окупаемость_покупка_лет': round(payback_years(n, 'buy') or 0, 1), 'окупаемость_строительство_лет': round(payback_years(n, 'build') or 0, 1),
                    'поток_безубыточности_покупка_т': round(be['buy']) if be['buy'] else '', 'поток_безубыточности_строительство_т': round(be['build']) if be['build'] else ''})
    return out


def sens():
    out = []
    for n in NODES:
        for k in (1.0, 1.5, 2.0):
            m = replace(n, lease_usd_t=n.lease_usd_t * k)
            b, c = breakeven_flow(m, 'buy'), breakeven_flow(m, 'build')
            out.append({'узел': n.name, 'аренда_x': k, 'аренда_USD_т': round(m.lease_usd_t, 2), 'NPV_покупка_минус_аренда_при_потоке': round(npv(m, 'buy') - npv(m, 'lease')),
                        'поток_безубыточности_покупка_т': round(b) if b else '', 'поток_безубыточности_строительство_т': round(c) if c else ''})
    return out


if __name__ == '__main__':
    r = rows(); OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'zagranica_uzly.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(r[0])); w.writeheader(); w.writerows(r)
    for x in r: print(x['узел'], x['NPV_аренда'], x['NPV_покупка'], x['NPV_строительство'], x['поток_безубыточности_покупка_т'], x['поток_безубыточности_строительство_т'])
    t = sens()
    with open(OUT / 'zagranica_chuvstvitelnost.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(t[0])); w.writeheader(); w.writerows(t)
