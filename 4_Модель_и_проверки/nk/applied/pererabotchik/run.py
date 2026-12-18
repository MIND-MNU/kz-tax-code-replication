"""12.5: таблица docs/v4/pererabotchik/shemy.csv: годовой импорт сырья 1,2 млрд тг, цена денег 16%.
Порядок возврата: «тематическая» (проверка по ст. 128), «упрощённый при подтверждении» (подтверждение за 12 месяцев есть на весь год, нижняя граница цены),
«упрощённый устойчивый» (подтверждение даёт только тематическая проверка не реже раза в 12 месяцев, Г4-30 п. 1)."""
import csv
from nk.applied.pererabotchik.model import SOURCES, Proc, annual, thematic_share

MODES = (('тематическая', dict()), ('упрощённый при подтверждении', dict(simplified=True, confirmed_12m=True)),
         ('упрощённый устойчивый', dict(simplified=True, steady=True)))


def main():
    rows = []
    for src in SOURCES:
        for s, label in ((0.0, 'продажа внутри РК'), (0.5, 'экспорт 50%'), (1.0, 'экспорт 100%')):
            for mode, kw in (MODES[:1] if not s else MODES):
                a = annual(src, Proc(export_share=s, **kw))
                rows.append({'источник': src, 'продажа': label, 'порядок возврата': mode, **a})
        # Р4.5-1 вариант А: переработка на таможенной территории, экспорт 100% (ст. 479 п. 1 пп. 5)), только сырьё из третьих стран (Г4-42)
        if src != 'third':
            continue
        a = annual(src, Proc(export_share=1.0, processing=True))
        rows.append({'источник': src, 'продажа': 'экспорт 100%', 'порядок возврата': 'переработка на таможенной территории (вариант А)', **a})
    with open('docs/v4/pererabotchik/shemy.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return rows

if __name__ == '__main__':
    print('доля тематических требований при квартальных:', round(thematic_share(), 4))
    for r in main():
        print(r)
