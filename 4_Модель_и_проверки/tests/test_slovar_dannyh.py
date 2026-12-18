"""Словарь данных docs/v4/slovar_dannyh.md покрывает каждый CSV в docs/v4/."""
import glob
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_slovar_lists_every_csv():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "slovar_dannyh.py")],
                         capture_output=True, text=True, check=True).stdout
    csvs = glob.glob(os.path.join(ROOT, "docs", "v4", "**", "*.csv"), recursive=True)
    assert csvs, "в docs/v4 нет CSV"
    for p in csvs:
        rel = os.path.relpath(p, ROOT)
        assert f"## {rel}" in out, rel
    assert f"Всего файлов: {len(csvs)}" in out


def test_pokrytie_otrasley_72_rows():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "pokrytie_otrasley.py")],
                         capture_output=True, text=True, check=True).stdout
    rows = [r for r in out.splitlines() if r]
    assert len(rows) == 73, len(rows)  # заголовок и 72 отрасли БНС
    assert sum(1 for r in rows[1:] if ",да," in r) == 8
