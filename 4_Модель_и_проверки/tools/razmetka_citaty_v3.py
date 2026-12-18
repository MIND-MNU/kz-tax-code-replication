"""П-1 PLAN4.md (нечётные строки таблицы Т-25): разметка 310 ненайденных цитат публикации 1.

Вид: Ц (цитата закона, акта или формы), Т (название, термин, ярлык), С (слова отчёта, пересказ, расчёт).
Результат по Ц: «дословно (ё, тире)», «исправлено» (см. docs/v3/citaty_pravki.csv) или «сокращено или пересказ, не правлено»
(ближайший текст приведён). Разметка по правилу плюс ручной список ЯРЛЫКИ; спорные строки аудитору.
Выход: docs/v3/citaty_razmetka.csv и docs/v3/citaty_razmetka.md. Запуск: python3 tools/razmetka_citaty_v3.py
"""
import csv
import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import citaty_p1 as c  # noqa: E402
import razmetka_citaty as rz  # noqa: E402

OUT_CSV = os.path.join(ROOT, "docs", "v3", "citaty_razmetka.csv")
OUT_MD = os.path.join(ROOT, "docs", "v3", "citaty_razmetka.md")
PRAVKI = os.path.join(ROOT, "docs", "v3", "citaty_pravki.csv")

ЯРЛЫКИ = re.compile(
    r"^(несоразмерн|неадекватн|несправедлив|нелогичн|неопределённ|ползуч|обрыв|нелогич|оценочн|новое|вероятно новое|"
    r"развилка|предмет|мёртвая зона|двойное обложение|лазейк)", re.I)
КОД_СТРОКИ = re.compile(r"\d{3}\.\d{2}\.\d{3}|\bграф[аыеу]\b|\bстрок[аиу]\b", re.I)


def dash(s):
    return re.sub(r"[–—−]", "-", s)


def nf(s):
    return dash(re.sub(r"\s+", " ", s.replace("ё", "е").replace("Ё", "Е")).lower().strip())


def main():
    # исходная таблица Т-25 (620 строк) из коммита 54854c92: исполнитель 8 потом убрал из docs/v3/citaty_proverka.md свои исправленные строки
    import subprocess
    tmp = os.path.join(ROOT, "docs", "v3", ".citaty_proverka_620.tmp")
    with open(tmp, "wb") as f:
        f.write(subprocess.check_output(["git", "show", "54854c92:docs/v3/citaty_proverka.md"], cwd=ROOT))
    try:
        rows = rz.parse_table(tmp)
    finally:
        os.remove(tmp)
    assert len(rows) == 620
    rows = rows[0::2]
    corpus = [(n, dash(t)) for n, t in c.load()]
    pravki = list(csv.reader(open(PRAVKI, encoding="utf8")))[1:]
    out = []
    for i, (name, line, frag) in enumerate(rows):
        num = 2 * i + 1
        parts = [nf(p).strip(" ,;:.") for p in re.split(r"…|\.\.\.", frag)]
        parts = [p for p in parts if len(p) >= 2]
        words = len(frag.split())
        fixed = next((p for p in pravki if p[0] == name and frag[:40] in p[2]), None)
        if fixed is None:
            fixed = next((p for p in pravki if p[0] == name and p[2][:40] in frag), None)
        hit = next((n for n, t in corpus if parts and all(p in t for p in parts)), None)
        if fixed:
            vid, res, near = "Ц", "исправлено на дословное (docs/v3/citaty_pravki.csv)", fixed[5]
        elif hit:
            vid, res, near = "Ц", "дословно с точностью до ё и тире", hit
        else:
            k, n, where, ctx = c.best(frag, [(a, nf(b)) for a, b in corpus]) if words >= 4 else (0, words, None, "")
            if where and n >= 5 and k / n >= 0.5:
                vid, res = "Ц", "сокращено или пересказ, правка не сделана (нужен разбор аудитора)"
                near = f"{where}: ...{ctx[:200]}..."
            elif ЯРЛЫКИ.match(frag.strip()) or (words <= 3 and frag[:1].isupper()):
                vid, res, near = "Т", "название, термин или ярлык отчёта", ""
            elif КОД_СТРОКИ.search(frag):
                vid, res, near = "С", "слова о строках формы в пересказе отчёта, дословного текста нет", ""
            else:
                vid, res, near = "С", "слова отчёта или пояснение", ""
        out.append([num, name, line, frag, vid, res, near])
    with open(OUT_CSV, "w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["№ в таблице Т-25", "отчёт", "строка", "фрагмент", "вид", "результат", "источник или ближайший текст"])
        w.writerows(out)
    cnt = Counter((r[4], r[5].split(" (")[0].split(",")[0]) for r in out)
    with open(OUT_MD, "w", encoding="utf8") as f:
        f.write("# Разметка нечётных ненайденных цитат публикации 1 (П-1, исполнитель 2)\n\n")
        f.write("Инструменты: tools/razmetka_citaty_v3.py, tools/citaty_p1.py, tools/citaty_pravki_p1.py. "
                f"Строк: {len(out)} (нечётные 1, 3, ... 619 из 620 таблицы docs/v3/citaty_proverka.md).\n")
        f.write("Таблица: docs/v3/citaty_razmetka.csv. Правки отчётов: docs/v3/citaty_pravki.csv.\n\n")
        f.write("| Вид | Результат | Строк |\n|---|---|---|\n")
        for (v, r), n in sorted(cnt.items()):
            f.write(f"| {v} | {r} | {n} |\n")
        f.write("\nВид по правилу, не вся разметка ручная: Ц с результатом «сокращено или пересказ» аудитору проверить.\n"
                "Без дословного текста в sources/ ничего не менялось.\n")
    print(cnt)


if __name__ == "__main__":
    main()
