"""Этап 11, п. 11.16: многолетняя модель типовых семей (8 лет, 2026-2033), перебор планов. Деньги в тенге 2026 года (без индексации, без дисконта:
отсрочка налога считается дешевле, а влияние дисконта указано в отчёте). НДС не учитывается (VAT_MODE='none'), чтобы выбор определяли нормы режимов.
Семьи: 1 ИП с ростом оборота через предел упрощёнки; 2 владелец ТОО, момент выплаты дивидендов; 3 продажа жилья (срок владения, ст. 841, 842, 382 п. 5);
4 самозанятый у предела 300 МРП в месяц."""
import pathlib
import datetime as dt
import pandas as pd
import nk.analysis.poisk as P
from nk import total
from nk.ipn.other import ipn_dividends
from nk.ipn.worker import ipn_scale
from nk.property.individual import progressive_tax
from nk.regimes.transitions import State, step
from nk.transition import real_estate_gain_taxable, housing_exempt

ROOT = pathlib.Path(__file__).resolve().parents[2]
YEARS = list(range(2026, 2034))
MRP = 4325


def mixed_year_ip_simpl_to_gen(T, margin, ip_base='full', mrp=MRP):
    """Год превышения предела упрощёнки (Г3-4, НК ст. 716 п. 11 части третья и четвёртая, п. 12 часть третья): общий порядок начинается с даты несоответствия, доход до неё
    остаётся на упрощёнке (ст. 726, 4%). Оборот равномерный по месяцам: упрощёнка до 600 000 МРП (долю года x = предел / оборот), ОУР на остаток; взносы за себя помесячно
    за все месяцы, СН ИП (2 МРП в месяц, ст. 557 п. 3) только за месяцы ОУР, базовый вычет ст. 403 один раз за год на доходе ОУР, ИПН ОУР по шкале ст. 363 пп. 4) на доходе ОУР."""
    from nk.regimes.transitions import SIMPL_LIMIT_MRP
    from nk.social.contrib import ip_self_contrib
    from nk.ipn.other import ipn_ip_general
    from nk.ipn.params import Params
    p = Params()
    lim = SIMPL_LIMIT_MRP * mrp
    x = min(lim / T, 1.0)                     # доля года на упрощёнке
    # ip_simplified сама делит год по пределу ст. 723 п. 1 пп. 1) (правка w1c): ей передаётся только доход до предела (x * T), иначе месяц превышения
    # считался бы второй раз по общеустановленному порядку. Налог упрощёнки 4 % с дохода до предела; взносы за себя за долю года x, как прежде.
    r = total.ip_simplified([x * T / 12] * 12, [0.0] * 12, ip_base=ip_base)
    t_simpl = r['taxes']['ИПН (упрощёнка)']
    simpl = t_simpl + x * (r['total'] - t_simpl)
    months_gen = 12 * (1 - x)
    pbt_gen = margin * (T - lim)
    c = ip_self_contrib(max(margin * T, 0.0) / 12, p, ip_base)     # месячные взносы при том же месячном доходе
    base = min(p.base_deduction_month_mrp * mrp * 12, p.base_deduction_year_mrp * mrp)
    taxable = max(pbt_gen - (c['opv'] + c['osms']) * months_gen - base, 0.0)
    gen = ipn_ip_general(taxable, p) + (c['opv'] + c['so'] + c['osms']) * months_gen + 2 * mrp * months_gen
    return simpl + gen


def fam1_ip_growth(T0=1_500_000_000.0, growth=0.25, margin=0.12, ip_base='full'):
    """ИП на упрощёнке, оборот растёт на 25% в год от 1,5 млрд тг; планы: А остаться на упрощёнке, пока можно (ст. 723 п. 1 пп. 1) -> общий режим с года превышения, возврат по ст. 716 п. 7 не ранее чем
    через год); Б сразу ОУР; В разделить на два ИП (семья) при приближении к пределу; Г перейти в ТОО на ОУР с дивидендами с года превышения."""
    P.VAT_MODE, P.IP_BASE = 'none', ip_base
    rows = []
    for plan in ('А упрощёнка до предела', 'Б сразу ОУР', 'В два ИП (дробление)', 'Г ТОО с года превышения'):
        st = State('SIMPL')
        prev_part_income = 0.0
        for i, y in enumerate(YEARS):
            T = T0 * (1 + growth) ** i
            W, pbt, n = 0.0, margin * T, 0
            if plan.startswith('А'):
                prev = st.regime
                st = step(st, y, T, prefer_simpl=True)
                if prev == 'SIMPL' and st.regime == 'GEN' and W == 0.0 and n == 0:
                    v, reg = mixed_year_ip_simpl_to_gen(T, margin, ip_base), 'SIMPL->GEN (год превышения)'
                else:
                    v = (P.v_ip_simplified if st.regime == 'SIMPL' else P.v_ip_general)(T, pbt, W, n)[0]
                    reg = st.regime
            elif plan.startswith('Б'):
                v, reg = P.v_ip_general(T, pbt, W, n)[0], 'GEN'
            elif plan.startswith('В'):
                k = 2 if T > 0.9 * P.SIMPL_LIM else 1
                if T / k <= P.SIMPL_LIM:
                    v = P.split(P.v_ip_simplified, k, T, pbt, W, n)[0]
                    reg = f'{k} ИП'
                elif i > 0 and prev_part_income <= P.SIMPL_LIM and W == 0.0 and n == 0:
                    v = k * mixed_year_ip_simpl_to_gen(T / k, margin, ip_base)     # Г3-4: у каждого из k ИП год превышения предела смешанный
                    reg = f'{k} ИП (год превышения у каждого)'
                else:
                    v = P.split(P.v_ip_general, k, T, pbt, W, n)[0]
                    reg = f'{k} ИП'
                prev_part_income = T / k
            else:
                if T <= P.SIMPL_LIM:
                    v, reg = P.v_ip_simplified(T, pbt, W, n)[0], 'ИП упрощёнка'
                else:
                    v, reg = P.v_too_general(T, pbt, W, n)[0], 'ТОО ОУР'
            rows.append({'семья': '1 ИП с ростом оборота', 'вариант условий': f'маржа {margin:.0%}, взносы ИП: {ip_base}', 'план': plan, 'год': y, 'оборот': T, 'режим': reg, 'нагрузка': v})
    P.VAT_MODE, P.IP_BASE = 'A', 'full'
    return rows


def fam2_too_dividends(annual_pbt=400_000_000.0, years=6, founders=1):
    """ТОО: прибыль до налога 400 млн тг в год копится 6 лет (КПН ежегодно, 20%), владелец выплачивает дивиденды: А всё в последний год; Б равными долями ежегодно;
    В всё в последний год двум получателям (супруги). Порог ставки 5%: 230 000 МРП на получателя (НК ст. 363 пп. 3))."""
    net = annual_pbt * (1 - 0.20)
    rows = []
    plans = {'А всё в последний год': [0] * (years - 1) + [net * years],
             'Б ежегодно равными долями': [net] * years,
             'В последний год, два получателя': [0] * (years - 1) + [net * years]}
    for name, divs in plans.items():
        recv = 2 if name.startswith('В') else 1
        for i, d in enumerate(divs):
            kpn = annual_pbt * 0.20
            div_tax = recv * ipn_dividends(d / recv) if d else 0.0
            rows.append({'семья': '2 владелец ТОО', 'вариант условий': 'без НДС', 'план': name, 'год': YEARS[i], 'оборот': annual_pbt, 'режим': 'ТОО ОУР', 'нагрузка': kpn + div_tax})
    return rows


def fam3_housing(price=40_000_000.0, growth=0.10, reg_date=dt.date(2026, 3, 1), nominal_growth_taxed=True):
    """Квартира куплена 01.03.2026 за 40 млн тг, цена растёт на 10% в год; продажа 1 июня года t; доход = разница цен. Налог: ИПН по шкале (ст. 363 пп. 1)), если срок владения
    короче льготного (ст. 841, 842, 382 п. 5: после регистрации в 2026 году два года, до продажи в 2028 году приостановка, с 2028 года основная норма, два года);
    налог на имущество (ст. 602 п. 1) за каждый год владения по стоимости на начало года."""
    rows = []
    for t in range(1, 6):
        sale = dt.date(2026 + t, 6, 1)
        value = price * (1 + growth) ** t
        gain = value - price
        taxable = real_estate_gain_taxable(reg_date, sale)
        tax_gain = ipn_scale(gain) if taxable else 0.0
        # НК ст. 603 п. 3 (Г3-5): налог за фактические месяцы владения, с 1 числа месяца возникновения права, без месяца прекращения: 2026 март-декабрь 10 мес.,
        # полные годы 12 мес., год продажи (1 июня) январь-май 5 мес.; стоимость на начало года
        months = {k: 12 for k in range(t + 1)}
        months[0] = 12 - (reg_date.month - 1)
        months[t] = sale.month - 1
        prop = sum(progressive_tax(price * (1 + growth) ** k) * months[k] / 12 for k in range(t + 1))
        rows.append({'семья': '3 продажа жилья', 'вариант условий': 'регистрация 01.03.2026', 'план': f'продажа 01.06.{2026 + t}', 'год': 2026 + t, 'оборот': value,
                     'режим': 'облагается' if taxable else 'освобождено', 'нагрузка': tax_gain + prop})
    return rows


def fam4_self_employed_limit(ip_base='full', months_over=12):
    """Самозанятый с доходом в месяц у предела 300 МРП (1 297 500 тг): план А держит 1 297 500 в месяц; Б 1 297 501 (превышение: уведомление об ИП, упрощёнка, ст. 716 п. 11); В 1 297 500 и перенос 1 тг
    на другой месяц невозможен при равномерном доходе: считается разница годовой нагрузки на ровно 1 тенге в месяц (12 тенге в год)."""
    P.VAT_MODE, P.IP_BASE = 'none', ip_base
    m = 300 * MRP
    rows = []
    for name, inc in (('А доход ровно на пределе', m), ('Б на 1 тенге выше предела', m + 1)):
        T = inc * 12
        if inc <= m:
            v, reg = P.v_self_employed(T, 0.5 * T, 0.0, 0)[0], 'самозанятый'
        else:
            v, reg = P.v_ip_simplified(T, 0.5 * T, 0.0, 0)[0], 'ИП упрощёнка'
        rows.append({'семья': '4 самозанятый у предела', 'вариант условий': f'взносы ИП: {ip_base}', 'план': name, 'год': 2026, 'оборот': T, 'режим': reg, 'нагрузка': v})
    P.VAT_MODE, P.IP_BASE = 'A', 'full'
    return rows


def run():
    rows = fam1_ip_growth() + fam1_ip_growth(ip_base='min') + fam1_ip_growth(margin=0.45) + fam1_ip_growth(margin=0.45, ip_base='min') + fam2_too_dividends() + fam3_housing() + fam4_self_employed_limit() + fam4_self_employed_limit('min')
    d = pd.DataFrame(rows)
    return d


if __name__ == '__main__':
    d = run()
    d.to_csv(ROOT / 'data/results/v3_mnogoletka.csv', index=False)
    s = d.groupby(['семья', 'вариант условий', 'план']).agg(итого=('нагрузка', 'sum')).round(0)
    pd.set_option('display.width', 200)
    print(s.to_string())
