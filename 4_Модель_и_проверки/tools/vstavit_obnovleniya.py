#!/usr/bin/env python3
"""Вставка абзацев «Обновление (перепроверка 10.12.2026, ...)» в записи реестров находок (SOSTOYANIE п. 5.5).

Вход: файлы chunk*.json (id, file, itog, reg, cert) и out*.jsonl (id, obnovlenie, cert_changed, theorems_changed,
snyat_kandidat) из одной папки. Абзац ставится в конец записи (перед следующим «## »); запись, где абзац уже есть,
не меняется. Пишет docs/v5/reestr_55.csv.
Запуск: python3 tools/vstavit_obnovleniya.py <папка>
Находки этапа 12: chunk*.json содержат только номера, реестр один:
python3 tools/vstavit_obnovleniya.py <папка> docs/v4/nahodki.md docs/v5/reestr_v4.csv
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METKA = "Обновление (перепроверка 10.12.2026"


def main(folder: str, reestr_v4: str | None = None, dst_csv: str = "docs/v5/reestr_55.csv") -> int:
    d = Path(folder)
    meta = {}
    for f in sorted(d.glob("chunk*.json")):
        for x in json.loads(f.read_text(encoding="utf-8")):
            if isinstance(x, str):     # этап 12: в списке только номер, реестр и файл единицы общие
                x = {"id": x, "reg": reestr_v4, "file": "исправленное ядро", "cert": ""}
            meta[x["id"]] = x
    out = {}
    for f in sorted(d.glob("out*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                o = json.loads(line)
                out[o["id"]] = o
    assert set(meta) == set(out), set(meta) ^ set(out)
    texts: dict[str, str] = {}
    rows = []
    for nid, m in meta.items():
        reestr = m["reg"].split(":")[0]
        unit = m["file"]
        o = out[nid]
        t = texts.setdefault(reestr, (ROOT / reestr).read_text(encoding="utf-8"))
        mm = re.search(r"^## " + re.escape(nid) + r"(?=[.\s:]).*?(?=^## |\Z)", t, flags=re.M | re.S)
        if not mm:
            raise SystemExit(f"нет записи {nid} в {reestr}")
        body = mm.group(0)
        if METKA not in body:
            par = o["obnovlenie"].strip()
            if not par.startswith(METKA):
                par = f"{METKA}, {unit}): " + par
            if unit not in par:
                par = par.replace(METKA, f"{METKA}, {unit}", 1)
            new = body.rstrip("\n") + "\n\n" + par + "\n\n"
            t = t[: mm.start()] + new + t[mm.end():]
            texts[reestr] = t
        itog = m.get("itog") or o.get("itog", "")
        rows.append({"id": nid, "реестр": reestr, "файл единицы": unit, "итог": itog.split(":")[0],
                     "сертификат": m.get("cert") or o.get("cert") or "", "сертификат изменён": o.get("cert_changed", False),
                     "теоремы изменены": o.get("theorems_changed", False),
                     "кандидат на снятие": o.get("snyat_kandidat", False)})
    for reestr, t in texts.items():
        (ROOT / reestr).write_text(t, encoding="utf-8")
    dst = ROOT / dst_csv
    with dst.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["реестр"], r["id"])))
    print(f"записей {len(rows)}, реестров {len(texts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
