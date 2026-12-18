"""12.T6: прогнозные эффективные ставки на инвестиции (EMTR, EATR) по методу Devereux-Griffith в изложении
Hanappi (2018), OECD Taxation Working Papers No. 38, формулы (1), (9), (11b), (12)-(16), (19). Формулы без личных налогов:
gamma = 1, rho = i, z = 0. Налоговые параметры Казахстана: НК ст. 276 п. 1 (группы), ст. 280 п. 2 (предельные нормы,
nk.kpn.fixed_assets.CAP_NORM), ст. 283-284 (преференции: вычет первоначальной стоимости в периоде признания), ст. 357 (ставки,
nk.kpn.core.RATES). Методика и допущения: docs/v4/metodika.md, раздел 12.T6."""
from dataclasses import dataclass

from nk.kpn.core import RATES
from nk.kpn.fixed_assets import CAP_NORM

# Hanappi 2018, приложение B (таблицы параметров стран): экономическая амортизация, % (одинакова для всех стран).
ECON_DEPR = {'MAP': 0.0314, 'OFB': 0.0247, 'MAE': 0.1043, 'TRA': 0.1925, 'COM': 0.1500, 'POW': 0.0211, 'SOL': 0.0303,
             'PC': 0.4009, 'RD': 0.1669, 'SW': 0.5500, 'INV': 0.0}
ASSET_NAMES = {'MAP': 'здания производственные', 'OFB': 'офисные здания', 'MAE': 'машины производственные',
               'TRA': 'транспорт', 'COM': 'связь', 'POW': 'энергетика', 'SOL': 'солнечные установки',
               'PC': 'компьютеры', 'RD': 'приобретённые НИОКР', 'SW': 'готовое ПО', 'INV': 'запасы'}
# Группа НК ст. 276 п. 1 для каждого актива (допущение: docs/v4/dopushcheniya.csv, строки T6-*).
KZ_GROUP = {'MAP': 'I', 'OFB': 'I', 'MAE': 'II', 'TRA': 'II', 'COM': 'II', 'POW': 'II', 'SOL': 'II', 'PC': 'III',
            'RD': 'IV', 'SW': 'III'}

SCEN = {1: dict(p=0.20, r=0.05, pi=0.02), 2: dict(p=0.20, r=0.02, pi=0.0073)}   # Hanappi 2018, таблицы 1-A, 1-B


@dataclass(frozen=True)
class Macro:
    p: float = 0.20
    r: float = 0.05
    pi: float = 0.02

    @property
    def i(self):
        return (1 + self.r) * (1 + self.pi) - 1


def a_db(tau, phi, rho, first_year=0.0):
    """Формулы (16), (19): текущая стоимость амортизации по убывающему остатку на единицу вложения (с налогом tau);
    first_year: доля мгновенного вычета (Phi_FY)."""
    return tau / (1 + rho) * (rho * first_year + phi) / (rho + phi) if first_year else tau * phi / (rho + phi)


def a_sl(tau, phi, rho):
    """Формула (17): равномерная амортизация, срок T = 1/phi (нецелый срок допускается, как у Hanappi)."""
    return tau * phi / rho * (1 - (1 + rho) ** (-1 / phi))


def _F(financing, gamma, rho, i, tau):
    return 0.0 if financing == 'equity' else gamma / (1 + rho) * (rho - i * (1 - tau))   # (11b), долг


def coc(tau, A, delta, m: Macro, financing='equity'):
    """Формула (13): стоимость капитала p~ (gamma = 1)."""
    rho = m.i
    F = _F(financing, 1.0, rho, m.i, tau)
    return ((1 - A) * (rho + delta * (1 + m.pi) - m.pi) / ((1 + m.pi) * (1 - tau))
            - F * (1 + rho) / ((1 - tau) * (1 + m.pi)) - delta)


def emtr(tau, A, delta, m: Macro, financing='equity'):
    """Формулы (14), (15): s = (i - pi) / (1 + pi) = r."""
    pt = coc(tau, A, delta, m, financing)
    s = (m.i - m.pi) / (1 + m.pi)
    return (pt - s) / pt, pt


def eatr(tau, A, delta, m: Macro, financing='equity'):
    """Формулы (1), (9), (11b), (12) при z = 0, gamma = 1, rho = i."""
    rho = m.i
    F = _F(financing, 1.0, rho, m.i, tau)
    R = (1 / (1 + rho) * ((m.p + delta) * (1 + m.pi) * (1 - tau)
                          - ((1 + rho) - (1 - delta) * (1 + m.pi)) * (1 - A)) + F)
    Rstar = (m.p - m.r) / (1 + m.r)
    return (Rstar - R) / (m.p / (1 + m.r))


def kz_allowance(asset, tau, regime='base', rho=0.071):
    """NPV вычетов на единицу вложения для актива в Казахстане.
    base: группа-пул, убывающий остаток по предельной норме (ст. 280 п. 2), первый вычет в конце первого года (ст. 276 п. 5: баланс на конец периода
    включает поступление). pref: ст. 283-284, вычет всей первоначальной стоимости в периоде признания (tau/(1+rho) по условному сроку выплаты
    налога; для зданий, машин и ПО; НИОКР как фиксированный актив группы IV в объекты преференций не входит, остаётся base).
    Параметр reading (мёртвый переключатель, развилки за ним не было) убран по В3-106: два прочтения нормы за ним не стоят."""
    if asset == 'INV':
        return 0.0
    if regime == 'pref' and asset != 'RD':
        return tau / (1 + rho)
    if asset == 'RD' and regime == 'ip269':
        return tau / (1 + rho)        # НК ст. 269 п. 2: права у вузов, научных организаций, стартапов относятся на вычеты (в периоде расхода)
    if asset == 'RD' and regime == 'ip337':
        return 3 * tau / (1 + rho)    # плюс уменьшение на 200% по ст. 337 п. 1 пп. 6): вычет 100% + 200% = 3 x
    return a_db(tau, CAP_NORM[KZ_GROUP[asset]], rho)


def run_ip(tau, regime, m: Macro, financing):
    """Только приобретённые права на ИС (актив RD) у вузов, научных организаций, стартапов: regime 'ip269' (ст. 269 п. 2) и 'ip337'
    (ст. 269 п. 2 + ст. 337 п. 1 пп. 6)). Возвращает (EMTR или None, EATR, стоимость капитала). При стоимости капитала p~ <= 0 EMTR по (14)
    не ставка (деление на p~ или смена знака): None, вложение субсидируется."""
    A = kz_allowance('RD', tau, regime, m.i)
    d = ECON_DEPR['RD']
    pt = coc(tau, A, d, m, financing)
    e = None if pt <= 0 else emtr(tau, A, d, m, financing)[0]
    return e, eatr(tau, A, d, m, financing), pt


def run(tau, regime, m: Macro, financing):
    out = {}
    for a, d in ECON_DEPR.items():
        A = kz_allowance(a, tau, regime, m.i)
        e, pt = emtr(tau, A, d, m, financing)
        out[a] = (e, eatr(tau, A, d, m, financing), pt)
    return out


REGIMES = {  # ключ: (подпись, ставка, режим вычетов, основание)
    'общий': ('КПН 20%, амортизация групп', RATES['other'], 'base'),
    'преференции': ('КПН 20%, преференции ст. 283-284', RATES['other'], 'pref'),
    'сельхоз': ('сельхозпроизводитель 3%, амортизация', RATES['agri'], 'base'),
    'сельхоз_преф': ('сельхозпроизводитель 3%, преференции', RATES['agri'], 'pref'),
    'банк': ('банки 25%, амортизация', RATES['bank'], 'base'),
}
