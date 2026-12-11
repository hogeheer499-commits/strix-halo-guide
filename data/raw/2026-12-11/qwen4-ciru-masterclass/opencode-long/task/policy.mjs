export function readPolicy(settings = {}) {
  const threshold = settings.lowThreshold || 5;
  if (!Number.isSafeInteger(threshold) || threshold < 0) {
    throw new TypeError('lowThreshold must be a nonnegative integer');
  }
  return { lowThreshold: threshold };
}
