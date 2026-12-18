"""Разметка ненайденных фрагментов Т-13 (docs/v4/citaty_proverka.md) по колонке «вид» (Т-21 PLAN4.md).

Вид:
  Ц - цитата закона или нормативного акта (в том числе внешнего, если текста нет в sources/);
  Т - название или термин (название публикации, режима, колонки, термин расчёта, ярлык критерия);
  С - слова отчёта (оценка, статус «не сверен», вопрос, число, пересказ, слова самого расчёта).

Для Ц и для спорных строк: ближайший текст в sources/ и расхождение (записано вручную по проверке файлов, NOTES).
Для каждой строки отдельно: совпадает ли фрагмент с текстом sources/ после замены ё на е и приведения к нижнему
регистру (частая причина ложного «не найдено» в check_citaty.py, который ё не различает).

Тексты отчётов и находок скрипт не меняет. Выход: docs/v4/citaty_razmetka.md.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import check_citaty as cc  # noqa: E402

SOURCE_TABLE = os.path.join(ROOT, "docs", "v4", "citaty_proverka_t21.md")   # снимок таблицы Т-13 на момент Т-21 (135 строк); новая таблица: citaty_proverka.md
OUT = os.path.join(ROOT, "docs", "v4", "citaty_razmetka.md")
CODES = ("Ц", "Т", "С")

# Коды по файлам, в порядке строк таблицы «Не найдено в sources» (135 строк).
LABELS = {
    "reports/v4/arenda.md": "С С С С С Т Т С",
    "reports/v4/avtoperevozchik.md": "С",
    "reports/v4/etalon.md": "Т Т Т С С",
    "reports/v4/fari.md": "С",
    "reports/v4/it_hub.md": "С",
    "reports/v4/marketplace.md": "С Т С",
    "reports/v4/maslihaty_net_sverka.md": "Т",
    "reports/v4/maslihaty_proverka.md": "Т Т Т Ц С Ц С Т С Т Т Ц С Т С С Т",
    "reports/v4/medicina.md": "С",
    "reports/v4/mezhdunarodnye_testy.md": "Т С С Т Т Т С С С Т Ц С Т Т Т Т С С С",
    "reports/v4/ndsimport.md": "С С С Т Т Т С С С С С Т С С",
    "reports/v4/pererabotchik.md": "С Т Т",
    "reports/v4/selhoz.md": "С Т Т Т Т С",
    "reports/v4/stroitelstvo.md": "С",
    "reports/v4/vozvrat_otrasli.md": "С С Т Т",
    "reports/v4/zerno.md": "С С С С Т С",
    "reports/v4/zerno_zagranica.md": "С С Т С С",
    "reports/v4/zoloto.md": "С",
    "docs/v4/nahodki.md": (
        "С С С Т С С Т Т Т Т С С Ц С С Т Ц Ц С Т Т С Т Т Ц С С С Ц Ц Ц Ц Т Ц Т С Т Ц"
    ),
}

# Примечания: (файл, строка, подстрока фрагмента, ближайший текст в sources, расхождение).
LAW_602_P6 = (
    "sources/nk/st_0602.txt, ст. 602 п. 6: маслихат «имеет право понижать или повышать базовые налоговые ставки на "
    "земли, занятые жилищным фондом ... не более чем на 50 процентов»; «запрещается понижение или повышение ставок "
    "индивидуально для отдельных налогоплательщиков»"
)
VYBOROCHNO = (
    "«выборочно» в отчёте не из закона. Ст. 602 п. 6 разрешает изменение по зонам (проекты зонирования), "
    "но запрещает индивидуальные решения по отдельным налогоплательщикам. Слово надо уточнить: "
    "по зонам можно, по отдельным плательщикам нельзя"
)
NOTES = [
    ("docs/v4/nahodki.md", 123, "без включения НДС",
     "sources/nk/st_0462.txt, п. 7: «без включения в него налога на добавленную стоимость»",
     "сокращено: «НДС» вместо полного названия, слово «в него» опущено. Норма та же (ст. 462 п. 7)."),
    ("docs/v4/nahodki.md", 143, "техническое обслуживание и обновление ПО",
     "sources/nk/st_0459.txt, п. 2 пп. 4): «по техническому обслуживанию и обновлению программного обеспечения»",
     "не дословно: «ПО» вместо полного названия, «обновление» вместо «обновлению», пропущено «по». Смысл тот же."),
    ("docs/v4/nahodki.md", 143, "передача прав на использование ИС",
     "sources/nk/st_0459.txt, п. 2 пп. 4): «передача прав на использование объектов интеллектуальной собственности»",
     "«ИС» вместо полного названия. Смысл тот же."),
    ("docs/v4/nahodki.md", 199, "не зачитывается",
     "sources/nk/st_0510.txt, строка 3 (ссылка отчёта: п. 1 ч. 2): «Сумма превышения налога не зачитывается в счет "
     "уплаты налога по импортируемым товарам и (или) при приобретении работ, услуг от нерезидента»",
     "дословно, кроме буквы ё: в отчёте «счёт», в законе «счет». Проверка ложно не нашла из-за ё."),
    ("docs/v4/nahodki.md", 241, "наличии подтвержденного",
     "sources/nk/st_0127.txt, п. 3 пп. 2): «наличия подтвержденного к возврату по результатам налоговой проверки "
     "суммы превышения налога в течение двенадцати месяцев, предшествующих дате...»",
     "падеж: в отчёте «наличии» вместо «наличия» (после «при»). Остальное дословно."),
    ("docs/v4/nahodki.md", 243, "лицам пункта 1",
     "sources/nk/st_0127.txt, п. 3: «плательщикам налога, указанным в пункте 1 настоящей статьи»",
     "сокращено: «лицам пункта 1» вместо «плательщикам налога, указанным в пункте 1». Адресат тот же."),
    ("docs/v4/nahodki.md", 243, "без налоговой проверки",
     "sources/nk/st_0127.txt, п. 1: «без проведения налоговой проверки»",
     "пропущено «проведения». Смысл тот же (возврат без проверки)."),
    ("docs/v4/nahodki.md", 248, "чтобы иностранные предприниматели",
     "текста ОЭСР (Guidelines, п. 2.5) в sources/ и vendor/ нет: см. NEED_SOURCES.md",
     "не сверено: цитата по тексту ОЭСР, которого в облаке нет."),
    ("docs/v4/nahodki.md", 251, "may choose",
     "английского текста ОЭСР в sources/ и vendor/ нет: см. NEED_SOURCES.md",
     "не сверено: короткая англ. цитата, в облаке не проверяется."),
    ("reports/v4/mezhdunarodnye_testy.md", 91, "explicitly provided",
     "английского текста в sources/ и vendor/ нет: см. NEED_SOURCES.md",
     "не сверено: короткая англ. цитата, в облаке не проверяется."),
    ("docs/v4/nahodki.md", 305, "31 балл",
     "vendor/v4/НЕ_ДЛЯ_ОПУБЛИКОВАНИЯ_bready_handbook_ed2_gl8_taxation.txt, строка 917 (англ.): «total score of 31 points (14 points on "
     "firm flexibility and 16 points on social benefits)»",
     "перевод и сокращения «FFP», «SBP» (определены в строке 910 handbook). Числа совпадают, текст не дословный."),
    ("reports/v4/maslihaty_proverka.md", 19, "понижена на 50 процентов",
     "sources/v4/maslihaty/G25UD35164M.txt, п. 1 (Туркестан, 35/164-VIII): «Понизить ... на 50 процентов»",
     "в решении нет слов «понижена» и «снижение»: это пересказ. Процент в тексте назван (50 процентов), поэтому "
     "пометка в той же строке отчёта «процент в тексте не назван» неверна."),
    ("reports/v4/maslihaty_proverka.md", 20, "понизить на 2 процента",
     "sources/v4/maslihaty/G25FI29572M.txt, п. 1 (Урджар, 29-572/VIII): «Понизить в Урджарском районе ... на 2 процента»",
     "в решении между «понизить» и «на 2 процента» длинная вставка, фраза в отчёте сокращена. Исходной ставки "
     "в тексте нет, как и сказано в отчёте."),
    ("reports/v4/maslihaty_proverka.md", 113, "2 946 600",
     "sources/nk/st_0602.txt (таблица налога на имущество физлиц): «2 946 600 теңге + 2 процента с суммы, превышающей "
     "450 000 000 теңге»",
     "сокращено: «тг», «%», «млн» вместо полной записи. Сумма та же (450 000 000 = 450 млн)."),
    ("reports/v4/maslihaty_proverka.md", 113, "повышение на 50% выборочно",
     LAW_602_P6, VYBOROCHNO),
    ("reports/v4/maslihaty_proverka.md", 102, "могут выборочно поднять на 50%",
     LAW_602_P6, VYBOROCHNO),
]


def parse_table(path=SOURCE_TABLE):
    """Строки раздела «Не найдено в sources»: [(файл, строка, фрагмент)]."""
    rows = []
    in_section = False
    with open(path, encoding="utf8") as f:
        for line in f:
            if line.startswith("## "):
                in_section = line.strip() == "## Не найдено в sources"
                continue
            if not in_section or not line.startswith("| ") or line.startswith("| Файл"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3 or not cells[1].isdigit():
                continue
            rows.append((cells[0], int(cells[1]), cells[2].strip("«»")))
    return rows


def _fold(s):
    """Нижний регистр, ё как е, одинарные пробелы: для проверки «с точностью до ё»."""
    return re.sub(r"\s+", " ", s.replace("ё", "е").replace("Ё", "Е")).lower().strip()


def yo_match(fragment, folded_texts):
    """Совпадение после _fold. Части через «…» или «...» проверяются отдельно (как в check_citaty)."""
    parts = [_fold(p.strip(" ,;:.")) for p in re.split(r"…|\.\.\.", fragment)]
    parts = [p for p in parts if len(p) >= cc.MIN_LEN]
    if not parts:
        return False
    return all(any(p in t for t in folded_texts) for p in parts)


def find_note(name, line, frag):
    for n_file, n_line, sub, near, div in NOTES:
        if n_file == name and n_line == line and sub in frag:
            return near, div
    return None


def build():
    rows = parse_table()
    assert len(rows) == 135, f"строк в таблице {len(rows)}, ожидалось 135"

    per_file = {}
    for name, line, frag in rows:
        per_file.setdefault(name, []).append((line, frag))
    codes_flat = []
    for name, items in per_file.items():
        codes = LABELS[name].split()
        assert all(c in CODES for c in codes), f"{name}: неизвестный код"
        assert len(codes) == len(items), f"{name}: кодов {len(codes)}, строк {len(items)}"
        codes_flat.extend(codes)
    assert len(codes_flat) == 135

    texts = cc.load_sources()
    folded = [_fold(t) for t in texts.values()]

    out_rows = []
    per_file_pos = {name: 0 for name in per_file}
    for name, line, frag in rows:
        code = LABELS[name].split()[per_file_pos[name]]
        per_file_pos[name] += 1
        yo = "да" if yo_match(frag, folded) else "нет"
        note = ""
        found = find_note(name, line, frag)
        if found:
            near, div = found
            note = f"Ближайший текст: {near}. Расхождение: {div}"
        out_rows.append((name, line, frag, code, yo, note))
    return out_rows


def write(out_rows, path=OUT):
    counts = {c: 0 for c in CODES}
    for r in out_rows:
        counts[r[3]] += 1
    yo_yes = sum(1 for r in out_rows if r[4] == "да")
    lines = [
        "# Разметка ненайденных цитат этапа 12 (Т-21)",
        "",
        "Скрипт: tools/razmetka_citaty.py. Вход: docs/v4/citaty_proverka_t21.md (раздел «Не найдено в sources», 135 строк).",
        "Тексты отчётов и находок не менялись.",
        "",
        "Виды: Ц = цитата закона или нормативного акта; Т = название или термин; С = слова отчёта "
        "(оценка, статус, вопрос, число, пересказ). Колонка «ё» показывает, совпадает ли фрагмент с текстом "
        "sources/ после замены ё на е и приведения к нижнему регистру.",
        "",
        f"Итого: {len(out_rows)} строк. Ц: {counts['Ц']}. Т: {counts['Т']}. С: {counts['С']}. "
        f"С совпадением после замены ё: {yo_yes} из {len(out_rows)}.",
        "",
        "## Строки разметки",
        "",
        "| № | Файл | Строка | Фрагмент | Вид | ё | Примечание |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, (name, line, frag, code, yo, note) in enumerate(out_rows, 1):
        lines.append(f"| {i} | {name} | {line} | «{frag}» | {code} | {yo} | {note} |")
    lines += [
        "",
        "## Вывод",
        "",
        "- Цитаты закона (Ц) сверены с sources/: в примечаниях указан ближайший текст и расхождение. "
        "Дословных совпадений, кроме буквы ё, мало: в большинстве случаев это сокращения и пересказ.",
        "- Внешние тексты (ОЭСР, англ. цитаты): в облаке нет, записаны в NEED_SOURCES.md.",
        "- Два расхождения с решениями маслихатов: строка 19 (процент назван в тексте решения) и строки 102, 113 "
        "(«выборочно» не соответствует ст. 602 п. 6 для индивидуальных решений). Тексты отчётов не менялись, "
        "правка за аудитом.",
        "- Часть «не найдено» в check_citaty.py только из-за буквы ё (колонка «ё»). check_citaty.py не менялся.",
        "",
    ]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8") as f:
        f.write("\n".join(lines))
    return counts, yo_yes


if __name__ == "__main__":
    rows_out = build()
    counts, yo_yes = write(rows_out)
    print(f"строк {len(rows_out)}: Ц {counts['Ц']}, Т {counts['Т']}, С {counts['С']}; "
          f"с ё-нормализацией совпало {yo_yes}; отчёт {OUT}")
