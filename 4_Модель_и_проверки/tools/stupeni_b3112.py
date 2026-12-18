"""Б3-112 пп. 5-10: ступени шкал глав 52-71 без находки, пересчёт ядром nk/. Пишет docs/v3/stupeni_bez_nahodki_dop.csv."""
import csv
import os
from nk.transport.tax import Vehicle, annual_tax
from nk.fees.sbory import axle_fee, dimension_fee
from nk.fees import plata_prirodnye as pp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pp.RELIEF['reduced'] = 1.0  # приведённая удалённость задаётся напрямую (множитель рельефа 1)


def rows():
    out = []

    def add(p, norma, par, a, b, vid):
        a, b = round(a, 2), round(b, 2)
        out.append((p, norma, par, a, b, round(b - a, 2), round(b / a, 2) if a else '', vid))
    ax = lambda e: axle_fee(e, 100)
    add(5, 'НК ст. 616 п. 3 пп. 2)', 'осевая нагрузка 40,0 -> 40,01 процента, 100 км, одна ось', ax(40.0), ax(40.01), 'ступень по закону')
    add(5, 'НК ст. 616 п. 3 пп. 2)', 'осевая нагрузка 50,0 -> 50,01 процента, 100 км, одна ось', ax(50.0), ax(50.01), 'ступень по закону, x2,0')
    h = lambda x: dimension_fee(x, 2.0, 0, 100)
    add(6, 'НК ст. 616 п. 3 пп. 3)', 'высота 4,0 -> 4,01 м, 100 км (вход в сбор)', h(4.0), h(4.01), 'вход в сбор: до порога сбора нет')
    add(6, 'НК ст. 616 п. 3 пп. 3)', 'высота 5,0 -> 5,01 м, 100 км', h(5.0), h(5.01), 'ступень по закону, x2,0')
    w = lambda x, iso=False: dimension_fee(3.0, x, 0, 100, isometric_body=iso)
    add(7, 'НК ст. 616 п. 3 пп. 3)', 'ширина 2,55 -> 2,56 м, 100 км (вход в сбор)', w(2.55), w(2.56), 'вход в сбор: до порога сбора нет')
    add(7, 'НК ст. 616 п. 3 пп. 3)', 'ширина 2,6 -> 2,61 м, изометрический кузов (вход в сбор)', w(2.6, True), w(2.61, True), 'вход в сбор: до порога сбора нет')
    add(7, 'НК ст. 616 п. 3 пп. 3)', 'ширина 3,75 -> 3,76 м, 100 км', w(3.75), w(3.76), 'ступень по закону, x2,0')
    ln = lambda x: dimension_fee(3.0, 2.0, x, 100)
    add(8, 'НК ст. 616 п. 3 пп. 3), строка 3.1', 'длина: превышение 0 -> 0,01 м, 100 км (неполный метр считается полным)', ln(0), ln(0.01), 'вход в сбор: 0,01 м = полный метр')
    add(8, 'НК ст. 616 п. 3 пп. 3), строка 3.1', 'длина: превышение 1,0 -> 1,01 м, 100 км', ln(1.0), ln(1.01), 'следующий полный метр, +1 730 тг')
    car = lambda c: annual_tax(Vehicle('car', engine_cc=c))
    add(9, 'НК ст. 565 п. 1', 'легковой 1 100 -> 1 101 куб. см', car(1100), car(1101), 'ступень по закону, x2,0 (порога 1 100 в Н2-1 нет)')
    ac = lambda y: annual_tax(Vehicle('aircraft', power_kw=1000, year_made=2026 - y, aircraft_bought_abroad_after_1999_04_01=True))
    for y0 in (5, 15):
        add(10, 'НК ст. 565 п. 5', f'летательный аппарат 1 000 кВт, куплен за рубежом после 01.04.1999: {y0} -> {y0 + 1} лет', ac(y0), ac(y0 + 1),
            'ступень по закону: налог растёт с возрастом (у легковых п. 8 наоборот)')
    dc = lambda d: pp.distance_coefficient(d, 'reduced')
    for d in (10, 25, 40, 60, 80, 100):
        add(10, 'НК ст. 630 п. 3 пп. 1)', f'коэффициент лесосеки, приведённая удалённость {d} -> {d},01 км (в графах коэффициент, не тенге)', dc(d), dc(d + 0.01), 'ступень вниз: плата падает с удалённостью')
    return out


def main():
    with open(os.path.join(ROOT, 'docs/v3/stupeni_bez_nahodki_dop.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['пункт Б3-112', 'норма', 'параметр, ступень', 'до', 'после', 'скачок', 'отношение', 'вид'])
        w.writerows(rows())


if __name__ == '__main__':
    main()
