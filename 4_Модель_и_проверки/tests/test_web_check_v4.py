"""Т-27: страница docs/v4/web/index.html без сети: рисунки на месте, якоря на месте, внешних адресов нет."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_web_v4 as cw  # noqa: E402


def test_page_check_has_no_problems():
    res = cw.check()
    assert res["problems"] == []


def test_all_figures_present_and_captioned():
    res = cw.check()
    assert res["images"] == 15
    assert res["images_missing"] == []
    assert res["images_no_alt"] == []
    assert res["figures"] == res["captions"] == 15


def test_anchors_resolve_to_ids():
    res = cw.check()
    assert res["anchors"] == 3
    assert res["anchors_bad"] == []


def test_report_text_mentions_result():
    text = cw._report(cw.check())
    assert "замечаний нет" in text
    assert "tools/check_web_v4_browser.js" in text
