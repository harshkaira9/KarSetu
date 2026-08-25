import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MoneyValue } from "@/components/money-value";

/**
 * MoneyValue is the single place money reaches the DOM. These tests verify it
 * renders the canonical formatting and — crucially — carries the exact integer
 * paise in `data-paise`, so the raw value survives rendering, copy tooling, and
 * assertions even though only the formatted string is visible.
 */
describe("MoneyValue", () => {
  it("renders formatted paise and exposes the raw integer", () => {
    render(<MoneyValue paise={123456} />);

    const el = screen.getByText("₹1,234.56");
    expect(el).toBeInTheDocument();
    expect(el).toHaveAttribute("data-paise", "123456");
  });

  it("supports bigint paise without precision loss", () => {
    render(<MoneyValue paise={9807654321n} />);

    expect(screen.getByText("₹9,80,76,543.21")).toHaveAttribute(
      "data-paise",
      "9807654321",
    );
  });

  it("honours the symbol toggle", () => {
    render(<MoneyValue paise={123456} symbol={false} />);

    expect(screen.getByText("1,234.56")).toBeInTheDocument();
  });
});
