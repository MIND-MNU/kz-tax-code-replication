import csv, re, sys
P = "docs/v2/svyazi.csv"
rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
CH = {'Глава 80', 'Глава 81', 'Глава 82', 'Глава 83', 'Глава 84'}
def rule(r):
    u, a = r['упоминание'], r['статья']
    if re.match(r'^(Глава|РАЗДЕЛ) \d+$', u):
        return ('не влияет', 'заголовок следующей главы попал в конец текста статьи', '')
    if re.search(r'(настоящ\w+ (пункт|стать|глав)\w*|части \w+ настоящего пункта|частью \w+ настоящего пункта)', u) and 'Кодекса' not in u:
        w = {'734': 'nk/prefs/sez.py', '735': 'nk/prefs/sez.py', '736': 'nk/prefs/invest.py', '737': 'nk/prefs/invest.py',
             '738': 'nk/prefs/hub.py', '739': 'nk/prefs/hub.py', '740': 'nk/prefs/hub.py', '741': 'nk/prefs/hub.py',
             '743': 'nk/prefs/invest.py', '744': 'nk/prefs/invest.py', '745': 'nk/prefs/invest.py'}.get(a, 'nk/prefs')
        return ('учтено', f'{w}: связь внутри статьи или главы выражена параметрами функций', '')
    if 'статьей 345' in u: return ('учтено', 'исчисленный КПН (nk/kpn/rates.py kpn_by_activity) подаётся в функции nk/prefs входом', '')
    if 'статьей 17' in u: return ('учтено', 'nk/kpn/status.py astana_hub_participant; nk/prefs/hub.py hub_kpn (conforms)', '')
    if 'статьей 740' in u or 'статьей 741' in u or 'статьей 745' in u: return ('учтено', 'nk/prefs/hub.py, nk/prefs/invest.py', '')
    if 'статьей 343' in u: return ('учтено', 'nk/kpn/losses.py (убытки по ИС)', '')
    if 'подпунктом 6) статьи 536' in u: return ('вне волны', 'акцизы: исполнитель 2, пункт 8.3; в nk/prefs/sez.py excluded_from_sez признак excisable_assembly_art536_6 входом', 'влияет на состав участников СЭЗ')
    if 'статьями 470 и 471' in u or 'разделом 7' in u or 'статьи 479' in u or 'статьи 474' in u: return ('учтено', 'nk/nds/zero_rate.py, nk/nds/exempt_list.py, nk/nds/turnover.py (НДС первой волны)', '')
    if '474' in u or '479' in u: return ('учтено', 'nk/nds/exempt_list.py (освобождения НДС)', '')
    if '556' in u: return ('учтено', 'nk/social/sn.py (объект социального налога)', '')
    if '454' in u: return ('учтено', 'nk/nds/turnover.py (оборот по приобретению у нерезидента)', '')
    if '429' in u: return ('учтено', 'nk/ipn (уменьшение дохода работника у источника)', '')
    if 'разделом 15' in u: return ('вне волны', 'раздел 15 (нерезиденты): исполнитель 3, пункт 8.5', 'не влияет на расчёт nk/prefs')
    if 'статьей 756' in u or 'статьи 756' in u: return ('вне волны', 'ст. 756 (глава 86): пункт 8.8 (исполнитель 4); в nk/prefs/invest.py gas_onshore_kpn признак входом', 'ставится «учтено» после 8.8')
    return None
n = 0
for r in rows:
    if r['глава'] in CH and not r['статус']:
        x = rule(r)
        if x:
            r['статус'], r['где'], r['примечание'] = x; n += 1
with open(P, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(n, [ (r['статья'], r['упоминание']) for r in rows if r['глава'] in CH and not r['статус']])
