"""Пункт 11.42в: проверка существования ссылок на НК в тексте приказа МФ РК № 695 (формы налоговой отчётности).
Для каждой ссылки «подпункт K) пункта N статьи M Налогового кодекса» проверяется: есть ли файл ст. M, пункт N (строка «N. ...» в статье, у статьи без нумерации
допустим только п. 1), подпункт K) внутри пункта N. Выход: data/results/v3_formy_otsylki.csv (строка формы, ссылка, найдено или нет)."""
import csv
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
FORMS = ROOT / 'sources/forms/formy_nalogovoy_otchetnosti_rus.txt'
NK = ROOT / 'sources/nk'
REF = re.compile(r'(?:(?:подпункт\w*|пп\.)\s*(?P<pp>\d+(?:-\d+)?)\)\s*)?(?:пункт\w*|п\.)\s*(?P<p>\d+(?:-\d+)?)\s+стать\w+\s+(?P<a>\d+(?:-\d+)?)\s+Налогового\s+кодекса')
# В3-87 п. 2 (В3-18 п. 6): перечни «пунктами N и M статьи A», «подпунктами N), M) пункта P статьи A», «подпунктом N) статьи A» (без пункта)
ITEM = r'\d+(?:-\d+)?\)?'
SEP = r'(?:\s*,\s*и\s+|\s*,\s*|\s+и\s+)'
REF_LIST = re.compile(rf'(?P<kind>подпункт\w*|пункт\w*)\s+(?P<lst>{ITEM}(?:{SEP}{ITEM})+)\s+(?:пункта\s+(?P<p>\d+(?:-\d+)?)\s+)?стать\w+\s+(?P<a>\d+(?:-\d+)?)\s+Налогового\s+кодекса')
REF_PP_ONLY = re.compile(r'подпункт\w*\s+(?P<pp>\d+)\)\s+стать\w+\s+(?P<a>\d+(?:-\d+)?)\s+Налогового\s+кодекса')


def _article(num: str):
    n = num.split('-')[0]
    f = NK / f'st_{int(n):04d}.txt'
    return f.read_text(encoding='utf-8').splitlines() if f.exists() else None


def check(p: str, pp: str | None, a: str) -> str:
    m = re.fullmatch(r'(\d+)-(\d+)', p)
    if m and int(m.group(1)) < int(m.group(2)) and int(m.group(2)) - int(m.group(1)) <= 5 and not pp:
        # диапазон «пунктами 1-3»: каждый пункт диапазона должен быть в статье
        res = {check(str(k), None, a) for k in range(int(m.group(1)), int(m.group(2)) + 1)}
        return 'есть' if res == {'есть'} else sorted(res - {'есть'})[0]
    lines = _article(a)
    if lines is None:
        return 'нет статьи'
    starts = [i for i, ln in enumerate(lines) if re.match(rf'{re.escape(p)}\.\s', ln)]
    if not starts:
        has_numbered = any(re.match(r'\d+(?:-\d+)?\.\s', ln) for ln in lines[1:])
        if p == '1' and not has_numbered:
            blk = lines[1:]
        else:
            return 'нет пункта'
    else:
        i = starts[0]
        j = next((k for k in range(i + 1, len(lines)) if re.match(r'\d+(?:-\d+)?\.\s', lines[k])), len(lines))
        blk = lines[i:j]
    if pp is None:
        return 'есть'
    return 'есть' if any(re.match(rf'{re.escape(pp)}\)', ln) for ln in blk) else 'нет подпункта'


def check_pp_anywhere(pp: str, a: str) -> str:
    """Подпункт N) без указания пункта: есть ли в статье строка «N) ...» в любом пункте."""
    lines = _article(a)
    if lines is None:
        return 'нет статьи'
    return 'есть' if any(re.match(rf'{re.escape(pp)}\)', ln) for ln in lines) else 'нет подпункта'


def list_refs(ln: str):
    """Разворачивает перечни в одиночные проверки: (ссылка, пункт, подпункт, статья)."""
    for m in REF_LIST.finditer(ln):
        items = re.findall(r'\d+(?:-\d+)?\)?', m.group('lst'))
        for it in items:
            if m.group('kind').startswith('подпункт') or it.endswith(')'):
                yield m.group(0), m.group('p'), it.rstrip(')'), m.group('a')
            else:
                yield m.group(0), it, None, m.group('a')
    for m in REF_PP_ONLY.finditer(ln):
        yield m.group(0), None, m.group('pp'), m.group('a')


# В3-88 п. 2: ссылки «пункт N статьи A» без слов «Налогового кодекса» сразу после номера (пары, перечни пунктов,
# слитное «1статьи», «НК», «части первой статьи 536»). Разбираются все такие места строки.
X_PP_P = re.compile(r'подпункт\w*\s+(?P<pp>\d+)\)\s+пункта\s+(?P<p>\d+)\s*стать\w+\s+(?P<a>\d+(?:-\d+)?)')
X_P = re.compile(r'пункт(?:ом|у|ами)\s+(?P<p>\d+)\s*стать\w+\s+(?P<a>\d+(?:-\d+)?)(?P<rest>\s+и\s+(?P<a2>\d+)\b(?!\)))?')
X_PS = re.compile(r'пунктами\s+(?P<p1>\d+)\s+и\s+(?P<p2>\d+)\s+стать\w+\s+(?P<a>\d+(?:-\d+)?)')
X_PP_PART = re.compile(r'подпункт\w*\s+(?P<pp>\d+)\)\s+части\s+первой\s+стать\w+\s+(?P<a>\d+(?:-\d+)?)')


def extra_refs(ln: str):
    """(ссылка, пункт, подпункт, статья) для мест, которые не берут REF и REF_LIST."""
    for m in X_PP_P.finditer(ln):
        yield m.group(0), m.group('p'), m.group('pp'), m.group('a')
    for m in X_P.finditer(ln):
        yield m.group(0), m.group('p'), None, m.group('a')
        if m.group('a2'):
            yield m.group(0), m.group('p'), None, m.group('a2')
    for m in X_PS.finditer(ln):
        for k in ('p1', 'p2'):
            yield m.group(0), m.group(k), None, m.group('a')
    for m in X_PP_PART.finditer(ln):
        yield m.group(0), None, m.group('pp'), m.group('a')


def run(path=ROOT / 'data/results/v3_formy_otsylki.csv'):
    rows = []
    for no, ln in enumerate(FORMS.read_text(encoding='utf-8').splitlines(), 1):
        for m in REF.finditer(ln):
            rows.append({'строка_файла': no, 'ссылка': m.group(0), 'итог': check(m.group('p'), m.group('pp'), m.group('a'))})
        for ref, p, pp, a in list_refs(ln):
            res = check_pp_anywhere(pp, a) if p is None else check(p, pp, a)
            rows.append({'строка_файла': no, 'ссылка': f'{ref} [{"п. " + p if p else ""}{" пп. " + pp if pp else ""}]', 'итог': res})
        # дубли с разбором выше: ключ (пункт, подпункт, статья) в строке
        done = {(m.group('p'), m.group('pp'), m.group('a')) for m in REF.finditer(ln)}
        done |= {(p, pp, a) for _, p, pp, a in list_refs(ln)}
        if 'Налогового кодекса' in ln or re.search(r'\bНК\b', ln):   # иначе ссылка может вести на другой акт
            for ref, p, pp, a in extra_refs(ln):
                if (p, pp, a) in done:
                    continue
                done.add((p, pp, a))
                res = check_pp_anywhere(pp, a) if p is None else check(p, pp, a)
                rows.append({'строка_файла': no, 'ссылка': f'{ref} [{"п. " + p if p else ""}{" пп. " + pp if pp else ""} ст. {a}]', 'итог': res})
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['строка_файла', 'ссылка', 'итог'])
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    r = run()
    bad = [x for x in r if x['итог'] != 'есть']
    print(len(r), 'ссылок,', len(bad), 'не найдено')
    for x in bad:
        print(x['строка_файла'], x['итог'], x['ссылка'])
