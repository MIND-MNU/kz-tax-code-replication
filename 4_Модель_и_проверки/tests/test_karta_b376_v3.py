"""Б3-76: окна порогов карты обрывов (НДС ст. 99 п. 4 пп. 2) не для спецрежимов; ст. 596 п. 1 от базы 86 500 000)."""
import pandas as pd
import pathlib

R = pathlib.Path(__file__).resolve().parents[1]


def _row(i):
    d = pd.read_csv(R / 'data/results/v3_karta_obryvov.csv')
    return d[d['id'] == i].iloc[0]


def test_nds_window_only_general_regime():
    r = _row('Н-11, Н3.2-6')
    assert int(r.carriers_exact_subj) == 89
    assert 'на спецрежимах 53' in r.note and 'базовых 5' in r.note


def test_596_window_from_tax_base():
    r = _row('Н2-8')
    assert '86 500 000' in r.threshold
    assert int(r.carriers_exact_subj) == 31
