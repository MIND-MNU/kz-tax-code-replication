"""12.T2: прогон теста нейтральности ОЭСР -> docs/v4/intl/oecd_vat/*.csv."""
import csv
import pathlib
from nk.applied.intl import oecd_vat as o

OUT = pathlib.Path(__file__).resolve().parents[3] / 'docs/v4/intl/oecd_vat'


def _w(name, rows, out=OUT):
    with open(pathlib.Path(out) / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main(out=OUT):
    """Пишет CSV в out (по умолчанию docs/v4/intl/oecd_vat; тесты дают временную папку)."""
    pathlib.Path(out).mkdir(parents=True, exist_ok=True)
    sb = [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in o.schemes_burden()]
    _w('shemy_12_2a.csv', sb, out)
    zb = [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in o.zerno_burden()]
    _w('sdelki_12_1_1a.csv', zb, out)
    ps = o.population_stuck()
    _w('populyaciya.csv', [{'группа': g, **{k: round(v, 4) if isinstance(v, float) else v for k, v in d.items()}} for g, d in ps.items()], out)
    tp = o.threshold_pair()
    _w('porog_para.csv', [{'сторона': k, **{kk: round(vv, 2) for kk, vv in v.items()}} for k, v in tp.items() if isinstance(v, dict)], out)
    _w('import_vs_vnutri.csv', [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()} for r in o.import_vs_domestic()], out)
    return sb, zb, ps, tp


def summary(tp: dict) -> str:
    """Строка для печати: два показателя у порога (В4-14 заменил прежний ключ 'разница_тг' на два, печать отстала: KeyError)."""
    return f"разница бремени бизнеса: {tp['разница_бремени_бизнеса_тг']}; разница налога в цене: {tp['разница_налога_в_цене_тг']}"


if __name__ == '__main__':
    sb, zb, ps, tp = main()
    print(ps); print(summary(tp))
