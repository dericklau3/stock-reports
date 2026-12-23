"""在临时底稿中导入。传入同单位的原表数值，期间和披露口径由研究者核实。

苹果 FY2024 第四季度，百万美元，来源为 10-K 和第三季 10-Q（从 Skill 目录运行 python3）：
from scripts.statement_math import difference, compare, fcf, reconcile
cfo = difference("cfo", 118254, 91443)
print(fcf(cfo, difference("capex", 9447, 6539)))  # 23903
"""
from decimal import Decimal

FLOWS = {"revenue", "cost", "gross_profit", "expense", "operating_income",
         "net_income", "cfo", "cfi", "cff", "capex", "sbc", "dividends",
         "buybacks", "depreciation", "working_capital_change", "fx_effect"}


def number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("缺少有效财务数值")
    return result


def difference(metric, current_ytd, previous_ytd):
    if metric not in FLOWS:
        raise ValueError("仅允许可加发生额差分")
    return number(current_ytd) - number(previous_ytd)


def compare(current, prior):
    """返回金额变化和百分比变化，基期非正时仅返回金额变化。"""
    prior = number(prior)
    delta = number(current) - prior
    return delta, delta * 100 / prior if prior > 0 else None


def fcf(cfo, cash_spent):
    spent = number(cash_spent)
    if spent < 0:
        raise ValueError("购置现金支出须以正数或零输入")
    return number(cfo) - spent


def reconcile(label, reported, signed_parts, tolerance=0):
    """可核对资产、现金或收入。仅对已确认的披露舍入差指定容差。"""
    parts = [number(x) for x in signed_parts]
    delta = number(reported) - sum(parts)
    if not parts or abs(delta) > number(tolerance):
        raise ValueError(f"{label} 勾稽差额 {delta}")
    return delta
