"""Генератор выписок ст. 28 закона об ОСМС для сертификата N3_1_5 (В-45 п. 1): дословно из sources/osms/st_0028.txt."""
import sys
LINES = list(range(2, 12)) + [13, 14, 15] + list(range(17, 26))
MAXLEN = 180


def chunks(s):
    out, cur = [], ""
    for w in s.split(" "):
        add = w if not cur else cur + " " + w
        if len(add) > MAXLEN and cur:
            out.append(cur)
            cur = w
        else:
            cur = add
    out.append(cur)
    return out


def main():
    text = open("sources/osms/st_0028.txt", encoding="utf-8").read().split("\n")
    items = []
    for n in LINES:
        for i, c in enumerate(chunks(text[n - 1])):
            assert '"' not in c and "\\" not in c
            items.append((n, i, c))
    names = []
    for n, i, c in items:
        nm = f"vypiska_s28_{n}_{i}"
        names.append(nm)
        print(f"/-- ст. 28 закона об ОСМС, строка {n} файла, кусок {i} (дословно). -/")
        print(f'def {nm} : String := "{c}"')
    print()
    print("/-- Все выписки ст. 28, кроме п. 4-1 (строка 16): пп. 1, 1-1, 3, 4 (ставки), 5, 5-1, 5-2, 6. -/")
    print("def vse_vypiski : List String := [")
    print(",\n".join("  " + x for x in names))
    print("]")


main()
