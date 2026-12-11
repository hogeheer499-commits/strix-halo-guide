export function heldAt(rows, sku, at) {
  const time = Date.parse(at);
  return rows.some(row => row.sku === sku && Date.parse(row.start) <= time && time < Date.parse(row.end));
}
