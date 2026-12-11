export function readQuantity(input) {
  const text = String(input).trim();
  if (!/^-?\d+(?:\.\d+)?(?:\s*ea)?$/i.test(text)) {
    throw new TypeError(`Invalid quantity: ${input}`);
  }
  const value = Number.parseInt(text, 10);
  if (!Number.isSafeInteger(value)) {
    throw new TypeError(`Invalid quantity: ${input}`);
  }
  return value;
}
