# В3-12: переключатели и альтернативная ветка в тестах (исполнитель 7, 08.12.2026)

Таблица: `docs/v3/razvilki_obe_vetvi.csv` (143 строки реестра `docs/v3/perekljuchateli.csv`).
Скрипт: `scripts/razvilki_obe_vetvi_v3.py`. Проверка таблицы: `tests/test_razvilki_obe_vetvi_v3.py`.

Что считает скрипт: строка теста, где есть имя функции из реестра и `переключатель=значение` с значением
не из колонки «умолчание». Итог: 133 строки «да», 10 строк «нет» (после В3-106, см. ниже).

Что это не доказывает:
- нижняя оценка: скрипт ищет только вызов с именованным аргументом (`reading='one'`). Позиционный вызов
  (`non_working_days(year, 'one')` в `tests/test_properties_switches_v3c.py`) не распознан. Так, календарь
  (см. выше) и `dr_remit_deadline`, `initial_cost_trust_return`,
  `fx_gain_tenge` проверены тестами, но в таблице «нет»;
- «да» не означает, что тест проверяет ответ. Ветка может быть вызвана без сравнения результатов.

Вывод: В3-12 остаётся открытым. Таблица свойств по всем развилкам (docs/v3/svoystva.md) не закрыта;
строки «нет» нужно проверить вручную или дописать тесты, после этого пункт можно закрыть.

## В3-106 (запуск 7, 08.12.2026): проверка мутацией

Столбец «альтернативная ветка = да» теперь ставится только после мутации: `scripts/mutate_switch_v3.py` (плагин pytest) подменяет функцию так, что
переключатель всегда равен умолчанию, и прогоняет файлы из столбца «файлы». «Да» только если тест упал. Результат в столбце «мутация»:
103+ строк «падает», 5 строк «не применима» (умолчание не задано), строки «нет» не проверялись. Девять строк, где мутация проходила, исправлены
тестами на расходящихся входах (`tests/test_properties_divergence_v3q.py`, 11 тестов): initial_cost_trust_return, transition_initial_cost,
exempt_income_reduction (пп. 13, 2027-2028), group_dividends_reduction (p5_condition_met), held_at_least, housing_exempt_ddu, ddu_assignment_exempt
(01.01.2022 -> 31.12.2024 и подобные), uranium.v2_2026 (А 110, Б 130), paper_entry_deadline обеих модулей (07.02.2026: 22.02 и 23.02).
kz_allowance: параметр reading мёртвый, развилки за ним нет; параметр убран из nk/applied/intl/emtr.py, строка реестра удалена (144 -> 143).


Вторая партия (тот же запуск): для строк без ключевого вызова мутация прогнана по файлам, где функция вызывается по имени (позиционные вызовы, до 6 файлов;
общие имена run, add, burden не прогонялись). Новые тесты на расходящихся входах: real_estate_gain, vehicle_gain, vehicle_gain_taxable (01.01.2024 ->
31.12.2025 и 31.12.2024), ndpi_oil (цена 47 между столбцами), org_tax и person_tax (coef_on_surcharge, легковой 3000 куб. см 2010 года), add_workdays
(25.03.2026), fee (cat23_reading, II категория: Б даёт ValueError), mining_fee (возобновляемая энергия без лицензии: А 25 000 000, Б 1 000 000).
Осталось 10 строк «нет» из 143, по причинам:
- без умолчания у переключателя, мутация неприменима: forma_150.three_years (reading обязателен, три года проверены в test_properties_switches_v3p.py), povedenie.mechanism
  (row_variant: входное значение, не развилка), eaeu.vat.import_date_by_transport (mode: вид транспорта, результат от него не зависит), nonres.withholding._voluntary_event (reading обязателен, оба значения в test_properties_switches_v3o.py);
- мутация по имени не падает: koap_sostavy.table (variant), zerno.refund_speed.scenario (reading);
- не прогонялись, общие имена: selhoz.model.burden (reading_sn: мёртвый переключатель, В3-12 запись v3f), zerno.run_vozvrat.add, zerno.scenarios.run (reading, d_variant).
Это остаток для следующего прохода, пункт В3-12 остаётся открытым.

## Запуск 7, 08.12.2026 19:50: ещё две строки из остатка

tests/test_koap_table_variant_b_v3.py (3 теста): koap_sostavy.table('B') (форма 792 строки, различия с A только в составах ст. 277 ч. 1, 278 ч. 1, 287 ч. 1; ст. 287 ч. 1 даёт 0, ст. 278 ч. 1 малое 20 МРП) и zerno.refund_speed.scenario(reading='B') (возвраты и высвобождение капитала отличаются от A, отношение сохраняется). Остаток «нет»: 8 строк (без умолчания или мёртвый переключатель, см. выше). Пункт остаётся открытым.

## Запуск 7, 08.12.2026 21:00: ещё две строки из остатка

tests/test_zerno_run_variants_v3.py (3 теста): zerno.scenarios.run, переключатель reading (A и B дают разные строки) и d_variant (full и control расходятся только в наборах с мерой D; выигрыш «full» больше «control»). Итог: 135 строк «да», 8 строк «нет» из 143: четыре без умолчания (forma_150.three_years, povedenie.mechanism, import_date_by_transport, _voluntary_event: входные данные, не развилки, обе ветки в других тестах), run_vozvrat.add (параметр rule: локальная функция печати строки таблицы, не развилка), selhoz.model.burden reading_sn (мёртвый переключатель, запись v3f), koap_sostavy.table и refund_speed.scenario (проверены в test_koap_table_variant_b_v3.py, мутация по имени не падает: позиционные вызовы). Все восемь разобраны по существу; за каждой строкой есть тест либо довод, что развилки нет.

## Запуск 7, 09.12.2026: В3-108

1. Строки koap_sostavy.table (variant) и refund_speed.scenario (reading) переведены в «да» (файл tests/test_koap_table_variant_b_v3.py, мутация «падает»: подмена на умолчание роняет тесты). Итог: 137 строк «да», 5 строк «нет» из 142.
2. nk/applied/selhoz/model.py burden: мёртвый параметр reading_sn убран (развилки за ним нет), строка удалена из реестра docs/v3/perekljuchateli.csv, таблицы свойств и v3_switch.csv: 143 -> 142; тест test_burden_reading_sn_bez_effekta удалён.
