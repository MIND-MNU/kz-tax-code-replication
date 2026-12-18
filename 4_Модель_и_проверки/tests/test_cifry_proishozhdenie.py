import csv, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_proishozhdenie():
    subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools/cifry_proishozhdenie.py')], stdout=subprocess.DEVNULL)
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs/v4/cifry_proishozhdenie.csv'), encoding='utf-8')))
    src = list(csv.DictReader(open(os.path.join(ROOT, 'docs/v4/cifry_vyvod.csv'), encoding='utf-8')))
    assert len(rows) == len(src)
    for r in rows:
        assert r['происхождение'].startswith(('есть в данных', 'в данных репозитория нет', 'слишком много', 'мало знаков'))
    # каждое «есть в данных» указывает на существующий файл
    for r in rows:
        if r['происхождение'].startswith('есть'):
            p = r['происхождение'].split(': ')[1].split(';')[0].rsplit(':', 1)[0]
            assert os.path.exists(os.path.join(ROOT, p))
