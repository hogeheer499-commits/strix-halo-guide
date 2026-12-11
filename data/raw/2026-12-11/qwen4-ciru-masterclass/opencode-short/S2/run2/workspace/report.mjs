import { summarize, topCategory } from "./ledger.mjs";

export function formatSummary(entries) {
  const totals = Object.entries(summarize(entries)).sort((a, b) => a[0].localeCompare(b[0]));
  const top = topCategory(entries);
  if (!top) return "EMPTY";
  const lines = totals.map(([category, cents]) => `${category}: $${(cents / 100).toFixed(2)}`);
  lines.push(`TOP: ${top[0]} ($${(top[1] / 100).toFixed(2)})`);
  return lines.join("\n");
}
