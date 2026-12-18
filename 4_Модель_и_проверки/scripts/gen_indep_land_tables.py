"""Разбор таблиц ст. 576 НК из sources/nk/st_0576.txt в indep/land_tables.py (балл бонитета -> ставка, тг за га)."""
import re
lines = [l.strip() for l in open("sources/nk/st_0576.txt", encoding="utf-8")]
zones, cur = {}, None
i = 0
while i < len(lines):
    l = lines[i]
    if l.startswith("2. На земли степной"):
        cur = zones.setdefault("steppe", {})
    elif l.startswith("3. На земли полупустынной"):
        cur = zones.setdefault("desert", {})
    elif cur is not None and re.fullmatch(r"\d+\.", l) and i + 2 < len(lines):
        b, r = lines[i + 1], lines[i + 2]
        if re.fullmatch(r"\d+", b) and re.fullmatch(r"\d+(,\d+)?", r):
            cur[int(b)] = float(r.replace(",", "."))
            i += 2
    if cur is not None and l == "свыше 100" and i + 1 < len(lines) and re.fullmatch(r"[\d ]+(,\d+)?", lines[i + 1]):
        cur["over100"] = float(lines[i + 1].replace(" ", "").replace(",", "."))
    i += 1
with open("indep/land_tables.py", "w", encoding="utf-8") as f:
    f.write('"""Таблицы ст. 576 НК (сгенерированы scripts/gen_indep_land_tables.py из sources/nk/st_0576.txt)."""\n')
    for z, t in zones.items():
        f.write(f"BONITET_{z.upper()} = {t!r}\n")
print({z: (len(t), len(t)) for z, t in zones.items()})

# ст. 578: двухколоночная таблица баллов бонитета для земель промышленности вне населённых пунктов
L = [l.strip() for l in open("sources/nk/st_0578.txt", encoding="utf-8")]
t578, i = {}, 0
while i < len(L):
    if re.fullmatch(r"\d+\.", L[i]) and i + 2 < len(L) and re.fullmatch(r"\d+", L[i + 1]) and re.fullmatch(r"[\d ]+(,\d+)?", L[i + 2]):
        t578[int(L[i + 1])] = float(L[i + 2].replace(" ", "").replace(",", "."))
        i += 3
    else:
        i += 1
for j, l in enumerate(L):
    if l == "свыше 100":
        t578["over100"] = float(L[j + 1].replace(" ", "").replace(",", "."))
with open("indep/land_tables.py", "a", encoding="utf-8") as f:
    f.write(f"BONITET_ART578 = {t578!r}\n")
print("ст. 578:", len(t578))
