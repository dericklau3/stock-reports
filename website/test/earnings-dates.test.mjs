import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const earnings = JSON.parse(await readFile(new URL("../src/data/earnings-q3-2026.json", import.meta.url), "utf8"));

test("each tracked 2026 Q3 reporting-season stock has a verified date state", () => {
  const symbols = "AAPL AMZN AVAV CRCL GOOG HOOD INTC LMND META MSFT NVDA ORCL PL RKLB SKHY SPCX TEM TSLA VST".split(" ");
  assert.deepEqual(Object.keys(earnings.entries).sort(), symbols.sort());
  for (const [symbol, info] of Object.entries(earnings.entries)) {
    assert.ok(info.quarter, symbol + " missing fiscal quarter");
    assert.match(info.source, /^https:\/\//, symbol + " missing original source");
    assert.ok(["reported", "scheduled", "unannounced", "not-applicable"].includes(info.status), symbol);
    if (info.status === "reported" || info.status === "scheduled") {
      assert.match(info.date, /^2026-\d{2}-\d{2}$/, symbol + " missing confirmed date");
    } else {
      assert.equal(info.date, null, symbol + " must not invent a date");
    }
  }
});

test("December 1 earnings calendar reflects official NVDA, AVAV, PL and ORCL updates", () => {
  for (const [symbol, quarter, date, status] of [
    ["NVDA", "FY2027 Q3", "2026-11-17", "reported"],
    ["AVAV", "FY2027 Q2", "2026-12-08", "scheduled"],
    ["PL", "FY2027 Q3", "2026-12-10", "scheduled"],
    ["ORCL", "FY2027 Q2", "2026-12-14", "scheduled"],
  ]) {
    const entry = earnings.entries[symbol];
    assert.equal(entry.quarter, quarter, symbol);
    assert.equal(entry.date, date, symbol);
    assert.equal(entry.status, status, symbol);
  }
});

test("removed stocks have no earnings entries", () => {
  for (const symbol of ["IAU", "QCOM", "CBRS"]) {
    assert.equal(Object.hasOwn(earnings.entries, symbol), false);
  }
});

test("LMND Q3 2026 earnings are marked reported after the November 5 release", () => {
  const lmnd = earnings.entries.LMND;
  assert.equal(lmnd.quarter, "2026 Q3");
  assert.equal(lmnd.date, "2026-11-05");
  assert.equal(lmnd.status, "reported");
  assert.match(lmnd.source, /^https:\/\/www\.sec\.gov\/Archives\/edgar\/data\/1691421\//);
});

test("RKLB and VST Q3 2026 results are reported with actual company release dates", () => {
  for (const [symbol, date, hostname] of [
    ["RKLB", "2026-11-09", "investors.rocketlabcorp.com"],
    ["VST", "2026-11-06", "investor.vistracorp.com"],
  ]) {
    const info = earnings.entries[symbol];
    assert.equal(info.quarter, "2026 Q3");
    assert.equal(info.date, date);
    assert.equal(info.status, "reported");
    assert.equal(new URL(info.source).hostname, hostname);
  }
});

test("scheduled earnings must be later than the calendar verification date", () => {
  for (const [symbol, info] of Object.entries(earnings.entries)) {
    if (info.status === "scheduled") {
      assert.ok(info.date > earnings.asOf, symbol + " has an outdated scheduled earnings status");
    }
  }
});

test("META Q3 2026 result is shown on stock card using official release date", () => {
  const meta = earnings.entries.META;
  assert.equal(meta.quarter, "2026 Q3");
  assert.equal(meta.date, "2026-10-21");
  assert.equal(meta.status, "reported");
  assert.equal(new URL(meta.source).hostname, "investor.atmeta.com");
});
