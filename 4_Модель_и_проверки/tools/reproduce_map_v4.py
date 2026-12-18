"""Карта воспроизводимости публикации 2 (reports/v4): выход -> скрипт -> функция -> входные данные.

Для каждого файла в reports/v4 (включая fig/ и viz/) ищем модуль в nk/, tools/, scripts/, который пишет этот файл:
- полный путь или путь внутри reports/v4 в кавычках, либо имя файла в кавычках, рядом с записью
  (savefig, write_text, to_csv, open(..., 'w'));
- для PNG и SVG из fig/ и viz/ дополнительно имя без расширения (в fig_v4.py это save(fig, "имя")).
Функция: блок модуля (от «def» до следующего «def» верхнего уровня), где найдена ссылка.
Данные: пути docs/, data/, vendor/, sources/ в кавычках внутри того же блока.

Выход: docs/v4/reproduce_map.csv. Скрипт ничего не запускает, только читает исходники.
Запуск: python3 tools/reproduce_map_v4.py  (шаги пересборки: scripts/reproduce_v4.sh, цель make reproduce4)
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V4 = ROOT / 'reports' / 'v4'
OUT = ROOT / 'docs' / 'v4' / 'reproduce_map.csv'
SRC_DIRS = ['nk', 'tools', 'scripts']
WRITE_RE = re.compile(r"write_text|savefig|to_csv|to_excel|open\([^)]*['\"]w['\"]|\.write\(|save\(")
DATA_RE = re.compile(r"['\"]((?:docs|data|vendor|sources)/[^'\"\s]+)['\"]")
# модули, которые рисуют картинки: для них допустимо совпадение по имени без расширения
RENDER_MODULE_RE = re.compile(r"(make_viz_|fig_v4|make_karta_maslihaty)")
COLUMNS = ['выход', 'статус', 'модуль', 'функция', 'данные']


def outputs():
    files = []
    for p in sorted(V4.rglob('*')):
        if p.is_file() and p.name != '.keep' and '__pycache__' not in p.parts:
            files.append(p.relative_to(ROOT).as_posix())
    return files


def sources():
    for d in SRC_DIRS:
        for p in sorted((ROOT / d).rglob('*.py')):
            if '__pycache__' in p.parts:
                continue
            yield p


def block_at(text, pos):
    """Имя функции верхнего уровня и её текст, в которые попадает позиция pos.

    Тело функции кончается на первой строке без отступа после def (код верхнего уровня после последней def к функции
    не относится, Г4-49: словарь с путями-ключами после write_report_v3 не делает её генератором)."""
    name, begin, end = '-', 0, 0
    for m in re.finditer(r"^def (\w+)", text, flags=re.M):
        if m.start() > pos:
            break
        stop = len(text)
        body = text.find('\n', m.end()) + 1       # заголовок def может занимать несколько строк: строки с отступом или «)» не конец
        for nxt in re.finditer(r"^(?![ \t\n#)\]}])", text[body:], flags=re.M):
            stop = body + nxt.start()
            break
        if pos < stop:
            name, begin, end = m.group(1), m.start(), stop
    if name == '-':
        return '-', ''
    return name, text[begin:end]


WRITE_CALL_RE = re.compile(r"(?:write_text|savefig|to_csv|to_excel|\bopen|\.write|\bsave)$")


def in_write_argument(text, pos, block):
    """Путь стоит в аргументе вызова записи (прямо или через присвоенную переменную, которая затем стоит в аргументе записи)."""
    depth = 0
    for i in range(pos - 1, max(-1, pos - 400), -1):
        ch = text[i]
        if ch in ')]}':
            depth += 1
        elif ch in '([{':
            if depth == 0:
                if ch == '(' and WRITE_CALL_RE.search(text[max(0, i - 20):i]):
                    return True
                # (ROOT / 'путь').write_text(...): круглые скобки закрываются перед вызовом записи
                if ch == '(':
                    d, j = 1, i + 1
                    while j < len(text) and d:
                        d += (text[j] == '(') - (text[j] == ')')
                        j += 1
                    if re.match(r"\s*\.\s*(?:write_text|open|write_bytes)\(", text[j:j + 30]):
                        return True
            else:
                depth -= 1
    line_start = text.rfind('\n', 0, pos) + 1
    m = re.match(r"\s*(\w+)\s*=", text[line_start:pos])
    if m and block:
        var = re.escape(m.group(1))
        for ln in block.splitlines():
            if WRITE_RE.search(ln) and re.search(r"\b" + var + r"\b", ln):
                return True
    return False


def find_writer(out, src):
    """Возвращает (модуль, функция, данные) для выхода или None."""
    rel = out[len('reports/v4/'):]
    base = out.split('/')[-1]
    stem = base.rsplit('.', 1)[0]
    names = [re.escape(f"reports/v4/{rel}"), re.escape(rel), re.escape(base)]
    pattern = re.compile(r"['\"](?:" + "|".join(names) + r")['\"]")
    # картинки: имя внутри строки JS или пути, например '/admin_nagruzka.png'
    picture = re.compile(r"(?<=[/'\"])" + re.escape(base) + r"(?=['\")])")
    # картинки из шаблона: "otsylki_%s.svg" или 'otsylki_' + n
    prefix = stem.rsplit('_', 1)[0] + '_' if '_' in stem else None
    template = re.compile(r"['\"]" + re.escape(prefix) + r"(?:%s|\{)") if prefix else None
    is_picture = rel.startswith(('fig/', 'viz/')) and base.endswith(('.png', '.svg'))
    for p, text in src:
        mod = p.relative_to(ROOT).as_posix()
        if not WRITE_RE.search(text):
            continue
        m = pattern.search(text)
        exact = m is not None
        if m is None and is_picture and RENDER_MODULE_RE.search(p.name):
            m = picture.search(text) or re.compile(r"['\"]" + re.escape(stem) + r"['\"]").search(text)
            if m is None and template is not None:
                m = template.search(text)
        if m is None:
            continue
        func, block = block_at(text, m.start())
        # путь выхода должен стоять там, где идёт запись: в той же функции есть вызов записи
        # (для кода вне функций: в пределах 300 знаков вокруг пути); словарь с путями-ключами
        # (как tools/razmetka_citaty.py) генератором не считается
        if exact and not in_write_argument(text, m.start(), block or text):
            continue
        data = _data_paths(block) or _data_paths(text)
        return mod, func, '; '.join(data)
    return None


def _data_paths(text):
    found = []
    for d in DATA_RE.findall(text):
        if d not in found:
            found.append(d)
    return found


def main():
    src = [(p, p.read_text(encoding='utf-8', errors='replace')) for p in sources()]
    rows = []
    for out in outputs():
        if out.endswith('/README.md'):
            rows.append({'выход': out, 'статус': 'описание', 'модуль': '', 'функция': '', 'данные': ''})
            continue
        hit = find_writer(out, src)
        if hit:
            mod, func, data = hit
            rows.append({'выход': out, 'статус': 'генератор найден', 'модуль': mod,
                         'функция': func, 'данные': data})
        else:
            rows.append({'выход': out, 'статус': 'вручную', 'модуль': '', 'функция': '', 'данные': ''})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    auto = sum(1 for r in rows if r['статус'] == 'генератор найден')
    manual = sum(1 for r in rows if r['статус'] == 'вручную')
    print(f'выходов: {len(rows)}, с генератором: {auto}, вручную: {manual}, описания: {len(rows) - auto - manual}')
    print(f'записано: {OUT.relative_to(ROOT).as_posix()}')


if __name__ == '__main__':
    main()
