# Воспроизводимость публикации 1 (этапы 1-11, reports/v3)

Что здесь: как от клона репозитория получить цифры reports/v3, какие выходы пересобираются скриптом и какие нет.
Проверено в облачной среде 08.12.2026 (Linux, Python 3.13.18). Подробная карта: `docs/v3/reproduce_map.csv`.

## Шаги от клона до цифр

1. `перейти в папку `4_Модель_и_проверки``
2. `make setup` (ставит requirements.txt и Catala из `vendor/`, без него нет z3, hypothesis и Catala; тесты падают).
3. `make test` (все тесты, около 5 минут; ожидаемо: 0 failed). Тесты свойств Hypothesis детерминированы: профиль `nk`
   в `tests/conftest.py` (derandomize=True, deadline=None), база `.hypothesis/` на результат не влияет. Усиленный случайный
   поиск контрпримеров отдельно: `make test-search` (по умолчанию N=3000 примеров на тест; `make test-search N=5000 SEED=7`).
   Следствие: зелёный `make test` (и `make test-fast`) случайного поиска не включает. При каждом запуске Hypothesis
   проверяет одни и те же примеры, повторный прогон новых входов не проверяет. Новые входы даёт только
   `make test-search` с новым SEED.
4. `make reproduce`: пересобирает все 15 выходов reports/v3, у которых есть генератор (см. ниже), и печатает, какие
   файлы отличаются от закоммиченных. Затем сверяет карту «выход → генератор» (`tools/reproduce_map.py`).

Версии, на которых проверено (чистое окружение `uv venv --python 3.13` + `uv pip install -r requirements.txt`,
10.12.2026): Python 3.13.15, numpy 2.5.5, pandas 3.1.2, matplotlib 3.11.2, networkx 3.7, pytest 9.2.0,
hypothesis 6.170.35, z3-solver 5.5.0.0, openpyxl 3.1.5, PyYAML 6.0.4, ninja 1.13.2; Catala 1.2.0. В requirements.txt
закреплена только hypothesis (`==6.170.35`: при профиле `nk` примеры совпадают только при одной версии), остальные
пакеты указаны именами, поэтому при другой их версии вывод может измениться. ninja нужен clerk (Catala) при сборке
в тестах Catala: ставится из requirements.txt в bin окружения, окружение должно быть в PATH при `make test`.
`make setup` ставит пакеты через pip, а в окружении от `uv venv` (там pip нет) через `uv pip`.

## Что пересобирается и совпадает побайтно

Положение на 10.12.2026 (PLAN4.md, К-4; проверено полным прогоном `make reproduce` на Linux, Python 3.13, версии ниже
в разделе шагов). С `PYTHONHASHSEED=0` (задан в `scripts/reproduce_v3.sh`) и с любым другим значением совпадают с
закоммиченными:

- `reports/v3/admin.md` (nk/analysis/admin_hh.py)
- `reports/v3/graf.md`, `data/results/v3_graf.csv` (nk/analysis/graf.py)
- `reports/v3/graf_akty.md` (nk/analysis/graf_akty.py)
- `reports/v3/indexaciya_poln.md` (nk/analysis/indexaciya_poln.py)
- `reports/v3/karta_obryvov.md` (nk/analysis/karta_obryvov.py)
- `reports/v3/masshtab.md` (nk/analysis/masshtab_vse.py)
- `reports/v3/regiony_poln.md` (nk/analysis/regiony_poln.py)
- `reports/v3/sravnenie.md` (scripts/compare_indep_nk.py)
- `reports/v3/karta.svg`, `karta_glavy.svg` (tools/make_karta.py)
- остальные таблицы `data/results/`, которые пишут эти модули, кроме семи из следующего раздела
- `docs/v3/reproduce_map.csv` (tools/reproduce_map.py)

Проверка в тестах: `tests/test_graf_poryadok_k4.py` (две сборки graf с разным `PYTHONHASHSEED` совпадают между собой
и с закоммиченными файлами), `tests/test_vosproizvedenie_k4_v3.py` (пять отчётов и карта воспроизведения).

Что для этого сделано в К-4. Раньше совпадения не было по трём причинам, все устранены в генераторах:
- порядок строк graf.md и v3_graf.csv зависел от `PYTHONHASHSEED`: теперь вершины и рёбра графа идут по номерам
  статей, сортировки устойчивые (при равном показателе раньше статья с меньшим номером);
- отчёты graf_akty.md, indexaciya_poln.md, regiony_poln.md, karta_obryvov.md, admin.md после сборки проходил скрипт
  пунктуации П-3 (`tools/punktuatsiya_p3.py`: «;» заменена запятой или точкой): то же преобразование теперь
  применяет сам генератор (`nk/analysis/punkt.py`);
- две замены цитаты на пометку «по смыслу» (Г4-55) в indexaciya_poln.md и regiony_poln.md и раздел Д3-16 в admin.md
  были внесены руками: перенесены в код генераторов.

## Что пересобирается с шумом в последнем знаке (7 таблиц)

Числа совпадают, отличается последний знак записи float (относительное расхождение не больше 5e-14): причина в порядке
сложения в numpy и pandas другой сборки, не в данных. Файлы: `data/results/v3_admin_hh.csv`, `v3_indeksy.csv`,
`v3_krivye.csv`, `v3_krivye_obryvy.csv`, `v3_krivye_postoyannye.csv`, `v3_raspredelenie_hh.csv`,
`v3_raspredelenie_subj_types.csv`. Побайтного совпадения у них нет, сравнивать по числам с допуском. Закоммиченные
файлы не перезаписаны: после `make reproduce` их нужно откатить (`git checkout -- data/results`).

## Какие рисунки перерисовываются

- `reports/v3/img/v3_krivye_effektivnaya.png`, `v3_krivye_predelnaya.png`, `v3_rate_by_decile.png`,
  `v3_suits_curve.png` (nk/analysis/krivye.py, raspredelenie.py): данные те же, размер и метаданные те же
  (Matplotlib 3.11.2), отличаются 4-13% пикселей. Причина: сглаживание шрифта зависит от установленных шрифтов и
  версии FreeType, а они в requirements.txt не закреплены. Побайтно совпадают только на машине, где рисунок записан.
- `reports/v3/img/v3_graf.png` (nk/analysis/graf.py): перерисован 10.12.2026 вместе с graf.md; на этой машине
  совпадает, на другой отличие будет того же рода.
- `reports/v3/karta.png`, `karta_glavy.png`: снимок SVG через браузер (`python3 tools/make_karta.py --png`, нужен
  Playwright). `make reproduce` их не делает. Сейчас они сняты с карты от 08.12.2026 и показывают прежние счётчики
  (7 645 норм), а `karta.svg` пересобран 10.12.2026 (7 928 норм): PNG нужно перерисовать там, где есть Playwright.

## Что зависит от ручных правок

- Отчёты из раздела «совпадает побайтно» ручных правок больше не содержат: любая правка текста такого отчёта руками
  будет стёрта следующей сборкой и поймана тестом, править нужно генератор.
- `reports/v3/admin.md`: генератор заменяет только часть файла между метками «Д3-5» (физические лица и событийные
  обязанности). Остальные разделы файла написаны руками и берутся из закоммиченного файла как есть.
- `tools/citaty_pravki_p1.py` и `tools/punktuatsiya_p3.py` это скрипты разовой правки готовых отчётов, а не
  генераторы: карта воспроизведения их генераторами не считает.
- Карта и реестры: `karta.svg`, `karta_obryvov.md` и счётчики в `reports/v3/itog.md` (строки 3 и 83) зависят от
  реестров покрытия, связей и находок. После правки реестров их нужно пересобрать, иначе они отстанут (так было
  до 10.12.2026: 54 строки переписи обрывов в отчёте против 56 в таблице).

## Что не имеет генератора в репозитории

22 выхода из 37 файлов reports/v3 (включая img/ и .keep). Их записывали вручную или скриптом, которого
сейчас нет в репозитории. Список: `docs/v3/reproduce_map.csv`, статус «вручную». Например: `itog.md`,
`cifra.md`, `semya.md`, `mutanty.md`, `mutanty_polnye.md`, `koap_sostavy.md`, `karta.png`, `karta_glavy.png`.
Для каждого из них либо добавить генератор, либо отметить в отчёте, что выход не воспроизводим.

## Ограничения

- Внешних данных в пересборке нет: нормы из `sources/`, популяция из `data/population/` (синтетическая).
- Catala нужна для части проверок; если Catala не установилась, nk/core/default.py работает без неё.
- `make reproduce` перезаписывает файлы в reports/v3 и data/results. Откат: `git checkout -- reports data`.
  Скрипт ничего не откатывает сам, чтобы сравнение с закоммиченным было видно.
