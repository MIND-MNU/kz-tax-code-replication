"""Validate delivered files and index paths without executing the model."""
import csv
import hashlib
from pathlib import Path
import unicodedata

BASE = Path(__file__).resolve().parent
MODEL = BASE / '4_Модель_и_проверки'
errors = []

def check(ok, info):
    if not ok:
        errors.append(info)

def resolve(name):
    f = (BASE / name).resolve()
    if not f.is_relative_to(BASE):
        raise ValueError(name)
    return f

def table(f):
    with f.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

hashes = (BASE / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
listed = set()
for entry in hashes:
    digest, name = entry.split('  ', 1)
    f = resolve(name)
    listed.add(name)
    check(f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == digest, name)
check(len(listed) == len(hashes), 'Duplicate file in SHA256SUMS')
rows = table(BASE / 'certificates.csv')
check(len(rows) == len({r['id'] for r in rows}) == 534, 'Certificate count')
for r in rows:
    check(1 <= int(r['page_pdf']) <= 253, r['id'])
    for col in ('lean_file', 'source_files', 'audit_csv', 'tests_included'):
        for name in filter(None, r[col].split(' | ')):
            check(unicodedata.normalize('NFC', name) in listed and resolve(name).is_file(), (r['id'], name))
proofs = {r['lean_file'] for r in rows}
check(len(proofs) == 513 and '' not in proofs, 'Distinct proof files')
check(sum(bool(r['audit_csv']) for r in rows) == 479, 'Audit references')
check([r['id'] for r in rows if not r['source_files']] == ['Н4.T4-1'], 'External source record')
for stem, field, counts in [('households', 'hh_id', (2000, 1200)), ('subjects', 'subject_id', (1000, 800))]:
    groups = []
    for prefix, expected in zip(('', 'awkward_'), counts):
        f = MODEL / 'data' / 'population' / (prefix + stem + '.csv')
        ids = {r[field] for r in table(f)}
        check(len(ids) == expected, f.name)
        groups.append(ids)
    check(groups[0].isdisjoint(groups[1]), stem + ' overlapping identifiers')
    print(stem, len(groups[0] | groups[1]))
if errors:
    raise SystemExit('Check failed: ' + str(errors[:15]))
print('OK', len(hashes), 'file hashes,', len(rows), 'certificate entries,', len(proofs), 'Lean paths')
