"""Пакет воспроизводимости публикации 2 (Т-17): карта, скрипт пересборки, цель make reproduce4, README."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / 'docs' / 'v4' / 'reproduce_map.csv'
SCRIPT = ROOT / 'scripts' / 'reproduce_v4.sh'
README = ROOT / 'README_REPRODUCE_v4.md'
MAKEFILE = ROOT / 'Makefile'
STATUSES = {'генератор найден', 'вручную', 'описание'}


def _outputs_on_disk():
    v4 = ROOT / 'reports' / 'v4'
    return {p.relative_to(ROOT).as_posix() for p in v4.rglob('*')
            if p.is_file() and p.name != '.keep' and '__pycache__' not in p.parts}


def _rows():
    with MAP.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def test_map_covers_every_output_in_reports_v4():
    listed = {r['выход'] for r in _rows()}
    assert listed == _outputs_on_disk()


def test_map_statuses_are_known_and_generated_rows_have_module():
    for r in _rows():
        assert r['статус'] in STATUSES, r['выход']
        if r['статус'] == 'генератор найден':
            assert r['модуль'], r['выход']
            assert (ROOT / r['модуль']).is_file(), r['модуль']
        else:
            assert r['модуль'] == '', r['выход']


def test_every_generator_is_run_by_reproduce_script():
    text = SCRIPT.read_text(encoding='utf-8')
    for r in _rows():
        if r['статус'] != 'генератор найден' or r['модуль'].startswith('nk/population/'):
            continue
        mod = r['модуль']
        dotted = mod[:-3].replace('/', '.')
        assert mod in text or dotted in text, f'{mod} не запускается в {SCRIPT.name}'


def test_reproduce_script_and_makefile_target():
    assert SCRIPT.is_file()
    assert 'reproduce_v4.sh' in MAKEFILE.read_text(encoding='utf-8')
    assert 'reproduce4:' in MAKEFILE.read_text(encoding='utf-8')
    assert 'PYTHONHASHSEED=0' in SCRIPT.read_text(encoding='utf-8')


def test_readme_names_target_and_known_drift():
    text = README.read_text(encoding='utf-8')
    assert 'make reproduce4' in text
    assert 'docs/v4/cifry_sverka.md' in text
    # К-4 (10.12.2026): расхождение otsylki_kpn.svg снято пересборкой, README называет положение по видам файлов
    assert 'reports/v4/viz/*.svg' in text and 'Какие рисунки перерисовываются' in text
    assert 'Что отстаёт и скриптом не пересобирается' in text
    assert '—' not in text


def test_razmetka_citaty_is_not_generator_of_reports():
    """Г4-49: tools/razmetka_citaty.py только хранит разметку, отчёты не пишет."""
    assert all(r['модуль'] != 'tools/razmetka_citaty.py' for r in _rows())
    import re
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    import reproduce_map_v4 as rm
    p = ROOT / 'tools' / 'razmetka_citaty.py'
    src = [(p, p.read_text(encoding='utf-8'))]
    assert rm.find_writer('reports/v4/arenda.md', src) is None
    assert re.search(r'matplotlib', README.read_text(encoding='utf-8'))


def test_path_in_dict_after_last_def_is_not_a_generator():
    """Г4-49 (возврат): путь выхода в словаре верхнего уровня после последней def не относится к этой функции, и путь должен
    стоять в аргументе записи. tools/check_citaty.py держит такие пути ключами словаря, генератором он не считается."""
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    import reproduce_map_v4 as rm
    text = ("def write_report():\n    (ROOT / 'reports/v4/a.md').write_text('x')\n\n"
            "TABLE = {('reports/v4/b.md', 'w'): 1}\n")
    assert rm.block_at(text, text.index('a.md'))[0] == 'write_report'
    assert rm.block_at(text, text.index('b.md'))[0] == '-'
    assert rm.in_write_argument(text, text.index('a.md'), text)
    assert not rm.in_write_argument(text, text.index('b.md'), '')
    rows = {r['выход']: r for r in _rows()}
    for name in ('avtoperevozchik', 'marketplace', 'medicina', 'ndsimport', 'vozvrat_otrasli'):
        r = rows[f'reports/v4/{name}.md']
        assert r['модуль'] != 'tools/check_citaty.py', name
