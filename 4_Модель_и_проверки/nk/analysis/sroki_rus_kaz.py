"""11.4 (углубить): сроки «число + единица (день, месяц, год)» в русском и казахском текстах НК, числа цифрами и словами (составные числительные суммируются).
Для каждой статьи множества пар (число, единица) должны совпасть; расхождение = кандидат на ручной разбор."""
import re
import pathlib
import pandas as pd
from nk.analysis import rus_kaz as R

ROOT = pathlib.Path(__file__).resolve().parents[2]
RU_UNITS = {'один': 1, 'одного': 1, 'одному': 1, 'одной': 1, 'одного': 1, 'два': 2, 'две': 2, 'двух': 2, 'двум': 2, 'три': 3, 'трех': 3, 'трёх': 3, 'трем': 3, 'четыре': 4, 'четырех': 4, 'четырёх': 4,
            'пять': 5, 'пяти': 5, 'шесть': 6, 'шести': 6, 'семь': 7, 'семи': 7, 'восемь': 8, 'восьми': 8, 'девять': 9, 'девяти': 9}
RU_TEENS = {'десять': 10, 'десяти': 10, 'одиннадцать': 11, 'одиннадцати': 11, 'двенадцать': 12, 'двенадцати': 12, 'тринадцать': 13, 'пятнадцать': 15, 'пятнадцати': 15, 'шестнадцать': 16, 'шестнадцати': 16, 'восемнадцать': 18, 'восемнадцати': 18}
RU_TENS = {'двадцать': 20, 'двадцати': 20, 'тридцать': 30, 'тридцати': 30, 'сорок': 40, 'сорока': 40, 'пятьдесят': 50, 'пятидесяти': 50, 'шестьдесят': 60, 'шестидесяти': 60, 'семьдесят': 70, 'семидесяти': 70, 'девяносто': 90, 'девяноста': 90}
RU_HUN = {'сто': 100, 'ста': 100}
KZ_UNITS = {'бір': 1, 'екі': 2, 'үш': 3, 'төрт': 4, 'бес': 5, 'алты': 6, 'жеті': 7, 'сегіз': 8, 'тоғыз': 9}
KZ_HUN = {'жүз': 100}
KZ_TENS = {'он': 10, 'жиырма': 20, 'отыз': 30, 'қырық': 40, 'елу': 50, 'алпыс': 60, 'жетпіс': 70, 'тоқсан': 90}
UNIT_RU = [('день', r'(?:календарн\w+\s+|рабоч\w+\s+)*дн\w+|(?:календарн\w+\s+|рабоч\w+\s+)*день'), ('месяц', r'(?:календарн\w+\s+)*месяц\w*'), ('год', r'лет|год\w*')]
UNIT_KZ = [('день', r'(?:күнтізбелік\s+|жұмыс\s+)*күн\w*'), ('месяц', r'(?:күнтізбелік\s+)*ай(?:дан|ға|да|дың|ы|\b)\w*'), ('год', r'жыл\w*')]
N = r'(\d+)'


def number_words(text, kz):
    """Цепочки числительных словами, стоящие перед единицей срока, заменяются цифрами (сумма цепочки)."""
    tens, units, teens, hun = (KZ_TENS, KZ_UNITS, {}, KZ_HUN) if kz else (RU_TENS, RU_UNITS, RU_TEENS, RU_HUN)
    if kz:
        text = re.sub(r'(?<!\w)бір\s+жүз(?!\w)', 'жүз', text, flags=re.I)   # «бір жүз алпыс» = 160, «бір» здесь множитель сотни
    allw = {**tens, **units, **teens, **hun}
    unit_rx = r'(?:жыл|ай|күн|жұмыс|күнтізбелік)' if kz else r'(?:лет|год|месяц|дн|день|рабоч|календарн)'
    def repl(m):
        words = re.findall(r'\w+', m.group(1).lower())
        tot = 0
        for w in words:
            if w not in allw:
                return m.group(0)
            tot += allw[w]
        return f'{tot} {m.group(2)}'
    rx = r'(?<!\w)((?:' + '|'.join(sorted(map(re.escape, allw), key=len, reverse=True)) + r')(?:\s+(?:' + '|'.join(sorted(map(re.escape, allw), key=len, reverse=True)) + r'))*)\s+(' + unit_rx + r')'
    return re.sub(rx, repl, text, flags=re.I)


def pairs(text, kz):
    text = number_words(text, kz)
    s = set()
    for name, rx in (UNIT_KZ if kz else UNIT_RU):
        for m in re.finditer(N + r'(?:-\w+)?\s+(?:' + rx + ')', text, re.I):
            s.add((m.group(1), name))
    return s


def compare():
    ru = R.split_articles(R.SRC / 'nk2025_rus.txt', False)
    kz = R.split_articles(R.SRC / 'nk2025_kaz.txt', True)
    out = []
    for n in ru:
        if n not in kz:
            continue
        a, b = pairs(ru[n], False), pairs(kz[n], True)
        for k in sorted(a - b):
            out.append(dict(статья=n, число=k[0], единица=k[1], вид='только в русском'))
        for k in sorted(b - a):
            out.append(dict(статья=n, число=k[0], единица=k[1], вид='только в казахском'))
    return pd.DataFrame(out)


if __name__ == '__main__':
    d = compare()
    d.to_csv(ROOT / 'data/results/v3_sroki_rus_kaz.csv', index=False)
    print(len(d)); print(d.to_string())
