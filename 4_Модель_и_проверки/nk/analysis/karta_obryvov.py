"""Пункт 11.46, Б3-59: карта обрывов по ВСЕМ признакам, не только по доходу. Две части.
1) Перепись находок с типом «обрыв у порога» скриптом по строкам «Тип:» docs/nahodki.md, docs/v2/nahodki.md, docs/v3/nahodki.md (находка со снятым типом, где в строке
   «Тип:» сказано «снят», в счёт не входит): ни одна не выпадает; data/results/v3_karta_obryvov_perepis.csv.
2) Носители порогов в населении (nagruzka.load_population: 5 634 строки членов в 3 200 домохозяйствах, 1 800 субъектов): число единиц ровно на пороге и в окне, размер скачка
   по норме модели (transport.tax.annual_tax, run.property_gain_taxable); data/results/v3_karta_obryvov.csv."""
import pathlib
import re
import pandas as pd
from nk.analysis import nagruzka as ng
from nk.population.targeted import MRP
from nk.analysis.punkt import punkt

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = ('docs/nahodki.md', 'docs/v2/nahodki.md', 'docs/v3/nahodki.md')
OUT_OF_POP = ('Н3.7-24', 'Н2-4-7', 'Н2-4-13', 'Н2-4-14', 'Н2-4-16', 'Н2-4-18', 'Н2-4-24', 'Н2-4-29', 'Н2-12', 'Н2-16', 'Н2-20', 'Н2-2-2', 'Н2-2-12', 'Н2-2-15',
              'Н2.3-29', 'Н2-4-42', 'Н2-4-44', 'Н2-4-46')   # из Б3-59 п. 4: виды вне популяции (недропользование, игорный бизнес, рыбная квота и др.)


def census():
    rows = []
    for f in FILES:
        t = (ROOT / f).read_text()
        for b in re.split(r'\n(?=#{2,4} )', t):
            head = b.split('\n')[0]
            for m in re.finditer(r'Тип[^:\n]{0,20}:([^\n]*)', b):
                low = m.group(1).lower()
                if 'обрыва нет' in low:   # Б3-65 п. 6: «Обрыва нет: налог непрерывен» (Н2-4-26) не утверждает обрыв
                    continue
                if 'обрыв у порога' in low or 'обрыв' in low:   # Б3-64 п. 3: подвиды «обрыв у режима», «обрыв во времени» входят в карту, колонка subtype
                    mid = re.match(r'#+\s*([^\s.]+(?:\.[0-9]+)?(?:-[0-9]+)*)\.?\s', head)
                    snyat = bool(re.search(r'«обрыв у порога» снят|снят[оа]?\b', low[:90]))
                    rows.append({'file': f, 'id': mid.group(1).rstrip('.') if mid else head[:12], 'title': head.lstrip('# ')[:110], 'type_line': m.group(1).strip()[:120],
                                 'type_removed': snyat, 'subtype': 'у порога' if 'обрыв у порога' in low else 'иной обрыв'})
                    break
    found = {(r['file'], r['title']) for r in rows}
    for f in FILES:      # Б3-64 п. 3: Н2.3-31 (тип «пробел», в тексте «обрыв при замене одного дня на месяц») включена явно
        for b in re.split(r'\n(?=#{2,4} )', (ROOT / f).read_text()):
            head = b.split('\n')[0]
            if re.match(r'#+\s*Н2\.3-31\.', head) and (f, head.lstrip('# ')[:110]) not in found:
                rows.append({'file': f, 'id': 'Н2.3-31', 'title': head.lstrip('# ')[:110], 'type_line': 'пробел; в тексте «обрыв при замене одного дня на месяц»', 'type_removed': False, 'subtype': 'иной обрыв'})
    found = {(r['file'], r['title']) for r in rows}
    for f in FILES:      # второй проход: блоки, где слова «обрыв у порога» стоят не в строке «Тип:» (дополнительные, в счёт типа не входят, но в карту смотрятся)
        t = (ROOT / f).read_text()
        for b in re.split(r'\n(?=#{2,4} )', t):
            head = b.split('\n')[0]
            if 'обрыв у порога' in b.lower() and (f, head.lstrip('# ')[:110]) not in found and head.startswith('#'):
                mid = re.match(r'#+\s*([^\s.]+(?:\.[0-9]+)?(?:-[0-9]+)*)\.?\s', head)
                rows.append({'file': f, 'id': mid.group(1).rstrip('.') if mid else head[:12], 'title': head.lstrip('# ')[:110], 'type_line': 'тип в другой строке (слова «обрыв у порога» в тексте)', 'type_removed': False, 'subtype': 'в тексте'})
    df = pd.DataFrame(rows)
    df['out_of_population'] = df.id.isin(OUT_OF_POP)
    df.to_csv(ROOT / 'data/results/v3_karta_obryvov_perepis.csv', index=False)
    return df


def carriers():
    from nk.run import property_gain_taxable
    from nk.transport.tax import Vehicle, annual_tax
    h, s = ng.load_population()
    out = []
    cars = pd.concat([h[['hh_id', 'car1_engine_cc', 'car1_age_years']].rename(columns={'car1_engine_cc': 'cc', 'car1_age_years': 'age'}),
                      h[['hh_id', 'car2_engine_cc', 'car2_age_years']].rename(columns={'car2_engine_cc': 'cc', 'car2_age_years': 'age'})]).dropna(subset=['cc'])
    cars = cars[cars.cc > 0]
    for cc in (1500, 2000, 2500, 3000, 4000):
        lo = annual_tax(Vehicle('car', engine_cc=cc, year_made=2021)); hi = annual_tax(Vehicle('car', engine_cc=cc + 1, year_made=2021))
        n_hh, n_s = int((cars.cc == cc).sum()), int((s.vehicles_engine_cc_avg == cc).sum())
        out.append({'id': 'Н2-1, Н3.7-18', 'norm': 'НК ст. 565 п. 1, п. 4', 'threshold': f'{cc} куб. см', 'jump': f'{lo:,.0f} -> {hi:,.0f} тг в год (+{hi - lo:,.0f}) при +1 куб. см'.replace(',', ' '),
                    'carriers_exact_hh': n_hh, 'carriers_exact_subj': n_s, 'note': 'автомобили домохозяйств: все члены; у субъектов средний объём парка'})
    for age in (10,):
        out.append({'id': 'Н2-2', 'norm': 'НК ст. 565 п. 8', 'threshold': 'возраст 10 лет', 'jump': 'коэффициент 1 -> 0,7 за год возраста (налог падает)', 'carriers_exact_hh': int((cars.age == age).sum()),
                    'carriers_exact_subj': 0, 'note': f'автомобили 10 лет и старше: {int((cars.age >= age).sum())} из {len(cars)}; ровно 10 лет нет'})
    g = h[h.property_gain.fillna(0) > 0].drop_duplicates('hh_id')
    one = g[g.property_held_years == 1.0]; two = g[(g.property_held_years >= 1.99) & (g.property_held_years <= 2.01)]
    out.append({'id': 'Н-6', 'norm': 'НК ст. 382 п. 5 пп. 1), ст. 841 пп. 1), ст. 842', 'threshold': 'срок владения 1 год (регистрация до 01.01.2026)',
                'jump': 'налог 0 при сроке 1,0 года (облагается: %s), при 0,99 года облагается: %s; по шкале 10%% налог %s тг у этих домохозяйств' % (property_gain_taxable(1.0), property_gain_taxable(0.99), format(one.property_gain.sum() * 0.10, ',.0f').replace(',', ' ')),
                'carriers_exact_hh': len(one), 'carriers_exact_subj': 0, 'note': f'всего продаж жилья {len(g)}'})
    out.append({'id': 'Н-6 (2 года)', 'norm': 'НК ст. 382 п. 5 пп. 1), ст. 841-842', 'threshold': 'срок владения 2 года (в 2026 году не применяется, носители с 2028 года)',
                'jump': f'в 2026 году при 1,99 и 2,01 года облагаются одинаково ({property_gain_taxable(1.99)}, {property_gain_taxable(2.01)}); скачок с 2028 года', 'carriers_exact_hh': len(two), 'carriers_exact_subj': 0, 'note': 'окно 1,99-2,01 года'})
    # Б3-76 п. 2: порог 300 МРП относится к расчётной сумме налога; при ставке 1,5% (ст. 592 п. 1) это база 300 МРП / 0,015 = 86 500 000 тг.
    # ИП на упрощёнке исключены ст. 596 п. 1; КФХ на спецрежиме: объекты ст. 588 п. 3 пп. 1) не облагаются (ст. 731 п. 1 пп. 3)), носители условные.
    mrp300 = 300 * MRP
    base596 = mrp300 / 0.015
    w596 = s[(s.property_book_value > base596 * 0.9) & (s.property_book_value < base596 * 1.1)]
    w596_no = w596[w596.type != 'ip_simplified']
    out.append({'id': 'Н2-8', 'norm': 'НК ст. 596 п. 1, ст. 592 п. 1', 'threshold': f'300 МРП = {mrp300:,.0f} тг расчётной суммы налога = база {base596:,.0f} тг при ставке 1.5%'.replace(',', ' ').replace('1.5%', '1,5%'), 'jump': 'ставка и условие меняются на пороге (текст находки Н2-8)',
                'carriers_exact_hh': 0, 'carriers_exact_subj': len(w596_no), 'note': f'окно ±10% от базы {base596:,.0f} тг (property_book_value); в окне {len(w596)}; без ИП на упрощёнке (исключены ст. 596 п. 1) {len(w596_no)}: ' .replace(',', ' ') + ', '.join(f'{k} {v}' for k, v in w596_no.type.value_counts().items()) + '; у farm объекты ст. 588 п. 3 пп. 1) не облагаются (ст. 731 п. 1 пп. 3)), носители условные'})
    mx = float(h.dwelling_value.max())
    out.append({'id': 'Н2-10', 'norm': 'НК ст. 600 п. 12', 'threshold': '450 000 000 тг стоимости', 'jump': 'скачок ставки на предельной стоимости', 'carriers_exact_hh': int((h.dwelling_value >= 450e6).sum()),
                'carriers_exact_subj': 0, 'note': f'наибольшая стоимость жилья в населении {mx:,.0f} тг: носителей 0'.replace(',', ' ')})
    out.append({'id': 'Н2-9', 'norm': 'НК ст. 600 п. 4', 'threshold': 'физический износ 65 и 70%', 'jump': 'коэффициент износа меняется ступенью', 'carriers_exact_hh': 0, 'carriers_exact_subj': 0,
                'note': 'признака износа в населении нет (0 носителей, причина: поле не задано; граница модели)'})
    out.append({'id': 'Н3.5-53', 'norm': 'НК ст. 453 пп. 3), ст. 370 пп. 2)', 'threshold': 'рекламный товар 5 МРП = 21 625 тг за единицу', 'jump': 'безвозмездная передача в рекламных целях освобождена до 5 МРП за единицу, выше порога облагается (текст находки)', 'carriers_exact_hh': 0, 'carriers_exact_subj': 0,
                'note': 'признака безвозмездной передачи в рекламных целях в популяции нет: носителей 0, граница модели'})
    d10 = s[s.disability_employer]
    out.append({'id': 'Н-27', 'norm': 'НК ст. 331 п. 3 пп. 1), 2)', 'threshold': 'ровно 10 работников с инвалидностью (перекрытие диапазонов)',
                'jump': 'уменьшение КПН на 50% или 100% (разница 5 000 000 тг при исчисленном КПН 10 000 000, текст находки)', 'carriers_exact_hh': 0, 'carriers_exact_subj': int((d10.employees == 10).sum()),
                'note': f'работодателей лиц с инвалидностью {len(d10)}; число работников с инвалидностью в популяции не задано, взято employees == 10 как верхняя оценка носителей'})
    r = s.export_turnover / s.turnover.replace(0, float('nan'))
    out.append({'id': 'Н2.1-4', 'norm': 'НК ст. 126 п. 2 пп. 2), ст. 127 п. 2 пп. 2)', 'threshold': 'доля нулевого оборота 70% и 50%', 'jump': 'при 69-70% возврат растёт скачком на сумму превышения (текст находки)',
                'carriers_exact_hh': 0, 'carriers_exact_subj': int(((r >= 0.68) & (r <= 0.72)).sum()), 'note': f'окно 0,68-0,72 доли экспорта в обороте; окно 0,48-0,52: {int(((r >= 0.48) & (r <= 0.52)).sum())}; нулевой оборот в популяции только экспорт (допущение)'})
    land = h[h.land_area_ha.gt(0)].drop_duplicates('hh_id')
    out.append({'id': 'Н3.6-4', 'norm': 'НК ст. 602 п. 3', 'threshold': 'категория населённого пункта (город республиканского и областного значения против прочих)', 'jump': 'скачок налога на участок в 10-20 раз (текст находки)',
                'carriers_exact_hh': len(land), 'carriers_exact_subj': 0, 'note': f'домохозяйств с участком {len(land)}, из них с жильём (признак города задан) {int(land.dwelling_value.gt(0).sum())}; без жилья участок считается сельским (допущение)'})
    out.append({'id': 'Н3.6-10', 'norm': 'НК ст. 597 п. 2 пп. 5), ст. 598 п. 2, 3', 'threshold': 'прописка родственников и форма собственности', 'jump': 'льгота есть/нет', 'carriers_exact_hh': 0, 'carriers_exact_subj': 0,
                'note': 'прописки родственников и формы собственности в популяции нет (0 носителей, причина: признак не задан)'})
    out.append({'id': 'Н2-15', 'norm': 'НК ст. 615 п. 3 таблица 4', 'threshold': 'возраст ввозимого автомобиля 2 и 3 года', 'jump': '1 081 -> 216 250 -> 2 162 500 тг (x200 и x10)', 'carriers_exact_hh': 0, 'carriers_exact_subj': 0,
                'note': 'первичной регистрации ввезённого автомобиля в популяции нет (0 носителей, причина: сделок ввоза нет)'})
    out.append({'id': 'Н2-17', 'norm': 'НК ст. 536 пп. 6), 10), ст. 537 п. 6', 'threshold': '3000 куб. см и 18 000 МРП (77 850 000 тг)', 'jump': '+300 100 тг акциза на +1 куб. см (вариант А Р2-10)', 'carriers_exact_hh': int((cars.cc == 3000).sum()),
                'carriers_exact_subj': int((s.vehicles_engine_cc_avg == 3000).sum()), 'note': 'акциз на ввоз и реализацию автомобилей; в популяции автомобили 3000 куб. см нет'})
    out.append({'id': 'Н2-4-36', 'norm': 'НК ст. 841, 842', 'threshold': 'день регистрации права 31.12.2025 против 02.01.2026', 'jump': '0 -> 1 000 000 тг ИПН на примере находки', 'carriers_exact_hh': len(one),
                'carriers_exact_subj': 0, 'note': 'даты регистрации в популяции нет, только срок владения; носители те же, что у Н-6'})
    out.append({'id': 'Н2-4-49', 'norm': 'НК ст. 667 п. 1 пп. 1)', 'threshold': 'стоимость отчуждаемой недвижимости 30 МРП (129 750 тг)', 'jump': 'пошлина растёт на 17 300 тг на 1 тг цены (текст находки)', 'carriers_exact_hh': 0,
                'carriers_exact_subj': 0, 'note': 'цены сделки в популяции нет (только доход от продажи): 0 носителей, причина: признак не задан'})
    ds = h[h.dividends_year.fillna(0) > 0].drop_duplicates('hh_id')
    thr = 230_000 * MRP
    out.append({'id': 'Н3.4-8', 'norm': 'НК ст. 363 пп. 3)', 'threshold': f'дивиденды 230 000 МРП = {thr:,.0f} тг в год'.replace(',', ' '), 'jump': '5% до порога и 15% свыше на превышение: скачка нет по предельной ставке, обрыв во времени получения (текст находки)',
                'carriers_exact_hh': int(((ds.dividends_year >= thr * 0.9) & (ds.dividends_year <= thr * 1.1)).sum()), 'carriers_exact_subj': 0, 'note': f'окно ±10% дивидендов; всего домохозяйств с дивидендами {len(ds)}'})
    big = 600_000 * MRP
    ips = s[s.type.isin(['ip_simplified', 'too_simplified'])]
    out.append({'id': 'Н-17, Н3.2-7, Н3.4-7', 'norm': 'НК ст. 723 п. 1 пп. 1), ст. 724', 'threshold': f'доход 600 000 МРП = {big:,.0f} тг'.replace(',', ' '), 'jump': '+1 тг оборота = +229 млн тг (Н3.2-7)',
                'carriers_exact_hh': 0, 'carriers_exact_subj': int(((ips.turnover > big * 0.9) & (ips.turnover < big * 1.1)).sum()), 'note': 'окно ±10% оборота ИП и ТОО на упрощёнке'})
    out.append({'id': 'Н3.6-25', 'norm': 'НК ст. 363 пп. 3), ст. 382 (продажа доли)', 'threshold': 'срок владения долей три года', 'jump': '0 -> 46 161 875 тг при прибыли 400 млн (текст находки)', 'carriers_exact_hh': 0,
                'carriers_exact_subj': int(((s.type.str.startswith('too')) & (s.profit_before_tax > 0)).sum()), 'note': 'ТОО с положительной прибылью, срока владения долей в популяции нет'})
    v = 10_000 * MRP
    win = lambda x, c: int(((x > c * 0.9) & (x < c * 1.1)).sum())
    # Б3-76 п. 1: порог ст. 99 п. 4 пп. 2) не действует на спецрежимы (ст. 99 п. 3 пп. 4), ст. 722 п. 4 пп. 2), ст. 731 п. 1 пп. 6)); режим по normalise_subject
    sn = pd.Series([ng.normalise_subject(r).type for r in s.itertuples(index=False)], index=s.index)
    carr = s[~sn.isin(ng.NO_VAT)]
    out.append({'id': 'Н-11, Н3.2-6', 'norm': 'НК ст. 99 п. 4 пп. 2), ст. 101 п. 1, ст. 503 п. 1', 'threshold': f'оборот 10 000 МРП = {v:,.0f} тг'.replace(',', ' '), 'jump': '0 -> 16% на оборот сверх порога: +1 тг оборота стоит от 1 604 071 до 3 789 868 тг (Н3.2-6)',
                'carriers_exact_hh': 0, 'carriers_exact_subj': win(carr.turnover, v), 'note': f'окно ±10% оборота плательщиков на общем режиме (ip_general, too_general*); в окне любых видов {win(s.turnover, v)}, из них на спецрежимах {win(s.turnover, v) - win(carr.turnover, v)} (порог к ним не относится); базовых {win(carr[carr.archetype == "base"].turnover, v)}'})
    sm = s[s.type == 'self_employed']; m300 = 300 * MRP * 12
    hse = h[h.status == 'self_employed']   # Б3-70 п. 3: самозанятые члены домохозяйств (месячный доход income_month)
    out.append({'id': 'Н-12, Н3.2-5, Н3.4-9', 'norm': 'НК ст. 718 п. 2 пп. 3), ст. 720 п. 1; Соцкодекс ст. 101-1, ст. 249 п. 1 пп. 2)', 'threshold': f'доход самозанятого 300 МРП в месяц = {m300:,.0f} тг в год'.replace(',', ' '),
                'jump': '538 500 -> 2 608 202 тг (+2 069 702 при +12 тг в год, вариант Б Р-7); 308 700 по варианту А', 'carriers_exact_hh': int((abs(hse.income_month - m300 / 12) < 0.5).sum()), 'carriers_exact_subj': win(sm.turnover, m300),
                'note': f'окно ±10% оборота самозанятых; базовых {win(sm[sm.archetype == "base"].turnover, m300)}; Б3-70 п. 3: в домохозяйствах {len(hse)} самозанятых членов, ровно на пороге {int((abs(hse.income_month - m300 / 12) < 0.5).sum())}, в окне ±10% {int(((hse.income_month >= 0.9 * m300 / 12) & (hse.income_month <= 1.1 * m300 / 12)).sum())}'})
    fm = s[s.type == 'farm']   # Б3-67: пороги доступа к режимам не по доходу
    out.append({'id': 'Н3.7-47', 'norm': 'НК ст. 728 п. 2 пп. 1)', 'threshold': 'площадь КФХ 5 000 га (1 территориальная зона, «не должна превышать»)',
                'jump': 'при +1 га режим КФХ недоступен: ИПН 0,5% оборота 11 707 681 -> ИПН ОУР с уменьшением 70% 6 269 649 у 23 КФХ (падает), СН за себя 0,6 МРП (ст. 557 п. 4), НДС у 17 из 23 (оборот выше 10 000 МРП, 2 143 004 483 тг) с дополнительным зачётом ст. 490 п. 4 (80%, закупки без НДС); полное изменение нагрузки (Б3-72) при балле 30 / 50 / 70: растёт у 3 / 4 / 6 из 23, сумма -55 394 755 / -38 748 505 / -13 782 005, макс +2 162 273 / +2 886 023 / +3 971 523',
                'carriers_exact_hh': 0, 'carriers_exact_subj': int((fm.farm_land_ha == 5000).sum()), 'note': 'зона в популяции не задана: 5 000 га это предел 1 зоны'})
    out.append({'id': 'Н3.7-47', 'norm': 'НК ст. 728 п. 2 пп. 4)', 'threshold': 'площадь КФХ 500 га (4 территориальная зона); 1 000 га выше предела 4 зоны',
                'jump': 'при 1 000 га в 4 зоне режим недоступен: ИПН 10 571 189 -> 3 839 118 (23 КФХ), НДС у 14 из 23 (с зачётом ст. 490 п. 4); полное изменение нагрузки (Б3-72) при балле 30 / 50 / 70: растёт у 0 / 0 / 1 из 23, сумма -70 907 799 / -67 578 549 / -62 585 249', 'carriers_exact_hh': 0, 'carriers_exact_subj': int((fm.farm_land_ha == 1000).sum()),
                'note': 'зона не задана: носители условные (1 000 га допустимо в 1-3 зонах)'})
    out.append({'id': 'Н3.7-47', 'norm': 'НК ст. 718 п. 2 пп. 2)', 'threshold': 'самозанятый без работников: первый работник', 'jump': 'при 1 работнике режим самозанятого недоступен (ст. 718 п. 2 пп. 2)): переход на упрощёнку (ст. 723 п. 1, ст. 726: 4%) или ОУР; скачок от одного работника (Б3-83, nk.compare.self_form, ip_simpl, без налогов и взносов за работника): R = 1 / 3 / 6 / 12 / 15,57 млн: 40 000 -> 264 400 (+224 400) / 120 000 -> 641 400 (+521 400) / 240 000 -> 1 211 400 (+971 400) / 431 400 -> 2 108 400 (+1 677 000) / 538 500 -> 2 608 200 (+2 069 700); ИП ОУР дороже (R = 6 млн 1 452 360)',
                'carriers_exact_hh': int(hse.hh_id.nunique()), 'carriers_exact_subj': int((sm.employees == 0).sum()), 'note': f'все самозанятые популяции без работников ({int((sm.employees == 0).sum())} из {len(sm)}; в домохозяйствах {len(hse)} самозанятых членов в {int(hse.hh_id.nunique())} домохозяйствах, работников у них нет по построению): стоят на пороге; скачок по доходу 192 носителей с доходом не выше 300 МРП в месяц (15 570 000 тг; 20 носителей с 17 127 000 уже на упрощёнке по normalise_subject): минимум +224 400, медиана +1 137 290, максимум +2 069 700 тг в год, сумма +235 589 205; взносы и налоги за самого работника не входят'})
    out.append({'id': 'Н3.7-47', 'norm': 'НК ст. 723 п. 2 пп. 1)', 'threshold': 'доля участия других юридических лиц более 25% (упрощёнка)', 'jump': 'режим недоступен: КПН 20% вместо 4%',
                'carriers_exact_hh': 0, 'carriers_exact_subj': 0, 'note': 'признак не задан (доли участия в популяции нет): 0 носителей, причина: признак не задан'})
    w24 = 24_000 * MRP; st = s[s.type.isin(['ip_simplified', 'too_simplified'])]
    out.append({'id': 'Н-14, Н3.2-12', 'norm': 'НК ст. 724 п. 1 абз. 2, ст. 726', 'threshold': f'оборот 24 000 МРП = {w24:,.0f} тг'.replace(',', ' '), 'jump': 'налог падает на 119 999,52 тг при +12 тг (Н-14); -122 481 тг у субъекта 1134 (Н3.2-12)',
                'carriers_exact_hh': 0, 'carriers_exact_subj': win(st.turnover, w24), 'note': 'окно ±10% оборота ИП и ТОО на упрощёнке'})
    out.append({'id': 'Н3.5-2', 'norm': 'НК ст. 503 п. 1, п. 2 пп. 1)', 'threshold': 'перечень лекарств Правительства (5%, 10% или 16%)', 'jump': '5 000 000 или 16 000 000 тг НДС на 100 млн оборота (разница 11 000 000)', 'carriers_exact_hh': 0, 'carriers_exact_subj': 0,
                'note': 'перечня Правительства нет в sources, кода товара в популяции нет (0 носителей, причина: признак не задан)'})
    nr = h[h.resident == False]
    out.append({'id': 'Н2.3-7', 'norm': 'НК ст. 682 п. 1 пп. 1), 8), ст. 692 п. 3', 'threshold': 'разрешение на труд у нерезидента-работника', 'jump': '250 000 -> 439 450 тг на примере находки (10% против 20%)', 'carriers_exact_hh': int(len(nr)),
                'carriers_exact_subj': 0, 'note': 'нерезидентов-работников в популяции 100 (число членов); признака разрешения нет, носители могут быть по обе стороны'})
    out.append({'id': 'Н2-4-37', 'norm': 'НК ст. 841 пп. 2), ст. 843, ст. 382 п. 6', 'threshold': 'срок уступки права по ДДУ 31.12.2027 / 01.01.2028', 'jump': '0 -> ИПН с дохода 10 000 000 на примере находки', 'carriers_exact_hh': 0, 'carriers_exact_subj': 0,
                'note': 'уступок прав по ДДУ в популяции нет (0 носителей, причина: признак не задан)'})
    out.append({'id': 'Н2.3-31', 'norm': 'НК ст. 656 п. 1 ч. 2', 'threshold': 'срок размещения рекламы месяц', 'jump': '12 975 тг за день и за 30 дней, 25 950 тг за 35 дней (текст находки)', 'carriers_exact_hh': 0, 'carriers_exact_subj': 0,
                'note': 'плательщиков платы за рекламу нет среди видов популяции (вне видов)'})
    # Б3-87: пороги доступа к ставке по доле дохода и к режиму не по доходу (носителей в популяции нет: признаков social, astana_hub нет)
    from nk import compare, total
    from nk.kpn.rates import kpn_by_activity
    R87 = 60_000_000

    def _soc(share, year):
        sd = R87 * share
        k = kpn_by_activity(sd, 'social', year) + kpn_by_activity(R87 - sd, 'other', year)
        return k + total.ipn_dividends(R87 - k)
    for yr, lab in ((2026, '5% в 2026'), (2027, '10% с 2027')):
        k_all = kpn_by_activity(R87, 'other', yr)
        lo, hi = _soc(0.9, yr), k_all + total.ipn_dividends(R87 - k_all)
        out.append({'id': 'Н3.2-29' + ('' if yr == 2026 else ' (2027)'), 'norm': 'НК ст. 15 п. 1, ст. 357 п. 2 пп. 3), 5), ст. 363 пп. 3)', 'threshold': f'доля доходов социальной сферы 90% совокупного годового дохода (КПН {lab})',
                    'jump': f'R = 60 млн: ровно 90% (54 млн социальных и 6 млн иных) {lo:,.0f} -> при +1 тг иного дохода вне ст. 15 п. 3 (реализация несоциальных услуг) {hi:,.0f} тг (КПН + дивиденды 5%): +{hi - lo:,.0f} тг ({(hi - lo) / MRP:,.0f} МРП) за 1 тг'.replace(',', ' '),
                    'carriers_exact_hh': 0, 'carriers_exact_subj': 0, 'note': 'признака «доход социальной сферы» в популяции нет (0 носителей, причина: признак не задан); «вне видов популяции». Иной доход вне ст. 15 п. 3 (реализация несоциальных услуг): вознаграждение по депозиту, безвозмездно полученное имущество, взносы учредителя и курсовая разница засчитываются в долю (п. 3), обрыва от них нет'})
    hub_lo = compare.too_hub(R87)['tax']; hub_hi = compare.too(R87)['tax']
    out.append({'id': 'Н3.2-29', 'norm': 'НК ст. 17 п. 1 пп. 2), ст. 739 п. 1 пп. 3), п. 4, ст. 738 п. 1 пп. 3), 5), ст. 429 пп. 3)', 'threshold': 'доля доходов от приоритетных видов ИКТ 90% совокупного годового дохода (участник Астана Хаб)',
                'jump': f'R = 60 млн: ровно 90% {hub_lo:,.0f} -> ниже 90% {hub_hi:,.0f} тг (общий порядок с начала периода, п. 4): +{hub_hi - hub_lo:,.0f} тг ({(hub_hi - hub_lo) / MRP:,.0f} МРП) за 1 тг, без ИПН работников (ст. 429 пп. 3)) и НДС (ст. 738 п. 1 пп. 3))'.replace(',', ' '),
                'carriers_exact_hh': 0, 'carriers_exact_subj': 0, 'note': 'признака «участник Астана Хаб» в популяции нет (0 носителей, причина: признак не задан); «вне видов популяции»'})
    w_o = compare.worker_form(6e6)['tax']; w_e = compare.worker_form_ep(6e6)['tax']; w_s = compare.worker_form_simpl(6e6)['tax']
    out.append({'id': 'Н3.2-29', 'norm': 'НК ст. 820 п. 2', 'threshold': 'агент единого платежа только субъект микро-, малого, среднего предпринимательства (критерии в статье 24 Предпринимательского кодекса: в sources есть редакция до 01.01.2026, редакции 2026 года нет, NEED_SOURCES.md, Н3.5-9)',
                'jump': (lambda f: f'найм одного работника с затратами 6 млн: ЕП {f(w_e)} тг, после перехода в крупные по доходу (упрощёнка закрыта, ст. 723 п. 1 пп. 1)) юрлицо на ОУР {f(w_o)} тг: +{f(w_o - w_e)} тг в год, по численности (упрощёнка сохраняется, СН нет, ст. 722 п. 4 пп. 1)) работодатель на упрощёнке {f(w_s)} тг: +{f(w_s - w_e)} тг в год (Б3-60, gorizont.md, В4-68)')(lambda x: f'{x:,.0f}'.replace(',', ' ')),
                'carriers_exact_hh': 0, 'carriers_exact_subj': 0, 'note': 'носителей на границах статьи 24 Предпринимательского кодекса нет: ровно 250 или 251 работник у субъектов, которым ст. 820 п. 2 открыта (упрощёнка с оборотом не свыше 600 000 МРП, КФХ, переработка сельхозпродукции), ни у одного (250 работников только у субъекта 612, too_general_medium, ему ст. 820 п. 2 закрыта режимом), оборот ровно 3 000 000 МРП ни у кого (0, причина: на границах категорий субъектов нет, Н3.5-9); «вне видов популяции»'})
    df = pd.DataFrame(out)
    df.to_csv(ROOT / 'data/results/v3_karta_obryvov.csv', index=False)
    return df


def report(c, d):
    cnt = c.groupby('file').size().to_dict()
    L = ['# Карта обрывов по всем признакам (пункт 11.46, Б3-59)', '',
         'Код nk/analysis/karta_obryvov.py; данные data/results/v3_karta_obryvov_perepis.csv (перепись находок) и v3_karta_obryvov.csv (носители). Дополняет карту по доходу в krivye.md и predelnye.md (НДС 10 000 МРП, самозанятый 300 МРП, упрощёнка 600 000 и 24 000 МРП).', '',
         '## Перепись находок', '',
         f'Скрипт берёт блоки находок трёх реестров, где в строке «Тип:» есть слово «обрыв»: строка «обрыв у порога» {int((c.subtype == "у порога").sum())} (docs/nahodki.md {int(((c.file == "docs/nahodki.md") & (c.subtype == "у порога")).sum())}, docs/v2/nahodki.md {int(((c.file == "docs/v2/nahodki.md") & (c.subtype == "у порога")).sum())}, docs/v3/nahodki.md {int(((c.file == "docs/v3/nahodki.md") & (c.subtype == "у порога")).sum())}); подвиды «обрыв у режима», «обрыв во времени» и находка с обрывом в тексте (Н2.3-7, Н2-4-37, Н2.3-31, Б3-64 п. 3; Н2-4-37 того же вида, что Н2-4-36: срок ДДУ до и после 01.01.2026; Н2-4-26 исключена: в строке «Тип:» «Обрыва нет», Б3-65 п. 6; Н2.3-31: тип «пробел», в тексте «обрыв при замене одного дня на месяц») {int((c.subtype == "иной обрыв").sum())}; ещё один блок (Н3.5-10, снята нормой) содержит слова только в тексте. Тип снят в {int(c.type_removed.sum())} (Н3.5-14, Н3.5-16). Всего в csv {len(c)} строк. Счёт аудитора в Б3-59 (6 + 30 + 15 = 51) складывался из строки «обрыв у порога» (6 + 26 + 15 = 47) и подвидов; ошибка счёта признана аудитором.',
         f'Вне видов популяции (недропользование, игорный бизнес, рыбная квота, лицензии, НДПИ и др.): {int(c.out_of_population.sum())}: ' + ', '.join(c[c.out_of_population].id) + '. В таблице носителей ниже они не повторяются.', '',
         '## Носители порогов в населении (3 200 домохозяйств, 5 634 члена, 1 800 субъектов)', '',
         '| находка | норма | порог | размер скачка | носителей ровно у порога (домохозяйств / субъектов) | примечание |', '|---|---|---|---|---|---|']
    for r in d.itertuples():
        L.append(f'| {r.id} | {r.norm} | {r.threshold} | {r.jump} | {r.carriers_exact_hh} / {r.carriers_exact_subj} | {r.note} |')
    L += ['', 'Ярлыки: несоразмерное (налог растёт быстрее дохода или базы на малом интервале); принцип НК ст. 27 (определённость) и ст. 29 (справедливость) затронуты там, где скачок не следует из цели нормы (транспорт по объёму: +9 482 тг за 1 куб. см при шаге 1 МРП = 4 325 тг). Предлагаемая правка по каждому порогу записана в самой находке (колонка id).',
          'Пороги с 0 носителей не означают отсутствие дефекта: это граница населения (признак не задан), не результат о норме.', '']
    (ROOT / 'reports/v3/karta_obryvov.md').write_text(punkt('\n'.join(L)), encoding='utf-8')   # К-4: пунктуация П-3 в генераторе


if __name__ == '__main__':
    c = census()
    print(len(c), c.type_removed.sum(), c.groupby('file').size().to_dict(), int(c.out_of_population.sum()))
    d = carriers()
    report(c, d)
    pd.set_option('display.width', 250, 'display.max_colwidth', 120)
    print(d[['id', 'threshold', 'jump', 'carriers_exact_hh', 'carriers_exact_subj']].to_string())
