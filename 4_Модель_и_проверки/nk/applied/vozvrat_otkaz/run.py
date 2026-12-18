"""12.13: таблицы docs/v4/vozvrat_otkaz/*.csv. Запуск: PYTHONHASHSEED=0 python -m nk.applied.vozvrat_otkaz.run"""
import csv
import os
from dataclasses import replace

from nk.applied.vozvrat_otkaz.model import (Params, refusal_scenario, later_audit_scenario, expected_delay, compare_2017, refund_date,
                                            decl_deadline, money_cost)
from nk.applied.zerno.refund_speed import refund_per_t

OUT = 'docs/v4/vozvrat_otkaz'
RATES = (0.12, 0.16, 0.25)          # допущение 13-2
# основание НК ст. 166 п. 11 (коды ядра nk.admin.audit_proc.REFUND_DENIAL_REASONS) и число кварталов до его отпадения (допущения 13-3, 13-4)
GROUNDS = (('pp5_nedoimka_postavshchika', 'supplier_arrears', (1, 2)),
           ('pp1_net_otveta_vstrechnaya', 'no_counter_check_reply', (1, 2)),
           ('pp3_ugolovnoe_delo', 'criminal_case_216_245', (4, 8, 12)))
SHARE_B = 0.10                      # доля затронутого поставщика при чтении Б (допущение 13-6)


def _r(k, x):
    if not isinstance(x, float):
        return x
    return round(x) if k.endswith('_tg') or k.endswith('_tg_god') else round(x, 4)


def write(name, rows):
    os.makedirs(OUT, exist_ok=True)
    with open(f'{OUT}/{name}', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: _r(k, v) for k, v in r.items()})


def scenarii():
    rows = []
    for rate in RATES:
        p = Params(rate=rate)
        rows.append({'osnovanie_st166_p11': 'net', 'stavka_deneg': rate, **refusal_scenario(0, p)})
        for name, code, ks in GROUNDS:
            for k in ks:
                for reading, share in (('A', 1.0), ('B', SHARE_B)):
                    r = refusal_scenario(k, p, reading=reading, affected_share=share, reason=code)
                    rows.append({'osnovanie_st166_p11': name, 'stavka_deneg': rate, **r})
                if code == 'supplier_arrears':        # Р4.13-1, чтение Б: ст. 30 п. 2 ч. 2, недоимка поставщика одна отказа не даёт
                    r = refusal_scenario(k, p, reason=code, reading_30='B')
                    rows.append({'osnovanie_st166_p11': name, 'stavka_deneg': rate, **r})
    write('scenarii.csv', rows)
    return rows


def kaskad():
    """После отказа подтверждения за 12 месяцев нет (НК ст. 127 п. 3 пп. 2)): требование за следующий квартал идёт через проверку, а не упрощённо."""
    rows = []
    for rate in RATES:
        p = Params(rate=rate)
        d = decl_deadline(2026, 2)
        t, s = refund_date('thematic', d), refund_date('simplified', d)
        extra = (t - s).days
        rows.append({'stavka_deneg': rate, 'kvartal': '2026-2', 'deklaraciya': d, 'uproshchennyy': s, 'tematicheskaya': t, 'lishnih_dney': extra,
                     'trebovanie_tg': p.claim, 'cena_kaskada_tg': money_cost(p.claim, extra, rate)})
    write('kaskad.csv', rows)
    return rows


def pozdnyaya_proverka():
    rows = [later_audit_scenario(m) for m in (6, 12, 24)]
    write('pozdnyaya_proverka.csv', rows)
    return rows


def postavshchiki():
    base = refusal_scenario(1)['lishnih_dney']          # задержка на один квартал (92 дня)
    rows = []
    for rate in RATES:
        for p1 in (0.01, 0.03, 0.10):                   # допущение 13-5
            for n in (1, 3, 10, 30, 100):
                rows.append({'stavka_deneg': rate, 'lishnih_dney': base, **expected_delay(n, p1, 4 * Params().claim, base, rate)})
    write('postavshchiki.csv', rows)
    return rows


def sravnenie():
    c = compare_2017()
    rows = [
        {'priznak': 'срок общего порядка для требования за 1 квартал 2026, дней от срока декларации', 'nk2017': c['dney_2017'], 'nk2025': c['dney_2025'],
         'izmenenie': 'смягчено', 'normy': 'НК 2017 ст. 431 п. 2; НК ст. 128 п. 5'},
        {'priznak': 'срок упрощённого порядка, дней от срока декларации', 'nk2017': c['dney_uproshchennyy'], 'nk2025': c['dney_uproshchennyy'],
         'izmenenie': 'без изменения', 'normy': 'НК 2017 ст. 434 п. 3; НК ст. 127 п. 4'},
        {'priznak': 'предел упрощённого возврата, % превышения', 'nk2017': '50-90', 'nk2025': '100', 'izmenenie': 'смягчено', 'normy': 'НК 2017 ст. 434 п. 2; НК ст. 127'},
        {'priznak': 'отказ «в пределах сумм» по поставщику', 'nk2017': 'да', 'nk2025': 'нет («в случаях, если»)', 'izmenenie': 'ужесточено или неопределённо (Р2-4-16)',
         'normy': 'НК 2017 ст. 152 п. 12; НК ст. 166 п. 11'},
        {'priznak': 'дата, на которую проверяется основание', 'nk2017': 'на дату завершения налоговой проверки', 'nk2025': 'не названа', 'izmenenie': 'неопределённо',
         'normy': 'НК 2017 ст. 152 п. 12; НК ст. 166 п. 11'},
        {'priznak': 'основание: возбуждено уголовное дело по ст. 216, 245 УК', 'nk2017': 'нет', 'nk2025': 'да', 'izmenenie': 'ужесточено', 'normy': 'НК ст. 166 п. 11 пп. 3)'},
        {'priznak': 'основание: недоимка по НДС у непосредственного поставщика', 'nk2017': 'нет', 'nk2025': 'да', 'izmenenie': 'ужесточено', 'normy': 'НК ст. 166 п. 11 пп. 5)'},
        {'priznak': 'основание: приостановлена выписка ЭСФ у плательщика или поставщика', 'nk2017': 'нет', 'nk2025': 'да', 'izmenenie': 'ужесточено', 'normy': 'НК ст. 166 п. 11 пп. 4)'},
        {'priznak': 'основание по нарушениям поставщиков (проверка 10.12.2026)', 'nk2017': 'нарушения по «Пирамиде» у поставщиков всей цепочки',
         'nk2025': 'занижение НДС у непосредственного поставщика', 'izmenenie': 'смягчено (круг поставщиков)', 'normy': 'НК 2017 ст. 152 п. 12 пп. 2); НК ст. 166 п. 11 пп. 2)'},
        {'priznak': 'неуплата поставщиком не единственное обоснование неподтверждения взаиморасчетов (проверка 10.12.2026)', 'nk2017': 'нет', 'nk2025': 'да',
         'izmenenie': 'смягчено (соотношение со ст. 166 не определено, Р4.13-1)', 'normy': 'НК 2017 ст. 8; НК ст. 30 п. 2 ч. 2'},
        {'priznak': 'встречные запросы', 'nk2017': 'с поставщиком', 'nk2025': 'с поставщиком и покупателем', 'izmenenie': 'ужесточено', 'normy': 'НК 2017 ст. 152 п. 12 пп. 1); НК ст. 166 п. 11 пп. 1)'},
        {'priznak': 'исключение для поставщика, устранившего нарушение по «Пирамиде»', 'nk2017': 'да (для четырёх категорий)', 'nk2025': 'нет', 'izmenenie': 'ужесточено',
         'normy': 'НК 2017 ст. 152 п. 12 ч. 2'},
        {'priznak': 'пени бюджета при нехватке средств на контрольном счёте наличности', 'nk2017': 'начисляются', 'nk2025': 'не начисляются', 'izmenenie': 'ужесточено (Н4.T1-1)',
         'normy': 'НК 2017 ст. 104 п. 4, 5; НК ст. 125 п. 10'},
    ]
    write('sravnenie_2017_2025.csv', rows)
    return rows


def zerno():
    """Связь с 9.1: возврат трейдеру 3 200 тг на тонну (сделка 2, nk.applied.zerno.refund_speed.refund_per_t), цена отказа на k кварталов."""
    per_t = refund_per_t()['2']
    rows = []
    for k in (1, 4, 12):
        r = refusal_scenario(k, replace(Params(), claim=per_t))
        rows.append({'k_kvartalov': k, 'vozvrat_tg_na_t': per_t, 'lishnih_dney': r['lishnih_dney'], 'cena_otkaza_tg_na_t': r['cena_otkaza_tg'],
                     'dolya_ot_vozvrata': r['cena_otkaza_tg'] / per_t})
    write('zerno.csv', rows)
    return rows


def main():
    return {'scenarii': scenarii(), 'kaskad': kaskad(), 'pozdnyaya': pozdnyaya_proverka(), 'postavshchiki': postavshchiki(), 'sravnenie': sravnenie(), 'zerno': zerno()}


if __name__ == '__main__':
    res = main()
    for r in res['scenarii']:
        if r['stavka_deneg'] == 0.16:
            print(r['osnovanie_st166_p11'], r['k_kvartalov'], r['chtenie'], r['lishnih_dney'], round(r['cena_otkaza_tg']), round(r['penya_esli_by_prosrochka_tg']))
    for key in ('kaskad', 'pozdnyaya', 'zerno'):
        for r in res[key]:
            print(key, r)
