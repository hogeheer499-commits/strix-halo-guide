import { utcDay } from './clock.mjs';
import { readQuantity } from './quantity.mjs';

export function prepareEvents(input, throughDay) {
  const seen = new Set();
  const events = [];
  for (const event of input) {
    const day = utcDay(event.at);
    if (day > throughDay || seen.has(event.sku)) continue;
    seen.add(event.sku);
    events.push({ ...event, day, quantity: readQuantity(event.quantity) });
  }
  return events;
}
