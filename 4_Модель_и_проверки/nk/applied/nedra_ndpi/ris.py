"""12.16: рисунок publikaciya1/red5/fig/nedra_ndpi_nagruzka.png (подраздел 9.9) из готовых таблиц docs/v4/nedra_ndpi/*.csv.

Модель не пересчитывается: ряды берутся из neft_nagruzka.csv (добыча 1,5 млн т в год).
  * 2026: нагрузка_% 2026 года (НДПИ 9% и рентный налог по шкале ст. 749);
  * 2027, экспорт напрямую: нагрузка_% 2027 года (только НДПИ, ст. 778);
  * 2027, через трейдера, прочтение Б ст. 746: нагрузка_% 2027 года плюс ставка шкалы ст. 749 того же года; сумма сверяется
    с neft_treider.csv (канал trader, прочтение B) на всех ценах, которые там есть.
Цена Brent 2025 (вертикальная линия) из docs/v4/nedra_ndpi/istochniki.csv.
Запуск: PYTHONHASHSEED=0 python -m nk.applied.nedra_ndpi.ris [--en]
--en: английский вариант в publikaciya1/red5/en/fig под тем же именем, надписи по словарю publikaciya1/red5/en/fig_terminy.csv.
"""
import csv
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'docs', 'v4', 'nedra_ndpi')
NAME = 'nedra_ndpi_nagruzka.png'
FIG = os.path.join(ROOT, 'publikaciya1', 'red5', 'fig', NAME)
FIG_EN = os.path.join(ROOT, 'publikaciya1', 'red5', 'en', 'fig', NAME)
DOBYCHA = 1_500_000


def _csv(name):
    with open(os.path.join(SRC, name), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def brent_2025():
    for r in _csv('istochniki.csv'):
        if r['показатель'].startswith('Цена нефти Brent') and r['период'] == '2025':
            return float(r['значение'].replace(',', '.'))
    raise ValueError('istochniki.csv: нет цены Brent за 2025 год')


def ryady():
    """Цены и три ряда нагрузки, % стоимости экспорта, для добычи DOBYCHA."""
    rows = [r for r in _csv('neft_nagruzka.csv') if int(r['добыча_т']) == DOBYCHA]
    g26 = {float(r['цена_долл_барр']): float(r['нагрузка_%']) for r in rows if r['год'] == '2026'}
    g27 = {float(r['цена_долл_барр']): float(r['нагрузка_%']) for r in rows if r['год'] == '2027'}
    sh27 = {float(r['цена_долл_барр']): float(r['ставка_шкалы_ст749_%']) for r in rows if r['год'] == '2027'}
    ceny = sorted(g26)
    assert ceny == sorted(g27), 'neft_nagruzka.csv: разные сетки цен 2026 и 2027'
    tr27 = {p: g27[p] + sh27[p] for p in ceny}
    for r in _csv('neft_treider.csv'):
        if (r['год'], int(r['добыча_т']), r['добытчик'], r['канал'], r['прочтение_746']) == ('2027', DOBYCHA, 'ndpi', 'trader', 'B'):
            p = float(r['цена_долл_барр'])
            assert abs(tr27[p] - float(r['нагрузка_%'])) < 0.011, (p, tr27[p], r['нагрузка_%'])
    return ceny, [g26[p] for p in ceny], [g27[p] for p in ceny], [tr27[p] for p in ceny]


def _risunok(path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams['font.family'] = 'DejaVu Sans'
    ceny, g26, g27, tr27 = ryady()
    brent = brent_2025()
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150)
    fig.patch.set_facecolor('white')
    ax.step(ceny, g26, where='pre', color='#1f77b4', lw=1.5, label='2026: НДПИ 9% + рентный налог (ст. 749)')
    ax.step(ceny, g27, where='pre', color='#d62728', lw=1.5, label='2027: только НДПИ (ст. 778, экспорт напрямую)')
    ax.step(ceny, tr27, where='pre', color='#7f7f7f', lw=1.5, ls='--', label='2027: через трейдера, прочтение Б ст. 746')
    ax.axvline(brent, color='black', lw=0.8, ls=':')
    ax.text(brent + 1, 3, f'Brent 2025\n{brent:.2f}'.replace('.', ','), fontsize=8)
    ax.set_xlim(ceny[0], ceny[-1])
    ax.set_ylim(0, 95)
    mln = f'{DOBYCHA / 1e6:g}'.replace('.', ',')
    ax.set_title(f'Нагрузка на экспортную нефть, добыча {mln} млн т в год', fontsize=10)
    ax.set_xlabel('Мировая цена нефти, долларов США за баррель')
    ax.set_ylabel('Налоги, % стоимости экспорта')
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc='upper left')
    fig.tight_layout()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, facecolor='white')
    plt.close(fig)
    return path


def risunok(path=None, lang='ru'):
    """Рисунок в path (по умолчанию publikaciya1/red5/fig, для lang='en' publikaciya1/red5/en/fig)."""
    if lang == 'en':
        sys.path.insert(0, os.path.join(ROOT, 'publikaciya1', 'red5', 'en'))
        import fig_en
        with fig_en.anglijskij(NAME[:-4]):
            _risunok(path or FIG_EN)
        fig_en.prover()
        return path or FIG_EN
    return _risunok(path or FIG)


if __name__ == '__main__':
    print(risunok(lang='en' if '--en' in sys.argv[1:] else 'ru'))
