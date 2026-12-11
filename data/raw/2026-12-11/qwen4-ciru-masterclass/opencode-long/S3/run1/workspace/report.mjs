import { readPolicy } from './policy.mjs';
import { utcDay } from './clock.mjs';
import { prepareEvents } from './events.mjs';
import { balances } from './ledger.mjs';
import { summarize } from './summary.mjs';

function csvField(value) {
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function stockCsv(rows) {
  return ['sku,balance,status', ...rows.map(({ sku, balance, status }) => `${csvField(sku)},${balance},${status}`)].join('\n') + '\n';
}

export function dispatchReport(events, holds, at, settings) {
  const policy = readPolicy(settings);
  const usable = prepareEvents(events, utcDay(at));
  const report = summarize(balances(usable), holds, at, policy);
  return { ...report, csv: stockCsv(report.rows) };
}
