"""Б3-94 п. 1: сертификат lean/Certificates/rus_kaz_osms_27.lean: закон об ОСМС ст. 27 п. 2-1, рус «статьи 820» и каз «802-бабының» (выписки по номеру строки)."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent


def line(p, n):
    return (ROOT / p).read_text(encoding='utf-8').split('\n')[n - 1]


rus = line('sources/osms_rus.txt', 394)
kaz = line('sources/osms_kaz.txt', 391)
n820 = line('sources/nk/st_0820.txt', 3)
n802 = line('sources/nk/st_0802.txt', 3)
assert 'пункте 2 статьи 820' in rus and '802-бабының 2-тармағында' in kaz
assert n820.startswith('2. Налоговыми агентами') and n802.startswith('2. Превышение вычетов')
q = lambda s, k: '"' + s[:k].replace('"', '\\"') + '"'
txt = f'''/-! Сертификат расхождения рус/каз (Б3-94 п. 1, Н3.4-31). Чистый Lean 4, без Mathlib.
Закон об ОСМС ст. 27 п. 2-1: русский текст ссылается на пункт 2 статьи 820 НК (налоговые агенты единого платежа), казахский на 802-бабының 2-тармағы (перенос превышения вычетов по налогу на сверхприбыль).
Выписки: sources/osms_rus.txt строка 394, sources/osms_kaz.txt строка 391, sources/nk/st_0820.txt и st_0802.txt строка 3 (scripts/gen_sertifikat_osms27.py). Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/
set_option maxRecDepth 100000
def rus_nomer_stati : Nat := 820
def kaz_nomer_stati : Nat := 802
def rus_pravilo_start : String := {q(rus[:60], 60)}
def n820_p2 : String := {q(n820, 70)}
def n802_p2 : String := {q(n802, 70)}
/-- Номера статей в русском и казахском текстах разные. -/
theorem nomera_razlichny : rus_nomer_stati ≠ kaz_nomer_stati := by decide
/-- Цифры одни и те же, порядок разный (820 и 802): перестановка двух последних. -/
theorem cifry_pereставлены : [8, 2, 0] ≠ [8, 0, 2] := by decide
/-- Начала текстов пунктов 2 статей 820 и 802 различны (предметы разные). -/
theorem celi_razlichny : n820_p2 ≠ n802_p2 := by decide
'''.replace('cifry_pereставлены', 'cifry_perestavleny')
(ROOT / 'lean/Certificates/rus_kaz_osms_27.lean').write_text(txt, encoding='utf-8')

# Б3-94 п. 2: закон об ОСМС ст. 4 пп. 9) в русском тексте дважды, в казахском один раз
r1, r2 = line('sources/osms_rus.txt', 53), line('sources/osms_rus.txt', 54)
k9 = line('sources/osms_kaz.txt', 52)
assert r1 == r2 and r1.startswith('9) возвратности средств') and k9.startswith('9) көрсетілетін қызметтерді')
txt2 = f'''/-! Сертификат дефекта текста (Б3-94 п. 2): закон об ОСМС ст. 4 пп. 9) напечатан дважды в русском тексте и один раз в казахском. Чистый Lean 4, без Mathlib.
Выписки: sources/osms_rus.txt строки 53 и 54 (sources/osms/st_0004.txt строки 11 и 12), sources/osms_kaz.txt строка 52 (scripts/gen_sertifikat_osms27.py). Проверка компиляции: на Mac владельца (NEED_SOURCES.md). -/
set_option maxRecDepth 100000
def rus_pp9_a : String := {q(r1, 160)}
def rus_pp9_b : String := {q(r2, 160)}
/-- Две строки пп. 9) в русском тексте совпадают. -/
theorem rus_dubl : rus_pp9_a = rus_pp9_b := by decide
/-- Номера подпунктов ст. 4 по тексту: русский 1)-8), 9), 9); казахский 1)-9). -/
def nomera_rus : List Nat := [1, 2, 3, 4, 5, 6, 7, 8, 9, 9]
def nomera_kaz : List Nat := [1, 2, 3, 4, 5, 6, 7, 8, 9]
theorem devyat_dvazhdy_rus : nomera_rus.count 9 = 2 := by decide
theorem devyat_odin_raz_kaz : nomera_kaz.count 9 = 1 := by decide
'''
(ROOT / 'lean/Certificates/dublikat_osms_4_pp9.lean').write_text(txt2, encoding='utf-8')
