# Покрытие тестами ядра nk/ (Т-6, пересчёт по Г4-46, исполнитель 6, 08.12.2026)

Прогон: `python3 -m pytest --cov=nk --cov-report=json:...`, 6 359 passed, 2 skipped, 7 упавших в порядке прогона (после пересборки web-данных и правки пунктуации проходят). Общее покрытие строк nk/: 86.5% (15,432 из 17,842 строк, 318 файлов).
Таблица по пакетам и файлам закоммичена: docs/v4/pokrytie_nk_pakety.csv, docs/v4/pokrytie_nk_files.csv (сборка tools/pokrytie_nk.py из cov.json). Сумма строк таблицы равна итогу. Логика формул не менялась.
Воспроизведение: Python 3.13.18, pytest 9.1.1, pytest-cov 7.1.0, coverage 7.18.0; команда `python3 -m pytest -q --cov=nk --cov-report=json:cov.json`, затем `python3 tools/pokrytie_nk.py cov.json`. Контрольный перепрогон 08.12.2026 на коммите 9d0a8b68: 6 415 passed, 2 skipped; покрытие 86,8% (15 546 из 17 910 строк, 318 файлов), нулевых файлов 23. Таблицы ниже и в CSV остались от прогона на 6 359 тестах (86,5%), разница 0,3 п. п. из-за новых тестов и модулей, пересборка не делалась, чтобы не менять числа отчёта без пересчёта текста.
Прежняя версия отчёта перечисляла не все пакеты (сумма 15 609 при итоге 17 816); исправлено.

## По пакетам

| Пакет | Файлов | Строк | Покрытие |
|---|---:|---:|---:|
| nk/core | 4 | 79 | 100.0% |
| nk/ecom | 2 | 24 | 100.0% |
| nk/ipn | 14 | 647 | 99.1% |
| nk/kpn2 | 15 | 612 | 99.0% |
| nk/subsoil | 13 | 756 | 98.8% |
| nk/nonres | 11 | 777 | 97.9% |
| nk/land | 2 | 188 | 97.9% |
| nk/kpn | 19 | 871 | 97.6% |
| nk/regimes | 6 | 246 | 97.6% |
| nk/gambling | 2 | 39 | 97.4% |
| nk/nds | 13 | 817 | 97.3% |
| nk/eaeu | 3 | 259 | 97.3% |
| nk/transport | 2 | 208 | 97.1% |
| nk/admin | 23 | 1 026 | 96.9% |
| nk/social | 4 | 242 | 96.7% |
| nk/fees | 8 | 791 | 96.5% |
| nk/prefs | 4 | 193 | 96.4% |
| nk/population | 5 | 168 | 94.6% |
| nk/verify | 4 | 135 | 94.1% |
| nk/excise | 2 | 151 | 93.4% |
| nk/(верхний уровень) | 11 | 784 | 81.9% |
| nk/property | 3 | 309 | 80.3% |
| nk/analysis | 83 | 6 170 | 78.7% |
| nk/applied | 65 | 2 350 | 70.8% |
| **Итого** | 318 | 17 842 | 86.5% |

Налоговые формулы (nk/core, ipn, kpn, kpn2, nds, admin, social, fees, regimes, eaeu, transport, land, prefs, gambling, excise, nonres, subsoil) покрыты на 93-100%, самый низкий nk/excise (93,4%, вторая волна: акцизы, главы 53-55, PLAN2.md); в волну входящие пакеты 96,5-100%. Исключения: nk/property 80,3% (имущественные налоги, вторая волна) и модули верхнего уровня nk/ 81,9% (compare, total, marginal, transition, residency, vat_pop, links, plots_itog, run, run2): их низкое покрытие тянут marginal.py, links.py, plots_itog.py (0%).
Низкое покрытие в nk/analysis (78,7%) и nk/applied (70,8%): сценарные и отчётные скрипты.

## Файлы с нулевым покрытием (23)

nk/analysis: mutants_rerun.py, mutants_svodka.py, rus_kaz_razbor.py. nk/applied: run.py в arenda, carrier, impvat, ithub, marketplace, medicine, pererabotchik, zerno; zerno/run_nds.py, run_refund_speed.py, run_scenarios.py, run_vozvrat.py, run_zagranica.py; intl/run_fari.py, run_oecd_vat.py, run_ra_gap.py, run_taxing_wages.py. Верхний уровень: nk/links.py, nk/marginal.py, nk/plots_itog.py. Ближе всего к расчёту nk/marginal.py (предельные нагрузки по сетке доходов поверх nk/total.py, сам налог считает ядро); отдельной налоговой нормы в нём нет, но прежнее утверждение «все в nk/analysis и nk/applied» было неточным: три файла лежат в верхнем уровне nk/.

## Непокрытые места в налоговых пакетах (сделано и нет)

- Сделано (tests/test_vetvi_formul_t6.py, 6 тестов): ветви ошибок неизвестного вида НДС (nds/core.py), неизвестной
  развилки КПН (kpn/rates.py: social_org_kpn, agri_with_subsidies), КИК (ipn/reductions.py: cfc_ipn), неизвестного
  подпункта ст. 400 (reduction_400), ветвь переработки с дальнейшим вывозом без электронного уведомления (nds/zero_rate.py).
- Не сделано: остальные одиночные строки ошибок (около 60 файлов с 1-10 непокрытыми строками, список в cov.json
  прогона, он не коммитится). Они не меняют цифр: это ветви ValueError и редкие ветви пограничных условий.
  Если аудитор сочтёт нужным, следующим шагом добавить тесты по файлам с наибольшим числом строк: nk/admin/obligation.py (12),
  nk/fees/gosposhlina_667.py (10), nk/excise/tax.py (10), nk/nds/turnover.py (7), nk/transport/tax.py (7).

## Оговорки

- Покрытие строк, не ветвей: `--cov-branch` не включался. Тесты на ветви не означают полноты проверки формул.

