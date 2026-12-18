"""В3-14: таблица «кандидат (строка файла форм, статья) -> вердикт» по отсылкам форм, у которых предмет статьи не найден в контексте.
Вердикт «в находке Н3.7-N» ставится, если номер строки файла форм назван в находке Н3.7-N (docs/v3/nahodki.md) и статья названа рядом (ст. N или «статьи N»);
остальные помечены «не разобрано» (список работы, не вывод: эвристика даёт ложные срабатывания). Результат data/results/v3_formy_verdikty.csv."""
import csv
import re
from pathlib import Path
from nk.analysis import formy_otsylki_vse as f

ROOT = Path(__file__).resolve().parents[2]


def findings():
    txt = (ROOT / 'docs/v3/nahodki.md').read_text(encoding='utf-8')
    return {m.group(1): p for p in re.split(r'(?m)^## ', txt) if (m := re.match(r'(Н3\.7-\d+)', p))}


# вердикты ручной сверки (запуск 9 исполнителя 7, 06.12.2026): статья по заголовку и тексту пункта подходит к контексту строки приказа, слова заголовка с контекстом не совпали.
# Вердикт «верно» ставится по номеру статьи для всех её мест в списке кандидатов; места, где ручная сверка по пункту показала ошибку (например, строка 1386, «пунктами 2 и 3 статьи 339»: п. 3 нет),
# имеют приоритет: они названы в находке Н3.7-N, и вердикт «в находке» ставится раньше «верно» (ветка hit). Сверка шла по каждому месту, а не только по статье.
OK = set('21 50 92 112 113 114 115 116 117 240 246 250 257 258 275 276 277 279 280 282 283 289 293 294 296 302 303 304 306 315 319 320 323 324 329 332 339 341 345 346 355 357 359 363 392 393 404 414 423 481 490 505 538 557 571 596 601 617 625 636 639 640 696 709 715 724 729 731 752 753 757 759 765 770 776 777 786 789 791 797 807 812 818 820 252 555 556 562 778 781 811'.split())
SPECIAL = {'722': 'в находке Н3.7-14 (форма 200.04 п. 28 «по контрактам» ссылается на ст. 722 п. 1 вместо ст. 755 п. 1; Н3.7-29 снята и объединена с Н3.7-14, В3-25)'}


# В3-62 п. 4, 4б: места, где по общей основе (до исправления STOP) значилось «предмет совпал», а ручная сверка аудитора 3 (запуск 11) нашла ошибку формы или приказа.
ERR_62 = {
    '566': 'пропущен номер пункта (Н3.7-13): «в пункте статьи 329»',
}


ERR_ART = {'329'}

# В3-79: строки, названные в абзаце «к Н3.7-13» только как верные отсылки (не дефекты)
VERNO_L = {('4', '115'), ('305', '280'), ('3499', '280'), ('842', '114'), ('843', '114')}


def _old_match(r, L):
    """Место, которое при прежнем STOP (по целому слову) считалось «предмет совпал»: основы заголовка и контекста совпадали, но только общие."""
    return (L, r['статья']) in _OLD_CACHE.setdefault('lines', _old_lines())


_OLD_CACHE = {}


def _old_lines():
    import re as _re
    old_stems = lambda s: {w[:5] for w in _re.findall(r'[а-яё]{5,}', s.lower()) if w not in f.STOP}
    t = f.FORMS.read_text(encoding='utf-8')
    out = {}
    for m in f.REF.finditer(t):
        tail = t[m.end():m.end() + 200].split('\n\n')[0]
        k = tail.find('Налогового кодекса')
        if (k < 0 and 'НК' not in tail) or (k >= 0 and f.OTHER.search(tail[:k])):
            continue
        ctx = t[max(0, m.start() - 300):m.start()]
        line = t.count('\n', 0, m.start()) + 1
        for a in f.NUM.findall(m.group('lst')):
            for b in f.expand(a):
                ttl = f.title(b)
                if ttl and old_stems(ttl) & old_stems(ctx):
                    out[(str(line), b)] = 1
    return out


def _art_in(text, a):
    """Статья названа в находке одна или внутри диапазона «644-679»."""
    n = int(a.split('-')[0])
    if re.search(r'(?<![\d-])' + re.escape(a) + r'(?![\d-])', text):
        return True
    return any(int(x) <= n <= int(y) for x, y in re.findall(r'(?<![\d.])(\d{3})-(\d{3})(?![\d.])', text))


def _lines(text):
    """Номера строк файла форм, названные в тексте находки: одиночные и диапазоны «3320-3323»."""
    out = set()
    for a, b in re.findall(r'(?<![\d.])(\d{2,5})(?:\s*-\s*(\d{2,5}))?(?![\d.])', text):
        lo = int(a)
        hi = int(b) if b else lo
        if hi >= lo and hi - lo <= 40:
            out.update(range(lo, hi + 1))
    return out


def run(path=ROOT / 'data/results/v3_formy_verdikty.csv'):
    fin = findings()
    out = []
    for r in f.run(ROOT / 'data/results/v3_formy_otsylki_vse.csv'):
        if r['итог'].startswith(('предмет совпал', 'исключение по норме')):
            continue
        L, A = str(r['строка_файла']), r['статья']
        hit = [k for k, v in fin.items() if int(L) in _lines(v) and _art_in(v, A)]
        base = A.split('-')[0]
        if r['итог'].startswith('ручной вердикт'):
            ver = 'в находке Н3.7-13 (дополнение В3-66): ' + r['итог'][len('ручной вердикт: '):]
        elif L in ERR_62 and A in ERR_ART:
            ver = ERR_62[L]
        elif (L, A) in VERNO_L:
            ver = 'верно (сверено вручную, В3-79)'
        elif hit:
            ver = 'в находке ' + ', '.join(hit)
        elif L == '999' and A == '320':
            ver = 'в находке Н3.7-27 (дополнение В3-76: код 1092 в форме 101.04 «по 31 декабря 2012 года включительно», ст. 320 п. 4 ч. 1 «после 31 декабря 2012 года»: условие по дате обратное)'
        elif L == '4607' and 644 <= int(base) <= 679:
            ver = 'в находке Н3.7-22 (диапазон 644-679, код 1040: статьи о платах и сборах вместо доходов нерезидента)'
        elif base in SPECIAL:
            ver = SPECIAL[base]
        elif base in OK:
            ver = 'верно (сверено вручную)'
        elif r['итог'] == 'предмет не найден в контексте' and _old_match(r, L):
            ver = 'верно (просмотрено аудитором 3, запуск 11: общие только основы «налог», «респу» и т. п., предмет совпадает по тексту статьи)'
        else:
            ver = 'не разобрано'
        out.append({**r, 'вердикт': ver})
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['строка_файла', 'статья', 'заголовок', 'итог', 'вердикт'])
        w.writeheader()
        w.writerows(out)
    return out


if __name__ == '__main__':
    import collections
    o = run()
    print(len(o), collections.Counter(x['вердикт'].split(' ')[0] for x in o))
