"""Простановка статусов в docs/v2/pokrytie.csv по таблице правил: (статья, пункт) -> (статус, где, примечание); подпункты наследуют пункт,
если для (статья, пункт, подпункт) нет своего правила. Для главы файл с правилами: tools/rules_v2/<имя>.py со словарём RULES."""
import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "docs" / "v2" / "pokrytie.csv"


def main(rules_file: str):
    spec = importlib.util.spec_from_file_location("rules", rules_file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    R = m.RULES
    rows = list(csv.DictReader(open(P, encoding="utf-8", newline="")))
    n = 0
    for r in rows:
        a, p, s = r["статья"], r["пункт"], r["подпункт"]
        rule = R.get((a, p, s)) or R.get((a, p)) or R.get((a,))
        if rule and not r["статус"]:
            r["статус"], r["где"], r["примечание"] = (list(rule) + [""])[:3]
            n += 1
    with open(P, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("проставлено", n, "без статуса в файле:", sum(1 for r in rows if not r["статус"]))


if __name__ == "__main__":
    main(sys.argv[1])
