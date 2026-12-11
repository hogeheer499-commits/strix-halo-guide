# Stockroom reconciliation

This small Node.js library turns warehouse stock events into a dispatch report. There are no dependencies. Run the tests with `node --test`.

The queue is ordered by the numbered tests (01–08). The last test uses all eight modules together. Each incident belongs in the corresponding production module. Preserve the existing exported names, the test file and this README.

1. `policy.mjs`: Policy thresholds accept zero and default only when absent. Explicit invalid values still throw.
2. `clock.mjs`: Normalize timestamps to the UTC calendar day, including input with an explicit offset.
3. `quantity.mjs`: Parse integral quantities with the optional `ea` suffix, including zero and negatives. Reject partial decimals, unknown units and unsafe integers.
4. `events.mjs`: A replay of an event ID keeps the first observation. Other events with the same SKU are independent.
5. `ledger.mjs`: A correction replaces the current balance of that SKU. Receipts and shipments continue to apply deltas.
6. `holds.mjs`: A SKU is held when at least one of its applicable half-open time windows is active. Each row applies only to its own SKU.
7. `summary.mjs`: A row is low when its balance is at or below the threshold and it is not held. A held row still contributes to units and SKU count.
8. `report.mjs`: Serialize SKU, balance and status as CSV, including the header and a final newline. Quote a SKU containing a comma, quote or line break and escape interior quotes by doubling them.
