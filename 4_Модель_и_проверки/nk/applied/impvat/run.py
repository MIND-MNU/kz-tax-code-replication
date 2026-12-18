"""12.2а: таблица схем -> docs/v4/impvat/shemy.csv и чувствительность к цене денег и дате выпуска."""
import csv
from datetime import date
from nk.applied.impvat.model import run, SCHEMES, Params

def main():
    rows = []
    for rel in (date(2026, 1, 10), date(2026, 3, 25), date(2026, 5, 10)):
        for rate in (0.12, 0.16, 0.25):
            for s in SCHEMES:
                for simp in ((False, True) if s == 'raw_3c_export' else (False,)):
                    r = run(s, Params(release=rel, rate=rate, simplified=simp))
                    rows.append({'схема': s, 'выпуск': rel, 'ставка_денег': rate, 'упрощённый': simp, 'НДС': round(r['НДС_импорта']), 'деньгами': round(r['уплачено_деньгами']),
                                 'дата_уплаты': r['дата_уплаты'], 'дата_возврата_или_нетто': r['дата_возврата_или_нетто'], 'дни': r['дни'],
                                 'цена_денег_тг': round(r['цена_денег_тг']), 'потеря_тг': round(r['потеря_тг']), 'пояснение': r['пояснение']})
    with open('docs/v4/impvat/shemy.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return rows

if __name__ == '__main__':
    for r in main():
        if r['ставка_денег'] == 0.16 and not r['упрощённый']:
            print(r['схема'], r['выпуск'], r['дни'], r['цена_денег_тг'], r['пояснение'][:90])
