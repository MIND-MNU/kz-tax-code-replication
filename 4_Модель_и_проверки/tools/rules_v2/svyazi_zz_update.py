"""Уточнение связей между главами 80-93 после закрытия пункта 8.8: ссылки, которые раньше были «вне волны» из-за ещё не разобранной цели. Запускается последним (имя zz)."""
import csv, re
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
MY = {'Глава %d' % i for i in range(80, 94)}
UPD = [
    (r'статьи 776|статьей 776|пунктом 3 статьи 776|пункте 3 статьи 776', 'nk/subsoil/ndpi_hc.py world_price (мировая цена нефти, ст. 776 п. 3)'),
    (r'статьи 780|статьей 780|статьях? 780', 'nk/subsoil/ndpi_min.py value, exchange_price, weighted_sale_price (ст. 780)'),
    (r'статьи 755|статье 755|статьей 755|пункте 1 статьи 755', 'nk/subsoil/general.py tax_law_year, cancelled_tax_continues (ст. 755)'),
    (r'статьи 756|статьей 756|пунктом 4 статьи 756', 'nk/subsoil/general.py complex_window, tax_law_year (ст. 756)'),
    (r'статьей 819|главой 93', 'nk/subsoil/in_kind.py (порядок исполнения в натуральной форме, ст. 818, 819)'),
    (r'статьи 791', 'nk/subsoil/royalty.py is_payer (ст. 791)'),
    (r'статьи 781|781 настоящего', 'nk/subsoil/ndpi_min.py RATES, EXEMPT контракт: строка 13 (ст. 781)'),
    (r'раздела 19', 'nk/subsoil/rent_export.py is_export; nk/subsoil/ndpi_hc.py split_volume (определение экспорта применяется в разделе 19)'),
]
n = 0
for r in rows:
    if r['глава'] in MY and r['статус'] == 'вне волны' and 'пункт 8.5' not in r['где'] and 'исполнитель 3' not in r['где'] and 'пункта 9.' not in r['где'] and '9.7' not in r['где']:
        for pat, where in UPD:
            if re.search(pat, r['упоминание']):
                r['статус'], r['где'], r['примечание'] = 'учтено', where, 'цель разобрана в пункте 8.8'
                n += 1
                break
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print('обновлено', n, [(r['глава'], r['статья'], r['упоминание'][:40], r['где'][:40]) for r in rows if r['глава'] in MY and r['статус'] == 'вне волны'])
