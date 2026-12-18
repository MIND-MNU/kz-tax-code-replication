"""12.T6: расчёт EMTR/EATR для Казахстана, проверка по таблицам Hanappi (2018), сравнение со странами таблицы.
Запуск: python3 -m nk.applied.intl.run_emtr"""
import csv
import os
import statistics

from nk.applied.intl import emtr as E

ROOT = os.path.join(os.path.dirname(__file__), '..', '..', '..')
OUT = os.path.join(ROOT, 'docs', 'v4', 'intl', 'emtr')
ASSETS = ['MAP', 'OFB', 'MAE', 'TRA', 'COM', 'POW', 'SOL', 'PC', 'RD', 'SW']
NINE = ASSETS[:9]


def kz_rows():
    rows = []
    for sc, par in E.SCEN.items():
        m = E.Macro(**par)
        for key, (label, tau, regime) in E.REGIMES.items():
            for fin in ('equity', 'debt'):
                res = E.run(tau, regime, m, fin)
                for a, (em, ea, pt) in res.items():
                    rows.append([sc, key, label, tau, fin, a, E.ASSET_NAMES[a], round(em * 100, 2), round(ea * 100, 2), round(pt * 100, 2)])
    return rows


def kz_ip_rows():
    """В4-13: права на ИС у вузов, научных организаций, стартапов (НК ст. 269 п. 2, ст. 337 п. 1 пп. 6)); EMTR пусто при стоимости капитала <= 0 (субсидия)."""
    rows = []
    for sc, par in E.SCEN.items():
        m = E.Macro(**par)
        for regime, label in (('base', 'куплено у прочих продавцов, группа IV'), ('ip269', 'ст. 269 п. 2'), ('ip337', 'ст. 269 п. 2 и ст. 337 п. 1 пп. 6)')):
            for fin in ('equity', 'debt'):
                if regime == 'base':
                    em, ea, pt = E.run(0.20, 'base', m, fin)['RD']
                else:
                    em, ea, pt = E.run_ip(0.20, regime, m, fin)
                rows.append([sc, regime, label, fin, '' if em is None else round(em * 100, 2), 'субсидия' if em is None else 'ставка', round(ea * 100, 2), round(pt * 100, 2)])
    return rows


def validation_rows():
    """Словакия 2015 (НК-параметры по Hanappi, приложение B): равномерная амортизация без правила половины года."""
    m = E.Macro(**E.SCEN[1])
    tab = {}
    with open(os.path.join(OUT, 'hanappi_tables.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['страна'].startswith('Slovak'):
                tab[int(r['таблица'])] = r
    rows = []
    for a, phi in (('MAP', 0.05), ('OFB', 0.025), ('MAE', 0.167), ('TRA', 0.25), ('COM', 0.25), ('POW', 0.167), ('SOL', 0.167), ('PC', 0.25), ('RD', 0.25)):
        A = E.a_sl(0.22, phi, m.i)
        mine = {2: A / 0.22 * 100, 3: E.eatr(0.22, A, E.ECON_DEPR[a], m) * 100, 4: E.emtr(0.22, A, E.ECON_DEPR[a], m)[0] * 100}
        for t, nm in ((2, 'A, %'), (3, 'EATR, %'), (4, 'EMTR, %')):
            ref = float(tab[t][a])
            rows.append(['Словакия 2015', 'собственный капитал', a, nm, round(mine[t], 1), ref, round(mine[t] - ref, 1)])
    return rows


def compare_rows():
    """Казахстан (общий режим, сценарий 1, собственный капитал) против 36 стран таблицы 4 Hanappi (EMTR) и 3 (EATR)."""
    m = E.Macro(**E.SCEN[1])
    kz = E.run(0.20, 'base', m, 'equity')
    rows = []
    for t, idx in ((4, 0), (3, 1)):
        data = {}
        with open(os.path.join(OUT, 'hanappi_tables.csv'), encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if int(r['таблица']) == t:
                    data[r['страна']] = r
        for a in NINE:
            vals = sorted(float(r[a]) for r in data.values() if r[a] not in ('-', ''))
            k = kz[a][idx] * 100
            rank = 1 + sum(v > k for v in vals)
            rows.append([('EMTR', 'EATR')[idx], a, round(k, 1), min(vals), round(statistics.median(vals), 1), max(vals), rank, len(vals) + 1])
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, head, rows in (
            ('kz_emtr.csv', ['сценарий', 'режим', 'подпись', 'ставка', 'финансирование', 'актив', 'название', 'EMTR_%', 'EATR_%', 'стоимость_капитала_%'], kz_rows()),
            ('kz_emtr_ip.csv', ['сценарий', 'режим', 'подпись', 'финансирование', 'EMTR_%', 'EMTR_смысл', 'EATR_%', 'стоимость_капитала_%'], kz_ip_rows()),
            ('proverka_slovakia.csv', ['страна', 'финансирование', 'актив', 'показатель', 'наш', 'Hanappi', 'разница'], validation_rows()),
            ('sravnenie.csv', ['показатель', 'актив', 'КЗ', 'мин', 'медиана', 'макс', 'место_по_убыванию', 'из'], compare_rows())):
        with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(head)
            w.writerows(rows)


if __name__ == '__main__':
    main()
