export function readPolicy(settings = {}) {
  const threshold = settings.lowThreshold === undefined ? 5 : settings.lowThreshold;
  if (!Number.isSafeInteger(threshold) || threshold < 0) {
    throw new TypeError('lowThreshold must be a nonnegative integer');
  }
  return { lowThreshold: threshold };
}
