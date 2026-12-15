import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { buildReportIndex } from "../scripts/report-index.mjs";
import { getEarningsEntry } from "../src/lib/earnings.js";

const earnings = JSON.parse(await readFile(new URL("../src/data/earnings-q3-2026.json", import.meta.url), "utf8"));

function assertCalendarDate(value, label) {
  assert.match(value, /^\d{4}-\d{2}-\d{2}$/, label);
  const parsed = new Date(value + "T00:00:00Z");
  assert.ok(Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value, label);
}

test("all supplied earnings entries have a valid date, state and source", () => {
  assertCalendarDate(earnings.asOf, "invalid calendar verification date");
  assert.ok(earnings.entries && typeof earnings.entries === "object" && !Array.isArray(earnings.entries));
  // Validate data that exists, never require a particular stock or frozen earnings date.
  for (const [symbol, info] of Object.entries(earnings.entries)) {
    assert.ok(typeof info.quarter === "string" && info.quarter.trim(), symbol + " missing fiscal quarter");
    assert.match(info.source, /^https:\/\//, symbol + " missing original source");
    assert.ok(["reported", "scheduled", "unannounced", "not-applicable"].includes(info.status), symbol);
    if (info.status === "reported" || info.status === "scheduled") {
      assertCalendarDate(info.date, symbol + " invalid calendar date");
      if (info.status === "reported") {
        assert.ok(info.date <= earnings.asOf, symbol + " reported date is after verification date");
      } else {
        assert.ok(info.date > earnings.asOf, symbol + " scheduled date is not later than verification date");
      }
    } else {
      assert.equal(info.date, null, symbol + " must not invent a date");
    }
  }
});

test("earnings lookup supports a new stock, deletion, and re-addition without requiring calendar edits", () => {
  const entry = { quarter: "2026 Q3", date: "2026-10-30", status: "reported", source: "https://example.com/ir" };
  const entries = { "MOCK.A": entry };
  assert.equal(getEarningsEntry(entries, "MOCK.A"), entry);
  assert.equal(getEarningsEntry(entries, "MOCK.NEW"), null);
  assert.equal(getEarningsEntry(entries, "constructor"), null);
  delete entries["MOCK.A"];
  assert.equal(getEarningsEntry(entries, "MOCK.A"), null);
  entries["MOCK.A"] = entry;
  assert.equal(getEarningsEntry(entries, "MOCK.A"), entry);
});

test("every currently published stock can render with or without verified earnings data", async () => {
  const { companies } = await buildReportIndex(fileURLToPath(new URL("../../research/COMPANIES/", import.meta.url)));
  for (const { symbol } of companies) {
    const expected = Object.hasOwn(earnings.entries, symbol) ? earnings.entries[symbol] : null;
    assert.equal(getEarningsEntry(earnings.entries, symbol), expected);
  }
});
