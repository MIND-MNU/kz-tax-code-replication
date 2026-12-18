"""Сборка черновика страницы публикации 2: docs/v4/web/index.html (Т-19).

Вход: docs/v4/web/data.json (собирает tools/make_web_data_v4.py) и таблица рисунков reports/v4/fig/README.md.
Цифры не пересчитываются: таблицы выводятся из строк data.json дословно, рисунки ссылаются на готовые PNG.
Страница одна, без скриптов и внешних библиотек; рисунки подключаются относительными путями.

Запуск: python3 tools/make_web_index_v4.py            (записать docs/v4/web/index.html)
        python3 tools/make_web_index_v4.py --stdout   (вывести HTML без записи)
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "v4" / "web" / "data.json"
OUT = ROOT / "docs" / "v4" / "web" / "index.html"
FIG_DIR = ROOT / "reports" / "v4" / "fig"
FIG_README = FIG_DIR / "README.md"
# От docs/v4/web/index.html до корня репозитория: три уровня вверх.
FIG_REL = "../../../reports/v4/fig/"

CSS = """
:root {
  --bg: #fbfaf7; --fg: #1d1d1b; --muted: #5b5a55; --line: #d9d6cc; --head: #efece3; --accent: #1f5f8b;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #161614; --fg: #ecebe6; --muted: #a6a39a; --line: #3a3934; --head: #22221f; --accent: #7fb3d9;
  }
}
:root[data-theme="dark"] {
  --bg: #161614; --fg: #ecebe6; --muted: #a6a39a; --line: #3a3934; --head: #22221f; --accent: #7fb3d9;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, sans-serif; }
body { overflow-wrap: anywhere; }
main { max-width: 1100px; margin: 0 auto; padding: 24px 16px 64px; }
h1 { font-size: 1.7rem; margin: 0 0 8px; }
h2 { font-size: 1.3rem; margin: 40px 0 8px; border-bottom: 1px solid var(--line); padding-bottom: 4px; }
h3 { font-size: 1.05rem; margin: 24px 0 6px; }
p.lead, .muted { color: var(--muted); }
code { font-size: 0.9em; word-break: break-word; }
a { color: var(--accent); }
.note { border-left: 3px solid var(--accent); padding: 8px 12px; background: var(--head); margin: 16px 0; }
.wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 4px; }
table { border-collapse: collapse; width: 100%; font-size: 0.85rem; }
th, td { border-bottom: 1px solid var(--line); padding: 4px 8px; text-align: left; vertical-align: top; }
th { background: var(--head); position: sticky; top: 0; }
td { font-variant-numeric: tabular-nums; }
figure { margin: 16px 0 28px; }
figure img { max-width: 100%; height: auto; display: block; border: 1px solid var(--line); background: #fff; }
figcaption { color: var(--muted); font-size: 0.9rem; margin-top: 6px; }
ol.nahodki > li { margin-bottom: 14px; }
ol.nahodki .id { font-weight: 600; }
.tip { color: var(--muted); font-size: 0.9rem; }
"""


def read_blocks(data: dict) -> list[tuple[str, dict]]:
    return list(data["blocks"].items())


def parse_figures(readme: Path) -> list[dict[str, str]]:
    """Строки таблицы README: «| `имя.png` | отчёт | источник |». Берём только существующие файлы."""
    figs: list[dict[str, str]] = []
    for line in readme.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        name = cells[0].strip("`")
        if not name.endswith(".png") or not (FIG_DIR / name).is_file():
            continue
        figs.append({"name": name, "report": cells[1], "source": cells[2]})
    return figs


def render_table(rows: list[dict[str, str]]) -> str:
    if not rows:
        return "<p class=\"muted\">Строк нет.</p>"
    cols = list(rows[0].keys())
    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = []
    for row in rows:
        cells = "".join(f"<td>{html.escape(str(row.get(c, '')))}</td>" for c in cols)
        body.append(f"<tr>{cells}</tr>")
    return (
        "<div class=\"wrap\"><table><thead><tr>" + head + "</tr></thead><tbody>"
        + "".join(body) + "</tbody></table></div>"
    )


def render_block(key: str, block: dict) -> str:
    return (
        f"<section id=\"{html.escape(key)}\">"
        f"<h3>{html.escape(block['title'])}</h3>"
        f"<p class=\"muted\">Источник: <code>{html.escape(block['file'])}</code>, строк: {len(block['rows'])}</p>"
        + render_table(block["rows"])
        + "</section>"
    )


def render_figure(fig: dict[str, str]) -> str:
    caption = f"{fig['report']}. Данные: {fig['source']}."
    return (
        "<figure>"
        f"<img src=\"{FIG_REL}{html.escape(fig['name'])}\" loading=\"lazy\" alt=\"{html.escape(caption)}\">"
        f"<figcaption>{html.escape(caption)}</figcaption>"
        "</figure>"
    )


def render_nahodka(item: dict) -> str:
    return (
        "<li>"
        f"<span class=\"id\">{html.escape(item['id'])}</span> {html.escape(item['zagolovok'])}"
        f"<div>Норма: {html.escape(item['norma'])}</div>"
        f"<div class=\"tip\">Тип: {html.escape(item['tip'])}</div>"
        "</li>"
    )


def build_html(data: dict | None = None, figs: list[dict[str, str]] | None = None) -> str:
    if data is None:
        data = json.loads(DATA.read_text(encoding="utf-8"))
    if figs is None:
        figs = parse_figures(FIG_README)
    blocks = read_blocks(data)
    items = data["nahodki"]["items"]
    tables_html = "".join(render_block(k, b) for k, b in blocks)
    figs_html = "".join(render_figure(f) for f in figs)
    nahodki_html = "<ol class=\"nahodki\">" + "".join(render_nahodka(i) for i in items) + "</ol>"
    title = "Публикация 2: черновик страницы"
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style>
</head>
<body>
<main>
<h1>{html.escape(title)}</h1>
<p class="lead">Этап 12, прикладные исследования. Страница собрана из готовых файлов репозитория, текст отчётов не переписан.</p>
<div class="note">Черновик. {html.escape(data['primechanie'])} Числа в таблицах дословные, без пересчёта.</div>
<nav>
<p>Разделы: <a href="#tablicy">таблицы</a> · <a href="#risunki">рисунки</a> · <a href="#nahodki">находки</a></p>
</nav>
<h2 id="tablicy">Таблицы</h2>
{tables_html}
<h2 id="risunki">Рисунки</h2>
<p class="muted">Рисунки берутся из reports/v4/fig, сборка: tools/fig_v4.py.</p>
{figs_html}
<h2 id="nahodki">Находки ({len(items)})</h2>
<p class="muted">Полный текст и ссылки на тесты: docs/v4/nahodki.md.</p>
{nahodki_html}
</main>
</body>
</html>
"""


def main(argv: list[str]) -> int:
    text = build_html()
    if "--stdout" in argv:
        sys.stdout.write(text)
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"записано: {OUT.relative_to(ROOT)} ({len(text)} байт)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
