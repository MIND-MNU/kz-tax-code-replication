from nk.analysis.masshtab_vse import run, window_above, MRP


def test_all_findings_classified():
    d = run()
    assert len(d) >= 120 and (d.group != '?').all() and d.id.is_unique
    assert set(d.group) <= set('АБВГС')


def test_windows():
    vat = window_above(['ip_general', 'ip_simplified', 'too_general_small', 'too_general_medium', 'too_simplified', 'farm'], 10000 * MRP)
    # окно скачка НДС у порога из записи Н3.2-6 (docs/v3/nahodki.md, обновление 10.12.2026, w1a_nds_eksport.md): 33 554 - 2 688 531 тг у 16 из 19;
    # было 1,6e6 - 3,79e6 (88,8 - 210,5 млрд) до обложения экспорта по нулевой ставке
    assert round(vat) == 55530 and round(vat * 33554 / 1e9, 1) == 1.9 and round(vat * 2688531 / 1e9, 1) == 149.3
    up = window_above(['ip_simplified'], 24000 * MRP)
    assert round(up) == 31919 and round(up * 127836 / 1e9, 1) == 4.1


def test_no_default_group_and_report_matches_csv():
    import nk.analysis.masshtab_vse as m
    d = run()
    assert 'Н3.7-6' in m.CLASS and m.group_of('Н3.9-999', '') is None
    assert d.group.value_counts().get('?', 0) == 0
    txt = (m.ROOT / 'reports/v3/masshtab.md').read_text(encoding='utf-8')
    for r in d.itertuples():
        assert f'| {r.id} | {r.group} |' in txt
    assert d.set_index('id').group['Н3.7-6'] == 'В' and d.set_index('id').group['Н3.7-28'] == 'В'


def test_report_header_counts_match_csv():
    import re
    import nk.analysis.masshtab_vse as m
    d = run()
    txt = (m.ROOT / 'reports/v3/masshtab.md').read_text(encoding='utf-8')
    assert f'({len(d)} из docs/v3/nahodki.md)' in txt
    cnt = d.group.value_counts()
    assert 'Число: ' + ', '.join(f'{g} {int(cnt.get(g, 0))}' for g in 'АБВГС') + '.' in txt
    g = d.set_index('id').group
    assert g['Н3.2-33'] == 'Б' and g['Н3.2-34'] == 'Б' and g['Н3.5-50'] == 'Б'
    # Г3-54: у Н3.5-51 есть разница в тенге (пени), нет числа случаев: группа В, не Б
    assert g['Н3.5-51'] == 'В'


def test_ids_match_all_nahodki_headings():
    """А4-40: множество id таблицы равно полному перечню заголовков nahodki.md (включая Н3.9-RK и суффикс -1); диапазон Н3.8-3...5 раскрыт."""
    import re
    import nk.analysis.masshtab_vse as m
    txt = (m.ROOT / 'docs/v3/nahodki.md').read_text(encoding='utf-8')
    ids = set()
    for line in txt.splitlines():
        if not line.startswith('## Н3'):
            continue
        r = re.match(r'## (Н3\.\d+)-(\d+) \.\.\. Н3\.\d+-(\d+)\.', line)
        if r:
            ids |= {f'{r.group(1)}-{k}' for k in range(int(r.group(2)), int(r.group(3)) + 1)}
            continue
        ids.add(re.match(r'## (\S+?)\.\s', line + ' ').group(1))
    d = run()
    assert set(d.id) == ids and d.id.is_unique
    assert 'Н3.9-RK460-1' in ids and 'Н3.9-781-1' in ids and 'Н3.9-34-1' in ids
    g = d.set_index('id').group
    for k in ('Н3.9-88', 'Н3.9-96', 'Н3.9-781-1', 'Н3.9-93'):
        assert g[k] == 'В'
    # А4-56: НК ст. 464 п. 2 пп. 6) «наступления иных случаев, в результате которых происходит изменение размера оборота»
    # покрывает возврат внутри страны в обоих текстах, денежной разницы у Н3.9-104 нет
    assert g['Н3.9-104'] == 'Б'
