"""Б3-31 (11.4, 11.2): союз «и (или)» / «және (немесе)» без первой части («приостановлении (или) возобновлении», «тоқтата тұру (немесе) қайта бастау»):
типографский дефект, при котором «(или)» стоит без «и» перед скобкой. Ищем «(или)» и «(немесе)», перед которыми нет «и» / «және» / «мен» / «бен» / «пен»."""
import re
from nk.analysis import rus_kaz as R

RU = re.compile(r'(\S+)\s+\(или\)')
KZ = re.compile(r'(\S+)\s+\(немесе\)')
OK_RU = {'и'}
OK_KZ = {'және'}


def orphan_or():
    """Возвращает [(язык, статья, слово перед скобкой)] для обоих текстов."""
    ru = R.split_articles(R.SRC / 'nk2025_rus.txt', False)
    kz = R.split_articles(R.SRC / 'nk2025_kaz.txt', True)
    out = []
    for lang, d, rx, ok in (('рус', ru, RU, OK_RU), ('каз', kz, KZ, OK_KZ)):
        for n, t in d.items():
            for m in rx.finditer(t):
                if m.group(1).lower() not in ok:
                    out.append((lang, n, m.group(1)))
    return out


if __name__ == '__main__':
    for r in orphan_or():
        print(r)
