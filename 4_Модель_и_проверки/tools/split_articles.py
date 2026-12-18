"""Разбить текст кодекса (выгрузка Әділет) на файлы по статьям и составить оглавление.

Использование: python tools/split_articles.py sources/nk2025_rus.txt sources/nk
"""
import json
import re
import sys
from pathlib import Path

ART = re.compile(r"^Статья (\d+(?:-\d+)?)\.\s*(.*)$")
PART = re.compile(r"^(РАЗДЕЛ|Раздел|ГЛАВА|Глава|ЧАСТЬ|ОБЩАЯ ЧАСТЬ|ОСОБЕННАЯ ЧАСТЬ)\b.*$")


def main(src: str, out: str) -> None:
    lines = Path(src).read_text(encoding="utf-8").splitlines()
    head, body = lines[0], lines[1:]
    outdir = Path(out)
    outdir.mkdir(parents=True, exist_ok=True)
    toc, cur, buf, context = [], None, [], {"раздел": "", "глава": ""}

    def flush():
        if cur is None:
            return
        name = f"st_{cur['номер'].replace('-', '_').zfill(4)}.txt"
        (outdir / name).write_text("\n".join(buf).strip() + "\n", encoding="utf-8")
        cur["файл"] = name
        cur["строк"] = len(buf)
        toc.append(cur)

    for ln in body:
        m = ART.match(ln.strip())
        if m:
            flush()
            cur = {"номер": m.group(1), "заголовок": m.group(2).strip(), **context}
            buf = [ln.strip()]
            continue
        p = PART.match(ln.strip())
        if p:
            key = "глава" if p.group(1).lower() == "глава" else "раздел"
            context[key] = ln.strip()
            if key == "раздел":
                context["глава"] = ""
        if cur is not None:
            buf.append(ln)
    flush()
    meta = {"источник": head.lstrip("# ").strip(), "статей": len(toc), "статьи": toc}
    (outdir / "_оглавление.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(outdir / "_оглавление.md", "w", encoding="utf-8") as f:
        f.write(f"# Оглавление\n\nИсточник: {meta['источник']}\n\n")
        last = None
        for a in toc:
            sec = (a["раздел"], a["глава"])
            if sec != last:
                f.write(f"\n## {a['раздел']} / {a['глава']}\n\n")
                last = sec
            f.write(f"- ст. {a['номер']} {a['заголовок']} ({a['файл']})\n")
    print(f"{src}: статей {len(toc)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
