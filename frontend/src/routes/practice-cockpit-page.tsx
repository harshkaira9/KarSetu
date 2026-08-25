import { MoneyValue } from "@/components/money-value";

/**
 * Practice Cockpit — practice altitude. P0 placeholder: the ranked triage worklist (the reason a
 * firm pays per seat, UX_ARCHITECTURE_V1 §3) arrives in a later phase. Shown here only to
 * exercise the canonical money renderer end to end.
 */
export function PracticeCockpitPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Practice Cockpit</h1>
        <p className="text-muted-foreground">
          Triage across clients. This is a P0 placeholder — the ranked worklist arrives in a later
          phase.
        </p>
      </div>

      <div className="max-w-sm rounded-lg border p-4">
        <p className="text-sm text-muted-foreground">
          Canonical money renderer (exact integer paise, hover for the raw value):
        </p>
        <div className="mt-3 flex flex-col items-end gap-1">
          <MoneyValue paise={123456} />
          <MoneyValue paise={9807654321} />
        </div>
      </div>
    </div>
  );
}
