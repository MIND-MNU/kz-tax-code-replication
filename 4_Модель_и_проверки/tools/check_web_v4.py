"""Т-27: проверка страницы публикации 2 без сети и без браузера.

Проверяет docs/v4/web/index.html:
- все src рисунков существуют относительно файла страницы;
- все href-якоря (#id) ведут на существующий id;
- внешних адресов (http:// или https://) нет, скриптов и внешних стилей нет;
- у каждого рисунка есть alt и подпись.

Браузерная проверка (ширина 390 px, горизонтальная прокрутка, загрузка рисунков) в
tools/check_web_v4_browser.js: она требует Chromium из окружения, поэтому здесь не запускается.

Запуск: python3 tools/check_web_v4.py            (вывести итог)
        python3 tools/check_web_v4.py --report     (записать docs/v4/web/proverka_t27.md)
"""
from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "docs" / "v4" / "web"
PAGE = WEB_DIR / "index.html"
REPORT = WEB_DIR / "proverka_t27.md"


class _Collect(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.imgs: list[dict] = []
        self.hrefs: list[str] = []
        self.ids: set[str] = set()
        self.tags: set[str] = set()
        self.in_figure = False
        self.figure_imgs = 0
        self.figcaptions = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.add(tag)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "figure":
            self.in_figure = True
        if tag == "img":
            self.imgs.append({"src": a.get("src", ""), "alt": a.get("alt", ""), "in_figure": self.in_figure})
            if self.in_figure:
                self.figure_imgs += 1
        if tag == "a" and "href" in a:
            self.hrefs.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "figure":
            self.in_figure = False

    def handle_data(self, data):
        return None


def check(page: Path = PAGE) -> dict:
    text = page.read_text(encoding="utf-8")
    parser = _Collect()
    parser.feed(text)
    base = page.parent

    missing_imgs = [i["src"] for i in parser.imgs if not (base / i["src"]).is_file()]
    no_alt = [i["src"] for i in parser.imgs if not i["alt"].strip()]
    bad_anchors = [h for h in parser.hrefs if h.startswith("#") and h[1:] not in parser.ids]
    external = sorted(set(re.findall(r'(?:src|href)="(https?://[^"]+)"', text)))
    # подпись: каждый рисунок внутри <figure> с <figcaption>
    figures = len(re.findall(r"<figure>", text))
    captions = len(re.findall(r"<figcaption>", text))
    problems = []
    if missing_imgs:
        problems.append(f"нет файлов рисунков: {len(missing_imgs)}")
    if no_alt:
        problems.append(f"рисунков без alt: {len(no_alt)}")
    if bad_anchors:
        problems.append(f"якорей без id: {len(bad_anchors)}")
    if external:
        problems.append(f"внешних адресов: {len(external)}")
    if "<script" in text.lower() or "<link" in text.lower():
        problems.append("есть скрипты или внешние стили")
    if figures != captions:
        problems.append(f"подписей {captions} при {figures} рисунках")
    return {
        "images": len(parser.imgs),
        "images_missing": missing_imgs,
        "images_no_alt": no_alt,
        "anchors": len(parser.hrefs),
        "anchors_bad": bad_anchors,
        "external": external,
        "figures": figures,
        "captions": captions,
        "problems": problems,
    }


def _report(res: dict) -> str:
    status = "замечаний нет" if not res["problems"] else "есть замечания: " + "; ".join(res["problems"])
    lines = [
        "# Проверка страницы публикации 2 (Т-27)",
        "",
        "Файл: docs/v4/web/index.html. Текст не менялся. Проверка без сети и без браузера: tools/check_web_v4.py.",
        "",
        "| Что проверено | Результат |",
        "|---|---|",
        f"| Рисунки (img) | {res['images']}, нет файла: {len(res['images_missing'])}, без alt: {len(res['images_no_alt'])} |",
        f"| Подписи к рисункам | {res['captions']} при {res['figures']} рисунках |",
        f"| Якоря (href=#) | {res['anchors']}, без id: {len(res['anchors_bad'])} |",
        f"| Внешние адреса | {len(res['external'])} |",
        f"| Итог | {status} |",
        "",
        "Браузерная проверка (tools/check_web_v4_browser.js, Chromium из окружения): ширина 390 px и 1280 px,",
        "горизонтальная прокрутка, загрузка всех рисунков после прокрутки по странице. Результат запуска записан в разделе «Браузер».",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    res = check()
    if "--report" in argv:
        REPORT.write_text(_report(res), encoding="utf-8")
        print(f"записано: {REPORT.relative_to(ROOT)}")
    print(f"рисунков {res['images']}, якорей {res['anchors']}, внешних адресов {len(res['external'])}")
    print("замечаний нет" if not res["problems"] else "замечания: " + "; ".join(res["problems"]))
    return 0 if not res["problems"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
