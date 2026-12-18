"""Графики к итоговому отчёту."""
import pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from nk.regimes.core import simplified_year

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/img'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m = pd.read_csv(ROOT / 'data/results/marginal_worker.csv'); i = pd.read_csv(ROOT / 'data/results/marginal_ip_general.csv')
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(m.зарплата_мес / 1e3, m.предельная * 100, label='работник (с работодателем)')
    ax.plot(i.прибыль_мес / 1e3, i.предельная * 100, label='ИП на общем режиме')
    ax.set_xscale('log'); ax.set_xlabel('Доход в месяц, тыс. тг'); ax.set_ylabel('Предельная нагрузка, %'); ax.legend()
    ax.set_title('Н-16. Предельная нагрузка'); fig.tight_layout(); fig.savefig(OUT / 'marginal.png', dpi=130); plt.close(fig)
    t = pd.read_csv(ROOT / 'data/results/forms_comparison.csv')
    fig, ax = plt.subplots(figsize=(7, 4))
    for f, g in t.groupby('форма'):
        g = g[g['доступна']]
        ax.plot(g.R / 1e6, g['доля налогов'] * 100, marker='o', label=f)
    ax.set_xscale('log'); ax.set_xlabel('Выручка за год, млн тг'); ax.set_ylabel('Налоги и платежи, % выручки'); ax.legend(fontsize=7)
    ax.set_title('Н-15. Формы при одинаковой экономике'); fig.tight_layout(); fig.savefig(OUT / 'forms.png', dpi=130); plt.close(fig)
    xs = [8.60e6 + k * 5e3 for k in range(0, 21)]
    ys = [simplified_year([x] * 12, [3e6] * 12)['tax'] / 1e6 for x in xs]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot([x / 1e6 for x in xs], ys, drawstyle='steps-post'); ax.axvline(8.65, color='r', ls='--')
    ax.set_xlabel('Доход в месяц, млн тг'); ax.set_ylabel('Налог за год, млн тг'); ax.set_title('Н-14. Обрыв упрощёнки (зарплаты 3 млн в месяц)')
    fig.tight_layout(); fig.savefig(OUT / 'cliff_simplified.png', dpi=130); plt.close(fig)


if __name__ == '__main__':
    main()
