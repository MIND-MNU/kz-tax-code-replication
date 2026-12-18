# 12.T9: сравнение со странами CEQ (попытка, 08.12.2026, исполнитель 4)

Цель: сравнить Джини до и после налогов и индекс Kakwani по НДФЛ и социальным взносам с опубликованными
результатами CEQ по одной стране-соседу или по нескольким странам CEQ.

Что сделано в облаке (08.12.2026, UTC):
- WebSearch «CEQ Data Center fiscal incidence Kakwani…»: цифр по стране по НДФЛ и взносам не найдено. Источники,
  которые поиск назвал: CEQ Handbook 2022 Vol 1 (brookings.edu), commitmentoequity.org/?p=8389, отчёт ВБ по Эфиопии.
  Поиск отсылает к Standard Indicators на сайте CEQ Data Center.
- WebSearch «CEQ Data Center Kazakhstan…»: записи CEQ по Казахстану не найдено. Найден отчёт ВБ «Poverty and
  Equity Assessment» по Казахстану 2024 (графики Джини 2006-2021, эффект фискальной политики 2021), но это не результаты
  CEQ, методика может отличаться. Не использовано в расчётах.
- WebFetch commitmentoequity.org/?p=8389 → 301 на ceqinstitute.org. Страница ceqinstitute.org: страны и годы не
  перечислены; указано «более 70 стран»; Standard Indicators отданы как dataset по ссылке box.com (tulane). Формат
  файла и состав стран не подтверждены.
- WebFetch openknowledge.worldbank.org (publication ed922db0…): HTTP 403, текст не получен.
- WebFetch sidalc.net (Fiscal Incidence in Kyrgyzstan, dig-okr-1098641907): HTTP 403, текст не получен.

Итог: сравнения нет. Цифр CEQ по Казахстану, России или Кыргызстану в облаке не получено, поэтому в
`docs/v4/intl/ceq/` новых значений не внесено и в `docs/v4/istochniki.csv` строк с числами не добавлено.
Пункт 12.T9 остаётся [~].

Что нужно, чтобы закрыть: скачать Standard Indicators CEQ Data Center (box.com, ссылка с ceqinstitute.org) и
отчёт ВБ по Кыргызстану (CEQ-анализ) на Mac владельца; записано в NEED_SOURCES.md.
