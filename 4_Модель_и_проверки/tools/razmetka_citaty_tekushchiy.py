"""В4-24 п. 2: разметка ВСЕХ ненайденных фрагментов на текущем прогоне check_citaty.py (docs/v4/citaty_proverka.md).

Коды Ц/Т/С как в tools/razmetka_citaty.py. Для строк снимка Т-21 (file + фрагмент совпали) код берётся из LABELS
снимка, для новых строк код записан ниже вручную (NEW). Цитат закона среди новых строк нет.
Выход: docs/v4/citaty_razmetka_tekushchiy.md. Тексты отчётов не менялись.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import razmetka_citaty as r  # noqa: E402
import check_citaty as cc  # noqa: E402

CURRENT = os.path.join(ROOT, "docs", "v4", "citaty_proverka.md")
OUT = os.path.join(ROOT, "docs", "v4", "citaty_razmetka_tekushchiy.md")

# (файл, фрагмент) -> код для строк, которых не было в снимке Т-21
NEW = {
    ("reports/v4/avtoperevozchik.md", "почти 1,5 трлн тенге"): "С",
    ("reports/v4/avtoperevozchik.md", "не сверен"): "С",
    ("reports/v4/marketplace.md", "завышал"): "С",
    ("reports/v4/maslihaty_proverka.md", "плата ЗК, вне модели"): "С",
    ("reports/v4/medicina.md", "половина выручки освобождена"): "С",
    ("reports/v4/medicina.md", "половина выручки платная"): "С",
    ("reports/v4/mezhdunarodnye_testy.md", "прямые налоги"): "Т",
    ("reports/v4/mezhdunarodnye_testy.md", "Качество регулирования"): "Т",
    ("reports/v4/mezhdunarodnye_testy.md", "Услуги налогового администрирования"): "Т",
    ("reports/v4/mezhdunarodnye_testy.md", "Операционная эффективность на практике"): "Т",
    ("reports/v4/mezhdunarodnye_testy.md", "наш балл против 53,67"): "С",
    ("reports/v4/ndsimport.md", "импорт к выпуску"): "Т",
    ("reports/v4/ndsimport.md", "Связка долей со схемами otrasli.csv"): "Т",
    ("reports/v4/ndsimport.md", "Схемы по норме для всех 72 кодов"): "Т",
    ("reports/v4/ndsimport.md", "стройматериалы"): "С",
    ("reports/v4/ndsimport.md", "Объём первой волны"): "Т",
    ("reports/v4/ndsimport.md", "Технические пункты на Haiku"): "Т",
    ("reports/v4/ndsimport.md", "какие отрасли дольше всего заморожены"): "С",
    ("reports/v4/ndsimport.md", "2."): "С",
    ("reports/v4/pererabotchik.md", "ЕАЭС, вариант А"): "Т",
    ("reports/v4/stroitelstvo.md", "более 300 млрд"): "С",
    ("reports/v4/vozvrat_otrasli.md", "2."): "С",
    ("reports/v4/vozvrat_otrasli.md", "Export of goods and services"): "Т",
    ("reports/v4/vozvrat_otrasli.md", "General demand for goods and services"): "Т",
    ("reports/v4/maslihaty_proverka.md", "ссылка плана на ст. 602 п. 3, 6 неверна"): "С",
    ("reports/v4/maslihaty_proverka.md", "шкале в пп. 3 и 6"): "С",
    ("reports/v4/maslihaty_proverka.md", "снизить с 6,00 до 0,20 теңге, придомовые"): "Ц",   # решение маслихата, текста в sources/ нет
    ("reports/v4/maslihaty_proverka.md", "О снижении базовой налоговой ставки на придомовые земельные участки, превышающие 1000 квадратных метров"): "Т",
    ("reports/v4/zerno.md", "разрыва нет"): "С",
    ("reports/v4/zerno.md", "неэффективна"): "С",
    ("docs/v4/nahodki.md", "прямые налоги"): "Т",
}


def build():
    old = r.parse_table(r.SOURCE_TABLE)
    codes_old = {}
    per_file = {}
    for name, line, frag in old:
        per_file.setdefault(name, []).append(frag)
    for name, frags in per_file.items():
        for frag, code in zip(frags, r.LABELS[name].split()):
            codes_old.setdefault((name, frag), []).append(code)
    new_rows = r.parse_table(CURRENT)
    folded = [r._fold(t) for t in cc.load_sources().values()]
    out = []
    for name, line, frag in new_rows:
        key = (name, frag)
        if codes_old.get(key):
            code = codes_old[key].pop(0)
        elif key in NEW:
            code = NEW[key]
        else:
            raise SystemExit(f"нет разметки: {name} {line} «{frag}»")
        out.append((name, line, frag, code, "да" if r.yo_match(frag, folded) else "нет"))
    return out


def write(rows):
    cnt = {c: sum(1 for x in rows if x[3] == c) for c in r.CODES}
    lines = ["# Разметка всех ненайденных цитат на текущем прогоне (В4-24 п. 2)", "",
             "Скрипт: tools/razmetka_citaty_tekushchiy.py. Вход: docs/v4/citaty_proverka.md (раздел «Не найдено в sources»).",
             "Коды как в docs/v4/citaty_razmetka.md (Ц цитата закона, Т название или термин, С слова отчёта). "
             "Строки снимка Т-21 берут прежний код, новые размечены вручную. Тексты отчётов не менялись.", "",
             f"Итого: {len(rows)} строк. Ц: {cnt['Ц']}. Т: {cnt['Т']}. С: {cnt['С']}.", "",
             "| № | Файл | Строка | Фрагмент | Вид | ё |", "|---|---|---|---|---|---|"]
    for i, (n, l, f, c, y) in enumerate(rows, 1):
        lines.append(f"| {i} | {n} | {l} | «{f}» | {c} | {y} |")
    lines.append("")
    with open(OUT, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines))
    return cnt


if __name__ == "__main__":
    rows = build()
    print(len(rows), write(rows))
