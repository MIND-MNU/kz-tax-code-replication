"""Пунктуация отчётов reports/v3 прямо в генераторах (PLAN4.md, К-4).

П-3 (cf36c19e) прошёл по готовым отчётам скриптом tools/punktuatsiya_p3.py: «;» вне кода, обратных кавычек и «ёлочек»
заменена на точку или запятую, длинное тире на дефис. Генераторы после этого писали прежний текст, и пересборка не совпадала
с закоммиченным файлом. Здесь то же преобразование (функция fix_text из tools/punktuatsiya_t26.py, слова и числа не меняет)
применяется к тексту перед записью: сборка даёт закоммиченный текст. Преобразование идемпотентно."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('punktuatsiya_t26', ROOT / 'tools' / 'punktuatsiya_t26.py')
_t26 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_t26)


def punkt(text: str) -> str:
    """Текст отчёта с пунктуацией П-3. Проверяет, что слова и числа не изменились."""
    out = _t26.fix_text(text)
    ok, why = _t26.check_pair(text, out)
    if not ok:
        raise ValueError('пунктуация изменила текст: ' + why)
    return out
