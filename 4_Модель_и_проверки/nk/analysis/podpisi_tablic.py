"""Б3-26 (11.4): построчная сверка подписей строк таблиц НК в русском и казахском текстах: границы, «включительно / қоса алғанда», «до / дейін», «свыше / жоғары, астам, асатын».
Подпись строки: короткая строка текста, за которой следует строка из одного числа (значение ячейки). Сверяются пары (подпись, значение) по порядку внутри статьи."""
import re
import pathlib
import pandas as pd
from nk.analysis import rus_kaz as R

ROOT = pathlib.Path(__file__).resolve().parents[2]
NUM = re.compile(r'\d+(?:[  ]\d{3})*(?:,\d+)?')
VAL = re.compile(r'^[\d\s,.]+%?$')
RU_UP = re.compile(r'\bдо\b', re.I); RU_LOW = re.compile(r'\bсвыше\b|\bболее\b|\bвыше\b|\bбольше\b|превышающ', re.I); RU_INC = re.compile(r'включительно', re.I)
KZ_UP = re.compile(r'дейін|дейiн', re.I); KZ_LOW = re.compile(r'жоғары|астам|асатын|артық|көп', re.I); KZ_INC = re.compile(r'(?<!жылын )қоса\s+алған', re.I)   # «шығарылған жылын қоса алғанда» = «включая год выпуска», границу не включает


def norm_i(s):
    return s.replace('i', 'і').replace('І', 'і')


def nums(s):
    return [x.replace(' ', '').replace(' ', '') for x in NUM.findall(s)]


def rows(text, kz):
    """[(подпись, значение)] для строк с границами (в подписи есть число и слово границы)."""
    L = [l.strip() for l in text.split('\n') if l.strip()]
    out = []
    low_re, up_re, inc_re = (KZ_LOW, KZ_UP, KZ_INC) if kz else (RU_LOW, RU_UP, RU_INC)
    for i, l in enumerate(L[:-1]):
        if len(l) < 120 and NUM.search(l) and not VAL.match(l) and VAL.match(L[i + 1].rstrip('.')) and (up_re.search(norm_i(l)) or low_re.search(norm_i(l)) or inc_re.search(norm_i(l))):
            out.append((l, L[i + 1]))
    return out


def feat(label, kz):
    s = norm_i(label)
    low_re, up_re, inc_re = (KZ_LOW, KZ_UP, KZ_INC) if kz else (RU_LOW, RU_UP, RU_INC)
    n = nums(label)
    return dict(числа=n, свыше=bool(low_re.search(s)) or len(n) >= 2, до=bool(up_re.search(s)), включ=bool(inc_re.search(s)))


FORMAT_DIFF = {'602', '621'}   # ст. 602 («+ x процента с суммы, превышающей N» / «N теңгеден асатын сомадан x пайыз») и ст. 621 («40, если ... от 120» / «120 және одан көп болса – 40»)


def compare():
    ru = R.split_articles(R.SRC / 'nk2025_rus.txt', False)
    kz = R.split_articles(R.SRC / 'nk2025_kaz.txt', True)
    res, stat = [], []
    for n in sorted(ru, key=lambda x: int(x.split('-')[0]) if x.split('-')[0].isdigit() else 0):
        if n not in kz:
            continue
        a, b = rows(ru[n], False), rows(kz[n], True)
        if not a and not b:
            continue
        stat.append(dict(статья=n, строк_рус=len(a), строк_каз=len(b)))
        if len(a) != len(b):
            res.append(dict(статья=n, строка='', рус='', каз='', расхождение=f'число подписей: рус {len(a)}, каз {len(b)}'))
            continue
        for k, ((la, va), (lb, vb)) in enumerate(zip(a, b), 1):
            fa, fb = feat(la, False), feat(lb, True)
            d = []
            if n in FORMAT_DIFF:   # значение входит в подпись, порядок слов другой: сверяются только числа строки как множество
                if sorted(fa['числа']) != sorted(fb['числа']):
                    res.append(dict(статья=n, строка=k, рус=la, каз=lb, расхождение=f"числа {fa['числа']} и {fb['числа']}"))
                continue
            if fa['числа'] != fb['числа']: d.append(f"границы {fa['числа']} и {fb['числа']}")
            for key in ('свыше', 'до', 'включ'):
                if fa[key] != fb[key]: d.append(f"{key}: рус {fa[key]}, каз {fb[key]}")
            if nums(va) != nums(vb) and va != vb: d.append(f'значение {va} и {vb}')
            for lang, f, lab in (('рус', fa, la), ('каз', fb, lb)):   # противоречие внутри одной подписи: «свыше N включительно», «до N и выше»
                explicit_low = bool(re.search(r'свыше|выше|жоғары|астам', norm_i(lab), re.I)) and len(f['числа']) == 1
                if explicit_low and f['включ'] and not f['до']:
                    d.append(f'{lang}: «свыше N» и «включительно» в одной подписи')
                if explicit_low and f['до'] and not f['включ'] and not re.search(r'включ', lab, re.I):
                    d.append(f'{lang}: «до N» и «выше» в одной подписи')
            if d:
                res.append(dict(статья=n, строка=k, рус=la, каз=lb, расхождение='; '.join(d)))
    return pd.DataFrame(res), pd.DataFrame(stat)


RU_PAIR = re.compile(r'до\s+(\d+)\s+(\S+)\s+(включительно)?\s*;\s*-\s*свыше\s+(\d+)', re.I)
KZ_UP_LINE = re.compile(r'^-\s*(\d+)\s+(\S+?)\s+дей[іi]н\s*;?\s*$', re.I)
KZ_LOW_LINE = re.compile(r'^-\s*(\d+)\s+(\S+?)\s+жоғары', re.I)


def pair_rows():
    """Б3-29 п. 1 (11.4): подписи, где две границы стоят в одной строке через «; -» (рус «до N включительно; - свыше N»; каз две строки «- N Вт-қа дейін;» и «- N Вт-тан жоғары»).
    В compare() такая подпись не видна (строка подписи не короче 120 знаков и значения стоят после неё в две строки). Возвращает строки той же формы, что compare()."""
    ru = R.split_articles(R.SRC / 'nk2025_rus.txt', False)
    kz = R.split_articles(R.SRC / 'nk2025_kaz.txt', True)
    out = []
    for n in sorted(ru, key=lambda x: int(x.split('-')[0]) if x.split('-')[0].isdigit() else 0):
        if n not in kz:
            continue
        mr = [(l, m) for l in ru[n].split('\n') for m in [RU_PAIR.search(l)] if m]
        L = [l.strip() for l in kz[n].split('\n') if l.strip()]
        mk = [(L[i], KZ_UP_LINE.match(norm_i(L[i])), KZ_LOW_LINE.match(norm_i(L[i + 1]))) for i in range(len(L) - 1) if KZ_UP_LINE.match(norm_i(L[i])) and KZ_LOW_LINE.match(norm_i(L[i + 1]))]
        for (la, m), (lb, u, lo) in zip(mr, mk):
            inc_ru = bool(m.group(3))
            inc_kz = bool(KZ_INC.search(norm_i(lb)))
            if m.group(1) == u.group(1) == lo.group(1) and inc_ru != inc_kz:
                out.append(dict(статья=n, строка='граница ' + m.group(1) + ' ' + m.group(2), рус=la[:120], каз=lb + ' | ' + L[L.index(lb) + 1][:60],
                                расхождение=f'граница {m.group(1)}: рус «включительно» {inc_ru}, каз «қоса алғанда» {inc_kz}: по каз тексту точное значение границы не отнесено ни к одной из двух строк'))
    return pd.DataFrame(out)


def bound_lines(text, kz):
    """Б3-29 п. 2 (11.4): строки-границы без отдельной строки значения (ст. 363, 682: «до N-кратного МРП (включительно)» / «свыше N-кратного МРП», ставка в следующей ячейке в виде «10 процентов»).
    Возвращает [(числа, до, свыше, включ)] по порядку."""
    low_re, up_re, inc_re = (KZ_LOW, KZ_UP, KZ_INC) if kz else (RU_LOW, RU_UP, RU_INC)
    res = []
    for l in text.split('\n'):
        l = l.strip()
        if 0 < len(l) < 140 and not VAL.match(l) and re.search(r'\d', l) and ('кратного' in l or 'еселенген' in l) and 'превышающ' not in l and 'аспайтын' not in l and 'пайыз' not in l and 'процент' not in l:   # ст. 423 «не превышающей предел 10000-кратного» это знак сравнения (znak_sravneniya.py)
            s = norm_i(l)
            if up_re.search(s) or low_re.search(s):
                res.append((tuple(nums(l)), bool(up_re.search(s)), bool(low_re.search(s)), bool(inc_re.search(s))))
    return res


def bound_compare():
    """Статьи, где границы «N-кратного МРП» есть в обоих текстах: возвращает (число статей, расхождения). Охват Б3-29 п. 2: ст. 363, 682 и все остальные с такими подписями."""
    ru = R.split_articles(R.SRC / 'nk2025_rus.txt', False)
    kz = R.split_articles(R.SRC / 'nk2025_kaz.txt', True)
    diff, cnt = [], []
    for n in ru:
        if n not in kz:
            continue
        a, b = bound_lines(ru[n], False), bound_lines(kz[n], True)
        if a or b:
            cnt.append(n)
            if a != b:
                diff.append((n, a, b))
    return cnt, diff


if __name__ == '__main__':
    r, s = compare()
    r = pd.concat([r, pair_rows()], ignore_index=True)
    r.to_csv(ROOT / 'data/results/v3_podpisi_tablic.csv', index=False)
    print(s.to_string()); print(len(r)); print(r.to_string())
