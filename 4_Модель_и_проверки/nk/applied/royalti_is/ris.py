"""Рисунок 9.8: нагрузка в РК на выплату роялти 1 000 000 тг по схемам (из docs/v4/royalti_is/shemy.csv) -> publikaciya1/red5/fig/royalti_nagruzka.png.

Запуск: python -m nk.applied.royalti_is.ris [--en]; --en: английский вариант publikaciya1/red5/en/fig/royalti_nagruzka.png,
надписи по словарю publikaciya1/red5/en/fig_terminy.csv."""
import csv
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PODPISI = [('astana_hub', 'Участник «Астана Хаб» (ст. 681 пп. 13))'), ('dogovor', 'Нерезидент, договор 10%'),
           ('rezident', 'Резидент-правообладатель (КПН с прибыли 50%)'), ('nerezident', 'Нерезидент без договора, 15%'),
           ('pokupatel_ne_nds_nerezident', 'Нерезидент, покупатель не плательщик НДС'), ('lgotnoe', 'Льготное государство, 20%'),
           ('lgotnoe_dogovor_vzaimosv', 'Территория из перечня с договором, взаимосвязанная'),
           ('pokupatel_ne_nds_rezident', 'Резидент-плательщик НДС, покупатель не плательщик НДС'),
           ('lgotnoe_vzaimosv', 'Льготное государство, взаимосвязанная сторона')]
CVET = {'налог_у_источника': '#3b6ea5', 'НДС_затрата': '#d08c34', 'КПН_покупателя_сверх': '#8c4d9e', 'КПН_правообладателя_РК': '#6a9a54'}
NAZV = {'налог_у_источника': 'налог у источника', 'НДС_затрата': 'НДС, не принятый в зачёт', 'КПН_покупателя_сверх': 'КПН покупателя с невычитаемой части',
        'КПН_правообладателя_РК': 'КПН резидента-правообладателя'}

OUT = 'publikaciya1/red5/fig/royalti_nagruzka.png'
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT_EN = os.path.join(ROOT, 'publikaciya1', 'red5', 'en', 'fig', 'royalti_nagruzka.png')


def _fig_en():
    """Модуль перевода надписей publikaciya1/red5/en/fig_en.py (словарь fig_terminy.csv)."""
    sys.path.insert(0, os.path.join(ROOT, 'publikaciya1', 'red5', 'en'))
    import fig_en
    return fig_en


def main(out=None, lang='ru'):
    """Рисунок в out (по умолчанию OUT, для lang='en' OUT_EN)."""
    if lang == 'en':
        fig_en = _fig_en()
        with fig_en.anglijskij('royalti_nagruzka'):
            _main(out or OUT_EN)
        fig_en.prover()
        return
    _main(out or OUT)


def _main(out):
    rows = {r['схема']: r for r in csv.DictReader(open('docs/v4/royalti_is/shemy.csv', encoding='utf-8'))}
    plt.rcParams['font.family'] = 'DejaVu Sans'
    fig, ax = plt.subplots(figsize=(10, 5.2), facecolor='white')
    y = list(range(len(PODPISI)))
    left = [0.0] * len(PODPISI)
    for k in CVET:
        vals = [float(rows[s][k]) / 1000 for s, _ in PODPISI]
        ax.barh(y, vals, left=left, color=CVET[k], label=NAZV[k])
        left = [a + b for a, b in zip(left, vals)]
    for i, s in enumerate(PODPISI):
        ax.text(left[i] + 4, i, f"{float(rows[s[0]]['нагрузка_РК']) / 1000:.0f}", va='center', fontsize=9)
    ax.set_yticks(y, [p for _, p in PODPISI], fontsize=9)
    ax.set_xlabel('тыс. тенге на выплату 1 000 000 тенге')
    ax.set_xlim(0, 400)
    ax.legend(loc='lower right', fontsize=8, frameon=False)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout()
    fig.savefig(out, dpi=150, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    main(lang='en' if '--en' in sys.argv[1:] else 'ru')
