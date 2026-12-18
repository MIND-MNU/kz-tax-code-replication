"""Выписка ставок G25FE30523M (Аягозский маслихат, ст. 582 НК, 2026) из текста решения в таблицу.

Вход: sources/v4/maslihaty/G25FE30523M.txt. Выход: docs/v4/maslihaty_gfe30523m_stavki.csv.
Построчно: приложение, зона, наименование (как в тексте), процент. Не в модель nk/, только выписка.
Проверка: число значений по приложениям 66 / 8 / 6 (счёт по тексту решения, см. docs/v4/maslihaty_net_sverka.csv).
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources/v4/maslihaty/G25FE30523M.txt"
OUT = ROOT / "docs/v4/maslihaty_gfe30523m_stavki.csv"
ZONA = re.compile(r"^[IVXІХ]+$")
PROC = re.compile(r"^[+-]\d+$")

lines = SRC.read_text(encoding="utf-8").splitlines()
rows = []
cur, zona, name = None, "", None
for n, ln in enumerate(lines, 1):
    m = re.match(r"^Приложение (\d) к решению", ln)
    if m:
        cur, zona, name = m.group(1), "", None
        continue
    if cur is None or not ln.strip():
        continue
    s = ln.strip()
    if s.startswith("Номер зоны") or s.startswith("Процент понижения") or s.startswith("Номер и наименование") or s.startswith("Наименование зоны"):
        continue
    if ZONA.match(s):
        zona, name = s, None
        continue
    if PROC.match(s):
        if name is not None:
            rows.append({"приложение": cur, "зона": zona, "наименование": name, "процент": int(s), "строка_текста": n})
            name = None
        continue
    if s.startswith("Председатель") or s.startswith("А. Ибрайшин") or s.startswith("Приложение"):
        continue
    if zona:
        name = s if name is None else name + " " + s

counts = {}
for r in rows:
    counts[r["приложение"]] = counts.get(r["приложение"], 0) + 1
print("по приложениям:", counts, "всего", len(rows))
assert counts == {"1": 66, "2": 8, "3": 6}, counts

with OUT.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["приложение", "зона", "наименование", "процент", "строка_текста"])
    w.writeheader()
    w.writerows(rows)
print("записано", OUT)
