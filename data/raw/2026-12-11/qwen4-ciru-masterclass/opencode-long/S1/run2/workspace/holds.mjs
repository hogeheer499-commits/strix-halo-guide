export function heldAt(rows, sku, at) {
  const time = Date.parse(at);
  return rows.some(candidate => candidate.sku === sku
    && Date.parse(candidate.start) <= time && time < Date.parse(candidate.end));
}
