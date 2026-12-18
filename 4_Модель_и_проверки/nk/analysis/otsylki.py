"""Пункт 11.1: парсер всех отсылок в НК, Социальном кодексе и законе об ОСМС и единый граф.
Выход: docs/v3/graf_otsylok.csv (откуда, куда, тип, акт). Только регулярные выражения по тексту sources/."""
import re
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
ACTS = {'НК': 'nk', 'СК': 'social', 'ОСМС': 'osms'}
ACT_NAME = {'НК': 'Налоговый кодекс 2025', 'СК': 'Социальный кодекс', 'ОСМС': 'Закон об ОСМС'}

NUM = r'\d+(?:-\d+)?\)?'
SEP = r'\s*(?:,|и|или|–|-|—|по)\s*'
_NL = rf'{NUM}(?:{SEP}{NUM})*'
NUMLIST = rf'{_NL}(?:\s*\([^()]{{0,90}}\),?\s*{_NL})?'
ORD = r'(?:перв\w+|втор\w+|трет\w+|четв[её]рт\w+|пят\w+|шест\w+|седьм\w+|восьм\w+|девят\w+|десят\w+|последн\w+|абзац\w*)'
LEVEL = re.compile(
    rf'(?P<lvl>подпункт\w*|пункт\w*|стат(?:ь\w+|ей)|глав\w+|раздел\w*|параграф\w*|част\w+|абзац\w*|п\.\s*п\.|пп\.|подп\.|ст\.|п\.|гл\.)\s*'
    rf'(?:(?P<w>{ORD})|(?P<nums>{NUMLIST}))', re.I)
SELF = re.compile(r'настоящ\w+\s+(?P<lvl>стат(?:ь\w+|ей)|пункт\w*|подпункт\w*|глав\w+|раздел\w*|параграф\w*|част\w+|подраздел\w*)', re.I)
CODEX = re.compile(r'настоящ\w+\s+(?:Кодекс\w*|Закон\w*)', re.I)
BARE = re.compile(r'(?:установлен\w*|предусмотрен\w*|определен\w*)\s+(?P<n>\d+(?:-\d+)?)\s+(?P<act>Налогов\w+\s+кодекс\w*|Социальн\w+\s+кодекс\w*)', re.I)   # Б3-4: «установлены 720 Налогового кодекса» (пропущено слово «статьей»)
LEGISL = re.compile(r'законодательств\w+\s+Республики\s+Казахстан\s+(?:о|об|в\s+области|по)\s+[^,.;:()]{3,70}', re.I)
ACT_AFTER = [
    (re.compile(r'^\W{0,3}(?:настоящ\w+\s+Кодекс\w*)', re.I), 'host_code'),
    (re.compile(r'^\W{0,3}Социальн\w+\s+кодекс\w*', re.I), 'СК'),
    (re.compile(r'^\W{0,3}Налогов\w+\s+кодекс\w*', re.I), 'НК'),
    (re.compile(r'^\W{0,3}Кодекс\w*\s+Республики\s+Казахстан\s+[«"](?P<n>[^»"]{3,80})', re.I), 'named'),
    (re.compile(r'^\W{0,3}Закон\w*\s+Республики\s+Казахстан\s+[«"](?P<n>[^»"]{3,80})', re.I), 'named'),
    (re.compile(r'^\W{0,3}Конституционн\w+\s+закон\w*\s+Республики\s+Казахстан\s+[«"](?P<n>[^»"]{3,80})', re.I), 'named'),   # Б3-2 п. 3: ст. 387 п. 4 «статьи 6 Конституционного закона ...»
    (re.compile(r'^\W{0,3}(?:Кодекс|Закон)\w*\s+(?:Республики\s+Казахстан|РК)\s+(?:от\s+[^«"]{5,70}?)?[«"](?P<n>[^»"]{3,80})', re.I), 'named'),
    (re.compile(r'^\W{0,3}Закон\w*\s+РК\s+от\s+(?P<n>[^,;)]{5,60})', re.I), 'named'),
    (re.compile(r'^\W{0,3}настоящ\w+\s+Закон\w*', re.I), 'host_law'),
    (re.compile(r'^\W{0,3}(?P<n>(?:(?!Налогов|Социальн|настоящ)[А-Яа-я-]+(?:ого|его)\s+){1,2}кодекс\w*)', re.I), 'named'),
]
# Б3-6: редакционные примечания Әділет («Статья 17 действует до ... в соответствии с п.п. 3) п.2 ст.848», «ст.835», «Подпункт 53) вводится в действие ... в соответствии со ст. 263»)
# не нормы кодекса и в граф не входят; ссылки ст. 848 п. 3 на прежний Налоговый кодекс 2017 года ведут в иной акт.
NOTE_DATES = re.compile(r'(?<![А-Яа-я])ст\.\d|^(?:Статья|Пункт|Подпункт|Часть|Абзац|Глава|Параграф)\s+[\d-]+\)?(?:\s*[,и]\s*[\d-]+\)?)*\s+(?:действует|вводится|в\s+редакции|утрачивает|признан\w*)', re.I)   # примечания о сроке действия и вводе в действие (Б3-9: таблица nk/analysis/tekst.py::notes_table)
NOTE = re.compile(r'(?<![А-Яа-я])ст\.\d|^(?:Статья|Пункт|Подпункт|Часть|Абзац|Глава|Параграф)\s+[\d-]+\)?(?:\s*[,и]\s*[\d-]+\)?)*\s+(?:действует|вводится|в\s+редакции|утрачивает|признан\w*)'
                  # Б3-10: редакционные примечания Әділет: «Сноска. ...», «Статью N предусматривается исключить Законом РК от ...», «В статью N предусматриваются изменения ...»,
                  # «Пункт N предусматривается дополнить ...», «Абзац пятый подпункт N) предусматривается в редакции ...», «Подпункт N) с 01.01.2028 действует в редакции ...»
                  r'|^(?:Сноска|Ескерту)\.'
                  r'|^(?:В\s+)?(?:Статью|Статья|Статьи|Пункт\w*|Подпункт\w*|Част\w+|Абзац\w*|Заголовок|Параграф\w*|Главу|Глава)\b(?:\d{2}\.\d{2}\.\d{4}|[^.;:]){0,80}?\b(?:предусматрива\w+|с\s+изменени\w+|в\s+редакции|дополнить|исключить)', re.I)
OLD_ACT = re.compile(r'^\d+\)\s+(?:Кодекс|Закон)\w*\s+Республики\s+Казахстан\s+от\s+\d', re.I)
ORDMAP = {'перв': 1, 'втор': 2, 'трет': 3, 'четв': 4, 'пят': 5, 'шест': 6, 'седьм': 7, 'восьм': 8, 'девят': 9, 'десят': 10}


def _kind(lvl):
    l = lvl.lower().replace(' ', '')
    if l in ('п.п.', 'пп.', 'подп.'):
        return 'пп'
    if l == 'п.':
        return 'п'
    if l == 'ст.':
        return 'ст'
    if l == 'гл.':
        return 'гл'
    for k, v in (('подпункт', 'пп'), ('пункт', 'п'), ('стат', 'ст'), ('глав', 'гл'), ('раздел', 'раздел'), ('параграф', 'параграф'),
                 ('част', 'часть'), ('абзац', 'абзац')):
        if l.startswith(k):
            return v
    return l


def expand(nums):
    """'2)-9)' -> ['2)', '3)', ...; '222-224' -> диапазон; '28-1' остаётся номером статьи с дефисом (если не диапазон)."""
    items = re.findall(NUM, nums)
    seps = re.split(NUM, nums)[1:-1]
    out = []
    i = 0
    while i < len(items):
        a = items[i]
        if i + 1 < len(items) and re.fullmatch(r'\s*(?:–|-|—|по)\s*', seps[i]) and a.rstrip(')').isdigit() and items[i + 1].rstrip(')').isdigit():
            lo, hi = int(a.rstrip(')')), int(items[i + 1].rstrip(')'))
            if 0 < hi - lo < 60:
                br = ')' if a.endswith(')') else ''
                out += [f'{k}{br}' for k in range(lo, hi + 1)]
                i += 2
                continue
        m = re.fullmatch(r'(\d+)-(\d+)', a)
        if m and 0 < int(m[2]) - int(m[1]) < 60:  # «222-224»: диапазон (суффикс статьи вроде 351-1 всегда меньше основы)
            out += [str(k) for k in range(int(m[1]), int(m[2]) + 1)]
        else:
            out.append(a)
        i += 1
    return out


def load_articles():
    """{act: {номер_статьи: [строки]}}"""
    arts = {}
    for act, d in ACTS.items():
        arts[act] = {}
        for f in sorted((ROOT / 'sources' / d).glob('st_*.txt')):
            lines = f.read_text(encoding='utf-8').splitlines()
            if not lines:
                continue
            m = re.match(r'Статья\s+(\d+(?:-\d+)?)\.', lines[0])
            num = m.group(1) if m else f.stem[3:].lstrip('0').replace('_', '-')
            arts[act][num] = lines
    return arts


def _find_act(tail, host):
    for rx, kind in ACT_AFTER:
        m = rx.match(tail)
        if m:
            if kind == 'host_code':
                return host, 'настоящего Кодекса' if host != 'ОСМС' else 'настоящего Закона', True
            if kind == 'host_law':
                return host, 'настоящего Закона', True
            if kind in ('СК', 'НК'):
                return kind, ACT_NAME[kind], True
            return 'иной', m.group('n').strip(), True
    return host, '', False


RANK = {'пп': 0, 'абзац': 0, 'часть': 1, 'п': 2, 'ст': 3, 'гл': 4, 'раздел': 5, 'параграф': 5}


def _chains(line):
    """Цепочки уровней: ... подпункт, часть, пункт, статья. Новая цепочка начинается, когда уровень не растёт."""
    spans = [(m.start(), m.end(), m) for m in LEVEL.finditer(line)]
    chains, cur = [], []
    for s, e, m in spans:
        k = _kind(m.group('lvl'))
        prev = _kind(cur[-1][2].group('lvl')) if cur else None
        if cur and re.fullmatch(r'[\s,;]*(?:\([^()]{0,90}\)[\s,;]*)?(?:и\s+|или\s+|в\s+)?', line[cur[-1][1]:s]) and (RANK.get(k, 9) > RANK.get(prev, 9) or (k == 'часть' and prev != 'ст')):
            cur.append((s, e, m))
        else:
            if cur:
                chains.append(cur)
            cur = [(s, e, m)]
    if cur:
        chains.append(cur)
    return chains


def _targets(ch):
    tgt = {'ст': [], 'п': [], 'пп': [], 'гл': [], 'раздел': [], 'параграф': [], 'часть': [], 'абзац': []}
    for s, e, m in ch:
        k = _kind(m.group('lvl'))
        if m.group('w'):
            w = m.group('w').lower()
            v = [str(ORDMAP.get(w[:4], w))]
            if k not in ('часть', 'абзац'):
                continue
        else:
            v = expand(m.group('nums'))
        if k == 'ст':
            v = [x for x in v if not x.endswith(')')]
            if not v:
                continue
        tgt[k] += v
    return tgt


def parse_line(host, art, p, pp, line):
    rows = []
    chains = _chains(line)
    info = []
    for ch in chains:
        tgt = _targets(ch)
        end = ch[-1][1]
        tail = line[end:end + 140]
        m_self = SELF.match(tail.lstrip(' ,'))
        act, act_text, explicit = _find_act(tail, host)
        info.append(dict(ch=ch, tgt=tgt, end=end, self=bool(m_self), act=act, act_text=act_text, explicit=explicit))
    # цепочка без статьи («подпункт 19) пункта 1 и подпункт 16) пункта 2 статьи 238») берёт статью и акт следующей
    for i in range(len(info) - 2, -1, -1):
        c, n = info[i], info[i + 1]
        if (not c['self'] and not c['explicit'] and n['explicit']
                and re.fullmatch(r'[\s,;]*(?:\([^()]{0,90}\)[\s,;]*)?(?:и|или|в)?\s*', line[c['end']:n['ch'][0][0]])):
            if not c['tgt']['ст'] and n['tgt']['ст']:
                c['tgt'] = dict(c['tgt'], ст=list(n['tgt']['ст']))
            c['act'], c['act_text'], c['explicit'] = n['act'], n['act_text'], n['explicit']
        elif (not c['tgt']['ст'] and not c['self'] and n['tgt']['ст']
                and re.fullmatch(r'[\s,;]*(?:\([^()]{0,90}\)[\s,;]*)?(?:и|или|в)?\s*', line[c['end']:n['ch'][0][0]])):
            c['tgt'] = dict(c['tgt'], ст=list(n['tgt']['ст']))
            c['act'], c['act_text'], c['explicit'] = n['act'], n['act_text'], n['explicit']
    for c in info:
        ch, tgt, end = c['ch'], c['tgt'], c['end']
        if not any(tgt.values()):
            continue
        arts_t = tgt['ст'] or [art]
        typ = 'статья' if tgt['ст'] else 'внутри статьи'
        for a in arts_t:
            for pv in (tgt['п'] or ['']):
                for ppv in (tgt['пп'] or ['']):
                    rows.append(dict(акт_откуда=host, статья_откуда=art, пункт_откуда=p, подпункт_откуда=pp,
                                     тип=typ, акт_куда=c['act'], статья_куда=a, пункт_куда=pv, подпункт_куда=ppv,
                                     часть_куда=','.join(tgt['часть']), глава_куда=','.join(tgt['гл']),
                                     раздел_куда=','.join(tgt['раздел'] + tgt['параграф']),
                                     акт_явно=int(c['explicit']), название_акта=c['act_text'],
                                     цитата=line[ch[0][0]:min(len(line), end + 60)].strip()[:200]))
    for m in LEGISL.finditer(line):
        rows.append(dict(акт_откуда=host, статья_откуда=art, пункт_откуда=p, подпункт_откуда=pp, тип='законодательство',
                         акт_куда='иной', статья_куда='', пункт_куда='', подпункт_куда='', часть_куда='', глава_куда='', раздел_куда='',
                         акт_явно=1, название_акта=m.group(0)[:120], цитата=m.group(0)[:200]))
    for m in BARE.finditer(line):
        rows.append(dict(акт_откуда=host, статья_откуда=art, пункт_откуда=p, подпункт_откуда=pp, тип='статья',
                         акт_куда='НК' if m.group('act').lower().startswith('налог') else 'СК', статья_куда=m.group('n'), пункт_куда='', подпункт_куда='',
                         часть_куда='', глава_куда='', раздел_куда='', акт_явно=1, название_акта=m.group('act')[:60],
                         цитата=line[max(0, m.start() - 20):m.end() + 40].strip()[:200]))
    return rows


def parse_all():
    arts = load_articles()
    rows = []
    for host, d in arts.items():
        for art, lines in d.items():
            p = pp = ''
            for ln in lines[1:]:
                if re.match(r'(?:Параграф|Глава|Раздел|Подраздел)\s+\d', ln):
                    continue
                m = re.match(r'(\d+(?:-\d+)?)\.\s', ln)
                if m:
                    p, pp = m.group(1), ''
                else:
                    m2 = re.match(r'(\d+(?:-\d+)?)\)\s', ln)
                    if m2:
                        pp = m2.group(1) + ')'
                if NOTE.search(ln):
                    continue
                new = parse_line(host, art, p, pp, ln)
                if host == 'НК' and art == '848' and OLD_ACT.match(ln):
                    for r in new:
                        if not r['акт_явно']:
                            r['акт_куда'] = 'иной'
                rows += new
    df = pd.DataFrame(rows)
    # сверка существования цели статьи (только для актов с текстом в sources)
    def exists(r):
        if r['тип'] == 'законодательство' or r['акт_куда'] not in arts:
            return ''
        return int(r['статья_куда'] in arts[r['акт_куда']])
    df['статья_цели_есть'] = df.apply(exists, axis=1)
    return df


def run():
    df = parse_all()
    out = ROOT / 'docs/v3/graf_otsylok.csv'
    df.to_csv(out, index=False)
    return df


if __name__ == '__main__':
    d = run()
    print(len(d)); print(d.groupby(['акт_откуда', 'тип']).size()); print(d['статья_цели_есть'].value_counts())
