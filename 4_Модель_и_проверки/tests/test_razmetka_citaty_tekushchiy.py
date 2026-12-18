"""В4-24 п. 2: разметка покрывает все строки таблицы «Не найдено в sources» на текущем прогоне."""
import sys
sys.path.insert(0, "tools")
import razmetka_citaty as r
import razmetka_citaty_tekushchiy as t


def test_razmetka_pokryvaet_vse_stroki():
    rows = t.build()
    assert len(rows) == len(r.parse_table(t.CURRENT))
    assert all(x[3] in r.CODES for x in rows)


def test_novye_stroki_bez_cityat_zakona():
    assert [k for k, code in t.NEW.items() if code == "Ц"] == [("reports/v4/maslihaty_proverka.md", "снизить с 6,00 до 0,20 теңге, придомовые")]   # решение маслихата, не закон
