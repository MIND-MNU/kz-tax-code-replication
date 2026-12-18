"""Г4-55 пп. 2-3 PLAN4.md: цитаты закона без дословного вхождения в sources/ (24 «сокращено или пересказ» нечётной половины
и 38 «нет» чётной): кавычки снимаются и ставится «по смыслу:»; «0,02 за каждые 12 месяцев» заменяется на дословное
«0,02 за каждые двенадцать месяцев» (Соцкодекс ст. 118). Три правки п. 2 (nahodki.md 322, 543, 1574) заданы в TOCHNYE.
Правки дописываются в docs/v3/citaty_pravki.csv. Запуск: python3 tools/citaty_g455_p23.py
"""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = os.path.join(ROOT, "docs", "v3", "citaty_pravki.csv")
NAHODKI = "docs/v3/nahodki.md"

# (файл, было, стало, источник)
TOCHNYE = [
    (NAHODKI, "«начиная с месяца, в котором такой объект налогообложения, определённый нарастающим итогом с начала календарного года, превысил 24 000-кратный размер МРП»",
     "«начиная с месяца, в котором такой объект налогообложения, определенный нарастающим итогом с начала календарного года, превысил 24 000-кратный размер месячного расчетного показателя»",
     "НК ст. 724 п. 1 ч. 2, sources/nk/st_0724.txt"),
    (NAHODKI, "«со дня начала налоговой проверки до дня исполнения уведомления о результатах»",
     "«со дня начала налоговой проверки до дня исполнения уведомления о результатах налоговой проверки»",
     "НК ст. 65 п. 9 пп. 1), sources/nk/st_0065.txt, строка 40"),
]
ZAMENA_12 = ("0,02 за каждые 12 месяцев", "0,02 за каждые двенадцать месяцев", "Соцкодекс ст. 118, sources/social/st_0118.txt, строка 22")


def targets():
    out = []
    for r in csv.DictReader(open(os.path.join(ROOT, "docs/v3/citaty_razmetka.csv"), encoding="utf8")):
        if r["результат"].startswith("сокращено"):
            out.append((r["отчёт"], r["фрагмент"]))
    for r in csv.DictReader(open(os.path.join(ROOT, "docs/v3/citaty_razmetka_chet.csv"), encoding="utf8")):
        if r["вид"] == "цитата закона" and r["правка внесена"] == "нет":
            out.append((r["отчёт"], r["фрагмент"]))
    return out


def main():
    new = []
    for rep, was, now, src in TOCHNYE:
        p = os.path.join(ROOT, rep)
        t = open(p, encoding="utf8").read()
        if t.count(was) == 1:
            open(p, "w", encoding="utf8").write(t.replace(was, now))
            new.append([rep, "", was, now, "", src + " (Г4-55 п. 2)"])
    for rep, fr in targets():
        p = os.path.join(ROOT, rep)
        t = open(p, encoding="utf8").read()
        if fr.startswith("0,02 за каждые 12 месяцев"):
            was = "«" + ZAMENA_12[0] + "»"
            if was in t:
                open(p, "w", encoding="utf8").write(t.replace(was, "«" + ZAMENA_12[1] + "»"))
                new.append([rep, "", was, "«" + ZAMENA_12[1] + "»", "", ZAMENA_12[2] + " (Г4-55 п. 3)"])
            continue
        if fr.startswith("начиная с месяца, в котором такой объект") or fr.startswith("со дня начала проверки"):
            continue
        was = "«" + fr + "»"
        if was in t:
            open(p, "w", encoding="utf8").write(t.replace(was, "по смыслу: " + fr))
            new.append([rep, "", was, "по смыслу: " + fr, "", "дословного текста в sources/ нет (Г4-55 п. 3)"])
    with open(PR, "a", encoding="utf8", newline="") as f:
        csv.writer(f).writerows(new)
    print(len(new))


if __name__ == "__main__":
    main()
