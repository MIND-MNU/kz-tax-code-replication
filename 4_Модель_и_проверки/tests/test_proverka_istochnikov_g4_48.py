"""Г4-48: в docs/v4/istochniki.csv нет адресов с лишним «.md» после .pdf или .html."""
import csv


def test_net_pdf_md_v_adresah():
    with open('docs/v4/istochniki.csv', encoding='utf-8', newline='') as f:
        rows = list(csv.reader(f))
    bad = [i for i, r in enumerate(rows[1:], 2) if len(r) > 4 and r[4].strip().endswith(('.pdf.md', '.html.md'))]
    assert not bad
