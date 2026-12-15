/** A missing entry means unverified, not that a company has made no announcement. */
export function getEarningsEntry(entries, symbol) {
  return entries && Object.hasOwn(entries, symbol) ? entries[symbol] : null;
}
