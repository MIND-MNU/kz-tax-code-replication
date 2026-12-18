"""12.1.3: инфраструктура за рубежом. Узлы (Китай, Афганистан, Туркменистан, Иран), сравнение: аренда или долгосрочный договор перевалки (база), покупка действующего объекта, строительство.
Все стоимости и мощности узлов, кроме отмеченных «источник» в docs/v4/istochniki.csv, допущения docs/v4/zerno/dopushcheniya_zagranica.csv: вывод «не сверен».
Налоги здесь не считаются, NPV до налогов допущением (ставка = безрисковая + страновая премия). Инвестор резидент РК: доход от объекта за рубежом облагается КПН РК 20% с зачётом иностранного налога по НК ст. 346 (nk/kpn/payment.py::foreign_tax_credit); вне волны только владение через дочернюю иностранную компанию (КИК, глава 33). Плата за перевалку вычитается сразу, капитал через амортизацию позже, поэтому после КПН аренда выигрывает больше. НДС РК не возникает (ст. 459 п. 2 пп. 1): объект за рубежом.
Экономия на тонну s: снижение простоя, демереджа и стоимости перевалки против текущей схемы (допущение); аренда: плата L за тонну (допущение), капитала нет."""
from dataclasses import dataclass

BASE_RATE = 0.10          # допущение: ставка дисконта в USD без страновой премии
HORIZON = 15              # лет эксплуатации, допущение
BUILD_YEARS = 2           # строительство, годы без потока


@dataclass(frozen=True)
class Node:
    name: str
    country: str
    kind: str               # зерновой терминал, элеватор, склад муки, ж/д перегрузка, порт
    capex_build_usd: float  # допущение
    buy_factor: float       # цена покупки действующего объекта / стоимость строительства, допущение
    capacity_t: float
    saving_usd_t: float     # экономия на тонну против текущей схемы
    opex_usd_t: float
    lease_usd_t: float      # плата за тонну по договору перевалки и хранения
    risk_pp: float          # страновая премия, п. п.
    flow_t: float           # гарантированный годовой поток, т
    source: str


NODES = [
    Node("Хоргос, зерновой терминал", "Китай", "зерновой терминал", 40e6, 0.8, 1.0e6, 6.0, 2.0, 5.0, 0.03, 600e3, "bes.media, informburo (истochniki.csv): хранение 50 тыс. т, план до 1 млн т"),
    Node("Хайратон (Афганистан), перегрузочный комплекс", "Афганистан", "ж/д перегрузочный комплекс", 30e6, 0.6, 2.0e6, 8.0, 3.0, 6.0, 0.12, 800e3, "КТЖ через astanatimes: 416 тыс. т сент.-янв.; Xinhua 18.07.2024: 5-6 поездов по 180+ вагонов в сутки (вагоны, не тонны); мощность 2,0 млн т допущение"),
    Node("Бейнеу-Берекет (Туркменистан), склад и транзит", "Туркменистан", "элеватор", 25e6, 0.7, 1.0e6, 7.0, 2.5, 5.5, 0.08, 400e3, "24.kz, forbes.kz: склад 100 тыс. т, 26 га; допущения"),
    Node("Бандар-Аббас (Иран), портовая перевалка", "Иран", "портовые мощности", 60e6, 0.5, 1.5e6, 10.0, 3.5, 8.0, 0.10, 500e3, "Baird Maritime 13.11.2026: BOT (июнь 2026), 27 лет, 15 га; 1,5 млн т в год прогноз иранской стороны, не проектная мощность; стоимость и поток допущения"),
]


def npv(node: Node, option: str, flow_t: float | None = None, rate_shift: float = 0.0) -> float:
    """option: 'build' (капитал за BUILD_YEARS, поток после), 'buy' (капитал сразу x buy_factor, поток с 1-го года), 'lease' (плата L за тонну, капитала нет)."""
    r = BASE_RATE + node.risk_pp + rate_shift
    q = min(node.flow_t if flow_t is None else flow_t, node.capacity_t)
    total = 0.0
    if option == 'build':
        total -= node.capex_build_usd / BUILD_YEARS * sum(1 / (1 + r) ** t for t in range(BUILD_YEARS))
        start = BUILD_YEARS + 1
        per_t = node.saving_usd_t - node.opex_usd_t
    elif option == 'buy':
        total -= node.capex_build_usd * node.buy_factor
        start = 1
        per_t = node.saving_usd_t - node.opex_usd_t
    elif option == 'lease':
        start = 1
        per_t = node.saving_usd_t - node.lease_usd_t
    else:
        raise ValueError(option)
    for t in range(start, start + HORIZON):
        total += q * per_t / (1 + r) ** t
    return total


def payback_years(node: Node, option: str, flow_t: float | None = None) -> float | None:
    """Простой срок окупаемости, годы от начала (для build с учётом лет строительства); None: не окупается."""
    q = min(node.flow_t if flow_t is None else flow_t, node.capacity_t)
    per_t = (node.saving_usd_t - node.opex_usd_t) * q
    if per_t <= 0:
        return None
    capex = node.capex_build_usd * (node.buy_factor if option == 'buy' else 1.0)
    return capex / per_t + (BUILD_YEARS if option == 'build' else 0)


def breakeven_flow(node: Node, option: str) -> float | None:
    """Наименьший годовой поток, при котором NPV варианта не меньше NPV аренды (т/год); None: выше мощности."""
    lo, hi = 0.0, node.capacity_t
    if npv(node, option, hi) < npv(node, 'lease', hi):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if npv(node, option, mid) >= npv(node, 'lease', mid):
            hi = mid
        else:
            lo = mid
    return hi
