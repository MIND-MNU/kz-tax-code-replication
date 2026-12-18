"""Е4-25 [уточн] (аудит 5): пример находки Н2-2-19 верен только для объекта без комплексного экологического разрешения (НК ст. 640 п. 2);
условие названо в реестре находки и в сертификате, числа из ядра."""
from pathlib import Path

R = Path(__file__).resolve().parents[1]
ARGS = dict(life_support=True, top50=True, kind="monopoly")


def test_chisla_primera_tolko_bez_razresheniya():
    from nk.fees.plata_eco import fee
    assert fee("waste", "1.2.4", 1000, 2026, 1, **ARGS) == 285_450
    assert fee("waste", "1.2.4", 1000, 2029, 1, table_reading="B", **ARGS) == 2_854_500
    assert fee("waste", "1.2.4", 1000, 2029, 1, **ARGS) == 570_900  # чтение А: умолчание переключателя
    for year in (2026, 2029):
        assert fee("waste", "1.2.4", 1000, year, 1, has_cep=True, **ARGS) == 0
        assert fee("waste", "1.2.4", 1000, year, 1, table_reading="B", has_cep=True, **ARGS) == 0


def test_uslovie_nazvano_v_reestre_i_sertifikate():
    norma = (R / "sources/nk/st_0640.txt").read_text(encoding="utf-8")
    q = "коэффициент 0 – к ставкам платы, предусмотренным пунктами 10, 11 и 12 статьи 639 настоящего Кодекса, за захоронение отходов в пределах лимитов"
    assert q in norma and "со дня выдачи комплексного экологического разрешения" in norma
    nah = (R / "docs/v2/nahodki.md").read_text(encoding="utf-8")
    blok = nah[nah.index("## Н2-2-19."):nah.index("## Н2-2-20.")]
    assert "комплексное экологическое разрешение не выдано" in blok and q in blok and "2 854 500" in blok
    cert = (R / "lean/Certificates/nahodki/N2_2_19.lean").read_text(encoding="utf-8")
    utv = next(l for l in cert.split("\n") if l.startswith("Утверждение:"))
    dan = next(l for l in cert.split("\n") if l.startswith("Данные:"))
    assert "комплексное экологическое разрешение не выдано" in utv and "комплексное экологическое разрешение не выдано" in dan
    assert "285 450" in utv and "2 854 500" in utv and "570 900" in utv
