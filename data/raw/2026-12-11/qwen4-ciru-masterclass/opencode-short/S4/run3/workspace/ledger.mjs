export function summarize(entries) {
  const totals = {};
  for (const { category, cents } of entries) {
    if (cents <= 0) continue;
    totals[category] = (totals[category] ?? 0) + cents;
  }
  return totals;
}

export function topCategory(entries) {
  const sorted = Object.entries(summarize(entries)).sort((a, b) => {
    if (b[1] !== a[1]) return b[1] - a[1];
    return a[0].localeCompare(b[0]);
  });
  return sorted[0] ?? null;
}
