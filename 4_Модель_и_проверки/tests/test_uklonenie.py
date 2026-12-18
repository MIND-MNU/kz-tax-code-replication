"""Нормы против уклонения (11.34): где применено понятие взаимосвязанных сторон (НК ст. 14)."""
import glob
import re

import pytest

SRC = "sources/nk/st_*.txt"
TERM = "взаимосвязанн"      # не «взаимосвяз»: ст. 147 содержит «взаимосвязям» (связь показателей отчётности при горизонтальном мониторинге), к ст. 14 не относится


def _articles_with_term():
    out = set()
    for f in glob.glob(SRC):
        if TERM in open(f, encoding="utf8").read().lower():
            out.add(int(re.search(r"st_(\d+)", f).group(1)))
    return out


def test_term_used_in_13_articles():
    """13 статей вместе со ст. 14 (12 без неё)."""
    assert _articles_with_term() == {12, 13, 14, 228, 258, 263, 264, 323, 368, 511, 740, 781, 782}


@pytest.mark.parametrize("art", [363, 411, 99, 100, 101, 102, 556, 557, 718, 722, 723, 724, 725, 726])
def test_term_absent_where_loopholes_are(art):
    assert art not in _articles_with_term()


def test_no_requalification_mechanism():
    text = " ".join(open(f, encoding="utf8").read().lower() for f in glob.glob(SRC))
    for w in ("переквалифиц", "деловой цел", "экономическая сущность", "экономической сущности"):
        assert w not in text


def test_dividend_split_saving():
    thr = 230000 * 4325
    def tax(d):
        return 0.05 * min(d, thr) + 0.15 * max(d - thr, 0)
    d = 1067441357
    assert round(tax(d), 2) == 60641203.55
    assert round(3 * tax(d / 3), 1) == 53372067.9
    assert round(tax(d) - 3 * tax(d / 3)) == round(0.10 * (d - thr)) == 7269136


def test_table_rows_d3_extra():
    """11.34 (углубление): лазейки Н3.2-5, Н3.2-7, Н3.2-12 в таблице; ст. 29 п. 1 процитирована верно."""
    t = open('docs/v3/protiv_uklonenia.md', encoding='utf-8').read()
    for k in ('| Н3.2-5 |', '| Н3.2-7 |', '| Н3.2-12 |', '| Н3.2-9 |', '| Н3.2-13 |', '| Н3.2-4 |', '| Н3.2-6 (см. Н-20) |', '| Н3.6-5 |', '| Н3.6-7, Н3.2-10 |', '| Н3.6-23 |', '| Н3.6-25 |'):
        assert k in t
    assert 'всеобщее и равное' not in t
    assert 12 * 1_297_500 == 15_570_000 and 2 * 538_500 == 1_077_000
