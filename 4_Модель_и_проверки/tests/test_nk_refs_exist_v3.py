"""В3-64: ссылки «НК ст. N п. M пп. K)» в nk/ и tests/ указывают на существующие статью, пункт и подпункт sources/nk."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = re.compile(r'НК ст\. (\d+(?:-\d+)?)(?: п\. (\d+(?:-\d+)?))?(?: пп\. (\d+(?:-\d+)?)\))?')
# намеренные ссылки на несуществующее: примеры дефектов и сами проверки
SKIP_FILES = {'tests/test_nk_refs_exist_v3.py', 'nk/analysis/tekst.py', 'nk/applied/zerno/run_vozvrat.py'}   # run_vozvrat: нумерация НК 2017 (12.1.1б)
# ссылки без «НК »: строки с другим актом (Соцкодекс, ОСМС, Конституция и т. д.) пропускаются
REF_BARE = re.compile(r'(?<!НК )(?<![А-Яа-я])ст\. (\d+(?:-\d+)?)(?: п\. (\d+(?:-\d+)?))?(?: пп\. (\d+(?:-\d+)?)\))?')
OTHER = re.compile(r'Соцкодекс|Социальн|СК ст|ОСМС|Конституц|[Зз]акон|КоАП|ГК |Гражданск|Бюджет|Трудов|ТК |Таможен|ЕАЭС|budget|бюджет|Договор|[Пп]риказ|Постановлен|ст\. 2(?:07|4[89])|ст\. (?:14|26|27|28) |ст\. (?:5|8|29|38|60) ')
# осознанные ссылки на нумерацию НК 2017 и на несуществующий пункт как пример дефекта
BARE_SKIP = ('ст. 355 п. 5', 'ст. 173 п. 4', 'ст. 11 п. 10', 'ст. 439 пп. 3)', 'ст. 665 пп. 6)',
             'ст. 1 пп.', 'ст. 7 пп.')   # ст. 1 пп.: Соцкодекс и иные законы; ст. 7 пп.: закон о бюджете 2026, не НК


def _article(n):
    p = ROOT / 'sources' / 'nk' / f'st_{int(n.split("-")[0]):04d}.txt'
    if '-' in n or not p.exists():
        return None
    return p.read_text(encoding='utf-8').split('\n')


# строка, где названа нумерация НК 2017 (сравнение кодексов): «голая» ссылка в ней может относиться к НК 2017; она считается
# ошибочной, только если такого места нет ни в НК 2025 (sources/nk), ни в НК 2017 (sources/nk2017, редакция на 26.12.2025)
NK2017_LINE = re.compile(r'НК 2017|nk2017|норма 2017')
NK2017_FILE = ROOT / 'sources' / 'nk2017' / 'nk2017_na_2025-12-26_rus.txt'
_NK2017 = {}


def _article_2017(n):
    if '-' in n:
        return None
    if not _NK2017:
        cur = None
        for line in NK2017_FILE.read_text(encoding='utf-8').split('\n'):
            m = re.match(r'Статья (\d+)\. ', line)
            if m:
                cur = _NK2017.setdefault(m.group(1), [])
            if cur is not None:
                cur.append(line)
    return _NK2017.get(n)


def _bad(art, n, p, k):
    lines = art[1:]
    pts = [i for i, l in enumerate(lines) if re.match(r'\d+(-\d+)?\. ', l)]
    if p is None or '-' in p or (k and '-' in k):
        return False  # диапазон «1-3» или номер вида 2-1: не проверяется  # ссылка на статью целиком или на подпункт статьи без пунктов
    if not pts:
        return True
    st = [i for i in pts if lines[i].split('.')[0] == p]
    if not st:
        return True
    if k is None:
        return False
    end = next((i for i in pts if i > st[0]), len(lines))
    return not any(re.match(re.escape(k) + r'\)', l) for l in lines[st[0]:end])


def test_refs_exist():
    bad = []
    files = [*ROOT.glob('nk/**/*.py'), *ROOT.glob('tests/*.py')]
    for f in files:
        rel = str(f.relative_to(ROOT))
        if rel in SKIP_FILES:
            continue
        for no, line in enumerate(f.read_text(encoding='utf-8').split('\n'), 1):
            for m in REF.finditer(line):
                art = _article(m.group(1))
                if art is None:
                    continue
                if _bad(art, *m.groups()):
                    bad.append(f'{rel}:{no}: {m.group(0)}')
    assert not bad, '\n'.join(bad[:60]) + f'\nвсего {len(bad)}'


def test_bare_refs_exist():
    """В3-75 п. 1: ссылки «ст. N п. M пп. K)» без слова «НК» (где строка не про другой акт)."""
    bad = []
    files = [*ROOT.glob('nk/**/*.py'), *ROOT.glob('tests/*.py'), *ROOT.glob('indep/*.py'), *ROOT.glob('scripts/*.py')]
    for f in files:
        rel = str(f.relative_to(ROOT))
        if rel in SKIP_FILES:
            continue
        for no, line in enumerate(f.read_text(encoding='utf-8').split('\n'), 1):
            if OTHER.search(line):
                continue
            for m in REF_BARE.finditer(line):
                if m.group(0).startswith(BARE_SKIP):
                    continue
                art = _article(m.group(1))
                if art is not None and _bad(art, *m.groups()):
                    if NK2017_LINE.search(line):
                        art17 = _article_2017(m.group(1))
                        if art17 is not None and not _bad(art17, *m.groups()):
                            continue
                    bad.append(f'{rel}:{no}: {m.group(0)}')
    assert not bad, '\n'.join(bad[:60]) + f'\nвсего {len(bad)}'


def test_nk2017_ssylka_proveryaetsya_po_nk2017():
    """Голая ссылка в строке про НК 2017 засчитывается, только если место есть в тексте НК 2017."""
    assert _bad(_article('82'), '82', '4', None)                   # в НК 2025 у ст. 82 нет п. 4
    assert not _bad(_article_2017('82'), '82', '4', None)          # в НК 2017 ст. 82 п. 4: минимум оборота 20 000 МРП
    assert _bad(_article_2017('82'), '82', '40', None)
    assert NK2017_LINE.search("# НК 2017 ст. 82 п. 4 ч. 1") and not NK2017_LINE.search("# НК ст. 82 п. 4")


def test_subpoint_without_point_matches_article_shape():
    """«ст. N пп. K)» без пункта: у статьи нет пунктов и подпункт есть; обратный случай (пункты есть, пункт не назван) запрещён."""
    bad = []
    rx = re.compile(r'(?:НК )?ст\. (\d+) пп\. (\d+)\)')
    for f in [*ROOT.glob('nk/**/*.py'), *ROOT.glob('tests/*.py'), *ROOT.glob('indep/*.py')]:
        rel = str(f.relative_to(ROOT))
        if rel in SKIP_FILES:
            continue
        for no, line in enumerate(f.read_text(encoding='utf-8').split('\n'), 1):
            if OTHER.search(line) and 'НК ст' not in line:
                continue
            for m in rx.finditer(line):
                if m.group(0).startswith(BARE_SKIP):
                    continue
                art = _article(m.group(1))
                if art is None:
                    continue
                lines = art[1:]
                has_pts = any(re.match(r'\d+(-\d+)?\. ', l) for l in lines)
                has_sub = any(re.match('["«]?' + re.escape(m.group(2)) + r'\)', l) for l in lines)
                if has_pts or not has_sub:
                    bad.append(f'{rel}:{no}: {m.group(0)}')
    assert not bad, '\n'.join(bad[:60]) + f'\nвсего {len(bad)}'
