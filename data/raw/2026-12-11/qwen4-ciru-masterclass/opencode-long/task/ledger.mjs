export function balances(events) {
  const stock = new Map();
  for (const { sku, kind, quantity } of events) {
    const prior = stock.get(sku) ?? 0;
    switch (kind) {
      case 'receive': stock.set(sku, prior + quantity); break;
      case 'ship': stock.set(sku, prior - quantity); break;
      case 'correct': stock.set(sku, prior + quantity); break;
      default: throw new TypeError(`Invalid event kind: ${kind}`);
    }
  }
  return stock;
}
