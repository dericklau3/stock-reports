import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(new URL("../src/pages/indicators.astro", import.meta.url), "utf8");
const layout = await readFile(new URL("../src/layouts/BaseLayout.astro", import.meta.url), "utf8");

test("indicator guide is accessible from shared navigation with base-aware link and active state", () => {
  assert.ok(layout.includes('withBase(base, "indicators/")'));
  assert.ok(layout.includes('>指标解释</a>'));
  assert.ok(layout.includes('aria-current={isIndicatorsPage ? "page" : undefined}'));
  assert.ok(layout.includes('const isReportsPage = !isValuationsPage && !isIndicatorsPage;'));
  assert.ok(page.includes('pageType="indicators"'));
});

test("three independent native disclosures are closed by default and contain explanations", () => {
  const cards = [...page.matchAll(/<details\b([^>]*)>([\s\S]*?)<\/details>/g)];
  assert.equal(cards.length, 3);
  for (const [index, id] of ["eps", "pe", "forward-pe"].entries()) {
    assert.ok(cards[index][1].includes('id="' + id + '"'));
    assert.doesNotMatch(cards[index][1], /\bopen\b|\bname=/);
    assert.match(cards[index][2], /<summary>/);
    assert.ok(cards[index][2].includes("举个例子"));
  }
  assert.ok(page.includes("2026 Q1"));
  assert.ok(page.includes("$6.50"));
  assert.ok(page.includes("Forward PE = 当前股价 ÷ 未来预计 EPS"));
  assert.ok(page.includes("股价 = EPS × PE"));
  assert.match(page, /summary:focus-visible/);
  assert.match(page, /@media \(max-width: 600px\)/);
});
