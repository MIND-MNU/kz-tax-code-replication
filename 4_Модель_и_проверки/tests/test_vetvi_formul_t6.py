"""Т-6 (исполнитель 6, 08.12.2026): тесты непокрытых ветвей ядра nk/ без изменения логики.
Покрывают: неизвестный вид ставки НДС (НК ст. 503), переработку с дальнейшим вывозом (НК ст. 468-474, нулевая ставка),
неизвестную развилку КПН (ст. 357 п. 2 пп. 3)) и КИК (ст. 399 п. 1), неизвестный подпункт ст. 400 (ИПН, вычеты)."""
import pytest
from nk.nds import core as nds_core
from nk.nds import zero_rate as Z
from nk.kpn import rates as kpn_rates
from nk.ipn import reductions as ipn_red


def test_vat_rate_unknown_kind_raises():
    with pytest.raises(ValueError):
        nds_core.vat_rate('несуществующий')


def test_tolling_after_export_needs_tolling_docs_when_declaration_not_notified():
    base = {'contract', 'declaration_with_marks', 'shipping_docs', 'foreign_import_decl', 'foreign_change_decl',
            'tolling_change_decl', 'tolling_decl'}
    # полный комплект: нулевая ставка
    assert Z.export_is_zero_rate(False, base, electronic_declaration_notified=False, further_export_after_tolling=True)
    # без документов переработки: ставки нет (ветвь tolling_*)
    assert not Z.export_is_zero_rate(False, base - {'tolling_decl'}, electronic_declaration_notified=False,
                                     further_export_after_tolling=True)
    # при электронном уведомлении декларация по переработке не нужна (ветвь пропущена)
    docs = {'contract', 'shipping_docs', 'foreign_import_decl', 'foreign_change_decl'}
    assert Z.export_is_zero_rate(False, docs, electronic_declaration_notified=True, further_export_after_tolling=True)


def test_social_org_kpn_unknown_reading_raises():
    with pytest.raises(ValueError):
        kpn_rates.social_org_kpn(1_000_000.0, 0.0, reading='X')


def test_agri_with_subsidies_unknown_activity_raises():
    with pytest.raises(ValueError):
        kpn_rates.agri_with_subsidies(1_000_000.0, 0.0, activity='неизвестная')


def test_cfc_ipn_unknown_reading_raises():
    with pytest.raises(ValueError):
        ipn_red.cfc_ipn(1_000_000.0, reading='X')


def test_reduction_400_unknown_subitem_raises():
    with pytest.raises(ValueError):
        ipn_red.reduction_400(999, 1.0)
