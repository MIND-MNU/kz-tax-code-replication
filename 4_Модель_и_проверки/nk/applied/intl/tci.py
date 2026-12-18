"""12.T5 Tax Complexity Index (Hoppe, Schanz, Sturm, Sureth-Sloane 2023, European Accounting Review 32(2), табл. 1).
Читает docs/v4/intl/tci/tablica1_hoppe2023.csv (100 стран, год опроса 2016) и воспроизводит опубликованные итоги.
Налоги ядром nk/ здесь не считаются: TCI это опрос консультантов, сравнение с нашими мерами сложности в sravnenie.md."""
import csv
import statistics
from pathlib import Path

CSV = Path(__file__).resolve().parents[3] / 'docs/v4/intl/tci/tablica1_hoppe2023.csv'


def load():
    out = {}
    with open(CSV, encoding='utf-8') as f:
        for r in list(csv.reader(f))[1:]:
            out[r[0].strip()] = {'tci': float(r[1]), 'code': float(r[3]), 'frame': float(r[5])}
    return out


def tci_identity_violations(data, tol=0.0101):
    """TCI = среднее арифметическое подиндексов кода и рамки (статья, раздел 3); округление до сотых."""
    return [k for k, v in data.items() if abs((v['code'] + v['frame']) / 2 - v['tci']) > tol]


def rank_desc(data, country, key):
    """Место по убыванию сложности: 1 самая сложная; ничьи получают лучшее место."""
    x = data[country][key]
    return 1 + sum(1 for v in data.values() if v[key] > x)


def means(data):
    return {k: round(statistics.mean(v[k] for v in data.values()), 3) for k in ('tci', 'code', 'frame')}


# Волны 2016-2024 с главной страницы https://www.taxcomplexity.org/ (объекты country(...), снято 07.12.2026).
# Значение меньше 0 в файле = нет данных по стране в волне; страна в волне считается, если оба блока >= 0.
VOLNY_CSV = Path(__file__).resolve().parents[3] / 'docs/v4/intl/tci/taxcomplexity_org_volny.csv'
BLOK_KOD = 'Tax_Code_Complexity'
BLOK_RAMKA = 'Tax_Framework_Complexity'


def load_waves():
    """{(страна, волна): {(блок, показатель): значение}}; показатель '' = итог блока."""
    out = {}
    with open(VOLNY_CSV, encoding='utf-8') as f:
        for c, w, b, p, v in list(csv.reader(f))[1:]:
            out.setdefault((c, w), {})[(b, p)] = float(v)
    return out


def wave_countries(waves, wave):
    return [c for (c, w), d in waves.items()
            if w == wave and d.get((BLOK_KOD, ''), -1) >= 0 and d.get((BLOK_RAMKA, ''), -1) >= 0]


def wave_tci(waves, wave):
    """TCI страны = среднее блоков кода и рамки (статья, раздел 3), без округления."""
    return {c: (waves[(c, wave)][(BLOK_KOD, '')] + waves[(c, wave)][(BLOK_RAMKA, '')]) / 2
            for c in wave_countries(waves, wave)}


def wave_means(waves, wave):
    cs = wave_countries(waves, wave)
    return {'n': len(cs),
            'tci': statistics.mean(wave_tci(waves, wave).values()),
            'code': statistics.mean(waves[(c, wave)][(BLOK_KOD, '')] for c in cs),
            'frame': statistics.mean(waves[(c, wave)][(BLOK_RAMKA, '')] for c in cs)}


def wave_rank(waves, wave, country='Kazakhstan', digits=None):
    """Место по убыванию сложности; digits=2 даёт место по округлённому TCI (как в таблице статьи, ничьи лучшее место)."""
    t = wave_tci(waves, wave)
    f = (lambda v: round(v, digits)) if digits is not None else (lambda v: v)
    return 1 + sum(1 for v in t.values() if f(v) > f(t[country]))


def sub_means(waves, wave, blok, pokazatel):
    vals = [waves[(c, wave)][(blok, pokazatel)] for c in wave_countries(waves, wave)
            if waves[(c, wave)].get((blok, pokazatel), -1) >= 0]
    return statistics.mean(vals)
