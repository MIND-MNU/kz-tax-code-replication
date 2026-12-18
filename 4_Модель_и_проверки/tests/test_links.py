

def test_v10c_sunset_notes_to_next_element():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('make_links', pathlib.Path(__file__).resolve().parent.parent / 'tools' / 'make_links.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    r = m.sunset_note('Подпункт 18) действует до 01.01.2029 в соответствии с п.п. 3) п.2 ст.848 настоящего Кодекса.', '3', '17)')
    assert r[0] == '3' and r[1] == '18)' and 'статьи 848' in r[2] and m.REF.search(r[2]).group('st') == '848'
    r = m.sunset_note('Часть 3 пункта 2 действует до 01.01.2031 в соответствии с п.п. 5) п.2 ст.848 настоящего Кодекса.', '2', '')
    assert r[0] == '2' and r[1] == ''


def test_v7c_targets_in_wave():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('make_links', pathlib.Path(__file__).resolve().parent.parent / 'tools' / 'make_links.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    w = {'238', '239', '240', '101-1', '102-1'}
    assert m.targets_in_wave('238 – 240', w) == 'да'
    assert m.targets_in_wave('238 – 241', w) == 'частично'
    assert m.targets_in_wave('101-1 и 102-1', w) == 'да'
    assert m.targets_in_wave('86 и 87', w) == 'нет'
    assert m.targets_in_wave('глава 27', w) == ''


def test_v8_act_nk_detected():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('make_links', pathlib.Path(__file__).resolve().parent.parent / 'tools' / 'make_links.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.ACT_NK.search('статьей 429 Налогового кодекса Республики Казахстан')
    assert m.ACT_NK.search('в соответствии с Налоговым кодексом')
    assert m.ACT_NK.search('Кодексом Республики Казахстан "О налогах и других обязательных платежах в бюджет"')
    assert not m.ACT_NK.search('статьей 14 настоящего Закона')


def test_g14_term_of():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('make_links', pathlib.Path(__file__).resolve().parent.parent / 'tools' / 'make_links.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.term_of('3) юридическое лицо – нерезидент – организация, созданная в соответствии с законодательством иностранного государства') == 'юридическое лицо – нерезидент'
    assert m.term_of('9) юридическое лицо – юридическое лицо – резидент, юридическое лицо – нерезидент;') == 'юридическое лицо'
    assert m.term_of('12) юридическое лицо – резидент – организация, созданная в соответствии с законодательством:') == 'юридическое лицо – резидент'
    assert m.term_of('1) налогоплательщик – лицо, на которое возложена обязанность') == 'налогоплательщик'


def test_v11_own_tail_act_from_words_after_number():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('make_links', pathlib.Path(__file__).resolve().parent.parent / 'tools' / 'make_links.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    line = 'в соответствии с подпунктом 2-1) пункта 2 статьи 14 настоящего Закона, статьей 426 Налогового кодекса'
    refs = list(m.REF.finditer(line))
    first, second = refs[0], refs[1]
    assert not m.ACT_NK.search(m.own_tail(first.group('tail')))
    assert m.ACT_NK.search(m.own_tail(second.group('tail')))


def test_v11_named_patterns_soc_plural_entrepreneurial():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location('make_links', pathlib.Path(__file__).resolve().parent.parent / 'tools' / 'make_links.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.SOC.search('в соответствии с Социальным кодексом Республики Казахстан')
    pl = m.PLURAL.search('законами Республики Казахстан «Об оперативно-розыскной деятельности», «О контрразведывательной деятельности»')
    assert [q.group(1) for q in m.QUOTED.finditer(pl.group(1))] == ['Об оперативно-розыскной деятельности', 'О контрразведывательной деятельности']
    assert m.ENTREPR.search('Предпринимательским кодексом Республики Казахстан')
    assert m.SOC_PROT.search('законодательством Республики Казахстан о социальной защите')


def test_v51_make_links_idempotent():
    """В-51: повторный прогон генератора не меняет docs/svyazi.csv (ручные цели и статусы сохраняются)."""
    import subprocess, pathlib
    root = pathlib.Path(__file__).resolve().parent.parent
    before = (root / 'docs' / 'svyazi.csv').read_bytes()
    subprocess.run(['python3', 'tools/make_links.py'], cwd=root, check=True, capture_output=True)
    assert (root / 'docs' / 'svyazi.csv').read_bytes() == before
