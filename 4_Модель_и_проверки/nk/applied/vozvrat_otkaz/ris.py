"""12.13: рисунок publikaciya1/red5/fig/vozvrat_otkaz_cena.png из docs/v4/vozvrat_otkaz/scenarii.csv и pozdnyaya_proverka.csv.
Запуск: PYTHONHASHSEED=0 python -m nk.applied.vozvrat_otkaz.ris [--en]
--en: английский вариант publikaciya1/red5/en/fig/vozvrat_otkaz_cena.png, надписи по словарю publikaciya1/red5/en/fig_terminy.csv."""
import csv
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SRC = 'docs/v4/vozvrat_otkaz'
OUT = 'publikaciya1/red5/fig/vozvrat_otkaz_cena.png'
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT_EN = os.path.join(ROOT, 'publikaciya1', 'red5', 'en', 'fig', 'vozvrat_otkaz_cena.png')


def _fig_en():
    """Модуль перевода надписей publikaciya1/red5/en/fig_en.py (словарь fig_terminy.csv)."""
    sys.path.insert(0, os.path.join(ROOT, 'publikaciya1', 'red5', 'en'))
    import fig_en
    return fig_en


def main(out=None, lang='ru'):
    """Рисунок в out (по умолчанию OUT, для lang='en' OUT_EN)."""
    if lang == 'en':
        fig_en = _fig_en()
        with fig_en.anglijskij('vozvrat_otkaz_cena'):
            _main(out or OUT_EN)
        fig_en.prover()
        return
    _main(out or OUT)


def _main(out):
    rows = [r for r in csv.DictReader(open(f'{SRC}/scenarii.csv', encoding='utf-8'))
            if r['stavka_deneg'] == '0.16' and r['chtenie_st30'] == 'A' and r['osnovanie_st166_p11'] in ('pp5_nedoimka_postavshchika', 'pp3_ugolovnoe_delo')]
    lab = {1: '1 квартал', 2: '2 квартала', 4: '1 год', 8: '2 года', 12: '3 года'}
    ks = sorted({int(r['k_kvartalov']) for r in rows})
    a = {int(r['k_kvartalov']): int(r['cena_otkaza_tg']) / 1e6 for r in rows if r['chtenie'] == 'A'}
    b = {int(r['k_kvartalov']): int(r['cena_otkaza_tg']) / 1e6 for r in rows if r['chtenie'] == 'B'}
    pen = {int(r['k_kvartalov']): int(r['penya_esli_by_prosrochka_tg']) / 1e6 for r in rows if r['chtenie'] == 'A'}
    plt.rcParams['font.family'] = 'DejaVu Sans'
    fig, ax = plt.subplots(figsize=(8.5, 4.6), facecolor='white')
    x = range(len(ks)); w = 0.27
    ax.bar([i - w for i in x], [a[k] for k in ks], w, color='#2f5d8a', label='отказ во всей сумме (текст ст. 166)')
    ax.bar([i for i in x], [b[k] for k in ks], w, color='#8fb3d9', label='отказ в части поставщика, 10%')
    ax.bar([i + w for i in x], [pen[k] for k in ks], w, color='#d98c3f', label='пеня, если бы задержка считалась просрочкой')
    ax.set_xticks(list(x)); ax.set_xticklabels([lab[k] for k in ks])
    ax.set_xlabel('время до отпадения основания отказа')
    ax.set_ylabel('млн тенге')
    ax.set_title('Цена отказа по ст. 166 п. 11 на требование 48 млн тенге (16% годовых); пеня бюджета по закону 0', fontsize=10)
    ax.legend(frameon=False, fontsize=9); ax.spines[['top', 'right']].set_visible(False)
    ax.grid(axis='y', color='#dddddd'); ax.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(out, dpi=160, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    main(lang='en' if '--en' in sys.argv[1:] else 'ru')
