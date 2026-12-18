"""Протокол поиска по всему кодексу на двух языках (О-2, раздел 8.3 docs/v4/metodika_predlozheniya_2026-12-10.md).

Ищет основу слова по всем sources/nk/st_*.txt (русский текст) и по sources/nk2025_kaz.txt (государственный), без учёта
регистра, «ё» = «е». Печатает: строку протокола и готовую строку CSV «поиск» для файла находки, затем список найденных мест
(файл:строка и начало строки), чтобы прочитать каждое и написать в примечании файла, почему место не подходит.

Запуск: python3 tools/pereprogon_poisk.py "льготным налогообложением | жеңілдікті салық салынатын"
        (слева основа по-русски, справа по-казахски, через «|»; обе стороны обязательны)
Тест файла находки (tests/test_pereprogon_nahodki.py) повторяет поиск и сверяет протокол с записанным.
"""
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KK = ROOT / "sources" / "nk2025_kaz.txt"
_RU = {}
_KK = []


def _low(s):
    return s.lower().replace("ё", "е")


def ru_lines():
    if not _RU:
        for p in sorted((ROOT / "sources" / "nk").glob("st_*.txt")):
            _RU[p] = p.read_text(encoding="utf-8").splitlines()
    return _RU


def kk_lines():
    if not _KK:
        cur = 0
        head = re.compile(r"^(\d+)-бап\.")
        for i, l in enumerate(KK.read_text(encoding="utf-8").splitlines(), 1):
            m = head.match(l.strip())
            if m:
                cur = int(m.group(1))
            _KK.append((i, cur, l))
    return _KK


def najti(ru: str, kk: str):
    """([(файл, строка, статья, текст)] по-русски, [(строка, статья, текст)] по-казахски)."""
    r_out, k_out = [], []
    if ru.strip():
        w = _low(ru.strip())
        for p, lines in ru_lines().items():
            st = int(re.search(r"st_(\d+)", p.name).group(1))
            for i, l in enumerate(lines, 1):
                if w in _low(l):
                    r_out.append((p.relative_to(ROOT).as_posix(), i, st, l))
    if kk.strip():
        w = _low(kk.strip())
        for i, st, l in kk_lines():
            if w in _low(l):
                k_out.append((i, st, l))
    return r_out, k_out


def _st(lst):
    return ", ".join(str(x) for x in sorted({a for a in lst}))


def stroka(chto: str) -> str:
    """Строка протокола для «что» = «основа рус | основа каз»."""
    ru, _, kk = chto.partition("|")
    r, k = najti(ru, kk)
    parts = []
    if ru.strip():
        parts.append(f"рус «{ru.strip()}»: {len(r)} вхождений, статьи: {_st(x[2] for x in r) or 'нет'}")
    if kk.strip():
        parts.append(f"каз «{kk.strip()}»: {len(k)} вхождений, статьи: {_st(x[1] for x in k) or 'нет'}")
    return "; ".join(parts)


def main():
    if len(sys.argv) < 2 or "|" not in sys.argv[1]:
        print(__doc__)
        sys.exit(2)
    ru0, _, kk0 = sys.argv[1].partition("|")
    if not ru0.strip() or not kk0.strip():
        print("нужны обе основы: «основа по-русски | основа по-казахски» (версия 2: пустая сторона не принимается;\n"
              "казахскую основу найди в sources/nk2025_kaz.txt по номеру статьи: grep -n \"<N>-бап\" sources/nk2025_kaz.txt)")
        sys.exit(2)
    chto = sys.argv[1]
    ru, _, kk = chto.partition("|")
    prot = stroka(chto)
    print("протокол:", prot)
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerow(["поиск", chto, "", "", "", "", "sources/nk/st_*.txt; sources/nk2025_kaz.txt", "", prot])
    print("строка для файла находки (вставить как есть):")
    print(buf.getvalue(), end="")
    r, k = najti(ru, kk)
    print(f"места по-русски ({len(r)}): прочитать каждое")
    for f, i, st, l in r:
        print(f"  {f}:{i}  ст. {st}: {l[:150]}")
    print(f"места по-казахски ({len(k)}):")
    for i, st, l in k:
        print(f"  sources/nk2025_kaz.txt:{i}  {st}-бап: {l[:150]}")


if __name__ == "__main__":
    main()
