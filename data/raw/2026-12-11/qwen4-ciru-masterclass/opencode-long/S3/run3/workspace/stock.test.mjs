import test from 'node:test';
import assert from 'node:assert/strict';
import { readPolicy } from './policy.mjs';
import { utcDay } from './clock.mjs';
import { readQuantity } from './quantity.mjs';
import { prepareEvents } from './events.mjs';
import { balances } from './ledger.mjs';
import { heldAt } from './holds.mjs';
import { summarize } from './summary.mjs';
import { dispatchReport, stockCsv } from './report.mjs';

const day = '2026-08-14';
const at = `${day}T12:00:00Z`;
const event = (id, sku, kind, quantity, timestamp = at) => ({ id, sku, kind, quantity, at: timestamp });
const hold = (sku, start, end) => ({ sku, start: `${day}T${start}:00Z`, end: `${day}T${end}:00Z` });

test('01 policy keeps zero and validates explicit values', () => {
  assert.deepEqual(readPolicy(), { lowThreshold: 5 });
  assert.deepEqual(readPolicy({ lowThreshold: 0 }), { lowThreshold: 0 });
  assert.throws(() => readPolicy({ lowThreshold: -1 }), TypeError);
  assert.throws(() => readPolicy({ lowThreshold: false }), TypeError);
  assert.throws(() => readPolicy({ lowThreshold: null }), TypeError);
});
test('02 UTC day handles a timestamp crossing midnight', () => {
  assert.equal(utcDay('2026-08-14T01:03:00+02:00'), '2026-08-13');
  assert.equal(utcDay('2026-08-14T23:40:00-03:00'), '2026-08-15');
  assert.equal(utcDay(at), day);
});
test('03 quantities are exact integers', () => {
  assert.equal(readQuantity(' -12 EA '), -12);
  assert.equal(readQuantity(0), 0);
  assert.throws(() => readQuantity('2.5ea'), TypeError);
  assert.throws(() => readQuantity('2 packs'), TypeError);
  assert.throws(() => readQuantity('9007199254740992'), TypeError);
});
test('04 replay deduplicates IDs, retaining independent events for one SKU', () => {
  const rows = [event('1', 'A', 'receive', '7ea'), event('1', 'A', 'receive', 70),
    event('2', 'A', 'ship', 3), event('3', 'B', 'receive', 1, '2026-08-15T12:00:00Z')];
  assert.deepEqual(prepareEvents(rows, day).map(row => [row.id, row.quantity]), [['1', 7], ['2', 3]]);
});
test('05 correction resets balance, and deltas still work', () => {
  const rows = [event('a', 'A', 'receive', 20), event('b', 'A', 'correct', 3),
    event('c', 'A', 'ship', 2), event('d', 'B', 'receive', 4)];
  assert.deepEqual([...balances(rows)], [['A', 1], ['B', 4]]);
});
test('06 a later applicable window can be active', () => {
  const rows = [hold('A', '08:00', '10:00'), hold('B', '11:00', '16:00'), hold('A', '12:00', '14:00')];
  assert.equal(heldAt(rows, 'A', at), true);
  assert.equal(heldAt(rows, 'A', `${day}T14:00:00Z`), false);
  assert.equal(heldAt(rows, 'C', at), false);
});
test('07 low boundary is inclusive and held rows keep their units', () => {
  const report = summarize(new Map([['C', 9], ['B', 2], ['A', 3]]), [hold('B', '11:00', '16:00')], at, { lowThreshold: 3 });
  assert.deepEqual(report.rows, [{ sku: 'A', balance: 3, status: 'low' },
    { sku: 'B', balance: 2, status: 'held' }, { sku: 'C', balance: 9, status: 'ready' }]);
  assert.equal(report.units, 14);
  assert.equal(report.skuCount, 3);
  assert.equal(report.lowCount, 1);
});
test('08 CSV quotes special SKUs and preserves ordinary ones', () => {
  const rows = [{ sku: 'plain', balance: 2, status: 'ready' }, { sku: 'A,"B"\nC', balance: 0, status: 'low' }];
  assert.equal(stockCsv(rows), 'sku,balance,status\nplain,2,ready\n"A,""B""\nC",0,low\n');
});
test('09 dispatch joins the full stockroom flow', () => {
  const rows = [event('a', 'A', 'receive', 7), event('b', 'A', 'correct', '0ea'),
    event('b', 'A', 'correct', 100), event('c', 'B,blue', 'receive', 3, '2026-08-15T01:00:00+02:00'),
    event('d', 'C', 'receive', 1, '2026-08-15T01:00:00Z')];
  const holds = [hold('B,blue', '08:00', '10:00'), hold('B,blue', '11:00', '14:00')];
  const result = dispatchReport(rows, holds, at, { lowThreshold: 0 });
  assert.equal(result.units, 3);
  assert.equal(result.skuCount, 2);
  assert.equal(result.lowCount, 1);
  assert.equal(result.csv, 'sku,balance,status\nA,0,low\n"B,blue",3,held\n');
});
