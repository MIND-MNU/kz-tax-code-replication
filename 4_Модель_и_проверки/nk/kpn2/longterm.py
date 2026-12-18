"""КПН: долгосрочные контракты строительного подряда (НК ст. 294-296)."""
from datetime import date
from typing import Optional

METHODS = ('actual', 'completion')
MIN_MONTHS = 12


def is_long_term_contract(is_construction_contract: bool, term_months: float) -> bool:
    """НК ст. 294 п. 1: долгосрочный контракт: договор строительного подряда сроком более 12 календарных месяцев."""
    return is_construction_contract and term_months > MIN_MONTHS


def contract_end_date(last_stage_act: Optional[date], commissioning_act: Optional[date]) -> Optional[date]:
    """НК ст. 294 п. 1 часть вторая: датой окончания срока долгосрочного контракта является наиболее поздняя из дат: подписания акта выполненных работ за последний этап (весь объём), подписания акта
    приёмки объекта в эксплуатацию."""
    dates = [d for d in (last_stage_act, commissioning_act) if d is not None]
    return max(dates) if dates else None


def chosen_method(register_method: Optional[str]) -> str:
    """НК ст. 294 п. 3: метод (фактический или завершения) выбирается подрядчиком по каждому контракту отдельно, указывается в налоговом регистре и не меняется в течение срока контракта;
    при отсутствии регистра или информации в нём: фактический метод."""
    return register_method if register_method in METHODS else 'actual'


def deductible_costs(costs_in_period: float, costs_after_end: float = 0.0) -> float:
    """НК ст. 294 п. 4-5: расходы относятся на вычеты по главе 26 с особенностями глав 29-31; расходы после даты завершения контракта не учитываются (costs_after_end исключаются)."""
    return max(costs_in_period, 0.0)


def actual_method_income(receivable_in_period: float, deducted_costs_in_period: float, total_contract_income: float, recognized_before: float,
                         reading_72: str = 'B', capped_before: bool = False, after_contract_term: bool = False) -> dict:
    """НК ст. 295 п. 1-2: фактический метод: доход периода = доход, подлежащий получению (полученный) за период, но не менее расходов, отнесённых на вычеты за период; если накопленный доход превышает
    общий доход по контракту за весь срок: в периоде превышения доход = положительная разница между общим доходом по контракту и включённым ранее; в последующих периодах 0.
    Возвращает {'income': ..., 'capped': bool}.
    Развилка Р3.9-72 (п. 2 «доход ..., определенный в соответствии с пунктом 1 настоящей статьи, превышает общую сумму дохода», reading_72): 'B' (по умолчанию):
    сравнивается накопленный доход (включённый ранее плюс доход периода); 'A': сравнивается доход одного отчётного периода. Для варианта А признак
    capped_before сообщает, что превышение уже было в одном из прошлых периодов (пп. 2): тогда 0; в варианте Б это видно из recognized_before.
    Пример: общий доход 100 млн, включено ранее 60 млн, доход периода 60 млн: Б 40 млн (превышение), А 60 млн (превышения нет).
    after_contract_term: доход подлежит получению после даты окончания срока контракта (ст. 294 п. 1 ч. 2, contract_end_date): правило превышения п. 2 действует только
    «в течение срока действия долгосрочного контракта» (sources/nk/st_0295.txt, строка 3), доход признаётся по п. 1. Пример: общий доход 100, включено ранее 100,
    доход 10 после окончания срока: 10 (в сроке: 0)."""
    if reading_72 not in ('A', 'B'):
        raise ValueError(reading_72)
    period = max(receivable_in_period, deducted_costs_in_period, 0.0)
    if after_contract_term:
        return {'income': period, 'capped': False}
    if reading_72 == 'A':
        if capped_before:
            return {'income': 0.0, 'capped': True}
        if period > total_contract_income:
            return {'income': max(total_contract_income - recognized_before, 0.0), 'capped': True}
        return {'income': period, 'capped': False}
    if recognized_before + period > total_contract_income:
        return {'income': max(total_contract_income - recognized_before, 0.0), 'capped': True}
    return {'income': period, 'capped': False}


def completion_share(costs_to_date: float, costs_to_finish: float, last_period: bool = False) -> float:
    """НК ст. 296 п. 2-3: доля исполнения = А / (А + Б): А расходы по контракту (МСФО) в прошлых и отчётном периодах, Б расходы последующих периодов для завершения (по проектно-сметной документации);
    в периоде окончания контракта доля равна 1."""
    if last_period:
        return 1.0
    return costs_to_date / (costs_to_date + costs_to_finish) if (costs_to_date + costs_to_finish) > 0 else 0.0


def completion_method_income(total_contract_income: float, share_at_end_of_period: float, recognized_before: float) -> float:
    """НК ст. 296 п. 1: доход периода = общая сумма дохода по контракту за весь срок × доля исполнения на конец периода минус доход по контракту за прошлые периоды (может быть отрицательным при снижении
    доли после пересмотра смет: Н2.3-14). Пример: контракт на 1 000 млн, доля 40%, ранее 300 млн: доход 100 млн."""
    return total_contract_income * share_at_end_of_period - recognized_before


def apply_changes(income_changes: float, expense_changes: float) -> tuple:
    """НК ст. 294 п. 6: изменения сумм доходов и расходов в течение срока учитываются с налогового периода, в котором они произошли (без пересчёта прошлых периодов)."""
    return income_changes, expense_changes
