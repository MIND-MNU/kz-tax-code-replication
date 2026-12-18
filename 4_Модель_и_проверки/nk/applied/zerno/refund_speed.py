"""12.1.1д: эффект ускорения возврата НДС экспортёру до 15, 30, 60 календарных дней. Сумма к возврату на тонну берётся из vat_chain (ядро nk/):
сделка 2 (трейдер), сделка 3 (мука, чтения А и Б ст. 484 п. 2 пп. 7)), сделка 1 (хозяйство плательщик). Срок D: 80 и 180 считаются от подачи требования (декларации), 280 это ожидание уже подтверждённой суммы (после подтверждения; от требования 77 + 281 = 358 дней).
Базовые сроки: 80 календарных дней по закону (55 рабочих дней с праздниками 2026, ст. 128 п. 5), 180 (допущение), 280 (оценка по остатку: остаток 1 000 млрд / возвраты 1 300 в год x 365,
закон Литтла, istochniki.csv). От платежа хозяйству до подачи требования общий лаг одинаков во всех сценариях и в разность не входит."""
from datetime import date

from nk.core.calendar import add_workdays
from nk.applied.zerno.vat_chain import Chain, deal1_farm_exports, deal2_via_trader, deal3_processor

SCEN_DAYS = (15, 30, 60)
LEGAL_DAYS = (add_workdays(date(2026, 5, 15), 55) - date(2026, 5, 15)).days   # НК ст. 128 п. 5: 55 рабочих дней с праздниками 2026, подача 15.05.2026 = 80
BASE_DAYS = {f'закон {LEGAL_DAYS}': LEGAL_DAYS, 'допущение 180': 180, 'остаток 280': 280}
RATES = {'16% (допущение)': 0.16, '25% (кредиты мукомолов 2023)': 0.25}
EXPORT_GRAIN_EQ_T = 15.3e6                 # Минсельхоз РК, 2024/25
SPLIT = {'1': 0.10, '2': 0.70, '3': 0.20}   # доли зернового эквивалента по сделкам: допущение
PAYER_SHARE = 0.5                          # доля закупок у плательщиков НДС: допущение (много хозяйств на КФХ-режиме)
FARM_SHARE = 0.40                          # доля выигрыша хозяйству (route.SHARES)


def refund_per_t(reading='A', c: Chain = Chain()):
    d1 = deal1_farm_exports('oyr_vat', c)['к_возврату']
    d2 = deal2_via_trader('oyr_vat', c)['к_возврату']
    d3 = deal3_processor('oyr_vat', Chain(**{**c.__dict__, 'reading_484_processor': reading}))['к_возврату']
    return {'1': d1, '2': d2, '3': d3 / c.grain_per_flour_t}     # сделка 3 на тонну зерна


def scenario(d_base: float, d_new: float, rate: float, reading='A', c: Chain = Chain()):
    r = refund_per_t(reading, c)
    per_t = {k: v * PAYER_SHARE * rate * (d_base - d_new) / 365 for k, v in r.items()}   # экономия на финансировании, тг на тонну экспорта
    tonnes = {k: EXPORT_GRAIN_EQ_T * SPLIT[k] for k in r}
    freed = sum(r[k] * PAYER_SHARE * tonnes[k] * (d_base - d_new) / 365 for k in r)       # высвобожденный капитал, тг
    avg = sum(per_t[k] * SPLIT[k] for k in r)
    return {'экономия_тг_т_по_сделкам': per_t, 'экономия_тг_т_среднее': avg, 'высвобождено_капитала_тг': freed,
            'прирост_цены_хозяйству_тг_т': avg * FARM_SHARE, 'возвраты_в_год_тг': sum(r[k] * PAYER_SHARE * tonnes[k] for k in r)}
