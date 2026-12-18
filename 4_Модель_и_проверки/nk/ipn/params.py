"""Параметры ИПН работника на 2026 год. Числа только из норм (ссылка рядом)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # Закон о республиканском бюджете на 2026-2028, ст. 7 (в CLAUDE.md указана ст. 8, расхождение записано в JOURNAL.md)
    mrp: int = 4325          # месячный расчётный показатель, тг
    mzp: int = 85000         # минимальная заработная плата, тг
    # НК ст. 363 пп. 1): шкала 10% до 8500 МРП включительно, свыше 15% с превышения
    scale_threshold_mrp: int = 8500
    rate_low: float = 0.10
    rate_high: float = 0.15
    # НК ст. 403: базовый вычет 30 МРП за месяц, за год не более 360 МРП
    base_deduction_month_mrp: int = 30
    base_deduction_year_mrp: int = 360
    # НК ст. 404 п. 1 пп. 1) и 2),3): социальные вычеты за год
    social_deduction_disability12_mrp: int = 5000
    social_deduction_other_mrp: int = 882
    # Социальный кодекс ст. 249 п. 1 пп. 1): ОПВ 10%, доход не более 50 МЗП в месяц
    opv_rate: float = 0.10
    opv_cap_mzp: int = 50
    # Закон об ОСМС ст. 28 п. 1: взносы работников 2% (с 01.01.2021), п. 5-2: доход не более 20 МЗП в месяц
    vosms_rate: float = 0.02
    vosms_cap_mzp: int = 20
    # НК ст. 437 п. 3 абз. 1: базовый вычет у одного налогового агента (переключатель развилки ниже)
    # Развилка Р-1: применять ли ОПВ и ВОСМС как вычет с полной суммы или с суммы до лимита (здесь: исчисленные, т.е. с лимитом)

    @property
    def scale_threshold(self):
        return self.scale_threshold_mrp * self.mrp
