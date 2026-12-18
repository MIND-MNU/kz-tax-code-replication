# Рисунки этапа 12 (reports/v4/fig)

Собираются скриптом `tools/fig_v4.py` из CSV в репозитории, внешних чисел не добавляют.
Перепроверка: `python3 tools/fig_v4.py`, тест `tests/test_fig_v4.py`.

| Рисунок | Отчёт | Источник данных |
|---|---|---|
| `ndsimport_dolya_importa.png` | ndsimport.md (12.2в) | docs/v4/impvat/sut2023_dolya.csv (БНС, Supply-Use 2023), 15 отраслей с наибольшей долей; коды отраслей без расшифровки в CSV |
| `zoloto_nalogi_po_cene.png` | zoloto.md (12.9) | docs/v4/zoloto/setka_cena.csv, металл; вертикальные отрезки: две строки при одной цене |
| `medicina_nds_2026.png` | medicina.md (12.11) | docs/v4/medicine/setka.csv, 2026, ставка 5%, все пять долей освобождённых (0-100%) |
| `emtr_ip_scenarii.png` | emtr.md (12.T6) | docs/v4/intl/emtr/kz_emtr_ip.csv, финансирование собственным капиталом; строки ip337 без значения не показаны |
| `marketplace_ostaetsya_prodavcu.png` | marketplace.md (12.6б) | docs/v4/marketplace/komissiya.csv, 100 тг цены; ставки комиссии вторичные, без НДС |
| `pererabotchik_zamorozhennyi_ostatok.png` | pererabotchik.md | docs/v4/pererabotchik/shemy.csv, замороженный остаток НДС |
| `zerno_sroki_vozvrata.png` | zerno.md (12.1) | docs/v4/zerno/vozvrat_sroki_po_godam.csv, сроки возврата по НК |
| `arenda_nagruzka_formy.png` | arenda.md (12.8) | docs/v4/arenda/setka.csv, доходность 4%, доля налогов и платежей в арендной плате по формам; проверка share = всего / аренда |
| `ithub_nagruzka_formy.png` | it_hub.md (12.10) | docs/v4/ithub/setka.csv, продажи 100 млн тг (с 11.12.2026, как в статье ред5; прежде 300 млн), доля персонала 60%; доля цены = всего / продажи, проверка в коде |
| `construction_pik_razriva.png` | stroitelstvo.md (12.7) | docs/v4/construction/setka.csv, без аванса, пиковый разрыв по НДС (млн тг) по сроку оплаты, 6/12/24 мес. |
| `avtoperevozchik_nds.png` | avtoperevozchik.md (12.12) | docs/v4/carrier/setka.csv, доля затрат с НДС 50%, НДС нетто на 1 млн тг цены по типам рейсов |
| `selhoz_zerno_formy.png` | selhoz.md (12.4) | docs/v4/selhoz/setka_cena_s_nds.csv, зерно, без НДС, доля налогов и платежей в выручке (поле доля_выручки) по формам и размеру выручки; пропуски в CSV не заполнены |
| `zerno_zagranica_npv.png` | zerno_zagranica.md (12.1.3) | docs/v4/zerno/zagranica_uzly.csv, NPV трёх вариантов по 4 узлам, млн долл. США (поля в долларах, как в отчёте) |
| `vozvrat_otrasli_cena_deneg.png` | vozvrat_otrasli.md (12.3) | docs/v4/impvat/otrasli.csv, строки с задержкой (дни > 0), цена_денег_тг_в_год, млн тг в год на 1 млрд тг НДС |
| `fari_aetr_po_cene.png` | fari.md (12.T7) | docs/v4/intl/fari/aetr_po_cene.csv, AETR по цене: золото, медь (НДПИ и роялти), нефть (НДПИ); строки с пустым AETR (база NPV < 0) не показаны |

Отчёты без рисунка этой итерации: etalon (сверка текстов, таблица), maslihaty_net_sverka, maslihaty_proverka (сверка решений по статусам), mezhdunarodnye_testy (сводка).
