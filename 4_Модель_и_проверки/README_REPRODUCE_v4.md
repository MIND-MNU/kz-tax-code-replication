# Воспроизводимость публикации 2 (этап 12, reports/v4)

Что здесь: как от клона репозитория получить выходы reports/v4 и docs/v4/web/data.json, какие выходы пересобираются
скриптом и какие нет. Проверено в облачной среде 08.12.2026 (Linux, make setup, `make reproduce4` за 8 секунд).
Карта по каждому файлу: `docs/v4/reproduce_map.csv` (собирает `tools/reproduce_map_v4.py`). Пакет публикации 1 описан
в `README_REPRODUCE.md`, его цели не менялись.

## Шаги от клона до цифр

1. `перейти в папку `4_Модель_и_проверки``
2. `make setup` (ставит requirements.txt и Catala из `vendor/`; без него нет z3, hypothesis и Catala, тесты падают).
3. `make test` (все тесты, около 5 минут). Тесты свойств Hypothesis детерминированы (профиль `nk`, см. шаг 3
   `README_REPRODUCE.md`): зелёный `make test` случайного поиска не включает, при каждом запуске проверяются одни и те
   же примеры. Новые входы даёт только `make test-search N= SEED=` с новым SEED.
4. `make reproduce4`: запускает генераторы reports/v4 (`scripts/reproduce_v4.sh`), пересобирает карту
   `docs/v4/reproduce_map.csv` и печатает, какие файлы отличаются от закоммиченных (пусто = совпало).

Источники: расчёты ядра `nk/` и CSV в `docs/v4/`, данные публикации 1 в `data/results/` (синтетическая популяция).
Внешних данных в пересборке нет: внешние цифры этапа 12 записаны в `docs/v4/istochniki.csv` и в пересборку
не входят. Откат после пересборки: `git checkout -- reports/v4 docs/v4`.

## Что пересобирается и совпадает побайтно

Положение на 10.12.2026 (PLAN4.md, К-4; полный прогон `make reproduce4` на Linux, Python 3.13, matplotlib 3.11.2).
Скрипт `scripts/reproduce_v4.sh` (с `PYTHONHASHSEED=0`; проверено и с другим значением) пересобирает 48 выходов из
69 файлов карты. Совпадают с закоммиченными побайтно:

- все `reports/v4/viz/*.svg`: карты отсылок по восьми темам, атлас обрывов, маршруты зерна, маслихаты, нагрузка, НДС
  зерна, сроки возврата (`tools/make_viz_*.py`, `tools/make_karta_maslihaty.py`);
- `docs/v4/web/data.json` (`tools/make_web_data_v4.py`);
- `docs/v4/reproduce_map.csv` (`tools/reproduce_map_v4.py`);
- `docs/v4/cifry_sverka.md` (`tools/cifry_sverka.py`): совпадает на состоянии 10.12.2026; файл сверяет числа всех
  отчётов с корпусом CSV, поэтому после любой правки отчёта reports/v4 или таблицы docs/v4, data/results он отстаёт
  и его нужно пересобрать.

Таблицы, которые скрипт не пересобирает, но у которых есть генератор и тест побайтного совпадения с пересборкой во
временную папку: `docs/v4/impvat/otrasli.csv` (`nk/applied/impvat/otrasli.py`), пять файлов `docs/v4/intl/oecd_vat/`
(`python3 -m nk.applied.intl.run_oecd_vat`; тесты `tests/test_vosproizvedenie_k4.py`),
`docs/v4/impvat/vozvrat_modelnaya.csv` (`tools/vozvrat_modelnaya.py`; тест `tests/test_vozvrat_modelnaya.py`).

Что пересобрано в К-4 (таблицы «было, стало» под пунктом К-4 в PLAN4.md): `vozvrat_modelnaya.csv` (файл был старше
правки ядра Г4-53), `shemy_12_2a.csv` (добавилась схема reduced_sale), восемь `otsylki_*.svg` (новые находки и
исправленный разбор номеров находок), `cifry_sverka.md`.

## Какие рисунки перерисовываются

`reports/v4/fig/*.png` (15 штук, `tools/fig_v4.py`) и `reports/v4/taxing_wages_razlozhenie.png`
(`nk/applied/intl/run_taxing_wages.py`): данные те же, размер и метаданные те же, отличаются 4-13% пикселей. Причина:
сглаживание шрифта зависит от установленных шрифтов и версии FreeType, они не закреплены. Побайтно рисунки совпадают
только на машине, где записаны. После `make reproduce4` их нужно откатить (`git checkout -- reports/v4`), если данные
не менялись. Тест `tests/test_fig_v4.py` рисует во временную папку и отслеживаемые файлы не трогает.

## Что отстаёт и скриптом не пересобирается

- `reports/v4/viz/otsylki_*.png` (и остальные `viz/*.png`): снимки SVG через браузер, см. следующий раздел. Карты
  отсылок в SVG пересобраны 10.12.2026, их PNG сняты раньше и показывают прежние счётчики находок.
- `docs/v4/slovar_dannyh.md` (`python3 tools/slovar_dannyh.py > docs/v4/slovar_dannyh.md`): записан при 107 таблицах,
  сейчас их 139; в `make reproduce4` не входит, не пересобран.
- `docs/v4/cifry_vyvod.csv`, `cifry_vyvod.md`, `cifry_proishozhdenie.csv`: в цитатах строк отчётов стоит текст на
  день сборки; числа, которые они разбирают, не менялись.

## Что пересобирается, но без PNG по умолчанию

Файлы `reports/v4/viz/*.png` делаются скриптами `tools/make_viz_*.py --png` (через браузер Playwright). Пакет
пересборки их не запускает. Для PNG карта указывает тот же скрипт, а воспроизводимость PNG по пикселям не проверена.

## Что не имеет генератора (вручную, 24 файла)

Отчёты с текстом записаны вручную: `arenda.md`, `avtoperevozchik.md`, `emtr.md`, `etalon.md`, `fari.md`,
`it_hub.md`, `marketplace.md`, `maslihaty_net_sverka.md`, `maslihaty_proverka.md`, `medicina.md`,
`mezhdunarodnye_testy.md`, `ndsimport.md`, `nedra_ann.md`, `nedra_ndpi.md`, `pererabotchik.md`, `porog_nds.md`,
`royalti_is.md`, `selhoz.md`, `stroitelstvo.md`, `vozvrat_otkaz.md`, `vozvrat_otrasli.md`, `zerno.md`,
`zerno_zagranica.md`, `zoloto.md` (пять отчётов исследований 9.6-9.10 добавлены 10.12.2026). Их числа проверяет
`tools/cifry_sverka.py` (отчёт docs/v4/cifry_sverka.md), а не пересборка.
Два файла `README.md` (fig/ и viz/) описательные, в карте помечены «описание».

## Поля «данные» без путей

У части выходов в тексте модуля нет явных путей к CSV: данные читаются через переменные или ядро `nk/`.
В карте для них поле «данные» пустое: `taxing_wages_razlozhenie.png`, `viz/marshruty_zerno.*`,
`viz/maslihaty_karta.*`, `viz/nds_zerno.*`, `viz/otsylki_*` (все восемь тем). Для них источник указан
в тексте самого отчёта и в подписи рисунка, но путь не записан в коде; добавлять его без правки кода нельзя.

## Ограничения

- Для `nk.applied.intl.run_taxing_wages` нужен пакет matplotlib (есть в requirements.txt, ставится `make setup`): без него `make reproduce4` падает.
- Версии пакетов не закреплены (requirements.txt с именами без версий, кроме hypothesis), поэтому при другой версии matplotlib
  PNG может отличаться по байтам при тех же данных.
- Публикация 1 (`make reproduce`) и публикация 2 (`make reproduce4`) независимы: `make reproduce4` не трогает reports/v3.
