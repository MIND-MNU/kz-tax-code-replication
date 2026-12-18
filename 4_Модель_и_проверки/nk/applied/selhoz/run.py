"""12.4: таблицы нагрузки сельхозпроизводителя. Запуск: python3 -m nk.applied.selhoz.run
Допущения по продукции и затратам: docs/v4/selhoz/dopushcheniya.csv (все цены и доли не сверены с источниками)."""
import csv, pathlib
from nk.nds.core import REG_THRESHOLD_MRP, RATE_STD
from .model import FORMS, Farm, burden

OUT = pathlib.Path(__file__).resolve().parents[3] / "docs/v4/selhoz"
MRP = 4325.0
# product: (единица, цена за единицу тг, доля закупок с НДС в выручке, доля затрат без НДС, выручка на работника, тг в год)
PRODUCTS = {
    'зерно (тонна)': ('т', 100_000, 0.35, 0.15, 30_000_000),
    'скот на мясо (голова)': ('гол.', 700_000, 0.45, 0.15, 25_000_000),
    'молоко (литр)': ('л', 200, 0.40, 0.20, 12_000_000),
}
WAGE = 250_000          # допущение: зарплата работника, тг в месяц
SIZES = (5e6, 20e6, REG_THRESHOLD_MRP * MRP, 100e6, 300e6, 1000e6)


def farm(R, key, vat_share=None, voluntary=False, agri_credit=True, area_per_R=1 / 120_000, basis='ex_vat'):
    unit, price, vs, os_, rev_per_worker = PRODUCTS[key]
    vs = vs if vat_share is None else vat_share
    return Farm(R=R, vat_costs_gross=R * vs, other_costs=R * os_, n_workers=int(R // rev_per_worker), wage_month=WAGE,
                area_ha=R * area_per_R if key.startswith('зерно') else 0.0, voluntary_vat=voluntary, agri_vat_credit=agri_credit, price_basis=basis)


def _row(R, key, form, f):
    b = burden(form, f)
    units = R / PRODUCTS[key][1]
    t = b['taxes']
    return {'продукция': key, 'выручка': round(R), 'форма': form, 'НДС_учёт': b['vat_registered'], 'всего': round(b['total']),
            'доля_выручки': round(b['share'], 4), 'на_единицу_тг': round(b['total'] / units, 2), 'без_зарплатных_налогов_доля': round((b['total'] - b['payroll_part']) / R, 4),
            'НДС_к_уплате': round(t['НДС к уплате']), 'скрытый_входной_НДС': round(t['невозмещаемый входной НДС'])}


def grid(basis='ex_vat'):
    rows = []
    for key in PRODUCTS:
        for R in SIZES:
            for form in FORMS:
                try:
                    rows.append(_row(R, key, form, farm(R, key, basis=basis)))
                except ValueError:
                    pass
    return rows


def sensitivity():
    """Чувствительность к доле закупок с НДС (20, 35, 50% выручки) и к дополнительному зачёту ст. 490 (есть и нет): зерно, выручка 200 млн."""
    rows = []
    for vs in (0.2, 0.35, 0.5):
        for credit in (True, False):
            for form in FORMS:
                f = farm(200e6, 'зерно (тонна)', vat_share=vs, agri_credit=credit)
                r = _row(200e6, 'зерно (тонна)', form, f)
                r.update({'доля_закупок_с_НДС': vs, 'доп_зачёт_ст490': credit})
                rows.append(r)
    return rows


def cliffs(basis='ex_vat'):
    """Обрывы: (1) площадь 3 500 га 2-й зоны (НК ст. 728 п. 2 пп. 2)): 3 500 га и 3 501 га зерна (выручка пропорциональна площади), КФХ спецрежим -> общий порядок;
    (2) порог НДС 10 000 МРП: ТОО на общем порядке без и с учёта по НДС в точке порога."""
    rows = []
    for ha in (3500, 3501):
        R = ha * 120_000
        f = farm(R, 'зерно (тонна)', basis=basis)
        form = 'kfh_spec' if ha <= 3500 else 'kfh_oyr'
        b = burden(form, f)
        rows.append({'обрыв': 'площадь КФХ', 'точка': f'{ha} га', 'форма': form, 'выручка': round(R), 'всего': round(b['total']), 'доля_выручки': round(b['share'], 4)})
    R = REG_THRESHOLD_MRP * MRP / (1 + RATE_STD) if basis == 'incl_vat' else REG_THRESHOLD_MRP * MRP     # Г4-9 п. 2: в б оборот неплательщика R x 1,16, порог при R = 43 250 000 / 1,16
    d1 = 1.0
    for label, d in (('на пороге (учёт обязателен при превышении)', 0.0), ('выше порога на 1 тг', d1)):
        f = farm(R + d, 'зерно (тонна)', basis=basis)
        b = burden('too_oyr', f)
        rows.append({'обрыв': 'порог НДС 10 000 МРП', 'точка': label, 'форма': 'too_oyr', 'выручка': round(R + d), 'всего': round(b['total']), 'доля_выручки': round(b['share'], 4)})
    f = farm(R, 'зерно (тонна)', voluntary=True, basis=basis)
    b = burden('too_oyr', f)
    rows.append({'обрыв': 'порог НДС 10 000 МРП', 'точка': 'добровольный учёт на пороге', 'форма': 'too_oyr', 'выручка': round(R), 'всего': round(b['total']), 'доля_выручки': round(b['share'], 4)})
    return rows


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    write('setka.csv', grid())                    # а) цена без НДС, покупатель плательщик (по умолчанию)
    write('setka_cena_s_nds.csv', grid('incl_vat'))   # б) цена с НДС, покупатель конечный (Г4-6)
    write('chuvstvitelnost.csv', sensitivity())
    write('obryvy.csv', cliffs())
    write('obryvy_cena_s_nds.csv', cliffs('incl_vat'))
