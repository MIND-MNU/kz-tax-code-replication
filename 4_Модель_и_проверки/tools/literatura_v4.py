"""Список литературы публикации 2 (Т-16): из docs/v4/istochniki.csv в docs/v4/literatura.md.

Строки CSV разобраны регулярными выражениями: поля без кавычек сдвигаются запятыми,
поэтому адрес и дата ищутся по шаблону, а не по номеру столбца. Новых источников не добавляется.
Запуск: python3 tools/literatura_v4.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "v4" / "istochniki.csv"
OUT = ROOT / "docs" / "v4" / "literatura.md"

URL_RE = re.compile(r"https?://[^,\s\"]+")
DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
DATE_RU = re.compile(r"\b(\d{2})\.(\d{2})\.(\d{4})\b")


def first_field(line: str) -> str:
    if line.startswith('"'):
        end = line.find('",', 1)
        return line[1:end] if end > 0 else line.strip('"')
    return line.split(",", 1)[0]


def date_of(line: str):
    """Дата обращения как кортеж (год, месяц, день) и строка ДД.ММ.ГГГГ."""
    m = DATE_ISO.search(line)
    if m:
        y, mo, d = m.groups()
        return (int(y), int(mo), int(d)), f"{d}.{mo}.{y}"
    m = DATE_RU.search(line)
    if m:
        d, mo, y = m.groups()
        return (int(y), int(mo), int(d)), f"{d}.{mo}.{y}"
    return None, ""


def main() -> None:
    lines = SRC.read_text(encoding="utf-8").splitlines()[1:]
    groups: dict[str, dict] = {}
    no_url: list[str] = []
    for line in lines:
        if not line.strip():
            continue
        m = URL_RE.search(line)
        if not m:
            no_url.append(first_field(line))
            continue
        url = m.group(0).rstrip(".;")
        key, label = date_of(line)
        g = groups.setdefault(url, {"titles": [], "dates": []})
        title = first_field(line).strip()
        if title and title not in g["titles"]:
            g["titles"].append(title)
        if key:
            g["dates"].append((key, label))

    entries = []
    for url, g in groups.items():
        title = g["titles"][0] if g["titles"] else "Без заглавия"
        dates = sorted(g["dates"])
        label = dates[-1][1] if dates else "не указана"
        entries.append((title.lower(), title, url, label, len(g["titles"])))
    entries.sort()

    out = [
        "# Список литературы публикации 2 (этап 12)",
        "",
        "Составлен по `docs/v4/istochniki.csv` скриптом `tools/literatura_v4.py` (Т-16). Формат: ГОСТ Р 7.0.100-2018,",
        "электронный ресурс. Новых источников не добавлено. Заглавие берётся из первого показателя, который ссылается",
        "на адрес: отдельных заглавий документов в CSV нет, поэтому авторы и выпускающие органы не указаны, если они",
        "не вошли в текст показателя. Дата обращения: последняя из строк CSV с этим адресом.",
        "",
        f"Адресов: {len(entries)}. Строк без адреса (описание источника без URL): {len(no_url)}, см. раздел в конце.",
        "",
        "## Источники с адресом",
        "",
    ]
    for i, (_, title, url, label, n) in enumerate(entries, 1):
        extra = f" Показателей по адресу: {n}." if n > 1 else ""
        out.append(f"{i}. {title} [Электронный ресурс]. URL: {url} (дата обращения: {label}).{extra}")
    out += ["", "## Источники без адреса в строке CSV", "",
            "Адреса в строке нет, список приведён как есть из первого поля. Проверить и дополнить вручную.", ""]
    for i, title in enumerate(no_url, 1):
        out.append(f"{i}. {title}")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"адресов {len(entries)}, без адреса {len(no_url)}, записано {OUT}")


if __name__ == "__main__":
    main()
