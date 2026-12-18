"""Общие функции генераторов сертификатов находок (исполнитель 4): выписки берутся из sources программой, дословно."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'lean/Certificates/nahodki'

PRELUDE = '''set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в образце N3_8_6.lean). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList
'''


def lines(path):
    return (ROOT / path).read_text(encoding='utf-8').split('\n')


def lineno(path, start):
    """Номер (с 1) первой строки, начинающейся с start."""
    for i, l in enumerate(lines(path)):
        if l.startswith(start):
            return i + 1
    raise KeyError((path, start))


def block(path, start, n=1):
    """Строки с первой, начинающейся с start, n штук, через пробел (дословно по строкам файла)."""
    i = lineno(path, start)
    return ' '.join(l.strip() for l in lines(path)[i - 1:i - 1 + n])


def span(path, a, b=None):
    """Подстрока одной строки от a до конца b включительно (или до конца строки)."""
    for l in lines(path):
        if a in l:
            j = l.index(a)
            if b is None:
                return l[j:].strip()
            k = l.index(b, j) + len(b)
            return l[j:k]
    raise KeyError((path, a))


def lit(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


class Cert:
    def __init__(self, fid, fname, norma, src, src_desc, strok, utv, dannye):
        self.fid, self.fname, self.src = fid, fname, src
        self.head = (f'/-! Сертификат находки {fid} (реестр, см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib. Выписки копирует программа scripts/gen_sertifikaty_i4*.py.\n'
                     f'Норма: {norma}\n'
                     f'Официальный текст: {src} ({src_desc}), строки {strok}.\n'
                     f'Утверждение: {utv}\n'
                     f'Данные: {dannye} -/\n')
        self.body = ''
        self.n = 0

    def vyp(self, name, doc, text, src=None):
        src = src or self.src
        assert re.sub(r'\s+', ' ', text) in re.sub(r'\s+', ' ', '\n'.join(lines(src))), text[:60]
        self.body += f'/-- {doc} (дословно из {src}). -/\ndef vypiska_{name} : String := {lit(text)}\n\n'

    def has(self, name, doc, phrase):
        """Теорема: выписка содержит решающие слова."""
        self.n += 1
        self.body += f'/-- {doc} -/\ntheorem soderzhit_{name}_{self.n} : contains vypiska_{name} {lit(phrase)} = true := by decide +kernel\n\n'

    def hasnt(self, name, doc, phrase):
        """Теорема: в выписке нет слов (отсутствие нормы)."""
        self.n += 1
        self.body += f'/-- {doc} -/\ntheorem net_{name}_{self.n} : contains vypiska_{name} {lit(phrase)} = false := by decide +kernel\n\n'

    def raw(self, s):
        self.body += s.strip('\n') + '\n\n'

    def write(self):
        (OUT / f'{self.fname}.lean').write_text(self.head + '\n' + PRELUDE + '\n' + self.body, encoding='utf-8')


def ln(path, n):
    """Строка n (с 1) файла, без краевых пробелов."""
    return lines(path)[n - 1].strip()
