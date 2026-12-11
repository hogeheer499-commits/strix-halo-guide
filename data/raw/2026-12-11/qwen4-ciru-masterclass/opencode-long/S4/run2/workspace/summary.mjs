import { heldAt } from './holds.mjs';

export function summarize(stock, holds, at, policy) {
  const rows = [...stock].sort(([left], [right]) => left.localeCompare(right)).map(([sku, balance]) => {
    const held = heldAt(holds, sku, at);
    const status = held ? 'held' : balance <= policy.lowThreshold ? 'low' : 'ready';
    return { sku, balance, status };
  });
  return {
    rows,
    skuCount: rows.length,
    units: rows.reduce((total, row) => total + row.balance, 0),
    lowCount: rows.filter(row => row.status === 'low').length,
  };
}
