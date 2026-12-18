"""Свежесть вердиктов аудита покрытия: вердикт «подтверждено» относится к телу функции на коммите вердикта.

Для каждой строки docs/audit*_pokrytie.csv и docs/v2/audit*_pokrytie.csv со статусом «код» и вердиктом «подтверждено...»
берётся столбец «где» (файл nk/...py и имена функций, классов, констант). Коммит вердикта: тот, которым строка вердикта
записана в файл аудита последний раз (git blame), а не столбец «коммит» (в нём коммит исполнителя, а не состояние, которое
видел аудитор). Тело каждого названного имени (без докстринга, по AST) на коммите вердикта сравнивается с телом на HEAD. Тело изменилось: вердикт устарел, строку нужно
проверить заново (аудитор сверял другой код). По строке реестра берётся самый поздний вердикт.

Скрипт ничего не пишет в репозиторий. Запуск: python3 tools/verdikt_svezhest.py [--csv] (со --csv печатает строки).
Предел метода: имя ищется в файле из «где»; правка вызываемой функции в другом файле не видна (это видит только граф вызовов).
"""
import ast
import csv
import functools
import glob
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE_RE = re.compile(r'nk/[\w/]+\.py')
NAME_RE = re.compile(r'[A-Za-z_][A-Za-z_0-9]{2,}')


def bodies(src: str) -> dict:
    out = {}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            body = n.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                body = body[1:]
            head = ast.dump(n.args) if isinstance(n, ast.FunctionDef) else ''
            out[n.name] = head + '|' + '|'.join(ast.dump(b) for b in body)
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and t.id.isupper():
                    out[t.id] = ast.dump(n.value)
    return out


@functools.lru_cache(maxsize=None)
def bodies_at(commit: str, path: str):
    if commit == 'HEAD':
        p = ROOT / path
        return bodies(p.read_text(encoding='utf-8')) if p.exists() else None
    r = subprocess.run(['git', 'show', f'{commit}:{path}'], cwd=ROOT, capture_output=True, text=True)
    return bodies(r.stdout) if r.returncode == 0 else None


def audit_files():
    return sorted(glob.glob(str(ROOT / 'docs' / 'audit*_pokrytie.csv')) + glob.glob(str(ROOT / 'docs' / 'v2' / 'audit*_pokrytie.csv')))


def blame(path: str) -> list:
    """Коммит последней записи каждой строки файла (номер строки с 1)."""
    r = subprocess.run(['git', 'blame', '-s', '-l', '--', path], cwd=ROOT, capture_output=True, text=True)
    return [ln.split(' ', 1)[0].lstrip('^') for ln in r.stdout.split('\n') if ln]


def latest_verdicts():
    """Самый поздний вердикт «подтверждено» по строке (волна, статья, пункт, подпункт) со статусом «код»."""
    last = {}
    for f in audit_files():
        wave = 'v2' if '/v2/' in f.replace('\\', '/') else 'v1'
        commits = blame(str(Path(f).relative_to(ROOT)))
        with open(f, encoding='utf-8', newline='') as fh:
            rd = csv.DictReader(fh)
            for r in rd:
                r['_blame'] = commits[rd.line_num - 1] if rd.line_num - 1 < len(commits) else ''
                if (r.get('статус исполнителя') or '').strip() != 'код':
                    continue
                key = (wave, r.get('статья', ''), r.get('пункт', ''), r.get('подпункт', ''))
                if key not in last or (r.get('дата') or '') >= (last[key].get('дата') or ''):
                    last[key] = r
    return {k: r for k, r in last.items() if (r.get('вердикт') or '').strip().lower().startswith('подтверждено')}


def check():
    stale, no_commit, fresh = [], [], 0
    for key, r in sorted(latest_verdicts().items()):
        commit = (r.get('_blame') or r.get('коммит') or '').strip()
        where = r.get('где') or ''
        files = FILE_RE.findall(where)
        names = set(NAME_RE.findall(where))
        if not commit or not files:
            no_commit.append((key, where[:60]))
            continue
        changed = []
        unknown = False
        for path in files:
            old, new = bodies_at(commit, path), bodies_at('HEAD', path)
            if old is None:
                unknown = True
                continue
            if new is None:
                changed.append(path + ' (файла нет)')
                continue
            for name in sorted(names & set(old)):
                if name not in new:
                    changed.append(f'{path}::{name} (удалено)')
                elif old[name] != new[name]:
                    changed.append(f'{path}::{name}')
        if changed:
            stale.append((key, commit, r.get('дата', ''), changed))
        elif unknown:
            no_commit.append((key, where[:60]))
        else:
            fresh += 1
    return stale, no_commit, fresh


if __name__ == '__main__':
    stale, no_commit, fresh = check()
    print(f'строк «код» с последним вердиктом «подтверждено»: {len(stale) + len(no_commit) + fresh}')
    print(f'тело названной функции не менялось после вердикта: {fresh}')
    print(f'вердикт устарел (тело изменено после коммита вердикта): {len(stale)}')
    print(f'коммит вердикта не найден или файл в «где» не назван: {len(no_commit)}')
    if '--csv' in sys.argv:
        w = csv.writer(sys.stdout)
        w.writerow(['волна', 'статья', 'пункт', 'подпункт', 'коммит вердикта', 'дата', 'изменено'])
        for key, commit, date, changed in stale:
            w.writerow([*key, commit, date, '; '.join(changed)])
