"""Б2-59: неявные отсылки «срок исковой давности» без указания статьи 65 в sources/nk.
Результат: список мест (статья, пункт, подпункт, фрагмент). Запуск: python3 tools/davnost_b259.py [--csv]"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUNKT = re.compile(r"^(\d+(?:-\d+)?)\.\s+\S")
PODP = re.compile(r"^(\d+(?:-\d+)?)\)\s*\S")
HIT = re.compile(r"срок\w*\s+исковой\s+давности|исковой\s+давности", re.I)
NAMED65 = re.compile(r"стат\w+\s+65\b")


def find_places():
    out = []
    for f in sorted((ROOT / "sources" / "nk").glob("st_*.txt")):
        art = int(f.stem[3:].split("-")[0]) if f.stem[3:].split("-")[0].isdigit() else None
        text = f.read_text(encoding="utf-8")
        punkt, podp = "", ""
        for line in text.splitlines():
            m = PUNKT.match(line.strip())
            if m:
                punkt, podp = m.group(1), ""
            else:
                m = PODP.match(line.strip())
                if m:
                    podp = m.group(1) + ")"
            for h in HIT.finditer(line):
                tail = line[h.end():h.end() + 70]
                head = line[max(0, h.start() - 70):h.start()]
                if NAMED65.search(tail) or NAMED65.search(head):
                    continue
                out.append((f.stem[3:].lstrip("0"), punkt, podp, line.strip()[max(0, h.start() - 60):h.end() + 60]))
    return out


if __name__ == "__main__":
    pl = find_places()
    arts = {p[0] for p in pl}
    print(len(pl), "мест в", len(arts), "статьях")
    for p in pl:
        print(p[0], p[1], p[2], "|", p[3])
