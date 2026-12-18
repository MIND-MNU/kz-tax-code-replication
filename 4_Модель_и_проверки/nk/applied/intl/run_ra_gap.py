import csv, pathlib
from nk.applied.intl import ra_gap as r
OUT = pathlib.Path(__file__).resolve().parents[3] / 'docs/v4/intl/ra_gap'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (('adb_kz.csv', r.adb_check()), ('lgoty_474.csv', r.lgoty_474())):
        with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

if __name__ == '__main__':
    main()
