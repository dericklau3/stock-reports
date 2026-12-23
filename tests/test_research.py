"""真实披露与仓库报告回归。历史底稿用于复算，不代表对估值假设的认可。"""
import json
import os
import re
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
COMPANIES = ROOT / "research/COMPANIES"
SKILLS = ("company-quality-assessment", "three-statement-review", "us-equity-research")
for skill in SKILLS[1:]:
    sys.path.insert(0, str(ROOT / skill / "scripts"))

from statement_math import compare, difference, fcf, reconcile
from current_prices import check_timing, display, enterprise, equity, ranges


class AppleFilings(unittest.TestCase):
    # https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm
    # https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm
    # https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/a8-kex991q4202609262026.htm
    def test_fy26_revenue(self):
        # 单位百万美元，按产品类别核对合并收入，不再叠加地区收入。
        reconcile("AAPL FY26", 478834, [254098, 37929, 27929, 35577, 123301])
        self.assertEqual(round(D(254098) * 100 / 478834, 1), D("53.1"))

    def test_balance_sheet(self):
        # FY26 Q4、Q3、FY25 Q4，原表单位百万美元。
        for assets, liabilities, equity_value in [(404548, 292455, 112093),
                                                   (383266, 275746, 107520),
                                                   (359241, 285508, 73733)]:
            reconcile("AAPL 资产", assets, [liabilities, equity_value])
        with self.assertRaises(ValueError):
            difference("assets", 404548, 383266)

    def test_q4_cash_flow(self):
        cfo = difference("cfo", 145097, 116996)
        capex = difference("capex", 9041, 6799)
        self.assertEqual((cfo, capex, fcf(cfo, capex)), (28101, 2242, 25859))
        self.assertEqual(round(compare(cfo, 29728)[1], 1), D("-5.5"))
        with self.assertRaises(ValueError):
            fcf(cfo, -capex)  # 现金流量表原始流出符号须先转换

    def test_fy25_nonadditive(self):
        self.assertNotEqual(D("7.46") - D("5.62"), D("1.85"))
        for item, annual, nine_month in [
            ("eps", "7.46", "5.62"), ("weighted_shares", 15004697, 15051726)
        ]:
            with self.assertRaises(ValueError):
                difference(item, annual, nine_month)

    def test_after_close(self):
        # https://www.sec.gov/Archives/edgar/data/320193/0000320193-24-000120-index.htm
        # https://www.sec.gov/Archives/edgar/data/320193/0000320193-24-000123-index.htm
        release = "2024-10-31T16:30:25-04:00"
        annual = "2024-11-01T06:01:36-04:00"
        close = "2024-11-01T16:00:00-04:00"
        with self.assertRaises(ValueError):
            check_timing(release, "2024-10-31T16:00:00-04:00", close)
        check_timing(annual, close, close)

    def test_six_recorded_prices(self):
        # 保留原底稿的权益市值/净利口径，区别于用季度 EPS 加总的 PE。
        note = (COMPANIES / "AAPL/research-records/2026-12-03-research.md").read_text()
        shares = D(re.search(r"经济股数([\d.]+)百万", note)[1])
        spot = D(re.search(r"正式收盘\$([\d.]+)", note)[1])
        pairs, expected = {}, {}
        for name in ("悲观", "基础", "乐观"):
            pairs[name], expected[name] = [], []
            for end in ("下限", "上限"):
                row = next(s for s in note.splitlines() if s.startswith(f"| {name}{end} |"))
                _, profit, multiple, _, price, gap = [x.strip() for x in row.strip("|").split("|")]
                pairs[name].append(equity(D(profit) / shares, multiple))
                expected[name].append((D(price.strip("$")), D(gap.strip("%"))))
        for name, points in ranges(spot, pairs).items():
            self.assertEqual([(display(p), round(g, 1)) for p, g in points], expected[name])


class NvidiaRecords(unittest.TestCase):
    def test_ev_and_cash_flow_prices(self):
        folder = COMPANIES / "NVDA/research-records"
        data, recorded = [json.loads((folder / f"2026-12-01-valuation-{suffix}.json").read_text(),
                                     parse_float=D) for suffix in ("input", "output")]
        # 按原底稿使用加权股数代理，仅复算当时的公式，不把它当实际期末股数。
        shares = data["share_proxy"]
        cash = data["cash"] + data["marketable_debt_securities"] - data["debt"]
        q1, q2, q3 = data["quarterly"]
        _, earlier, latest = recorded["observations"]

        def price(q, point):
            multiple = (point["price"] * point["shares"] - point["net_cash"]) / point["ttm_ebit"]
            return enterprise(q["ebit"] * 4, multiple, cash, 0, shares)

        low = equity(q2["fcf"] * 4 / shares, latest["equity_value"] / latest["ttm_fcf"])
        result = ranges(data["reference_price"], {
            "悲观": (low, price(q1, latest)),
            "基础": (price(q2, latest), price(q3, latest)),
            "乐观": (price(q3, latest), price(q3, earlier)),
        })
        for name, key in zip(("悲观", "基础", "乐观"), ("bear", "base", "bull")):
            expected = recorded["scenarios"][key]
            for i, (value, gap) in enumerate(result[name]):
                self.assertEqual(display(value), display(expected["prices"][i]))
                self.assertEqual(display(gap), display(expected["price_gaps_pct"][i]))


def quarter(label):
    match = re.search(r"(?:20)?(\d{2})\s*Q([1-4])", label)
    return match.groups() if match else None


def eps_values(report, section):
    """仅匹配有明确财季的稀释或 B 股等效 EPS，保留缺失。"""
    headers = []
    for line in re.split("^## ", report, maxsplit=2, flags=re.M)[section].splitlines():
        if not line.startswith("|"):
            continue
        cells = [x.strip() for x in line.strip("|").split("|")]
        if cells[0] in {"项目", "指标"}:
            headers = [quarter(x) for x in cells[1:]]
        if not headers:
            continue
        title = cells[0].split("</summary>")[0]
        if not re.search(r"(稀释|摊薄|B股等效)\s*(EPS|每股收益|每股亏损)", title):
            continue
        values = {}
        for q, cell in zip(headers, cells[1:]):
            match = re.search(r"[-+]?\d+(?:\.\d+)?", cell)
            if q and match and not re.search("缺|待核|未披露|不适用", cell):
                values[q] = D(match[0])
        return values
    return {}


class Reports(unittest.TestCase):
    def test_entrypoints(self):
        for skill in SKILLS:
            folder = ROOT / skill
            if os.getenv("CHECK_INSTALLED_SKILLS"):
                installed = Path(os.getenv("CODEX_HOME", Path.home() / ".codex")) / "skills" / skill
                self.assertTrue(installed.samefile(folder), f"安装版本未指向仓库：{installed}")
            meta = yaml.safe_load((folder / "SKILL.md").read_text().split("---", 2)[1])
            prompt = yaml.safe_load((folder / "agents/openai.yaml").read_text())["interface"]["default_prompt"]
            self.assertEqual(meta["name"], skill)
            self.assertIn("$" + skill, prompt)
            self.assertNotIn("企业文化五维", prompt)

    def test_current_reports(self):
        checked = 0
        for company in COMPANIES.iterdir():
            reports = {}
            for kind, count in [("quality-assessment", 3), ("three-statement-review", 3), ("deep-research", 4)]:
                path = company / kind / (kind + ".md")
                if not path.exists():
                    continue
                body = reports[kind] = path.read_text()
                self.assertEqual(len(re.findall("^## ", body, re.M)), count, path)
                if kind == "quality-assessment":
                    business = re.split("^## ", body, flags=re.M)[2]
                    tables = re.findall(r"^\|[^\n]+\n\|[ :|\-]+\|", business, re.M)
                    self.assertGreaterEqual(len(tables), 2, path)
                if kind == "three-statement-review":
                    for section in re.split("^## ", body, flags=re.M)[1:]:
                        rows = [line for line in section.splitlines() if line.startswith("|")][2:]
                        self.assertTrue(rows, path)
                        for row in rows:
                            self.assertRegex(row, r"<details><summary>.+?</summary>.+?</details>", path)
            if {"three-statement-review", "deep-research"} <= reports.keys():
                left = eps_values(reports["three-statement-review"], 1)
                right = eps_values(reports["deep-research"], 0)
                if not left or not right:
                    print(f"{company.name} 无法自动识别同口径 EPS，请人工核对")
                for q in left.keys() & right.keys():
                    self.assertEqual(left[q], right[q], (company.name, q))
                    checked += 1
        self.assertGreater(checked, 0, "没有识别到可比 EPS")
        print(f"已比对 {checked} 组同公司同财季 EPS")
