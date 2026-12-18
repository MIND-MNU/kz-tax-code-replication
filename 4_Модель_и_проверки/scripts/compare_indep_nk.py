"""11.13: сравнение nk/ и indep/ по физлицам популяции (households.csv + awkward_households.csv): по каждому налогу."""
import sys, collections
import pandas as pd
sys.path.insert(0, ".")
from nk import total
from nk.run import person_regime
from indep.employee import employee_year
from indep.entrepreneur import selfemployed_month, simplified_year, ip_oyr_year, ip_social_month, kfh_special_year

TOL = 0.5  # тенге


def indep_person(status, inc, dis=None):
    status = person_regime(status, inc)   # допущение В3-8: самозанятый выше 300 МРП в месяц считается ИП на упрощёнке
    if status == "worker":
        t = employee_year([inc] * 12)
        return {"ИПН": t["ipn"], "ОПВ": t["opv"], "ВОСМС": t["osms_employee"], "ОПВР": t["opvr"],
                "СО": t["so"], "ООСМС": t["osms_employer"], "СН": t["sn"]}
    if status == "self_employed":
        r = selfemployed_month(inc)
        return {"ОПВ": 12 * r["opv"], "ОПВР": 12 * r["opvr"], "СО": 12 * r["so"], "ВОСМС": 12 * r["osms"], "ИПН": 0.0}
    if status == "ip_simplified":
        r = simplified_year([inc] * 12, [0] * 12)
        s = ip_social_month(inc)
        return {"ИПН (упрощёнка)": r["tax"], "ОПВ за себя": 12 * s["opv"], "СО за себя": 12 * s["so"], "ВОСМС за себя": 12 * s["osms"]}
    if status == "ip_general":
        r = ip_oyr_year(inc * 12, [0] * 12, social_deduction_mrp=(5000 if dis == 'inv12' else 882 if dis else 0))   # В3-9: НК ст. 411 п. 2, ст. 404
        return {"ИПН": r["ipn"], "ОПВ за себя": r["opv"], "СО за себя": r["so"], "ВОСМС за себя": r["osms"], "СН": r["sn"]}
    return None


def nk_person(status, inc, dis=None):
    status = person_regime(status, inc)
    if status == "worker":
        return total.worker(inc)["taxes"]
    if status == "self_employed":
        return total.self_employed(inc)["taxes"]
    if status == "ip_simplified":
        return total.ip_simplified([inc] * 12)["taxes"]
    if status == "ip_general":
        return total.ip_general(inc * 12, disability=dis, osms_exempt_disabled=False)["taxes"]
    return None


def main():
    frames = [pd.read_csv("data/population/households.csv"), pd.read_csv("data/population/awkward_households.csv")]
    df = pd.concat(frames, ignore_index=True)
    stat = collections.defaultdict(lambda: [0, 0])
    diffs = []
    for row in df.itertuples():
        dis = row.disability_group if isinstance(row.disability_group, str) and row.disability_group else None
        a = indep_person(row.status, row.income_month, dis)
        if a is None:
            continue
        b = nk_person(row.status, row.income_month, dis)
        if row.status == "worker" and dis:
            # В3-7: лица с инвалидностью: ст. 404 (вычет) и, как отдельный вариант, бессрочная инвалидность 1, 2 группы (ст. 248 п. 3 пп. 2), п. 6): ОПВ и ОПВР не платятся
            # I2: сверка в режиме нормы: закон об ОСМС ст. 28 п. 7 пп. 1) «Освобождаются от уплаты взносов в фонд: 1) лица, указанные в
            # пункте 1 статьи 26», ст. 26 п. 1 пп. 12) «лица с инвалидностью»; ст. 27 п. 3 пп. 1): работодатель за них отчисления не платит.
            # Режим «без освобождения» (osms_exempt_disabled=False) после I11a (docs/v5/yadro/i11a.md раздел 3 и 9) исчисляет ВОСМС и ООСМС
            # у всех групп одинаково: это расчёт для анализа, не норма; в сверке работника не используется, строки «ОСМС освобождён» основные.
            # «other»: инвалидность не признана, освобождения нет.
            for indef in ((False, True) if dis == "inv12" else (False,)):
                ded = 5000 if dis == "inv12" else 882
                ex = dis in ("inv12", "inv3")
                t = employee_year([row.income_month] * 12, social_deduction_mrp=ded, opv_exempt=indef, opvr_exempt=indef, osms_exempt=ex)
                ai = {"ИПН": t["ipn"], "ОПВ": t["opv"], "ВОСМС": t["osms_employee"], "ОПВР": t["opvr"], "СО": t["so"], "ООСМС": t["osms_employer"], "СН": t["sn"]}
                bi = total.worker(row.income_month, disability=dis, disability12_indefinite=indef)["taxes"]
                lab = f"worker {dis}" + (" бессрочно" if indef else "") + (" ОСМС освобождён" if ex else "")
                for k in set(ai) | set(bi):
                    stat[(lab, k)][1] += 1
                    if abs(ai.get(k, 0.0) - bi.get(k, 0.0)) <= TOL:
                        stat[(lab, k)][0] += 1
                    else:
                        diffs.append((lab, k, row.income_month, ai.get(k, 0.0), bi.get(k, 0.0)))
        for k in set(a) | set(b):
            va, vb = a.get(k, 0.0), b.get(k, 0.0)
            stat[(row.status, k)][1] += 1
            if abs(va - vb) <= TOL:
                stat[(row.status, k)][0] += 1
            else:
                diffs.append((row.status, k, row.income_month, va, vb))
    return stat, diffs, len(df)


def compare_property_transport():
    """Транспорт и имущество физлиц (households), транспорт и имущество организаций (subjects), по nk.run2."""
    import pandas as pd
    from nk.run2 import hh_wave2, subj_wave2, is_disabled, lonely_pensioner_hh_ids, housing_objects
    from nk.property.individual import settlement_row
    from indep.property import transport_tax_year, property_tax_person, property_tax_entity, transport_tax_person, property_tax_person_exempt, housing_objects_values, transport_tax_kfh
    res = collections.defaultdict(lambda: [0, 0])
    diffs = []

    def check(key, a, b, ctx):
        res[key][1] += 1
        if abs(a - b) <= TOL:
            res[key][0] += 1
        else:
            diffs.append((key, ctx, a, b))

    h = pd.concat([pd.read_csv("data/population/households.csv"), pd.read_csv("data/population/awkward_households.csv")], ignore_index=True)
    lp = lonely_pensioner_hh_ids(h)
    for r in h.itertuples():
        nk_t = hh_wave2(r, r.hh_id in lp)
        disabled = is_disabled(r)
        vs = [("car", float(getattr(r, f"car{k}_engine_cc")), int(getattr(r, f"car{k}_age_years"))) for k in (1, 2) if getattr(r, f"car{k}_engine_cc")]
        a = transport_tax_person(vs, disabled)
        if "Транспорт физлица" in nk_t or a:
            check("Транспорт физлица", a, nk_t.get("Транспорт физлица", 0.0), (r.hh_id, r.car1_engine_cc, r.car1_age_years, r.car2_engine_cc, r.car2_age_years))
        objs = housing_objects(r)   # nk: стоимость по ст. 600 п. 1
        # В3-17 п. 5: свои база и таблица ст. 600 в indep (строку таблицы по hh_id задаёт допущение популяции settlement_row, общее для обеих реализаций)
        objs_i = housing_objects_values(getattr(r, "dwelling_area_m2", 0.0) or 0.0, r.dwelling_value, r.second_property_value, settlement_row(int(r.hh_id)))
        check("База жилья ст. 600 п. 1 (сумма стоимостей)", sum(objs_i), sum(objs), (r.hh_id, r.dwelling_area_m2, r.dwelling_value))
        objs = objs_i
        lim = 1500 if disabled else (1000 if r.hh_id in lp else 0)   # ст. 597 п. 2 пп. 2) (инвалидность), пп. 5) (отдельно проживающие пенсионеры; допущение nk.run2.lonely_pensioner_hh_ids)
        a = property_tax_person_exempt(objs, lim)
        if "Имущество физлица" in nk_t or a:
            check("Имущество физлица", a, nk_t.get("Имущество физлица", 0.0), (r.hh_id, r.dwelling_value, r.second_property_value))
    s = pd.concat([pd.read_csv("data/population/subjects.csv"), pd.read_csv("data/population/awkward_subjects.csv")], ignore_index=True)
    for r in s.itertuples():
        nk_t = subj_wave2(r)
        if r.type == "self_employed":
            continue
        if r.vehicles_count > 0:
            a = r.vehicles_count * transport_tax_year("car", float(r.vehicles_engine_cc_avg), age_years=5)
            if r.type == "farm":   # I2: НК ст. 563 п. 3 пп. 2): один легковой до 2500 куб. см на КФХ на спецрежиме не облагается
                a = transport_tax_kfh([("car", float(r.vehicles_engine_cc_avg), 5)] * int(r.vehicles_count))
            check("Транспорт организации", a, nk_t.get("Транспорт организации", 0.0), (r.subject_id, r.type, r.vehicles_count, r.vehicles_engine_cc_avg))
        if r.property_book_value > 0 and r.type != "farm":
            kind = "ip" if r.type in ("ip_simplified", "ip_general") else ("simplified" if r.type == "too_simplified" else "standard")
            check("Имущество организации", property_tax_entity(r.property_book_value, kind), nk_t.get("Имущество организации", 0.0), (r.subject_id, r.type, r.property_book_value))
    return res, diffs


def employer_payments(wage_bill, employees, sn):
    """I2: платежи работодателя с фонда оплаты труда по indep.employee.employee_year, все работники обычные (возраст и статус
    в популяции не заданы), зарплата поровну: wage_bill / employees / 12 в месяц на работника.
    ОПВР Соцкодекс ст. 251 п. 1; СО ст. 244 п. 1, ст. 245; ООСМС закон об ОСМС ст. 27 п. 1; СН НК ст. 556, 557 п. 1 только у
    юрлиц на общем режиме: ИП на ОУР платит СН по ст. 557 п. 3 (в indep.ip_oyr_year), упрощёнка и КФХ не плательщики (ст. 555 п. 2 пп. 1))."""
    if employees <= 0 or wage_bill <= 0:
        return {}
    w = employee_year([wage_bill / employees / 12] * 12)
    out = {"ОПВР (работодатель)": employees * w["opvr"], "СО (работодатель)": employees * w["so"], "ООСМС (работодатель)": employees * w["osms_employer"]}
    if sn:
        out["СН (работодатель)"] = employees * w["sn"]
    return out


def compare_subjects():
    """Субъекты (subjects.csv + awkward_subjects.csv) против nk.run.subject_burden."""
    import pandas as pd
    from nk.run import subject_burden
    from indep.corporate import kpn, ipn_dividends, taxable_after_loss
    res = collections.defaultdict(lambda: [0, 0])
    diffs = []
    s = pd.concat([pd.read_csv("data/population/subjects.csv"), pd.read_csv("data/population/awkward_subjects.csv")], ignore_index=True)
    for r in s.itertuples():
        t = r.type
        try:
            b = {k[4:]: v for k, v in subject_burden(r).items() if k.startswith("tax:")}
        except ValueError:
            # nk отказал самозанятому с доходом месяца выше 300 МРП (ст. 718 п. 2 пп. 3)); indep должен дать eligible=False
            e = selfemployed_month(r.turnover / 12)["eligible"] if t == "self_employed" else None
            if t in ("ip_simplified", "too_simplified"):
                # I2: НК ст. 723 п. 1 пп. 1): предельный доход за год не выше 600 000 МРП; для предела «учитывается размер объекта
                # налогообложения, определяемого в соответствии со статьей 724» (ст. 724 п. 1: «доход (без учета расходов)»)
                e = not simplified_year([r.turnover / 12] * 12, [r.wage_bill / 12] * 12)["over_limit"]
            res[(t, "отказ режима")][1] += 1
            res[(t, "отказ режима")][0] += int(e is False)
            continue
        if t == "self_employed":
            a = selfemployed_month(r.turnover / 12)
            a = {"ОПВ": 12 * a["opv"], "ОПВР": 12 * a["opvr"], "СО": 12 * a["so"], "ВОСМС": 12 * a["osms"], "ИПН": 0.0}
        elif t == "ip_simplified":
            sim = simplified_year([r.turnover / 12] * 12, [r.wage_bill / 12] * 12)
            sc = ip_social_month(r.turnover / 12)
            a = {"ИПН (упрощёнка)": sim["tax"], "ОПВ за себя": 12 * sc["opv"], "СО за себя": 12 * sc["so"], "ВОСМС за себя": 12 * sc["osms"]}
        elif t == "ip_general":
            # I2: НК ст. 393 п. 1: облагаемый доход минус убытки прошлых лет (порядок ст. 339-342); срок переноса считается соблюдённым
            # заявленный доход для ОПВ и СО до переноса убытка (развилка declared_after_loss, по умолчанию False)
            o = ip_oyr_year(max(r.profit_before_tax, 0.0), [r.employees] * 12, had_income=r.turnover > 0, loss_prior=r.loss_prior_periods)
            a = {"ИПН": o["ipn"], "ОПВ за себя": o["opv"], "СО за себя": o["so"], "ВОСМС за себя": o["osms"], "СН": o["sn"]}
        elif t == "farm":
            sc = ip_social_month(r.turnover / 12)    # Е3-22: глава КФХ платит ОПВ, СО, ВОСМС за себя как ИП (Соцкодекс ст. 248 п. 4 пп. 1))
            a = {"ИПН КФХ 0,5%": kfh_special_year(r.turnover)["ipn"], "ОПВ за себя": 12 * sc["opv"], "СО за себя": 12 * sc["so"], "ВОСМС за себя": 12 * sc["osms"]}
        elif t.startswith("too_general"):
            k = kpn(taxable_after_loss(r.profit_before_tax, r.loss_prior_periods))   # I2: НК ст. 339 п. 1: перенос убытка
            a = {"КПН": k}
            if r.profit_before_tax > 0:
                a["ИПН с дивидендов"] = ipn_dividends(r.profit_before_tax - k)
        else:
            sim = simplified_year([r.turnover / 12] * 12, [r.wage_bill / 12] * 12)
            a = {"КПН упрощёнка 4%": sim["tax"]}
        a.update(employer_payments(r.wage_bill, r.employees, sn=t.startswith("too_general")))
        for key in set(a) | set(b):
            va, vb = a.get(key, 0.0), b.get(key, 0.0)
            res[(t, key)][1] += 1
            if abs(va - vb) <= TOL:
                res[(t, key)][0] += 1
            else:
                diffs.append((t, key, r.subject_id, round(va, 2), round(vb, 2)))
    return res, diffs


def opvr_all_workers_total():
    """Г3-55: ОПВР всем работникам популяции (верхняя граница завышения, Соцкодекс ст. 248 п. 6 ч. 3 пп. 6)), тенге в год."""
    df = pd.concat([pd.read_csv("data/population/households.csv"), pd.read_csv("data/population/awkward_households.csv")], ignore_index=True)
    tot = 0.0
    for r in df.itertuples():
        if person_regime(r.status, r.income_month) == "worker":
            tot += total.worker(r.income_month)["taxes"]["ОПВР"]
    return tot


def write_report(path="reports/v3/sravnenie.md"):
    st, d1, n_hh = main()
    r2, d2 = compare_property_transport()
    r3, d3 = compare_subjects()
    lines = ["# Сравнение nk/ и indep/ (11.13)", "",
             "Допуск 0,5 тг. Популяция: домохозяйства 2000 + 1600 «неудобных» (взрослых членов %d), субъекты 1000 + 800 «неудобных»." % n_hh, "",
             "## Физлица (по налогам)", "", "| статус | налог | совпало | всего |", "|---|---|---|---|"]
    for (s, k), (ok, t) in sorted(st.items()):
        lines.append(f"| {s} | {k} | {ok} | {t} |")
    lines += ["", "## Транспорт и имущество", "", "| налог | совпало | всего |", "|---|---|---|"]
    for k, (ok, t) in sorted(r2.items()):
        lines.append(f"| {k} | {ok} | {t} |")
    lines += ["", "## Субъекты (по налогам)", "", "| тип | налог | совпало | всего |", "|---|---|---|---|"]
    for (s, k), (ok, t) in sorted(r3.items()):
        lines.append(f"| {s} | {k} | {ok} | {t} |")
    r4 = compare_vat_land_tables()
    lines += ["", "## НДС и таблицы земельного налога", "", "| проверка | совпало | всего |", "|---|---|---|"]
    for name, ok, t in r4:
        lines.append(f"| {name} | {ok} | {t} |")
    r4d = {"x": [sum(o[1] for o in r4), sum(o[2] for o in r4)]}
    st = dict(st); st["__vat_land"] = r4d["x"]
    r5 = compare_land_parcels()
    r6 = compare_unified_payment()
    lines += ["", "## Земельный налог: ставки участков (nk.land.tax.base_rate против indep.land)", "", "| проверка | совпало | всего |", "|---|---|---|"]
    for k, (ok, t) in r5.items():
        lines.append(f"| {k} | {ok} | {t} |")
    lines += ["", "## Единый платёж (сетка доходов 10 тыс. до 6 млрд тг, 41 точка; чтение А = nk вариант A, чтение В = nk вариант C)", "", "| проверка | совпало | всего |", "|---|---|---|"]
    for k, (ok, t) in r6.items():
        lines.append(f"| {k} | {ok} | {t} |")
    r7 = compare_land_persons()
    lines += ["", "## Земля физлиц и пределы местной корректировки ставок", "", "| проверка | совпало | всего |", "|---|---|---|"]
    for k, (ok, t) in r7.items():
        lines.append(f"| {k} | {ok} | {t} |")
    st["__land_p"] = [sum(v[0] for v in r7.values()), sum(v[1] for v in r7.values())]
    st["__land"] = [sum(v[0] for v in r5.values()), sum(v[1] for v in r5.values())]
    st["__ep"] = [sum(v[0] for v in r6.values()), sum(v[1] for v in r6.values())]
    tot_ok = sum(v[0] for v in list(st.values()) + list(r2.values()) + list(r3.values()))
    tot = sum(v[1] for v in list(st.values()) + list(r2.values()) + list(r3.values()))
    lines += ["", f"Итого сравнений: {tot}, совпало до тенге: {tot_ok}, расхождений: {tot - tot_ok}.",
              "Из них 393 сравнения добавлены Е3-22: ОПВ, СО и ВОСМС за себя у глав КФХ (Соцкодекс ст. 248 п. 4 пп. 1)), по три платежа на 131 главу КФХ, как у ИП на упрощёнке; до Е3-22 КФХ сравнивались только по ИПН 0,5%.", "",
              "## Расхождения, найденные при первом прогоне, и их разбор", "",
              "1. **ИПН ИП на ОУР, 73 из 84 ИП-членов домохозяйств (в первом прогоне; по субъектам прогон уже шёл с исправлением).** indep вычитал собственное СО ИП из облагаемого дохода, nk нет. По тексту прав nk: НК ст. 402 пп. 3) включает в вычет только социальные отчисления, удержанные по договорам ГПХ, собственные СО ИП в перечне нет. Ошибка indep, исправлена (тест `test_ip_oyr_ipn_no_so_deduction`). Оговорка (В3-1): есть второй путь: ст. 393 п. 2 отсылает к статьям 257-287, ст. 258 п. 6 пп. 1) допускает вычет отчислений в ГФСС. Оформлено как развилка Р3.4-1 (docs/v3/razvilki.md): А (по умолчанию в обеих реализациях) СО за себя не вычитается, Б вычитается; обе реализации имеют переключатель `so_deductible` и дают одинаковый результат при любом значении (прибыль 12 000 000: ИПН 917 160 по А, 881 460 по Б).",
              "2. **СН ИП на ОУР, 20 из 270 субъектов (убыток при полученном доходе).** indep считал, что при убытке дохода нет и СН за себя не платится. НК ст. 556 п. 4 ч. 2 пп. 2) исключает объект только при отсутствии полученного дохода, убыток этого не означает. Ошибка indep, исправлена (параметр `had_income`).",
              "3. **КПН упрощёнка 4%, ТОО, 94 из 156 субъектов.** nk/run.py брал 4% от всего оборота и не вычитал расходы на оплату труда после накопленного дохода 24 000 МРП (НК ст. 724 п. 1 ч. 2: норма для всех плательщиков режима, у ИП nk её применял). Ошибка nk, исправлена в nk/run.py, тест tests/test_run_too_simplified.py, таблицы data/results пересчитаны (nk.run, nk.run2).",
              "4. **ИПН ИП на ОУР с инвалидностью (В3-9, пункт 3).** НК ст. 411 п. 2 вычитает «налоговые вычеты, указанные в пункте 1 статьи 401», а ст. 401 п. 1 пп. 3) включает социальные вычеты (ст. 404 п. 1: пп. 1) 5000 МРП при инвалидности 1, 2 группы, пп. 2) 882 МРП). nk.total.ip_general и indep.ip_oyr_year их не принимали: оба получили параметр (`disability`, `social_deduction_mrp`), person_burden передаёт группу инвалидности. После этого совпадение сохраняется (тест tests/test_ip_oyr_indep_nk.py::test_ip_oyr_social_deduction_disability, сверка nk с indep и ручным расчётом: ИПН 3 437 160, 1 274 660, 3 055 695).", "",
              "## Развилки толкования", "",
              "Развилок Р3.3-1...5 (docs/v3/razvilki.md) на этих выборках расхождений не дали: по ним indep и nk выбрали одно чтение (ЕП и СН работодателя на популяции не расходятся). ЕП: nk имеет варианты A, B, C (Р-11); indep сверен с A и C (nk B в indep нет). Популяция плательщиков ЕП не содержит, сверка по сетке доходов. Расхождений нет.", "",
              "Варианты развилок первой волны, на которых получено совпадение: СН Р-19 вариант Б (в nk `min_object='B'`, по умолчанию; в indep sn_month то же чтение); вариант А Р-19 не сравнивался (в indep его нет). ЕП Р-11: A и C; вариант B в indep не реализован. СО за себя ИП на ОУР Р3.4-1: вариант А в обеих реализациях (Б есть в обеих, при сверке не включался). Совпадение получено и на А-122 (opv_min_mzp=True, ОПВ ИП с 1 МЗП), Р3.4-5 (opv_cap_text='rus') и Р2-2 (коэффициент возраста на всю сумму).", "",
              "## Льготы физлиц и самозанятые выше порога (В3-7, В3-8, В3-9)", "",
              "- Лица с инвалидностью, работники: социальный вычет НК ст. 404 п. 1 пп. 1) 5000 МРП (inv12), пп. 2) 882 МРП (inv3, other); бессрочная инвалидность 1, 2 группы: ОПВ и ОПВР не платятся (Соцкодекс ст. 248 п. 3 пп. 2), п. 6). Строки «worker inv12», «worker inv12 бессрочно», «worker inv3», «worker other» в таблице физлиц: совпало всё. Подтверждено также сеткой доходов (scripts/compare_indep_social_grid.py, 595 проверок).",
              "- Транспорт (НК ст. 563 п. 3 пп. 6): у лица с инвалидностью одно транспортное средство не облагается; имущество (ст. 597 п. 2 пп. 2) инвалидность, пп. 5) отдельно проживающие пенсионеры): объекты ст. 599 пп. 1) в пределах 1500 МРП (инвалид) или 1000 МРП (пенсионер). Строки «Транспорт физлица» и «Имущество физлица» таблицы транспорта и имущества считались с этими льготами в обеих реализациях.",
              "- Самозанятые выше 300 МРП в месяц (НК ст. 718 п. 2 пп. 3): нарушают условие режима, 36 из 143 самозанятых awkward_households (их членов в таблице: строки «self_employed ... за себя», «ИПН (упрощёнка)», 36 шт.) считаются по правилам ИП на упрощёнке; остальные 235 по правилам самозанятого. Для субъектов (subjects) отказ режима сверяется отдельной строкой «отказ режима».",
              "- Допущения, общие для nk и indep (сравнение проверяет арифметику, а не их выбор): `nk.run.person_regime` (самозанятый выше 300 МРП считается ИП на упрощёнке, В3-8); `nk.run2.is_disabled` (признак инвалидности домохозяйства для льгот по транспорту и имуществу); `nk.run2.lonely_pensioner_hh_ids` (отдельно проживающие пенсионеры, ст. 597 п. 2 пп. 5)); срок инвалидности в популяции не задан, поэтому бессрочность сравнивается отдельным вариантом.", "",
              "## Дополнение 11.44: полный объём indep", "",
              "| модуль | скрипт | проверок | расхождений |", "|---|---|---|---|",
              "| налог на игорный бизнес, ст. 605-609 (indep/gaming.py) | scripts/compare_indep_gaming.py | 586 | 0 |",
              "| акцизы, ст. 535-537, 540, 546, 554 (indep/excise.py) | scripts/compare_indep_excise.py | 412 | 0 (в первом прогоне 24: ошибка indep, единица «1 000 штук») |",
              "| налог у источника с нерезидентов, ст. 682, 684 (indep/nonres.py) | scripts/compare_indep_nonres.py | 6 773 | 0 при согласованных переключателях |",
              "| работник с инвалидностью (ст. 404, 248) и ГПХ у источника: ОПВ, ВОСМС, СО, база, ИПН (ст. 439 п. 2, 244-245), 595 и 85 проверок | scripts/compare_indep_social_grid.py | 680 | 0 |", "",
              "Нерезиденты: расхождения были только по трём развилкам: постоянное учреждение (Р2-3-2: вся ст. 682 или только п. 3), приоритет п. 2 и п. 3 (Р2-3-1), ставка договора против п. 2 для лица из льготного государства (новая Р3.3-6, находка Н3.3-2: развилка Р3.3-6 закрыта по НК ст. 22 п. 5: обе реализации берут договор, 0 расхождений из 63 точек).", "",
              "## Что не сравнивалось (11.13б)", "",
              "- КФХ на ОУР по с/х деятельности (СН 0,6 и 0,3 МРП, НК ст. 557 п. 4) и СН юрлиц по с/х объектам (ставка 1,8%, ст. 557 п. 2): в indep есть (agri_kfh, sn_month(agri=True), проверено tests/test_indep_v3_85.py), в популяции и в nk-сравнении не задействованы.",
              "- Налоги второй волны вне indep (сборы и платы, ЕАЭС, недропользование): в indep нет или не заданы входы (акцизы основные виды, игорный бизнес и налог у источника с нерезидентов сверены в 11.44).",
              "- Транспорт организаций: nk считает всем одинаковый возраст 5 лет; indep по ставке тот же, возрастных поправок для этих строк нет.",
              "- Налог на имущество юрлиц: льготные ставки ст. 592 пп. 3), 5) по виду деятельности в популяции не заданы.",
              "- База налога на жильё физлица (НК ст. 600 п. 1, 2, 7, 8) в indep своя (indep.property.housing_value: таблица Сб по строкам ст. 600 п. 2, К изм. мрп = 4 325 / 3 932, К физ, К функц, К зон, К роск равны 1 по допущению популяции) и сверена с nk строкой «База жилья ст. 600 п. 1 (сумма стоимостей)». Общее допущение обеих реализаций: строка таблицы ст. 600 п. 2 по hh_id (nk.property.individual.settlement_row, в популяции категории населённого пункта нет), коэффициенты износа, этажа, зоны равны 1 (В3-17 п. 5).",
              "- ОПВР за лиц, родившихся до 01.01.1975 (Соцкодекс ст. 248 п. 6 ч. 3 пп. 6)): года рождения в популяции нет, обе реализации начисляют ОПВР всем 3 220 работникам (верхняя граница завышения " + f"{round(opvr_all_workers_total()):,}".replace(",", " ") + " тг в год). СН работников упрощёнки и КФХ (НК ст. 555 п. 2 пп. 1)) и ИП за работника (ст. 557 п. 3): вид работодателя не задан, завышение около 132 989 979 тг в год (В3-17 пп. 7, 8).",
              "- Общие допущения nk и indep (В3-20 п. 2; I2): работники с инвалидностью 1, 2 и 3 группы сверяются только с освобождением по ОСМС (закон об ОСМС ст. 26 п. 1 пп. 12), ст. 27 п. 3 пп. 1), ст. 28 п. 7 пп. 1)): строки «ОСМС освобождён», indep.employee_year(osms_exempt=True) и nk.total.worker по умолчанию; прежние строки без освобождения (665 сравнений) убраны, режим osms_exempt_disabled=False у работника inv12 после правки ядра смешанный. ИП на ОУР сравниваются с osms_exempt_disabled=False (ИП на ОУР с освобождением: tests/test_osms_disability_indep.py), ИП на упрощёнке без disability. Платежи работодателя с фонда оплаты труда (ОПВР, СО, ООСМС, у ТОО на общем режиме и СН) считаются по indep.employee_year, все работники обычные, зарплата поровну (I2). Убыток прошлых лет переносится (НК ст. 339 п. 1, ст. 393 п. 1), срок переноса считается соблюдённым; заявленный доход ИП на ОУР для ОПВ и СО за себя берётся до переноса убытка (развилка indep.ip_oyr_year(declared_after_loss)). КПН ТОО по ставке 20% и пустая книга убытков в обеих реализациях (НК ст. 357 п. 2 пп. 1), 4), ст. 339 п. 1; reports/v3/kpn_priznaki.md). Доходы домохозяйств вне налога (стипендии 127 202 544 тг в год по ст. 434 пп. 1), В3-17 п. 12, В3-20 п. 1; reports/v3/dohody_vne_nagruzki.md)."]
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return tot, tot_ok



def compare_vat_land_tables():
    """НДС по subjects_vat.csv (nk.vat_pop.analyse) и таблицы земельного налога nk/land/tables.json против indep."""
    import json
    from nk.vat_pop import analyse
    from nk.nds.core import reg_threshold
    from indep.corporate import vat_charged, vat_payable, vat_registration_required, vat_credit_proportional
    from indep.constants import MRP
    from indep.land_tables import BONITET_STEPPE, BONITET_DESERT, BONITET_ART578
    from indep.land import SETTLEMENT_RATES
    out = []
    s, _ = analyse()
    ok = n = ok2 = n2 = 0
    for r in s.itertuples():
        if not r.vat_registered:
            continue
        # I2: экспорт по нулевой ставке (НК ст. 467 п. 1, ст. 503 п. 4: «облагаются ... по нулевой ставке»), поэтому он входит в
        # облагаемый оборот О обл ст. 488 п. 1 и зачёт не уменьшает; отрицательный результат ст. 502 п. 3 пп. 2) есть превышение
        # зачёта, по ст. 510 п. 1 оно «зачитывается в счет предстоящих платежей» (умолчание ядра: перенос).
        exp = min(max(r.export_turnover, 0.0), r.turnover)
        a = vat_payable(vat_charged(turnover_std=r.turnover - exp, turnover_zero=exp), vat_credit_proportional(0.16 * r.purchases, r.turnover, r.turnover))
        n += 1
        ok += abs(a - r.vat_payable) <= TOL
        n2 += 1
        ok2 += abs(max(-a, 0.0) - r.vat_excess_carried) <= TOL
    out.append(("НДС к уплате (зарегистрированные на общем режиме)", ok, n))
    out.append(("превышение зачёта НДС, перенос (ст. 502 п. 3 пп. 2), ст. 510 п. 1)", ok2, n2))
    out.append(("порог постановки на учёт по НДС (ст. 99 п. 4 пп. 2))", int(abs(reg_threshold() - 10000 * MRP) < 0.5), 1))
    ok = n = 0
    for r in s.itertuples():
        gen = r.type not in ("self_employed", "ip_simplified", "too_simplified", "farm")
        n += 1
        ok += (bool(r.vat_registered) == (vat_registration_required(r.turnover) and gen))
    out.append(("обязанность встать на учёт по НДС (оборот выше порога, общий режим)", ok, n))
    T = json.load(open("nk/land/tables.json", encoding="utf-8"))
    for name, mine, key in (("ст. 576 п. 2 степная зона", BONITET_STEPPE, "steppe"), ("ст. 576 п. 3 пустынная зона", BONITET_DESERT, "desert"), ("ст. 578 п. 1", BONITET_ART578, "industry")):
        ok = sum(abs(v - T[key].get(str(k), -1)) < 1e-9 for k, v in mine.items())
        out.append((f"таблица земельных ставок {name}", ok, len(mine)))
    nk = {v["name"]: (v["non_housing"], v["housing"]) for v in T["settlements"].values()}
    pairs = [(k, v) for k, v in SETTLEMENT_RATES.items() if k in nk]
    out.append(("ставки ст. 577 (города)", sum(nk[k] == v for k, v in pairs), len(pairs)))
    return out


def compare_land_parcels():
    """Базовые ставки земельного налога nk.land.tax.base_rate против indep.land по всем строкам и баллам таблиц."""
    import json
    from nk.land.tax import Parcel, base_rate
    from indep.land import (SETTLEMENT_RATES, agri_base_rate, industry_base_rate_outside, special_land_rate,
                            land_tax_agri_violation, industry_unused_construction_rate)
    T = json.load(open("nk/land/tables.json", encoding="utf-8"))
    res = collections.defaultdict(lambda: [0, 0])

    def chk(key, a, b):
        res[key][1] += 1
        res[key][0] += abs(a - b) < 1e-6

    from indep.land import OBLAST_ROWS
    # В3-85 п. 6: сопоставление по номеру строки ст. 577 (имена в tables.json и indep различаются), пропуски считаются
    row_to_indep = {i + 1: n for i, n in enumerate(list(SETTLEMENT_RATES)[:20])}
    row_to_indep.update({29: "поселок", 30: "село"})
    skipped = []
    for row, v in T["settlements"].items():
        row = int(row)
        if row in OBLAST_ROWS:
            other, house = OBLAST_ROWS[row]
            name = None
            chk("ст. 577 прочие земли", other, base_rate(Parcel("settlement", 1, row=row)))
            chk("ст. 577 жилищный фонд", house, base_rate(Parcel("settlement", 1, row=row, housing=True)))
            # В3-87 п. 3: ст. 581 п. 1-4 для строк 22, 23, 25, 26 (раньше пропускались)
            chk("ст. 581 п. 1 АЗС x10", special_land_rate("gas_station", "", base_other=other), base_rate(Parcel("settlement", 1, row=row, use="azs")))
            chk("ст. 581 п. 2 казино x10", special_land_rate("casino", "", base_other=other), base_rate(Parcel("settlement", 1, row=row, use="casino")))
            chk("ст. 581 п. 3 паркинг", special_land_rate("parking", "", base_other=other), base_rate(Parcel("settlement", 1, row=row, use="parking")))
            chk("ст. 581 п. 4 под строительство, не используется x10", special_land_rate("unused_construction", "", base_other=other), base_rate(Parcel("settlement", 1, row=row, unused_construction=True)))
            continue
        name = row_to_indep.get(row)
        if name is None:
            skipped.append(row)
            continue
        other, house = SETTLEMENT_RATES[name]
        chk("ст. 577 прочие земли", other, base_rate(Parcel("settlement", 1, row=row)))
        chk("ст. 577 жилищный фонд", house, base_rate(Parcel("settlement", 1, row=row, housing=True)))
        chk("ст. 581 п. 1 АЗС x10", special_land_rate("gas_station", name), base_rate(Parcel("settlement", 1, row=row, use="azs")))
        chk("ст. 581 п. 2 казино x10", special_land_rate("casino", name), base_rate(Parcel("settlement", 1, row=row, use="casino")))
        chk("ст. 581 п. 3 паркинг", special_land_rate("parking", name), base_rate(Parcel("settlement", 1, row=row, use="parking")))
        chk("ст. 581 п. 4 под строительство, не используется x10", special_land_rate("unused_construction", name), base_rate(Parcel("settlement", 1, row=row, unused_construction=True)))
    # строки 27, 28 в tables.json нет (ставка есть процент от ставки областного центра): не сравниваются, indep.land.other_cities_rate проверена тестом
    res["строки ст. 577 без сопоставления (нет в tables.json)"] = [0, len(skipped)]
    for zone in ("steppe", "desert"):
        for ball in list(range(1, 101)) + [101]:
            chk(f"ст. 576 {zone}", agri_base_rate(ball, zone), base_rate(Parcel("agri", 1, bonitet=ball, zone=zone)))
            chk(f"ст. 581 п. 5 x40 {zone}", 40 * agri_base_rate(ball, zone), base_rate(Parcel("agri", 1, bonitet=ball, zone=zone, unused_agri=True)))
    for ball in list(range(0, 101)) + [101]:
        chk("ст. 578 п. 1", industry_base_rate_outside(ball), base_rate(Parcel("industry_outside", 1, bonitet=ball)))
        chk("ст. 581 п. 4 промышленность x10", industry_unused_construction_rate(ball), base_rate(Parcel("industry_outside", 1, bonitet=ball, unused_construction=True)))
    return res


def compare_unified_payment():
    """ЕП: indep.single_payment (чтение А) против nk variant 'A', indep.single_payment_capped против nk variant 'C' (потолки всех долей)."""
    from nk.regimes.core import unified_payment
    from indep.entrepreneur import single_payment, single_payment_capped
    names = {"ipn": "ipn", "opv": "opv", "opvr": "opvr", "so": "so", "osms_employee": "vosms", "osms_employer": "oosms"}
    grid = [10_000 * 1.35 ** i for i in range(0, 41)]
    res = collections.defaultdict(lambda: [0, 0])
    for x in grid:
        for key, fn, var in (("ЕП чтение А (без потолков)", single_payment, "A"), ("ЕП чтение В (все потолки)", single_payment_capped, "C")):
            a = fn(x)
            b = unified_payment(x, variant=var)
            res[key][1] += 1
            res[key][0] += abs(a["total"] - b["total"]) < 1e-6
            for k, nk_name in names.items():
                res[key + f", доля {k}"][1] += 1
                res[key + f", доля {k}"][0] += abs(a["parts"][k] - b["parts"][nk_name]) < 1e-6
    return res



def compare_land_persons():
    """Земля физлиц (ст. 602 п. 3, 4) и пределы местной корректировки (ст. 579 п. 2, ст. 582 п. 1): nk против indep на сетке значений."""
    from nk.property.individual import yard_plot_tax, agri_lph_plot_tax
    from nk.land.tax import local_factor
    from indep.land import yard_plot_tax_person, lph_land_tax_person, adjusted_rate, adjusted_rate_industry_inside
    res = collections.defaultdict(lambda: [0, 0])

    def chk(key, a, b):
        res[key][1] += 1
        res[key][0] += abs(a - b) < 0.011

    for area in [0, 100, 999, 1000, 1001, 2500, 5000, 5001, 8000, 20000, 100000]:
        for big in (True, False):
            for red in (False, True):
                chk("придомовой участок ст. 602 п. 3", yard_plot_tax_person(area, big, red), yard_plot_tax(area, big, reduced_above=red))
    for ha in [0.01, 0.1, 0.49, 0.5, 0.51, 1, 3.75, 10]:
        chk("ЛПХ, дача ст. 602 п. 4", lph_land_tax_person(ha), agri_lph_plot_tax(ha))
    for adj in [-0.5, -0.4, -0.31, -0.3, -0.29, -0.1, 0, 0.1, 0.5]:
        f = 1.0 + adj
        # ст. 582 п. 1: допустимы от -50% до +50% (для земель вне пунктов), ст. 579 п. 2: в черте пунктов снижение не более 30%
        chk("корректировка ст. 582 п. 1 (множитель)", adjusted_rate(100.0, f), 100.0 * local_factor(adj, "industry_outside"))
        try:
            b = 100.0 * local_factor(adj, "industry_inside")
        except ValueError:
            b = None
        try:
            a = adjusted_rate_industry_inside(100.0, f)
        except ValueError:
            a = None
        res["предел снижения 30% ст. 579 п. 2"][1] += 1
        res["предел снижения 30% ст. 579 п. 2"][0] += (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-9)
    return res


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "report":
        print(write_report())
    else:
        stat, diffs, n = main()
        for (s, k), (ok, tot) in sorted(stat.items()):
            print(f"{s:14s} {k:18s} совпало {ok}/{tot}")
        print("расхождений:", len(diffs))
        for d in diffs[:25]:
            print(d)
