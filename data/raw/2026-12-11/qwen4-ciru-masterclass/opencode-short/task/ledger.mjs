export function summarize(entries) {
  const totals = {};
  for (const { category, cents } of entries) {
    totals[category] = (totals[category] ?? 0) + cents;
  }
  return totals;
}

export function topCategory(entries) {
  return Object.entries(summarize(entries)).sort((a, b) => b[1] - a[1])[0];
}
