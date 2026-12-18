"""Б3-94 п. 1: сверка закона об ОСМС (рус/каз): единственное настоящее расхождение чисел отсылок: ст. 27 п. 2-1 (820 / 802); выписки сертификата дословно в sources."""
import pathlib

from nk.analysis import rus_kaz as R

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_osms_refs_only_27_real():
    refs = R.compare_refs('osms_rus.txt', 'osms_kaz.txt')
    real = [r for r in refs if r[1] and r[2]]
    assert real == [('27', ['820'], ['802'])]
    assert len(refs) == 9 and R.compare_order('osms_rus.txt', 'osms_kaz.txt') == []


def test_osms27_certificate_quotes():
    lean = (ROOT / 'lean/Certificates/rus_kaz_osms_27.lean').read_text(encoding='utf-8')
    rus = (ROOT / 'sources/osms_rus.txt').read_text(encoding='utf-8').split('\n')[393]
    kaz = (ROOT / 'sources/osms_kaz.txt').read_text(encoding='utf-8').split('\n')[390]
    assert rus[:60] in lean and 'пункте 2 статьи 820' in rus and '802-бабының 2-тармағында' in kaz
    st4 = (ROOT / 'sources/osms/st_0004.txt').read_text(encoding='utf-8').split('\n')
    assert st4[10][:40] == st4[11][:40] and st4[10].startswith('9) возвратности средств')
