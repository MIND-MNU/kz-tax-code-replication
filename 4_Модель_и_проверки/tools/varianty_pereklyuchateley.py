"""Сводка вариантов переключателей ядра (решение владельца: считать оба варианта), R1 (docs/v5/yadro/r1_peresborka.md).

Переключатели:
- экспорт подтверждён / не подтверждён: nk/vat_pop.py VAT_EXPORT ('confirmed' | 'unconfirmed'; НК ст. 467 п. 1, ст. 503 п. 4);
- превышение зачёта НДС перенос / возврат: nk/vat_pop.py VAT_EXCESS ('carry' | 'refund'; НК ст. 510 п. 1, ст. 125 п. 2 пп. 1));
- база подоходного налога после / до платежей работодателя: nk/run.py PROFIT_BASIS ('after' | 'before');
- доход ИП общего режима для ОПВ и СО за себя до / после переноса убытка прошлых лет: nk/total.py IP_CONTRIB_LOSS ('before' | 'after'; развилка Р-39,
  Соцкодекс ст. 249 п. 1 пп. 2), ст. 245 п. 2, НК ст. 393 п. 1; решение владельца 10.12.2026: умолчание 'before', 'after' альтернатива). Этот переключатель
  со всеми прочими не перемножается: строка 'after' одна, при остальных умолчаниях (задание I9); строка «до» это строка умолчаний. Столбцы
  ip_contrib_zatronuto (субъектов, у которых нагрузка изменилась) и ip_contrib_raznica (нагрузка варианта минус нагрузка умолчаний, тг) у прочих строк 0.
Доля закупок КФХ с НДС (kfh_porog, 1.0 и 0.0) уже собрана в data/results/v3_kfh_porog.csv обоими краями: здесь не повторяется.

Строка = вариант экспорта x вариант превышения x база прибыли (плюс одна строка IP_CONTRIB_LOSS='after'). Нагрузка (nk.analysis.nagruzka.subject_row) по исходной популяции
субъектов (1 000, nk.population.generator.subjects), как строки archetype='base' в data/results/v3_nagruzka.csv. Перебор форм
(nk.analysis.poisk.search, НДС 'A', база 'full') по той же популяции, что data/results/v3_poisk.csv (исходная и добавка); перебор
от PROFIT_BASIS не зависит (свой расчёт подоходного налога), поэтому его столбцы зависят только от экспорта и превышения.

Скрипт ядро не правит: передаёт варианты параметрами функций, PROFIT_BASIS и IP_CONTRIB_LOSS задаёт на время расчёта и возвращает прежние значения.
Запуск: python3 tools/varianty_pereklyuchateley.py (пишет data/results/v5_varianty_pereklyuchateley.csv).
"""
import itertools
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nk import run as run1  # noqa: E402
from nk import total as total1  # noqa: E402
from nk import vat_pop  # noqa: E402
from nk.analysis import nagruzka, poisk  # noqa: E402
from nk.population.generator import subjects  # noqa: E402

OUT = ROOT / 'data' / 'results' / 'v5_varianty_pereklyuchateley.csv'
EXPORT = ('confirmed', 'unconfirmed')
EXCESS = ('carry', 'refund')
BASIS = ('after', 'before')
CONTRIB_LOSS = ('before', 'after')
FORMS = ('self_employed', 'ip_simplified', 'ip_general', 'farm', 'too_general_small', 'too_general_medium', 'too_general_large', 'too_simplified')


def _income_tax(row: dict) -> float:
    return sum(v for k, v in row.items() if k.startswith('tax:') and ('КПН' in k or 'ИПН' in k) and v == v)


def burden(vat_export: str, vat_excess: str, profit_basis: str, subj: pd.DataFrame | None = None, contrib_loss: str | None = None,
           detail: bool = False) -> dict:
    """Нагрузка исходной популяции субъектов при одном варианте переключателей (contrib_loss None: nk.total.IP_CONTRIB_LOSS).
    detail=True: ещё ключ '_total_direct' (нагрузка по субъектам) для подсчёта затронутых."""
    subj = subjects() if subj is None else subj
    old, old_cl = run1.PROFIT_BASIS, total1.IP_CONTRIB_LOSS
    run1.PROFIT_BASIS = profit_basis
    if contrib_loss is not None:
        total1.IP_CONTRIB_LOSS = contrib_loss
    try:
        rows = [nagruzka.subject_row(r, vat_export=vat_export, vat_excess=vat_excess) for r in subj.itertuples()]
    finally:
        run1.PROFIT_BASIS, total1.IP_CONTRIB_LOSS = old, old_cl
    d = pd.DataFrame(rows)
    ok = d[~d.ineligible.fillna(False).astype(bool)]
    out = {f'nagruzka_{t}': float(ok.loc[ok.unit_type == t, 'total_direct'].sum()) for t in FORMS}
    out['nagruzka_vsego'] = float(ok.total_direct.sum())
    out['nds_k_uplate'] = float(d.get('tax:НДС к уплате', pd.Series(dtype=float)).fillna(0).sum())
    out['nds_vozvrat_prevysheniya'] = abs(float(d.get('tax:НДС возврат превышения', pd.Series(dtype=float)).fillna(0).sum()))
    out['kpn_ipn'] = float(sum(_income_tax(r) for r in rows))
    out['subektov_nagruzka'] = int(len(d))
    if detail:
        out['_total_direct'] = d.total_direct.fillna(0.0).reset_index(drop=True)
    return out


def poisk_population() -> pd.DataFrame:
    s0 = subjects(); s0['population'] = 'исходная'
    s1 = pd.read_csv(ROOT / 'data/population/awkward_subjects.csv'); s1['population'] = 'добавка'
    s = pd.concat([s0, s1], ignore_index=True)
    s['resident'] = s['resident'].fillna(True).astype(bool)
    return s


def form_change(vat_export: str, vat_excess: str, s: pd.DataFrame | None = None) -> dict:
    """Перебор форм (как data/results/v3_poisk.csv: НДС 'A', база 'full'): сколько субъектов меняют форму и суммарный выигрыш."""
    s = poisk_population() if s is None else s
    saved = (poisk.VAT_MODE, poisk.IP_BASE, poisk.VAT_EXPORT, poisk.VAT_EXCESS)
    try:
        r = poisk.search(s, 'A', 'full', vat_export=vat_export, vat_excess=vat_excess)
    finally:
        poisk.VAT_MODE, poisk.IP_BASE, poisk.VAT_EXPORT, poisk.VAT_EXCESS = saved
    ch = r[(r.best_variant != r.baseline_form) & (r.gain > 1.0)]
    return {'menyayut_formu': int(len(ch)), 'vyigrysh_vsego': float(ch.gain.sum()), 'subektov_poisk': int(len(r))}


def build(variants=None) -> pd.DataFrame:
    """variants: тройки (экспорт, превышение, база прибыли) или четвёрки с IP_CONTRIB_LOSS; по умолчанию 8 троек и одна строка 'after' при умолчаниях."""
    dflt = (vat_pop.VAT_EXPORT, vat_pop.VAT_EXCESS, run1.PROFIT_BASIS, total1.IP_CONTRIB_LOSS)
    if variants is None:
        variants = list(itertools.product(EXPORT, EXCESS, BASIS)) + [dflt[:3] + ('after',)]
    variants = [tuple(v) + (dflt[3],) if len(v) == 3 else tuple(v) for v in variants]
    subj, s = subjects(), None
    cache = {}
    base_td = {}
    rows = []
    for ex, xs, pb, cl in variants:
        if (ex, xs) not in cache:
            s = poisk_population() if s is None else s
            cache[(ex, xs)] = form_change(ex, xs, s)
        b = burden(ex, xs, pb, subj, contrib_loss=cl, detail=True)
        td = b.pop('_total_direct')
        zatr, razn = 0, 0.0
        if cl != dflt[3]:
            if (ex, xs, pb) not in base_td:
                base = burden(ex, xs, pb, subj, contrib_loss=dflt[3], detail=True)
                base_td[(ex, xs, pb)] = (base['_total_direct'], base['nagruzka_vsego'])
            td0, sum0 = base_td[(ex, xs, pb)]
            zatr = int(((td - td0).abs() > 0.005).sum())
            razn = b['nagruzka_vsego'] - sum0
        rows.append({'vat_export': ex, 'vat_excess': xs, 'profit_basis': pb, 'ip_contrib_loss': cl,
                     'umolchanie': (ex, xs, pb, cl) == dflt,
                     **b, **cache[(ex, xs)], 'ip_contrib_zatronuto': zatr, 'ip_contrib_raznica': razn})
    return pd.DataFrame(rows)


if __name__ == '__main__':
    d = build()
    d.to_csv(OUT, index=False)
    pd.set_option('display.width', 250)
    print(d[['vat_export', 'vat_excess', 'profit_basis', 'ip_contrib_loss', 'ip_contrib_zatronuto', 'ip_contrib_raznica', 'nagruzka_vsego', 'nds_k_uplate', 'kpn_ipn', 'menyayut_formu', 'vyigrysh_vsego']]
          .assign(**{c: lambda x, c=c: (x[c] / 1e9).round(3) for c in ('nagruzka_vsego', 'nds_k_uplate', 'kpn_ipn', 'vyigrysh_vsego')}).to_string(index=False))
