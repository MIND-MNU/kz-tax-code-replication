"""К-4 (исполнитель 17): дефекты воспроизведения, найденные аудитором 3 (docs/v4/audit3.md, запуск 86).

(1) nk/applied/impvat/otrasli.py писал дни как «171.0»: после Г4-53 (c9681bd8) срок raw_3c_export считается
средневзвешенным делением и приходит float; tools/fig_v4.py читал поле через int() и падал. Целое число дней
теперь отдаётся int (nk/applied/impvat/model.py::_res), fig_v4 читает поле через float().
(2) nk.applied.intl.run_oecd_vat падал на печати tp['разница_тг']: В4-14 (9ae6699a) заменил ключ на два.
Генераторы пишут во временную папку: тесты не трогают отслеживаемые файлы.
"""
import csv
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_otrasli_csv_celye_dni_i_sovpadaet_s_zakommichennym(tmp_path):
    from nk.applied.impvat.otrasli import write
    out = tmp_path / 'otrasli.csv'
    write(out)
    rows = list(csv.DictReader(out.open(encoding='utf-8')))
    days = {r['отрасль']: r['дни'] for r in rows}
    assert days['машиностроение: комплектующие, продукция на экспорт'] == '171'
    assert days['пищевая переработка: сырьё, экспорт, упрощённый возврат'] == '115'
    assert not any(d.endswith('.0') for d in days.values())
    # пересборка совпадает с закоммиченным файлом побайтно
    assert out.read_bytes() == (ROOT / 'docs/v4/impvat/otrasli.csv').read_bytes()


def test_model_drobnye_dni_ostayutsya_drobnymi():
    from dataclasses import replace
    from nk.applied.impvat.model import Params, run
    whole = run('raw_3c_export', Params())
    assert whole['дни'] == 171 and isinstance(whole['дни'], int)
    part = run('raw_3c_export', replace(Params(), export_share=0.3))
    assert isinstance(part['дни'], float) and not part['дни'].is_integer()


def test_fig_v4_chitaet_dni_s_tochkoj(tmp_path):
    # на файле с «171.0» (как писал генератор до правки) отбор строк рисунка не падает и тот же, что на целых
    src = (ROOT / 'docs/v4/impvat/otrasli.csv').read_text(encoding='utf-8')
    dotted = tmp_path / 'otrasli.csv'
    dotted.write_text(src.replace(',постоянно,171,', ',постоянно,171.0,').replace(',постоянно,115,', ',постоянно,115.0,'), encoding='utf-8')
    assert ',171.0,' in dotted.read_text(encoding='utf-8')
    code = (ROOT / 'tools/fig_v4.py').read_text(encoding='utf-8')
    assert 'if float(r["дни"] or 0) > 0]' in code

    def pick(path):
        return [r['отрасль'] for r in csv.DictReader(open(path, encoding='utf-8')) if float(r['дни'] or 0) > 0]
    assert pick(dotted) == pick(ROOT / 'docs/v4/impvat/otrasli.csv')


def test_run_oecd_vat_bez_keyerror(tmp_path):
    from nk.applied.intl import run_oecd_vat as r
    sb, zb, ps, tp = r.main(tmp_path)
    s = r.summary(tp)
    assert 'разница бремени бизнеса' in s and 'разница налога в цене' in s
    assert sorted(p.name for p in tmp_path.iterdir()) == ['import_vs_vnutri.csv', 'populyaciya.csv', 'porog_para.csv',
                                                          'sdelki_12_1_1a.csv', 'shemy_12_2a.csv']
    # дни в import_vs_vnutri целые, как в закоммиченном файле; все пять файлов совпадают с закоммиченными побайтно
    # (shemy_12_2a.csv пересобран в К-4.6: строка reduced_sale появилась в ядре после записи файла)
    for p in tmp_path.iterdir():
        assert p.read_bytes() == (ROOT / 'docs/v4/intl/oecd_vat' / p.name).read_bytes(), p.name


def test_run_oecd_vat_kak_modul_kod_0(tmp_path):
    # запуск модулем целиком (как в scripts и аудите), но с выводом во временную папку
    prog = ('import sys, pathlib; sys.path.insert(0, %r); from nk.applied.intl import run_oecd_vat as r; '
            'sb, zb, ps, tp = r.main(pathlib.Path(%r)); print(r.summary(tp))') % (str(ROOT), str(tmp_path))
    res = subprocess.run([sys.executable, '-c', prog], cwd=ROOT, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
