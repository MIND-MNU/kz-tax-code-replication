"""W1-E: nk/run2.py::lonely_pensioner_hh_ids (НК ст. 597 п. 2 пп. 5) ч. 2)."""
import pandas as pd
from nk.run2 import lonely_pensioner_hh_ids


def test_lonely_pensioner_registration():
    # ст. 597 п. 2 пп. 5) ч. 2: «по юридическому адресу ... зарегистрированы исключительно пенсионеры»
    df = pd.DataFrame({'hh_id': [1, 1], 'pension_year': [1_200_000, 0], 'children': [0, 0]})
    assert lonely_pensioner_hh_ids(df) == set()                                           # допущение по составу (сохранение)
    assert lonely_pensioner_hh_ids(df, registered_only_pensioners={1: True}) == {1}       # сын зарегистрирован по другому адресу
    one = pd.DataFrame({'hh_id': [1], 'pension_year': [1_200_000], 'children': [0]})
    assert lonely_pensioner_hh_ids(one) == {1}
    assert lonely_pensioner_hh_ids(one, registered_only_pensioners={1: False}) == set()  # по адресу зарегистрирован не пенсионер
