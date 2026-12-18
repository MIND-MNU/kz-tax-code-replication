"""М-3 часть 1: проход по границе дня; все места «не ранее» входят в известный сертификат rus_kaz_ne_ranee.lean."""
import csv
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_ne_ranee_places_known():
    subprocess.run([sys.executable, str(ROOT / 'tools/granica_dnya.py')], check=True, capture_output=True)
    rows = [r for r in csv.DictReader((ROOT / 'docs/v4/granica_dnya_mesta.csv').open(encoding='utf-8')) if r['класс'] == 'не ранее' and r['рус'] != '0']
    assert len(rows) == 9      # десятое место, ст. 481 п. 2 пп. 2), передано словом «ерте емес» (счёт равен), но тоже в сертификате
    lean = (ROOT / 'lean/Certificates/rus_kaz_ne_ranee.lean').read_text(encoding='utf-8')
    for r in rows:
        assert f"НК ст. {r['статья']} п." in lean, r['статья']


def test_porog_operatory_sovpadayut():
    """М-3 часть 2: у чисел с оператором порога в обоих текстах (свыше/не более/не менее) операторы не конфликтуют."""
    subprocess.run([sys.executable, str(ROOT / 'tools/granica_porog.py')], check=True, capture_output=True)
    rows = list(csv.DictReader((ROOT / 'docs/v4/granica_porog_mesta.csv').open(encoding='utf-8')))
    assert rows == []


def test_29_fevralya_net():
    for f in list((ROOT / 'sources/nk').glob('st_*.txt')) + [ROOT / 'sources/nk2025_kaz.txt']:
        t = f.read_text(encoding='utf-8')
        assert '29 февраля' not in t and '29 ақпан' not in t, f.name


def test_data_predlogi_tolko_izvestnye():
    """М-3 часть 3: у дат с предлогом конфликты двух текстов только в уже известной Н3.2-22 (ст. 23 п. 2, ст. 144 п. 3)."""
    subprocess.run([sys.executable, str(ROOT / 'tools/granica_data.py')], check=True, capture_output=True)
    rows = list(csv.DictReader((ROOT / 'docs/v4/granica_data_mesta.csv').open(encoding='utf-8')))
    assert sorted((r['корпус'], r['статья'], r['ключ']) for r in rows) == [('НК', '144', '3'), ('НК', '23', '2')]
    lean = (ROOT / 'lean/Certificates/rus_kaz_ne_ranee.lean').read_text(encoding='utf-8')
    assert 'НК ст. 23 п. 2' in lean and 'НК ст. 144 п. 3' in lean


def test_granica_porog_odin_249():
    """В4-43 п. 2: 249 чисел с оператором только в одном тексте, 130 статей, у всех 249 мест разбор записан."""
    import csv
    import subprocess
    import sys
    subprocess.run([sys.executable, 'tools/granica_porog_odin.py'], check=True, capture_output=True)
    rows = list(csv.DictReader(open('docs/v4/granica_porog_odin.csv', encoding='utf-8')))
    assert len(rows) == 249
    assert len({r['статья'] for r in rows}) == 130
    assert all(r['разбор'] for r in rows)


def test_data_odin_chast4():
    """М-3 часть 4 (В4-43 п. 3): даты только в рус тексте (85 мест) и «со дня» против «бастап» (79 мест) разобраны; реальное расхождение одно: СК ст. 256 п. 8 (Н3.6-27)."""
    subprocess.run([sys.executable, str(ROOT / 'tools/granica_data_odin.py')], check=True, capture_output=True)
    a = list(csv.DictReader((ROOT / 'docs/v4/granica_data_odin.csv').open(encoding='utf-8')))
    b = list(csv.DictReader((ROOT / 'docs/v4/granica_sodnya_odin.csv').open(encoding='utf-8')))
    assert len(a) == 85 and len(b) == 79
    assert all(r['класс'] for r in b)
    izv = [r for r in b if r['класс'].startswith('известная')]
    assert [(r['корпус'], r['статья'], r['ключ']) for r in izv] == [('СК', '256', '8')]
    assert 'СК ст. 256 п. 8' in (ROOT / 'docs/v3/nahodki.md').read_text(encoding='utf-8')
