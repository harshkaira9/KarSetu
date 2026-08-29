/**
 * Money formatting for the SPA.
 *
 * The client mirrors the backend invariant: money is exact integer *paise*. The client never
 * performs monetary arithmetic beyond summing integers it received, and only formats at the
 * render boundary (TECHNICAL_ARCHITECTURE_V1 §3.4). Formatting uses integer / BigInt math — never
 * floating point — so large amounts render exactly, e.g. 123456789 paise → "₹12,34,567.89".
 */

const RUPEE = "₹"; // ₹

/** Group an integer rupee string with the Indian numbering system (…,xx,xx,xxx). */
function groupIndian(digits: string): string {
  if (digits.length <= 3) {
    return digits;
  }
  const head = digits.slice(0, digits.length - 3);
  const tail = digits.slice(digits.length - 3);
  // Comma every two digits from the right of the head (…,12,34 + last three).
  const groupedHead = head.replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${groupedHead},${tail}`;
}

export interface FormatPaiseOptions {
  /** Prefix the ₹ symbol (default true). */
  symbol?: boolean;
}

/**
 * Format integer paise as an INR string. Exact, no floats.
 *
 * @throws TypeError if given a non-integer number (guards against float money sneaking in).
 */
export function formatPaise(
  paise: number | bigint,
  options: FormatPaiseOptions = {},
): string {
  const { symbol = true } = options;

  let value: bigint;
  if (typeof paise === "bigint") {
    value = paise;
  } else {
    if (!Number.isInteger(paise)) {
      throw new TypeError(`paise must be an integer, received ${String(paise)}`);
    }
    value = BigInt(paise);
  }

  const negative = value < 0n;
  const abs = negative ? -value : value;

  const rupees = abs / 100n;
  const fraction = abs % 100n;

  const rupeeStr = groupIndian(rupees.toString());
  const fractionStr = fraction.toString().padStart(2, "0");

  const sign = negative ? "-" : "";
  const prefix = symbol ? RUPEE : "";
  return `${sign}${prefix}${rupeeStr}.${fractionStr}`;
}
