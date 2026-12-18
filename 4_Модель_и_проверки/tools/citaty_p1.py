"""П-1 PLAN4.md: ближайший текст закона для ненайденных цитат публикации 1 (нечётные строки таблицы Т-25).

Для каждого фрагмента из пяти и более слов ищется самая длинная цепочка слов (3 и больше), дословно (с точностью до ё
и регистра) присутствующая в sources/. Результат: список кандидатов с контекстом, дальше разметку делает человек.
Запуск: python3 tools/citaty_p1.py > файл
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import razmetka_citaty as rz  # noqa: E402

TABLE = os.path.join(ROOT, "docs", "v3", "citaty_proverka.md")
DIRS = ["nk", "social", "osms", "forms", "koap", "konst"]


def fold(s):
    return re.sub(r"\s+", " ", s.replace("ё", "е").replace("Ё", "Е")).lower().strip()


def load():
    corpus = []
    for d in DIRS:
        for p in sorted(glob.glob(os.path.join(ROOT, "sources", d, "**", "*.txt"), recursive=True)):
            with open(p, encoding="utf8", errors="replace") as f:
                corpus.append((os.path.relpath(p, ROOT), fold(f.read())))
    return corpus


def best(fragment, corpus, minw=3):
    words = fold(re.sub(r"[«»]", "", fragment)).split(" ")
    n = len(words)
    for k in range(n, minw - 1, -1):
        for i in range(0, n - k + 1):
            chunk = " ".join(words[i:i + k]).strip(" ,;:.")
            if len(chunk) < 12:
                continue
            for name, t in corpus:
                j = t.find(chunk)
                if j >= 0:
                    return k, n, name, t[max(0, j - 60): j + len(chunk) + 120]
    return 0, n, None, ""


def main():
    rows = rz.parse_table(TABLE)
    odd = rows[0::2]
    corpus = load()
    for idx, (name, line, frag) in enumerate(odd):
        num = idx * 2 + 1
        words = len(frag.split())
        if words < 4:
            continue
        k, n, where, ctx = best(frag, corpus)
        print(f"#{num}|{name}|{line}|{frag[:200]}|{k}/{n}|{where}|{ctx}")


if __name__ == "__main__":
    main()
