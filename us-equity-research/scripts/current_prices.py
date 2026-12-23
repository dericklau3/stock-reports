"""按未舍入输入复算三档价格与百分比价差。用法见 references/valuation.md。"""
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

SCENARIOS = ("悲观", "基础", "乐观")


def number(value):
    x = Decimal(str(value))
    if not x.is_finite():
        raise ValueError("数值必须有限")
    return x


def check_timing(released, quoted, cutoff):
    """ISO 8601 带时区。交易日、停牌及首个完整交易时段需另核实。"""
    times = [datetime.fromisoformat(t) for t in (released, quoted, cutoff)]
    if any(t.utcoffset() is None for t in times) or not times[0] < times[1] <= times[2]:
        raise ValueError("请核对披露、报价与截止时点及其时区")


def equity(per_share, multiple):
    """每股盈利或每股净资产乘相应倍数。每股 NAV 可直接传给 ranges。"""
    base, factor = number(per_share), number(multiple)
    if min(base, factor) <= 0:
        raise ValueError("每股基数与倍数必须为正")
    return base * factor


def enterprise(annual_base, multiple, net_cash, other_claims, shares):
    base, factor, cash, claims, count = map(
        number, (annual_base, multiple, net_cash, other_claims, shares))
    if min(base, factor, count) <= 0 or claims < 0:
        raise ValueError("请核对企业价值法输入")
    return (base * factor + cash - claims) / count


def ranges(spot, scenarios):
    """每档一对端点或 None。返回未舍入价格和价差百分数，缺档不补值。"""
    spot = number(spot)
    if spot <= 0 or set(scenarios) != set(SCENARIOS):
        raise ValueError("需要正股价及三档情景")
    result = {}
    previous = None
    for name in SCENARIOS:
        pair = scenarios[name]
        if pair is None:
            result[name] = None
            continue
        low, high = map(number, pair)
        if low < 0 or high < low:
            raise ValueError(f"{name} 区间无效，回查股权价值及上下限")
        if previous and (low < previous[0] or high < previous[1]):
            raise ValueError(f"{name} 端点顺序异常，回查情景假设")
        previous = low, high
        result[name] = [(p, (p / spot - 1) * 100) for p in previous]
    return result


def display(value):
    return number(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
