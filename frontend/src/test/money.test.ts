import { describe, expect, it } from "vitest";

import { formatPaise } from "@/lib/money";

/**
 * The money invariant (TECHNICAL_ARCHITECTURE_V1 §3): money is integer paise end
 * to end and is only ever formatted at the render boundary. These cases pin the
 * canonical formatter — Indian digit grouping, exact fractional paise, negatives,
 * the symbol toggle, lossless bigint, and rejection of non-integer input.
 */
describe("formatPaise", () => {
  it("formats whole and fractional rupees", () => {
    expect(formatPaise(0)).toBe("₹0.00");
    expect(formatPaise(1)).toBe("₹0.01");
    expect(formatPaise(100)).toBe("₹1.00");
    expect(formatPaise(123456)).toBe("₹1,234.56");
  });

  it("uses Indian digit grouping for large amounts", () => {
    // ...,xx,xx,xxx — groups of two above the last group of three.
    expect(formatPaise(9807654321)).toBe("₹9,80,76,543.21");
    expect(formatPaise(100000000000n)).toBe("₹1,00,00,00,000.00");
  });

  it("handles negative amounts", () => {
    expect(formatPaise(-123456)).toBe("-₹1,234.56");
    expect(formatPaise(-1)).toBe("-₹0.01");
  });

  it("omits the currency symbol when asked", () => {
    expect(formatPaise(123456, { symbol: false })).toBe("1,234.56");
    expect(formatPaise(-123456, { symbol: false })).toBe("-1,234.56");
  });

  it("accepts bigint beyond Number.MAX_SAFE_INTEGER without precision loss", () => {
    expect(formatPaise(900719925474099100n)).toBe("₹9,00,71,99,25,47,40,991.00");
  });

  it("rejects non-integer (float) money", () => {
    expect(() => formatPaise(1.5)).toThrow(TypeError);
    expect(() => formatPaise(0.1)).toThrow(TypeError);
  });
});
