"""12.15: таблицы схем выплаты роялти -> docs/v4/royalti_is/shemy.csv, varianty.csv. Запуск: PYTHONHASHSEED=0 python -m nk.applied.royalti_is.run"""
import csv
from pathlib import Path

from nk.applied.royalti_is.model import run_all, variants, Params

OUT = Path('docs/v4/royalti_is')


def _fmt(r: dict) -> dict:
    return {k: (round(v) if isinstance(v, float) and k != 'доля_выплаты' else round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}


def _write(name: str, rows: list) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(_fmt(r) for r in rows)


def svod(rows: list, p: Params = Params()) -> list:
    """Сравнения схем, на которые ссылается текст 9.8 (разности в тенге и долях выплаты)."""
    t = {r['схема']: r['нагрузка_РК'] for r in rows}
    w = {r['схема']: r['налог_у_источника'] for r in rows}
    vc = {r['схема']: r['НДС_затрата'] for r in rows}
    v = {(r['переключатель'], r['значение'], r['схема']): r['нагрузка_РК'] for r in variants(p)}
    out = [
        ('разброс нагрузки на выплату 1 млн, max схем роялти', max(t[s] for s in ('rezident', 'nerezident', 'dogovor', 'lgotnoe', 'lgotnoe_vzaimosv', 'lgotnoe_dogovor_vzaimosv', 'astana_hub'))),
        ('договор против Кодекса: экономия налога у источника', w['nerezident'] - w['dogovor']),
        ('льготное государство против обычного: надбавка', w['lgotnoe'] - w['nerezident']),
        ('взаимосвязанная сторона в льготном государстве: КПН с невычитаемой части', t['lgotnoe_vzaimosv'] - t['lgotnoe']),
        ('цена лицензии резидента-плательщика НДС для неплательщика НДС', p.amount + vc['pokupatel_ne_nds_rezident']),
        ('разница цены иностранной и отечественной лицензии для неплательщика НДС', vc['pokupatel_ne_nds_rezident'] - vc['pokupatel_ne_nds_nerezident']),
        ('ИП через площадку: у источника и НДС, если ИП физлицо ст. 826', v[('ip_as_individual_826', True, 'ip_ne_nds_ploshchadka')]),
        ('пакет ПО: раздельно ниже слитного на', t['paket_po_slitno'] - t['paket_po_razdelno']),
        ('пакет ПО: раздельно (сопровождение по пп. 3)) выше слитного на', v[('support_kind', 'pp3', 'paket_po_razdelno')] - t['paket_po_slitno']),
        ('пакет ПО раздельно, сопровождение по пп. 3)', v[('support_kind', 'pp3', 'paket_po_razdelno')]),
        ('судно без экипажа: рост налога НК 2017 -> НК 2025', t['sudno_bez_ekipazha'] - t['sudno_bez_ekipazha_2017']),
        ('судно с экипажем: снижение налога НК 2017 -> НК 2025', t['sudno_s_ekipazhem_2017'] - t['sudno_s_ekipazhem']),
        ('предел ст. 264: доход, при котором 3% покрывают выплату', p.amount / 0.03),
    ]
    return [{'показатель': k, 'значение': round(x, 2)} for k, x in out]


def main() -> list:
    rows = run_all(Params())
    _write('shemy.csv', rows)
    _write('varianty.csv', variants(Params()))
    s = svod(rows)
    with open(OUT / 'svod.csv', 'w', newline='', encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=['показатель', 'значение']); wr.writeheader(); wr.writerows(s)
    return rows


if __name__ == '__main__':
    for r in main():
        print(f"{r['схема']:30s} {round(r['нагрузка_РК']):>9} {r['доля_выплаты']:.1%}  {r['пояснение']}")
