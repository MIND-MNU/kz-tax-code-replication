from nk.vat_pop import analyse


def test_vat_structure():
    s, c = analyse()
    r = s[s.vat_registered]
    # W1-A: было: НДС = 16 % добавленной стоимости (экспорт по 16 %); по норме экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4):
    # НДС = 16 % x (добавленная стоимость - экспорт); прежнее равенство остаётся у vat_payable_unconfirmed
    assert len(r) > 0 and abs((r.vat_payable_unconfirmed / r.value_added).median() - 0.16) < 1e-9
    assert ((r.vat_payable - 0.16 * (r.value_added - r.export_turnover)).abs() < 1e-6).all()
    assert (c.turnover > 43_250_000).all() and (c.turnover <= 86_500_000).all()
    # было: «выгодно дробить, когда закупки меньше добавленной стоимости» (0,16 x (T - 2P) > 0, зачёт вычитался дважды); I11a п. 16 (вердикт аудита по Н-20):
    # при продавце, несущем НДС, экономия 0,16 x (T - экспорт - P) = vat_burden, без экспорта и превышения положительна всегда
    assert ((c.saving - c.vat_burden).abs() < 1e-6).all() and ((c.saving > 0) == (c.turnover - c.export_turnover.fillna(0) - c.purchases > 0)).all()


def test_three_options_after_audit():
    s, c = analyse()
    assert {'total_general', 'total_split', 'total_simplified', 'best_option'} <= set(c.columns)
    assert c.simpl_open.all()                                  # оборот кандидатов намного ниже 600 000 МРП
    assert set(c.best_option) <= {'general', 'split', 'simplified'}
    # упрощёнка не уменьшается ниже встроенного НДС плюс 4% оборота
    assert ((c.total_simplified - (c.embedded_vat_if_split + 0.04 * c.turnover)).abs() < 1e-6).all()


def test_social_tax_included():
    """А-23: СН (НК ст. 556, 557) входит в общий режим и дробление, упрощёнка без СН."""
    s, c = analyse()
    assert (c.social_tax >= 0).all() and (c.social_tax > 0).any()
    # W1-A: в общий режим идёт vat_burden (max(к уплате, 0) при переносе превышения, ст. 510 п. 1); было vat_payable
    # I11a п. 16: было total_general = vat_burden + ...; стало + НДС в цене закупок 0,16 x закупки (платится поставщику во всех путях)
    assert ((c.total_general - 0.16 * c.purchases - c.vat_burden - c.income_tax_general - c.social_tax).abs() < 1e-6).all()
    assert ((c.total_split - c.embedded_vat_if_split - c.income_tax_general - c.social_tax).abs() < 1e-6).all()
    # W1-B: было {'general': 44, 'split': 13, 'simplified': 2}; по норме база КПН (ИПН) уменьшается на убыток прошлых лет (НК ст. 339 п. 1, ст. 393 п. 1),
    # у одного кандидата с убытком общий режим становится дешевле упрощёнки: {'general': 45, 'split': 13, 'simplified': 1} (при экспорте по 16 %, vat_export='unconfirmed')
    # W1-A: экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4) снижает НДС общего режима
    # I11a п. 16 (вердикт аудита по Н-20, двойной вычет зачёта снят): было {'general': 55, 'split': 3, 'simplified': 1} и при 'unconfirmed'
    # {'general': 45, 'split': 13, 'simplified': 1}; при продавце, несущем НДС, общий режим дороже дробления на 0,16 x (T - экспорт - P)
    assert c.best_option.value_counts().to_dict() == {'split': 49, 'general': 7, 'simplified': 3}
    assert analyse(vat_export='unconfirmed')[1].best_option.value_counts().to_dict() == {'split': 56, 'simplified': 3}
