"""М-4: индекс прямых ссылок между статьями НК по русскому и государственному текстам
против реестра связей (docs/svyazi.csv, docs/audit*_svyazi.csv).

Ссылка = пара (статья-источник, статья-цель) со ссылкой «статья N», «N-бап». Реестр содержит
упоминание в свободной форме: из его полей «упоминание» и «цель статья» берутся номера статей
тем же разбором. Запуск: python3 tools/ssylki_indeks.py [--csv docs/v4/ssylki_indeks.csv]
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rus_kaz_mech as m  # noqa: E402

ROOT = m.ROOT
NUMRX = re.compile(r"\d+(?:-\d+)?")
# в реестре: «статьёй 102», «ст. 55, 58», «статьями 86 и 87»
# списки номеров без вложенных повторов (регулярки rus_kaz_mech на длинных строках цифр зависают)
LST = r"\d+(?:-\d+)?(?:\s*(?:,|и|–|және)\s*\d+(?:-\d+)?)*"
RU_RX = re.compile(r"(?:стат(?:ья|ьи|ье|ью|ьей|ей|ьям|ьями|ьях)\s+|ст\.\s*(?:ст\.\s*)?)(" + LST + ")")
KK_RX = re.compile("(" + LST + r")-?\s*(?:бап|баб|б\.)")
REG_REF = re.compile(r"(?:стат\w*|ст\.|бап\w*)\s+(" + LST + ")")
KK_REG = KK_RX


def text_refs(arts: range) -> tuple[dict, dict]:
    ru: dict[tuple[int, int], set[str]] = defaultdict(set)
    kk: dict[tuple[int, int], set[str]] = defaultdict(set)
    kka = m.kk_articles()
    for n in arts:
        for src, rx, store in ((m.ru_article(n), RU_RX, ru), (kka.get(n, []), KK_RX, kk)):
            if not src:
                continue
            for key, txt in m.split(src).items():
                for t in m.refs(txt, rx):
                    base = t.split("-")[0] if False else t
                    store[(n, base)].add(key)
    return ru, kk


def registry() -> dict[tuple[int, str], list[str]]:
    reg: dict[tuple[int, str], list[str]] = defaultdict(list)
    for f in ["docs/svyazi.csv", "docs/audit_svyazi.csv", "docs/audit2_svyazi.csv", "docs/audit3_svyazi.csv", "docs/v2/svyazi.csv"]:
        with open(ROOT / f, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                s = r.get("статья") or ""
                if not s.strip().isdigit():
                    continue
                src = int(s)
                tg: set[str] = set()
                txt = r.get("упоминание", "")
                for mm in REG_REF.finditer(txt):
                    tg |= set(NUMRX.findall(mm.group(1)))
                for mm in KK_REG.finditer(txt):
                    tg |= set(NUMRX.findall(mm.group(1)))
                c = (r.get("цель статья") or "").strip()
                tg |= set(NUMRX.findall(c))
                for t in tg:
                    reg[(src, t)].append(f"{f}:{r.get('пункт','')}:{r.get('подпункт','')}")
    return reg


def main(argv: list[str]) -> None:
    out = argv[argv.index("--csv") + 1] if "--csv" in argv else None
    ru, kk = text_refs(range(1, 849))
    reg = registry()
    pairs = sorted(set(ru) | set(kk), key=lambda p: (p[0], [int(x) for x in p[1].split("-")]))
    rows = []
    for p in pairs:
        if p[0] == int(p[1].split("-")[0]) and p[1] == str(p[0]):
            continue  # ссылка статьи на саму себя
        inreg = p in reg
        rows.append({
            "источник": p[0], "цель": p[1],
            "рус": "да" if p in ru else "нет", "каз": "да" if p in kk else "нет",
            "где рус": " ".join(sorted(ru.get(p, []))), "где каз": " ".join(sorted(kk.get(p, []))),
            "в реестре": "да" if inreg else "нет",
        })
    cols = list(rows[0])
    if out:
        with open(out, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
    tot = len(rows)
    no = [r for r in rows if r["в реестре"] == "нет"]
    only_ru = [r for r in rows if r["рус"] == "да" and r["каз"] == "нет"]
    only_kk = [r for r in rows if r["рус"] == "нет" and r["каз"] == "да"]
    print(f"пар {tot}; нет в реестре {len(no)}; только рус {len(only_ru)}; только каз {len(only_kk)}")


if __name__ == "__main__":
    main(sys.argv[1:])
