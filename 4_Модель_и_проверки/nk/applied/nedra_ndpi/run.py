"""12.16: таблицы docs/v4/nedra_ndpi/*.csv и рисунок publikaciya1/red5/fig/nedra_ndpi_nagruzka.png (nk/applied/nedra_ndpi/ris.py). Запуск: PYTHONHASHSEED=0 python -m nk.applied.nedra_ndpi.run"""
import csv
from pathlib import Path

from nk.applied.nedra_ndpi import model as m
from nk.applied.nedra_ndpi import ris
from nk.subsoil import rent_export

OUT = Path('docs/v4/nedra_ndpi')
PRICES = [20, 30, 40, 40.01, 50, 50.01, 60, m.BRENT_2025, 70, 70.01, 80, m.BRENT_2024, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 191, 200]


def _w(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _p(x, nd=4):
    return round(x * 100, nd - 2)


def neft_nagruzka():
    """НДПИ плюс рентный налог на экспортную нефть недропользователя - плательщика НДПИ, 2026 и 2027 годы, сетка цен."""
    rows = []
    for year in (2026, 2027):
        for size in m.SIZES:
            for price in PRICES:
                a = m.oil_case(price, year, size)
                b = m.oil_case(price, year, size, marginal=True)
                rows.append({'год': year, 'добыча_т': size, 'цена_долл_барр': price,
                             'ставка_НДПИ_%': _p(a['доля_НДПИ']), 'ставка_шкалы_ст749_%': _p(rent_export.rate_for_price(price)), 'ставка_рентного_%': _p(a['доля_рентного']),
                             'шкала_ст749_по_ступеням_%': _p(rent_export.effective_marginal_rate(price)),
                             'нагрузка_%': _p(a['доля_всего']), 'нагрузка_ступени_%': _p(b['доля_всего']),
                             'стоимость_экспорта_тг': round(a['стоимость']), 'НДПИ_тг': round(a['НДПИ']), 'рентный_тг': round(a['рентный']),
                             'всего_тг': round(a['всего']), 'всего_ступени_тг': round(b['всего']),
                             'налог_на_тонну_тг': round(a['всего'] / m.EXPORT_T)})
    _w('neft_nagruzka.csv', rows)
    return rows


def neft_treider():
    """Тот же экспорт напрямую и через покупателя-трейдера при двух прочтениях исключения ст. 746 (Р4.16-1)."""
    rows = []
    for year in (2026, 2027):
        for size in m.SIZES:
          for producer in ('ndpi', 'ant', 'none'):
            for price in (40, 40.01, m.BRENT_2025, m.BRENT_2024):
                for channel in ('direct', 'trader'):
                    for rd in ('A', 'B'):
                        r = m.oil_case(price, year, size, producer=producer, channel=channel, reading_746=rd)
                        rows.append({'год': year, 'добыча_т': size, 'добытчик': producer, 'цена_долл_барр': price, 'канал': channel, 'прочтение_746': rd,
                                     'облагаемый_экспорт_т': round(r['облагаемый_экспорт_т']), 'НДПИ_тг': round(r['НДПИ']),
                                     'рентный_тг': round(r['рентный']), 'всего_тг': round(r['всего']), 'нагрузка_%': _p(r['доля_всего'])})
    _w('neft_treider.csv', rows)
    return rows


def raznica_baz():
    """Цена сделки с трейдером ниже рыночной на d: база нефти (мировая цена) не меняется, база хромового концентрата падает до границы."""
    rows = []
    oil = m.oil_case(m.BRENT_2025, 2026, 1_500_000)
    for d in (0.0, 0.05, 0.10, 0.20, 0.30, 0.38, 0.50):
        c = m.chrome_ndpi_sale(m.CHROME_T, m.CHROME_PRICE * (1 - d))
        rows.append({'скидка_трейдеру_%': _p(d), 'нефть_НДПИ_и_рентный_тг': round(oil['всего']),
                     'хром_цена_сделки_долл': round(m.CHROME_PRICE * (1 - d), 2), 'хром_цена_базы_тг': round(c['цена_базы_тг'], 2),
                     'хром_база_тг': round(c['база']), 'хром_НДПИ_тг': round(c['НДПИ'])})
    _w('raznica_baz.csv', rows)
    return rows


def hrom_svyazannyi():
    """Продажа концентрата связанному трейдеру по нижней границе ст. 780 п. 7 при разной себестоимости (допущение 16-2)."""
    rows = []
    for cost in (100.0, 150.0, 220.0):
        for price in (m.CHROME_PRICE, 260.0, 320.0):
            r = m.related_trader(market_usd=price, cost_usd=cost)
            rows.append({'себестоимость_долл': cost, 'рыночная_цена_долл': price, 'цена_связанному_долл': round(r['цена_связанному_долл'], 2),
                         'НДПИ_рынок_тг': round(r['НДПИ_рынок']), 'НДПИ_связанному_тг': round(r['НДПИ_связанному']),
                         'экономия_НДПИ_тг': round(r['экономия_НДПИ']), 'экономия_после_КПН_тг': round(r['экономия_после_КПН']),
                         'доля_базы_выпадает_%': _p(r['экономия_НДПИ'] / r['НДПИ_рынок']),
                         'роялти_рынок_тг': round(r['роялти_рынок']), 'роялти_связанному_ТЦ_тг': round(r['роялти_связанному_ТЦ'])})
    _w('hrom_svyazannyi.csv', rows)
    return rows


def hrom_ruda():
    """Руда против концентрата (Р4.16-3) и потери сверх нормы (ст. 779)."""
    rows = []
    ore = m.CHROME_T / m.CHROME_YIELD
    for y in (0.35, 0.5, 0.7, 0.9, 1.0):
        for rd in ('A', 'B'):
            r = m.chrome_ore_base(m.CHROME_T / y, yield_=y, reading=rd)
            rows.append({'выход_концентрата': y, 'прочтение': rd, 'руда_т': round(m.CHROME_T / y), 'потери_сверх_нормы_т': 0,
                         'база_тг': round(r['база']), 'НДПИ_тг': round(r['НДПИ']), 'выручка_тг': round(r['выручка']),
                         'НДПИ_к_выручке_%': _p(r['НДПИ_к_выручке'])})
    for rd in ('A', 'B'):
        r = m.chrome_ore_base(ore, reading=rd, losses_actual=0.07 * ore, losses_norm=0.05 * ore)
        rows.append({'выход_концентрата': m.CHROME_YIELD, 'прочтение': rd, 'руда_т': round(ore), 'потери_сверх_нормы_т': round(0.02 * ore),
                     'база_тг': round(r['база']), 'НДПИ_тг': round(r['НДПИ']), 'выручка_тг': round(r['выручка']),
                     'НДПИ_к_выручке_%': _p(r['НДПИ_к_выручке'])})
    _w('hrom_ruda.csv', rows)
    return rows


def shkala_2027():
    """Ставка НДПИ на нефть с 2027 года (ст. 778 п. 1 пп. 2)) минус ставка рентного налога по той же цене (ст. 749), по строкам добычи."""
    from nk.subsoil.ndpi_tables import PRICES as TP, ROWS
    rows = []
    for ub, rates in ROWS:
        d = {'добыча_до_т': ub if ub is not None else 'свыше'}
        for p, r in zip(TP, rates):
            d[str(p)] = r - round(rent_export.rate_for_price(p) * 100)
        rows.append(d)
    _w('shkala_2027_minus_749.csv', rows)
    return rows


def stavki():
    """Ставки норм, на которые опирается расчёт (из ядра), для сверки чисел текста."""
    from nk.subsoil import ndpi_min, royalty
    from nk.subsoil.ndpi_hc import RATES_2026
    rows = [{'норма': 'НК ст. 781 п. 1 пп. 1) хромовая руда (концентрат)', 'ставка_%': ndpi_min.RATES['chrome_ore']},
            {'норма': 'НК ст. 794 концентраты (роялти)', 'ставка_%': round(royalty.RATES['concentrates_primary'] * 100, 2)},
            {'норма': 'НК ст. 780 п. 7 надбавка к себестоимости', 'ставка_%': round((ndpi_min.COST_UPLIFT - 1) * 100, 2)},
            {'норма': 'КПН (nk.kpn.rates.RATE_OTHER)', 'ставка_%': round(m.RATE_OTHER * 100, 2)},
            {'норма': 'НК ст. 778 п. 1 пп. 1) коэффициент внутреннего рынка 2026', 'ставка_%': round(__import__('nk.subsoil.ndpi_hc', fromlist=['x']).DOMESTIC_COEF_2026 * 100, 2)}]
    rows += [{'норма': f'НК ст. 778 п. 1 пп. 1) до {ub} т' if ub else 'НК ст. 778 п. 1 пп. 1) свыше', 'ставка_%': r} for ub, r in RATES_2026]
    rows += [{'норма': f'НК ст. 749 до {ub} долл.', 'ставка_%': round(r * 100, 2)} for ub, r in rent_export.RATE_TABLE]
    _w('stavki_norm.csv', rows)
    return rows


def obshcheraspr():
    rows = [{'вид': k, 'объём_м3': 100_000, 'НДПИ_тг': round(m.common_minerals(100_000, k))} for k in ('sedimentary', 'igneous', 'metamorphic')]
    _w('obshcheraspr.csv', rows)
    return rows


def main():
    out = {'neft': neft_nagruzka(), 'treider': neft_treider(), 'razn': raznica_baz(), 'hrom': hrom_svyazannyi(), 'ruda': hrom_ruda(),
           'obshch': obshcheraspr(), 'shkala': shkala_2027(), 'stavki': stavki()}
    ris.risunok()  # publikaciya1/red5/fig/nedra_ndpi_nagruzka.png из только что записанных CSV
    return out


if __name__ == '__main__':
    out = main()
    for k, v in out.items():
        print(k, len(v))
