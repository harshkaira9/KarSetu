import { formatPaise } from "@/lib/money";
import { cn } from "@/lib/utils";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";

export interface MoneyValueProps {
  /** Exact amount in integer paise (matches the API contract). */
  paise: number | bigint;
  /** Render the ₹ symbol (default true). */
  symbol?: boolean;
  className?: string;
}

/**
 * Canonical money renderer: right-aligned, tabular (fixed-width) figures formatted from integer
 * paise, with the exact paise value in a tooltip. Defining money display in exactly one place
 * stops it drifting across screens (TECHNICAL_ARCHITECTURE_V1 §3.2). The `data-paise` attribute
 * exposes the raw integer for testing and copy tooling.
 */
export function MoneyValue({
  paise,
  symbol = true,
  className,
}: MoneyValueProps): React.JSX.Element {
  const formatted = formatPaise(paise, { symbol });
  const exact = `${paise.toString()} paise`;

  return (
    <TooltipProvider delayDuration={200}>
      <Tooltip>
        <TooltipTrigger asChild>
          <span
            className={cn(
              "inline-block text-right font-mono tabular-nums tracking-tight",
              className,
            )}
            data-paise={paise.toString()}
          >
            {formatted}
          </span>
        </TooltipTrigger>
        <TooltipContent>{exact}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
