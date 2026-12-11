import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";

import { buildReportIndex, extractValuationRanges } from "../scripts/report-index.mjs";

const page = await readFile(new URL("../src/pages/valuations.astro", import.meta.url), "utf8");
const layout = await readFile(new URL("../src/layouts/BaseLayout.astro", import.meta.url), "utf8");

test("valuation overview has three scenario columns, source report links, search, and mobile styling", () => {
  for (const label of ["悲观情景", "基础情景", "乐观情景", "股票估值总览", "valuation-search", "valuation-result-count"]) {
    assert.ok(page.includes(label), label);
  }
  assert.ok(page.includes("import index from \"../data/report-index.json\""));
  assert.ok(page.includes("company.valuation?.[key]"));
  assert.ok(page.includes("reportUrl(base, company.symbol, company.reports[0].fileName)"));
  assert.ok(page.includes("data-valuation-filter=\"missing\""));
  assert.ok(page.includes("@media (max-width: 760px)"));
  assert.ok(layout.includes("pageType === \"valuations\""));
});

test("valuation parser reads scenario prices instead of financial metrics in the same table", () => {
  const report = [
    "# Mock report",
    "## 6. 估值分析",
    "| 情景 | 经营依据 | 合理价 |",
    "| --- | --- | --- |",
    "| **悲观** | 营业利润 $12.30–$18.40bn | **$42.42–$53.61** |",
    "| **基础** | 收入 $20.0–$24.0bn | **$55.92–$70.02/股** |",
    "| **乐观** | 增长假设 | **$83.00–$95.75** |",
    "## 7. 风险提示",
    "| 悲观 | $1.00–$2.00 |",
  ].join("\n");
  assert.deepEqual(extractValuationRanges(report), {
    bear: { low: 42.42, high: 53.61 },
    base: { low: 55.92, high: 70.02 },
    bull: { low: 83, high: 95.75 },
    currency: "USD",
    unit: "股",
  });
});

test("unquantified scenarios are explicitly missing, and ADS units are preserved", () => {
  const missing = extractValuationRanges([
    "## 6. 估值分析",
    "| 情景 | 合理价格区间 |",
    "| --- | --- |",
    "| 悲观 | **未能可靠量化** |",
    "| 基础 | **未能可靠量化** |",
    "| 乐观 | **未能可靠量化** |",
  ].join("\n"));
  assert.equal(missing.bear, null);
  assert.equal(missing.base, null);
  assert.equal(missing.bull, null);

  const ads = extractValuationRanges([
    "## 6. 估值分析",
    "| **悲观** | **$65.12–$81.83 / ADS** |",
    "| **基础** | **$98.47–$129.10 / ADS** |",
    "| **乐观** | **$145.37–$166.76 / ADS** |",
  ].join("\n"));
  assert.equal(ads.unit, "ADS");
  assert.deepEqual(ads.base, { low: 98.47, high: 129.1 });
});

test("active reports provide scenario price data and deleted stocks stay out of the index", async () => {
  const companiesDir = fileURLToPath(new URL("../../research/COMPANIES/", import.meta.url));
  const reportIndex = await buildReportIndex(path.resolve(companiesDir));
  const expectedSymbols = "AAPL AMZN GOOG HOOD LMND META MSFT NVDA ORCL PL RKLB SPCX TEM TSLA".split(" ");
  assert.ok(reportIndex.companies.length >= expectedSymbols.length);
  const companyBySymbol = new Map(reportIndex.companies.map((company) => [company.symbol, company]));
  for (const deletedSymbol of ["QCOM", "AVGO", "VST", "CRCL", "INTC", "SKHY", "AVAV"]) {
    assert.equal(companyBySymbol.has(deletedSymbol), false, deletedSymbol + " should not be indexed");
  }

  for (const symbol of expectedSymbols) {
    const company = companyBySymbol.get(symbol);
    assert.ok(company, symbol + " missing from index");
    const latest = company.reports[0];
    assert.ok(latest, symbol + " missing latest report");
    assert.match(company.lastUpdated, /^\d{4}-\d{2}-\d{2}$/, symbol + " missing report date");
    assert.equal(company.lastUpdated, latest.date, symbol + " date must follow latest report");
    assert.equal(company.lastUpdated, latest.title.match(/\d{4}-\d{2}-\d{2}/)?.[0], symbol + " date must match report title");
    assert.deepEqual(company.valuation, extractValuationRanges(latest.content), symbol + " valuation must come from latest report");
    for (const scenario of ["bear", "base", "bull"]) {
      const range = company.valuation?.[scenario];
      assert.ok(range && range.low > 0 && range.high >= range.low, symbol + " " + scenario + " missing or invalid");
    }
  }
});

test("market-implied scenario price ranges parse correctly from a stable report fixture", () => {
  const report = [
    "# Frozen valuation fixture",
    "## 3. 估值分析",
    "| 估值情景 | 经营依据与定价锚点 | 条件性市场隐含价格（USD/股） | 相对现价模型价差 |",
    "| --- | --- | --- | --- |",
    "| 悲观 | Q1+Q2年化收入 | **$97.33–$120.68/股** | -30.4% 至 -13.7% |",
    "| 基础 | Q1–Q3年化收入 | **$120.68–$160.78/股** | -13.7% 至 14.9% |",
    "| 乐观 | Q2+Q3年化收入 | **$160.78–$221.13/股** | 14.9% 至 58.1% |",
    "**独立内在合理价值核验仍未通过**，不是目标价或安全边际证明。",
  ].join("\n");
  assert.deepEqual(extractValuationRanges(report), {
    bear: { low: 97.33, high: 120.68 },
    base: { low: 120.68, high: 160.78 },
    bull: { low: 160.78, high: 221.13 },
    currency: "USD",
    unit: "股",
  });
});
