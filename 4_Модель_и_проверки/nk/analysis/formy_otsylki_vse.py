"""Пункт 11.31 (В3-10 п. 1): все формы ссылок приказа на НК, не только «пункт N статьи M Налогового кодекса»: «статьей N», «статьями N-M», «статьи N», «статье N»
с пометкой «Налогового кодекса» рядом (до 60 знаков после номера). Проверка 1: статья есть в sources/nk. Проверка 2 (предмет, эвристика): основы слов заголовка статьи
встречаются в 300 знаках перед ссылкой; ноль совпадений: кандидат на «статья не о том» (ручная сверка, не вывод). Выход: data/results/v3_formy_otsylki_vse.csv."""
import bisect
import csv
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
FORMS = ROOT / 'sources/forms/formy_nalogovoy_otchetnosti_rus.txt'
NK = ROOT / 'sources/nk'
REF = re.compile(r'(?<![а-яё])стать[а-яё]+\s+(?P<lst>\d+(?:-\d+)?(?:(?:\s*,\s*|\s+и\s+|\s*,\s*и\s+)\d+(?:-\d+)?)*)')
NUM = re.compile(r'\d+(?:-\d+)?')
OTHER = re.compile(r'Социальн|Закон|Кодекс[а-я]* Республики Казахстан об|Бюджетн|Таможенн|Гражданск|Предпринимательск')
STOP = {'налог', 'налога', 'налоги', 'статья', 'условия', 'порядок', 'общие', 'положения', 'особенности', 'отдельных', 'иные', 'иных', 'виды', 'видов'}


def title(a: str):
    f = NK / f'st_{int(a.split("-")[0]):04d}.txt'
    if not f.exists():
        return None
    return f.read_text(encoding='utf-8').splitlines()[0]


# В3-62 п. 4б: STOP сравнивается по основе (w[:5]), а не по целому слову, и дополнен общими основами, дающими совпадение почти всегда
# («налог» 491 место, «респу», «казах», «исчис», «опред», «орган», «предс», «строк», «отчет»): совпадение только по ним предмета не доказывает.
STOP_STEMS = {w[:5] for w in STOP} | {'респу', 'казах', 'исчис', 'опред', 'орган', 'предс', 'строк', 'отчет'}


def stems(s: str):
    return {w[:5] for w in re.findall(r'[а-яё]{5,}', s.lower())} - STOP_STEMS


def expand(a: str):
    """В3-17 п. 2: диапазон «274-282» даёт каждую статью (274, 275, ... 282); «63-1» остаётся одной."""
    if '-' in a:
        lo, hi = (int(x) for x in a.split('-'))
        if lo < hi <= lo + 100:
            return [str(i) for i in range(lo, hi + 1)]
    return [a]


# В3-58 п. 3: у статей с одинаковым заголовком («Ставки налога» 357/363/557/607 и др.) совпадение заголовка ничего не доказывает: сверяется раздел НК статьи
# (по оглавлению) с налогом формы (КПН: 100, 101, 110, 150; ИПН: 200, 220, 250, 270; НДС: 300). Исключения по норме: ст. 399 п. 1 (ст. 335 в ИПН), ст. 393 п. 2 (КПН-статьи для дохода ИП).
FORM_TAX = {'100': 5, '101': 5, '110': 5, '150': 5, '200': 6, '220': 6, '250': 6, '270': 6, '300': 7}
FORM_CODE = re.compile(r'(?<![\d.])(\d{3})\.\d{2}(?![\d])')


def sections():
    """статья -> номер раздела НК по оглавлению."""
    out, cur = {}, None
    for l in (NK / '_оглавление.md').read_text(encoding='utf-8').splitlines():
        m = re.match(r'## РАЗДЕЛ (\d+)', l)
        if m:
            cur = int(m.group(1))
            continue
        m = re.match(r'- ст\. (\d+(?:-\d+)?) ', l)
        if m and cur:
            out[m.group(1)] = cur
    return out


def dup_titles():
    """заголовки (без номера статьи), общие для двух и более статей."""
    import collections
    c = collections.Counter()
    for f in NK.glob('st_*.txt'):
        c[re.sub(r'^Статья\s+\S+\.\s*', '', f.read_text(encoding='utf-8').splitlines()[0]).strip().lower()] += 1
    return {k for k, v in c.items() if v > 1}


def run(path=ROOT / 'data/results/v3_formy_otsylki_vse.csv'):
    t = FORMS.read_text(encoding='utf-8')
    rows = []
    cm = list(FORM_CODE.finditer(t))
    starts, codes = [x.start() for x in cm], [x.group(1) for x in cm]
    for m in REF.finditer(t):
        tail = t[m.end():m.end() + 200].split('\n\n')[0]
        k = tail.find('Налогового кодекса')
        if k < 0 and 'НК' not in tail:
            continue
        if k >= 0 and OTHER.search(tail[:k]):
            continue
        ctx = t[max(0, m.start() - 300):m.start()]
        line = t.count('\n', 0, m.start()) + 1
        k = bisect.bisect_left(starts, m.start()) - 1
        form = codes[k] if k >= 0 else None
        for a in NUM.findall(m.group('lst')):
            for b in expand(a):
                rows.append(_row(b, ctx, line, form))
    return _save(rows, path)


_SEC, _DUP = None, None


# Ручные вердикты (В3-66 пп. 1, 2): автоматическая сверка по заголовку даёт «предмет совпал», но статья названа не та.
MANUAL = {
    (1780, '705'): 'ручной вердикт: статья не та, по международному договору о ставке налога на чистый доход ПУ ст. 713 п. 1 (ст. 705 п. 1 пп. 1) её исключает)',
    (1972, '705'): 'ручной вердикт: статья не та, ст. 713 п. 1 (ст. 705 п. 1 пп. 1) исключает ст. 713)',
    (2140, '705'): 'ручной вердикт: статья не та, ст. 713 п. 1 (ст. 705 п. 1 пп. 1) исключает ст. 713)',
    (2481, '302'): 'ручной вердикт: ст. 302 п. 1 пп. 1), 2) вычет недропользователя на финансирование науки и «Астана Хаб», к КИК не относится (ст. 335 п. 5 пп. 8), 9))',
    (2482, '302'): 'ручной вердикт: то же, ст. 302 п. 1 пп. 1), 2) не относится к КИК',
}


def _row(a, ctx, line, form=None):
    global _SEC, _DUP
    if _SEC is None:
        _SEC, _DUP = sections(), dup_titles()
    if True:
        ttl = title(a)
        if ttl is None:
            res = 'нет статьи'
        elif re.sub(r'^Статья\s+\S+\.\s*', '', ttl).strip().lower() in _DUP:
            # одинаковый заголовок у нескольких статей: по заголовку не судим, сверяем раздел НК с налогом формы
            ft, st = FORM_TAX.get(form or ''), _SEC.get(a)
            if ft is None or st is None:
                res = 'предмет совпал' if stems(ttl) & stems(ctx) else 'предмет не найден в контексте'   # форма вне перечня налогов: прежняя эвристика
            elif ft == st:
                res = 'предмет совпал (раздел налога)'
            elif a == '335' and ft == 6:
                res = 'исключение по норме: ст. 399 п. 1 (ст. 335 в ИПН)'
            elif ft == 6 and st == 5 and form == '220' and 'ставк' not in ttl.lower():   # ст. 393 п. 2 о порядке определения дохода ИП, ставок не касается
                res = 'проверить: исключение ст. 393 п. 2 (КПН-статьи для дохода ИП)'
            else:
                res = 'кандидат: статья другого налога (раздел %d), форма %s (раздел %d), проверить вручную' % (st, form, ft)
        else:
            res = 'предмет совпал' if stems(ttl) & stems(ctx) else 'предмет не найден в контексте'
        res = MANUAL.get((line, a), res)
        return {'строка_файла': line, 'статья': a, 'заголовок': (ttl or '')[:80], 'итог': res}


def _save(rows, path):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['строка_файла', 'статья', 'заголовок', 'итог'])
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    import collections
    r = run()
    print(len(r), collections.Counter(x['итог'] for x in r))
