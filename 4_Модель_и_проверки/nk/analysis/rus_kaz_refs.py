"""Б3-14: построчная сверка номеров отсылок «статья, пункт, подпункт» в русском и казахском текстах (СК и НК).
В каждой статье собираются номера, названные как статья, пункт, подпункт, часть, абзац (рус: «подпункте 4) части первой статьи 243», перечни «подпунктах 2), 8), 9) и 10)»;
каз: «243-бабы», «4) тармақшасында», «9-тармағында», перечни слева от слова). Сравниваются мультимножества номеров по категориям; номер самой статьи и сноски (СК «263», НК «848») убираются.
Видит расхождения, которые счёт только номеров статей (compare_refs) пропускает: другой подпункт или пункт при том же номере статьи."""
import re
from collections import Counter
from nk.analysis.rus_kaz import SRC, split_articles

_N = r'\d+(?:-\d+)?\)?'
RU_KEY = re.compile(r'(?<![А-Яа-яЁё])(подпункт\w*|пункт\w*|стат(?:ья|ьи|ье|ьей|ью|ьями|ьям|ьях|ей)|част\w*|абзац\w*)\s+(' + _N + r')')
RU_TAIL = re.compile(r'\s*(?:,|и|или|–|-)\s*(' + _N + r')(?![\d]|\s*(?:%|процент))')
KZ_KEY = re.compile(r'(' + _N + r')[-\s]*(ба[пб]\w*|тармақш\w*|тармағ\w*|тармақ\w*|бөлік\w*|абзац\w*)')
KZ_HEAD = re.compile(r'(?:,|және|немесе|–|-)\s*$')
KZ_PREV = re.compile(r'(' + _N + r')\s*$')
_CAT = {'под': 'пп', 'пун': 'п', 'ста': 'ст', 'час': 'ч', 'абз': 'абз'}


def _cat_ru(w):
    return _CAT[w[:3]]


def _cat_kz(w):
    if w.startswith(('бап', 'баб')):
        return 'ст'
    if w.startswith('тармақш'):
        return 'пп'
    if w.startswith('тарм'):
        return 'п'
    return 'ч' if w.startswith('бөл') else 'абз'


def refs_ru(text):
    out = Counter()
    for m in RU_KEY.finditer(text):
        c = _cat_ru(m.group(1))
        out[(c, m.group(2))] += 1
        pos = m.end()
        while True:
            t = RU_TAIL.match(text, pos)
            if not t:
                break
            out[(c, t.group(1))] += 1
            pos = t.end()
    return out


def refs_kz(text):
    out = Counter()
    for m in KZ_KEY.finditer(text):
        c = _cat_kz(m.group(2))
        out[(c, m.group(1))] += 1
        pos = m.start()
        while True:
            lo = max(0, pos - 12)
            h = KZ_HEAD.search(text[lo:pos])
            if not h:
                break
            cut = lo + h.start()
            pv = KZ_PREV.search(text[max(0, cut - 12):cut])
            if not pv:
                break
            out[(c, pv.group(1))] += 1
            pos = max(0, cut - 12) + pv.start()
    return out


MARK = re.compile(r'^(?:Примечание\s+ИЗПИ!|ЗҚАИ-ның\s+ескертпесі!)\s*$')
SNOSKA = re.compile(r'^(?:Сноска|Ескерту)\.')


def strip_notes(text):
    """Убирает редакционные примечания Әділет: строку-маркер «Примечание ИЗПИ!» / «ЗҚАИ-ның ескертпесі!» с следующей строкой и строки «Сноска.» / «Ескерту.»"""
    out, skip = [], False
    for ln in text.splitlines():
        if skip:
            skip = False
            continue
        if MARK.match(ln.strip()):
            skip = True
            continue
        if SNOSKA.match(ln.strip()):
            continue
        out.append(ln)
    return '\n'.join(out)


def compare(ru_file, kz_file, note_art):
    ru = split_articles(SRC / ru_file, False)
    kz = split_articles(SRC / kz_file, True)
    keys = sorted(set(ru) & set(kz), key=lambda x: [int(p) for p in x.split('-')])
    rows = []
    for i, k in enumerate(keys):
        a, b = refs_ru(strip_notes(ru[k])), refs_kz(strip_notes(kz[k]))
        nxt = keys[i + 1] if i + 1 < len(keys) else k
        for x in (k, nxt, note_art):
            for c in list(a):
                if c == ('ст', x):
                    del a[c]
            for c in list(b):
                if c == ('ст', x):
                    del b[c]
        # общий номер без категории: перестановка категории между языками («подпункт 4)» против «4) тармақша») не считается, пока сходится мультимножество номеров
        na, nb = Counter(n for (_, n) in a.elements()), Counter(n for (_, n) in b.elements())
        if na != nb:
            rows.append((k, sorted((na - nb).elements()), sorted((nb - na).elements())))
    return rows


if __name__ == '__main__':
    for rf, kf, na in (('social_rus.txt', 'social_kaz.txt', '263'), ('nk2025_rus.txt', 'nk2025_kaz.txt', '848')):
        rows = compare(rf, kf, na)
        print(rf, len(rows))
        for r in rows[:80]:
            print(r)


def _balance(text):
    t = strip_notes(text)
    t = re.sub(r'(?:^|(?<=[\s,(]))\d+(?:-\d+)?\)', '', t, flags=re.M)
    t = re.sub(r'(?:^|(?<=[\s,(]))[а-яәғқңөұүһіa-z]\)', '', t, flags=re.M)
    return (t.count('(') - t.count(')'), t.count('«') - t.count('»'), t.count('"') % 2)


def brackets_diff(ru_file, kz_file):
    """Б3-3, сверка казахского текста: статьи, где скобки и кавычки не сходятся в казахском и сходятся в русском (и наоборот). Возвращает (статья, баланс рус, баланс каз)."""
    ru = split_articles(SRC / ru_file, False)
    kz = split_articles(SRC / kz_file, True)
    rows = []
    for k in sorted(set(ru) & set(kz), key=lambda x: [int(p) for p in x.split('-')]):
        a, b = _balance(ru[k]), _balance(kz[k])
        if a != b:
            rows.append((k, a, b))
    return rows
