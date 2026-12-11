export function heldAt(rows, sku, at) {
  const row = rows.find(candidate => candidate.sku === sku);
  return !!row && Date.parse(row.start) <= Date.parse(at) && Date.parse(at) < Date.parse(row.end);
}
