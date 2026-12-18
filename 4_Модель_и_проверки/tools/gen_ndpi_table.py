"""Выгрузка таблицы НДПИ на нефть с 2027 года (НК ст. 778 п. 1 пп. 2)) из sources в nk/subsoil/ndpi_tables.py. Запуск: python tools/gen_ndpi_table.py"""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
t = [l.strip() for l in (ROOT / "sources/nk/st_0778.txt").read_text(encoding="utf-8").splitlines()]
i = t.index("Стоимость нефти за баррель, долларов США")
prices = []
k = i + 1
while re.fullmatch(r"\d+", t[k]):
    prices.append(int(t[k])); k += 1
rows = []
while len(rows) < 10:
    if re.fullmatch(r"\d+\.", t[k]) and t[k + 1].startswith(("до ", "свыше")):
        name = t[k + 1]
        vals = [int(x.rstrip("%")) for x in t[k + 2:k + 2 + len(prices)]]
        assert len(vals) == len(prices) and all(re.fullmatch(r"\d+%", x) for x in t[k + 2:k + 2 + len(prices)]), name
        m = re.search(r"([\d ]+) тонн", name)
        limit = int(m.group(1).replace(" ", "")) if "до" in name else None
        rows.append((limit, vals)); k += 2 + len(prices)
    else:
        k += 1
out = ['"""Таблица ставок НДПИ на нефть с 1 января 2027 года (НК ст. 778 п. 1 пп. 2)). Создано tools/gen_ndpi_table.py из sources/nk/st_0778.txt; не править вручную."""\n',
       f"PRICES = {prices}\n", "# (верхняя граница годовой добычи, тонн; None: свыше; ставки в процентах по ценам PRICES)\n", "ROWS = [\n"]
for lim, v in rows:
    out.append(f"    ({lim}, {v}),\n")
out.append("]\n")
(ROOT / "nk/subsoil/ndpi_tables.py").write_text("".join(out), encoding="utf-8")
print(len(prices), len(rows))
