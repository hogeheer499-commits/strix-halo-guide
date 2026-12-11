import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { summarize, topCategory } from "./ledger.mjs";
import { formatSummary } from "./report.mjs";

const tied = [{ category: "travel", cents: 500 }, { category: "books", cents: 500 }];

test("handles empty input", () => {
  assert.deepEqual(summarize([]), {});
  assert.equal(topCategory([]), null);
  assert.equal(formatSummary([]), "EMPTY");
});

test("skips non-positive entries", () => {
  const entries = [{ category: "food", cents: 1250 }, { category: "food", cents: -250 },
    { category: "books", cents: 0 }];
  assert.deepEqual(summarize(entries), { food: 1250 });
});

test("breaks ties alphabetically", () => {
  assert.deepEqual(topCategory(tied), ["books", 500]);
});

test("sorts report and removes debug marker", () => {
  assert.equal(formatSummary(tied), "books: $5.00\ntravel: $5.00\nTOP: books ($5.00)");
  assert.doesNotMatch(readFileSync(new URL("./report.mjs", import.meta.url), "utf8"), /DEBUG_MARKER/);
});
