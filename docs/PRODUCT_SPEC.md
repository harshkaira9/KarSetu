KarSetu — Product Specification V2
Status: Draft for review. This is not an instruction to begin coding. Once reviewed and approved, this becomes the source of truth for implementation (Codex). Supersedes: KarSetu — Product & Technical Blueprint (Critical Review) V1. Prepared as: senior product architect / UX strategist / technical architect / security reviewer / critical advisor. Date: 2026-08-22 Stance: This pass challenges V1 where V1 was loose, over-confident, or imprecise. Where V2 changes a V1 position, it says so and why.

How to read this document
Sections are numbered 1–17 to match your V2 change request exactly, so each point is easy to verify.
Terminology is now precise and enforced. Section 1 defines a controlled vocabulary; every later section uses it. If a word like "loss" appears outside a clearly-labelled exception, treat it as a defect.
Regulatory confidence tags are used throughout: [VERIFIED-TO-MEMORY] (I'm confident to ~May 2025, not live-verified), [CORRECTED] (V1/your-doc claim fixed here), [CONFIRM-CA] (must be confirmed with a practising CA / official source before build), [ASSUMPTION] (a product estimate, not a fact), [SIMULATED-MVP] (behaviour that is faked/user-supplied in MVP), [FUTURE-INTEGRATION] (real external dependency, not yet built).
⚠️ Regulatory verification status (read before trusting any rule here)
You asked (point 12) that regulatory claims be re-checked against authoritative sources (GST portal, CBIC, GST Council, official notifications) where live web access is available. Live web access is not available in this environment (search is unsupported on this model; outbound fetching is egress-blocked to all external domains). Therefore nothing in this document has been verified against a live authoritative source. All GST statements reflect my model knowledge, reliable to roughly May 2025, and are tagged accordingly. Every [VERIFIED-TO-MEMORY] and [CONFIRM-CA] item must be confirmed by a practising CA or against official CBIC/GSTN sources before it informs a shipped feature. Treat Section 12 as a verification worklist, not a certificate.

What changed from V1 (and why)
Terminology discipline (new). V1 used "ITC loss / lost credit" loosely. V2 forbids loss-language and introduces a precise ITC lifecycle vocabulary (§1). Why: a compliance product that says "you will lose ₹X" when the credit is merely deferred is both inaccurate and a trust/liability problem.
"Hold payment" → "Payment Timing Advisory" (changed). V1 flirted with a hold-payment recommendation. V2 reframes it as a clearly non-authoritative advisory with hard guardrails (§2).
IMS promoted from footnote to a first-class workflow (changed). V1 flagged IMS as an omission; V2 models the full supplier-filing→IMS→2B→recon→action→3B chain (§3) and retracts V1's "locked on the 14th" framing pending confirmation (§3, §12).
Four intelligence layers made explicit and non-collapsible (new). ITC Status, ITC Exposure, Action Urgency, Supplier Reliability are separate, independently explainable outputs — never one opaque "AI score" (§4, §10).
CA-buyer downgraded from "likely primary" to "hypothesis to validate" (changed). V1 leaned too hard on the CA-firm conclusion. V2 treats it as a PMF hypothesis with a comparison and a validation plan (§5).
MVP redefined around a single provable claim, with success criteria (sharpened). (§6)
Screens fully specified with a fixed template; dashboard specified fold-by-fold (new). (§7, §8)
1. Precise ITC terminology (the controlled vocabulary)
Rule: the product must never imply guaranteed loss. Most "problems" are deferred or under-review credit, not lost credit. The following vocabulary is mandatory in UI copy, data models, and code identifiers.

1.1 ITC Lifecycle Status (categorical — the state of one purchase document's credit in a given period)
This is a small, fixed enum. Exactly one primary status per document per period.

Status (code)	Meaning	Plain-language label	Colour
REFLECTED_MATCHED	Document appears in GSTR-2B for the period and matches the purchase record; credit currently available (subject to eligibility).	"Reflected & matched"	Green
NOT_YET_REFLECTED	In the purchase register but not in this period's GSTR-2B (supplier not filed / filed after cutoff / kept Pending in IMS). Credit is deferred, not lost.	"Not yet reflected"	Neutral/Amber
REFLECTED_DISCREPANCY	In GSTR-2B but value/tax/details differ from the purchase record.	"Reflected — needs review"	Amber
UNDER_REVIEW	Requires human confirmation: probable (fuzzy) match, IMS Pending decision, or ambiguous case.	"Under review"	Amber
IN_2B_NOT_IN_BOOKS	Appears in supplier filing/2B but no matching purchase document (possible missing entry or wrong GSTIN in books).	"In 2B, not in your books"	Amber
POTENTIALLY_INELIGIBLE	Rule-flagged possibility of ineligibility (e.g. blocked credit categories, supplier GSTIN inactive/cancelled, beyond the ITC time limit). A prompt to review, never a verdict.	"Potentially ineligible — review"	Red (review)
RESOLVED_RECOVERED	Was NOT_YET_REFLECTED/UNDER_REVIEW/REFLECTED_DISCREPANCY, now reflected & matched; credit recovered.	"Recovered"	Green
REVERSED	Credit reversed for a rule reason (e.g. non-payment to supplier within the prescribed period). Tracked separately.	"Reversed"	Neutral/Red
1.2 The distinctions the product must always preserve
Currently not reflected → NOT_YET_REFLECTED (deferred; may reflect next period).
May be delayed → a risk qualifier on NOT_YET_REFLECTED driven by Delayed-Reflection Risk (§1.4) and supplier reliability.
Requires review → REFLECTED_DISCREPANCY, UNDER_REVIEW, IN_2B_NOT_IN_BOOKS.
Potential permanent risk → POTENTIALLY_INELIGIBLE (flag for review) and the time-critical qualifier (§1.4) when a hard time limit is near.
Resolved/recovered → RESOLVED_RECOVERED.
1.3 ITC Exposure (money view — always bucketed, never a single "loss" number)
"Exposure" = rupee value of credit affected, shown broken down by status. It is explicitly not a loss figure.

Reported buckets (each a ₹ amount, integer paise internally):

Available (reflected & matched) — the healthy figure; show it, it's reassuring.
Not-yet-reflected exposure — sum of NOT_YET_REFLECTED.
Under-review exposure — REFLECTED_DISCREPANCY + UNDER_REVIEW + IN_2B_NOT_IN_BOOKS.
Potentially-ineligible exposure (review) — POTENTIALLY_INELIGIBLE.
Time-critical exposure — a cross-cutting subset: any of the above whose deadline is imminent (§1.4).
Recovered this period — RESOLVED_RECOVERED.
Copy guardrails. Banned phrases: "you will lose", "ITC loss", "lost credit", "guaranteed", "you must not pay". Preferred phrases: "not currently reflected", "affected", "at exposure", "time-critical (deadline in N days)", "requires review", "potentially ineligible — review", "recovered".

1.4 Action Urgency (ordinal — how soon to act) and its inputs
Urgency is derived and explainable, not a mood. Ordinal levels: Critical / Soon / Monitor / None. Inputs:

Deadline proximity — nearness of a hard cut-off (period filing; the ITC time-limit for the FY; an IMS/2B recompute window). [time limits are [CONFIRM-CA] — §12]
Status — e.g. NOT_YET_REFLECTED + near time-limit = Critical; discrepancy with no near deadline = Monitor.
Amount — larger exposure raises urgency.
Delayed-Reflection Risk — likelihood the credit reflects late/not at all, informed by Supplier Reliability (§1.5). This is a risk qualifier, kept separate from urgency but feeding it.
1.5 Supplier Reliability (band + confidence — see §10.4)
A behavioural signal per supplier: Reliable / Watch / Risky / Insufficient-data, always shown with a confidence/data-sufficiency note. Never a fake decimal. Feeds Delayed-Reflection Risk and the Payment Timing Advisory.

These five concepts (Status, Exposure, Urgency, Delayed-Reflection Risk, Supplier Reliability) are computed and displayed separately and are each independently explainable. They are never merged into a single opaque score. (See §4 and §10.)

2. Payment Timing Advisory (replaces any "auto payment-hold")
Position: KarSetu never decides, executes, or instructs a business to stop paying a supplier. It offers a Payment Timing Advisory — a clearly-labelled, non-binding prompt to review timing, with the reasons shown, so a human decides.

2.1 What it is
An advisory surfaced against a supplier/invoice that says, in effect: "You may want to review the timing of this payment," accompanied by the specific, factual reasons.

2.2 Inputs (all shown to the user as the rationale)
Current reconciliation status of that supplier's documents (§1.1).
Supplier filing behaviour / reliability (§1.5).
ITC exposure tied to the supplier this period (§1.3).
Relevant deadlines (§1.4).
Applicable business/payment conditions the user has configured (e.g. contractual payment terms, whether payment is already due). KarSetu does not know all commercial factors and must say so.
2.3 Output (structure)
A review prompt (not an instruction): "Consider reviewing payment timing for {Supplier}."
Rationale: itemised reasons with figures ("₹{X} of ITC from their invoices is not yet reflected; filed late in {n} of last {m} periods; period filing deadline in {d} days").
Options presented, user chooses: e.g. "Proceed", "Follow up with supplier first", "Snooze/Remind", "Dismiss".
A standing disclaimer: "This is a suggestion to review, not financial or legal advice. KarSetu does not account for all commercial factors and does not move money."
2.4 Hard constraints
Recommendation-only, always. No automated hold/release. No payment-gateway execution in MVP or near-term (see §6 DO-NOT-BUILD).
Never phrased as "do not pay" or "stop payment"; always "consider reviewing".
Every advisory is explainable (the rationale is the advisory) and logged.
3. IMS as a first-class workflow
V1 treated the Invoice Management System (IMS) as a gap to plug. V2 makes it a core workflow, because IMS now sits directly between supplier filing and the recipient's GSTR-2B, and managing it well (especially across many clients) is a genuine value area.

3.1 The modelled chain
Supplier files GSTR-1/IFF
   → Document appears in recipient's IMS with a status
   → Recipient IMS action (Accept / Reject / Keep Pending / No-action=deemed accepted)
   → GSTR-2B generated / recomputed from IMS state
   → Reconciliation (books ↔ 2B)  [§9]
   → Recommended action / resolution  [§1, §2]
   → GSTR-3B preparation (ITC drawn from 2B)
3.2 IMS document status (first-class enum — modelled per document per period)
ACCEPTED · REJECTED · PENDING · NO_ACTION (treated as deemed-accepted by default). [Exact behaviour and defaults are [CONFIRM-CA] — §12.]

Accepted / No-action (deemed accepted) → flows into GSTR-2B and is available for ITC.
Rejected → excluded from 2B (use for wrong/not-belonging documents). Rejecting a valid credit note has liability implications — flag before the user rejects.
Pending → carried forward, excluded from the current period's 2B; must be actioned before it becomes time-critical.
3.3 The "14th lock" correction
V1 stated GSTR-2B is "locked on the 14th." V2 retracts this as too strong [CORRECTED / CONFIRM-CA]. Under the IMS design (to my ~May 2025 knowledge), GSTR-2B is generated around the 14th but can be recomputed if the recipient takes IMS actions after generation and before filing GSTR-3B. So the operative constraint is closer to "2B is draft-generated ~14th and can be recomputed until GSTR-3B is filed." The exact current mechanics (recompute windows, any hard-locking of 2B/3B, mandatory-vs-optional IMS status in 2026) must be confirmed (§12) before building deadline logic on them. Do not hard-code "14th = permanently locked."

3.4 What KarSetu does around IMS (product surface)
Show each document's IMS status alongside its reconciliation status.
Recommend IMS actions with reasons ("Reject — this invoice's GSTIN isn't yours"; "Action Pending item — deadline approaching"; "Review this credit note before it's deemed accepted").
Track credit-note deemed-acceptance timing and flag it.
Surface the effect of IMS actions on the period's ITC exposure before the user files 3B.
MVP note: IMS status may be [SIMULATED-MVP] / imported from user-supplied data; live IMS sync is [FUTURE-INTEGRATION] (needs GSP/GSTN access — §12).
4. The four intelligence layers (kept distinct)
The product's core information model is four independent, individually-explainable outputs. This is the antidote to "one mysterious AI score."

Layer	Question it answers	Type	Source (see §10)	Never
ITC Status	What is happening now with this credit?	Categorical enum (§1.1)	Deterministic reconciliation + rules	…a probability or a black box
ITC Exposure	How much money is affected, and in which state?	₹ amounts, bucketed (§1.3)	Deterministic sum over statuses	…a single "loss" number
Action Urgency	How urgently should the user act?	Ordinal: Critical/Soon/Monitor/None (§1.4)	Deterministic rules over deadlines + status + amount + delayed-reflection risk	…opaque; must show why
Supplier Reliability	How consistently does this supplier behave, given available history?	Band + confidence (§1.5)	Transparent statistics; ML only later	…fake precision; must have an "insufficient data" state
Design implications:

Each layer has its own explanation ("why this status", "what makes up this exposure", "why this urgency", "what drives this reliability band").
The UI presents them as distinct dimensions (e.g. a document row shows Status + its Exposure + its Urgency; a supplier shows Reliability). They may be combined for sorting/prioritisation, but the combination is transparent (e.g. "sorted by urgency, then exposure"), never a hidden composite.
In the data model, each is stored separately with its inputs (§14).
5. The buyer/segment question — a PMF hypothesis to validate (not a conclusion)
Correction to V1: V1 concluded CA firms are "likely the primary buyer." That was an over-reach on zero market evidence. V2 treats it as a hypothesis to test. Below is the honest comparison and a test-first recommendation with validation criteria.

5.1 Segment comparison
Segment	Likely user (does the work)	Likely buyer (pays)	Willingness-to-pay hypothesis	Distribution potential	MVP implication
CA / tax-consultancy firms	CA + juniors	Firm partner	Medium-High per-seat/per-GSTIN; already buy compliance software; ROI = staff-hours + fewer client escalations	High — one firm = many GSTINs; association/word-of-mouth channels	Needs multi-client cockpit early-ish, but single-client core still usable per client
In-house accountants (mid-market business)	The accountant	Owner / finance head	Medium; value is real but budget sits above them	Low-Medium — sold business-by-business	Single-org workflow is enough; approvals later
MSME owners (small)	Often the owner or a part-time accountant	Owner	Low; notoriously reluctant to pay for compliance; defer to CA/Tally	Low direct; best reached through their CA	Thin, calm, jargon-free view; hard to monetise directly
Finance teams (scaling / near e-invoicing threshold)	Finance staff	Controller / finance head	Medium-High but long sales cycle; want controls, audit, SSO, ERP fit	Low-Medium; higher ACV, slower	Approvals/SSO/ERP are "later"; not the fastest first test
5.2 Recommendation: which to test first
Test the small/mid CA-practice segment first (≈ practices managing ~20–150 client GSTINs) — but as a falsifiable hypothesis, not an assumption.

Why this segment first: concentration of the exact pain (many clients, monthly deadline pressure, staff-hours at stake), an existing budget for compliance tooling, a built-in multiplier for distribution (one buyer brings many GSTINs), and stickiness (switching cost once client data lives in the tool). The in-house mid-market accountant is the strongest secondary test.

How to validate before heavy build (do this in parallel with MVP, not after):

10–20 structured interviews + 3–5 design-partner practices who run a real client period through the MVP.
Validation signals: they complete a client period faster than their current workflow; they catch at least as many issues; they say (and ideally pre-commit) they'd pay a specific per-GSTIN/per-seat price; they'd let KarSetu hold client data.
Kill/pivot signals: "nice but I won't pay"; Tally/Clear "already does this for me"; unwilling to move client data; time-saved is marginal. If these dominate, pivot the target segment before scaling.
Explicitly: this recommendation is a starting bet to disprove quickly, not a settled fact. The MVP (§6) is deliberately designed to produce this evidence.

6. The 10/10 MVP
6.1 The one thing the MVP must prove
Does KarSetu help a real accountant/CA identify and resolve meaningful ITC issues faster and more reliably than their current workflow (Excel / Tally / Clear)?

Everything in the MVP either serves this proof or is cut. The benchmark is the user's current workflow, not perfection.

6.2 In scope (the MVP is incomplete without these)
Auth, single organization + one or more GSTINs, basic roles (admin/member), correct tenant isolation and audit trail from day one.
Purchase register import (Excel/CSV) with column mapping + row-level validation.
GSTR-2B import (JSON/Excel); optional GSTR-2A. IMS document status ingested if present in the file [SIMULATED-MVP / user-supplied].
Deterministic reconciliation (§9) producing the ITC Lifecycle Status (§1.1) per document.
ITC Status / Exposure / Urgency computation (§10) and the Risk Center to work them.
Supplier history & reliability (transparent, with confidence + insufficient-data) (§10.4).
Recommended actions (incl. Payment Timing Advisory §2 and IMS action prompts §3) and a resolution tracker (§7 Actions).
Reports — a client-ready period summary (PDF/Excel) and an action/resolution log.
The Dashboard (§8) as the 30-second entry point.
6.3 CA usage in the MVP
The MVP is a single-organization depth experience that a CA can use client-by-client (switch org, work the period). The cross-client Practice cockpit (§7.11) is the immediate next phase, not MVP — but the data model and RBAC are built multi-tenant/firm-aware from day one so it drops in without a rewrite. This keeps the MVP ruthless while still letting design-partner CAs test on real clients.

6.4 Explicitly NOT in the initial MVP (unless a validated reason emerges)
Live GSTN/GSP integration → [FUTURE-INTEGRATION]; MVP uses user-supplied/[SIMULATED-MVP] data. (Biggest demo→product gate; §12.)
Autonomous payment actions → never near-term; advisory-only (§2).
Native mobile app → responsive web only.
Complex/opaque ML → transparent rules first (§10); ML only when data + a proven lift exist.
Generic AI chatbot → no free-floating assistant in MVP; grounded "Ask KarSetu" is later (§11).
NBFC/lender scoring → different product; consent/DPDP landmine.
Proprietary OCR model → structured ingestion only in MVP; OCR (if ever) is off-the-shelf + human-verify, later.
(Also out: multi-language UI, ERP/Tally connectors, cross-tenant supplier aggregation.)
6.5 MVP success criteria (how we judge the proof)
Measured with 3–5 design-partner accountants/CAs on real client periods:

Speed: from import to a prioritised ITC-attention list in ≤ ~10 minutes for a typical period (say 100–500 documents), versus their current hours.
Coverage: KarSetu surfaces ≥ the issues they would find manually, with zero silent mis-classifications they later discover.
Explainability: for every flag, the accountant agrees with (or can quickly verify) the stated reason.
Resolution loop: they can record actions and, next period, see recovered exposure close the loop.
Trust/WTP: they'd rely on it for a real filing and express concrete willingness to pay (§5 validation).
If the MVP hits these with uploaded data, the concept is proven before spending on live GSTN integration.

7. Application screens (exact specification)
Each screen below uses the fixed template: Purpose · Target user · Primary question · Key components · Primary actions · Important data · Empty state · Loading state · Error state. All screens obey §1 terminology and the §7.12 global conventions.

7.1 Onboarding
Purpose: get a user from sign-up to a first meaningful reconciliation with correct setup.
Target user: CA/firm admin or single-business admin.
Primary question: "How do I get my data in and see something useful?"
Key components: account creation (email/pw + SSO); the routing question ("CA managing multiple businesses" vs "single business"); org + first GSTIN form (with format validation, filing frequency, turnover band); team invite + roles; guided first import (sample files + 3-step explainer); honest [SIMULATED-MVP] data banner ("GST data is imported by file; live GSTN sync is not connected").
Primary actions: create org, add GSTIN, invite team, start first import.
Important data: GSTIN, legal/trade name, state, filing frequency, turnover band.
Empty state: the guided setup is the empty state — a checklist, not a blank screen.
Loading state: inline validation on GSTIN; skeleton on team list.
Error state: field-level ("GSTIN format invalid"), never lose entered data; clear next step.
7.2 Dashboard
See §8 for the full fold-by-fold specification. (Purpose: the 30-second "what needs attention, why, what to do, what's urgent, what changed" screen.)

7.3 Risk Center (the hero working surface)
Purpose: the prioritised worklist of everything needing ITC attention this period, each row leading to an action.
Target user: accountant / CA (and juniors).
Primary question: "What should I work on, in what order, and why?"
Key components: a dense, sortable/filterable table of attention items, each showing ITC Status (§1.1), the document/supplier, Exposure ₹, Urgency (§1.4), supplier Reliability chip (§1.5), and the recommended action; saved/quick filters (by status, urgency, supplier, amount range, deadline window); bulk-select for bulk actions; a right-rail detail/preview.
Primary actions: open item detail; start recommended action; bulk follow-up; mark under-review/resolved; export current view.
Important data: status, exposure, urgency, deadline, supplier reliability, reason codes.
Empty state: confident, positive — "All clear for this period — ₹0 requires attention across {N} documents."
Loading state: skeleton rows; if reconciliation is still running, a progress banner ("Matching 1,240 documents…") with the option to navigate away.
Error state: if risk computation failed/partial, show what's available + a clear "recompute" with a reference ID; never show stale numbers as current.
7.4 Reconciliation
Purpose: the raw match workspace — how books map to GSTR-2B, and the queue of exceptions to confirm.
Target user: accountant / CA.
Primary question: "Which documents matched, which didn't, and why?"
Key components: period + GSTIN selector; run summary (counts by match type); the exception queue (probable matches to confirm, mismatches, missing-in-2B, in-2B-not-in-books, duplicates); per-pair match detail showing exact field diffs; engine/ruleset version label; re-run control.
Primary actions: run/re-run reconciliation; confirm/override a probable match; classify/annotate an exception; send an exception to Actions.
Important data: match type, confidence, field-level diffs, IMS status, source documents.
Empty state: "Import a purchase register and a GSTR-2B to reconcile" with links.
Loading state: async job with progress + completion notification; results appear when ready.
Error state: ingestion/parse errors surfaced with row references and a downloadable error report; a failed run never overwrites the last good run.
7.5 Invoice (document) detail
Purpose: the full truth about one purchase document and its credit.
Target user: accountant / CA.
Primary question: "What's the status of this document's credit and what do I do about it?"
Key components: header (supplier, invoice no., date, taxable value, tax split, period, IRN if any); ITC Status + explanation; its Exposure and Urgency; IMS status (§3); the matched 2B counterpart (or "not found in 2B"); field-diff panel if discrepancy; source file/image (if uploaded) side-by-side; history/audit of changes; recommended action.
Primary actions: confirm/override match; start recommended action; add note; open supplier.
Important data: everything feeding status/exposure/urgency, plus provenance.
Empty state: n/a (always has a document) — but "not found in 2B" is a designed, explained state, not blank.
Loading state: skeleton on panels; image lazy-loads.
Error state: if source file missing/unreadable, show metadata + a clear notice; never imply data you don't have.
7.6 Supplier detail
Purpose: understand a supplier's behaviour and its impact on the user's ITC.
Target user: CA / accountant (and owner for vendor decisions).
Primary question: "How reliable is this supplier, and how are they affecting my credit?"
Key components: supplier header (GSTIN, name, status — active/cancelled if known [CONFIRM-CA source]); Reliability band + confidence + the components (punctuality, mismatch rate, recency, volume, data sufficiency — §10.4); trend over periods; this supplier's documents by ITC Status; exposure attributable to this supplier; Payment Timing Advisory (§2) if triggered, with rationale.
Primary actions: follow up (pre-drafted message); open the advisory; view their documents; add note.
Important data: reliability components, per-period history, exposure, advisory rationale.
Empty state (thin data): explicit "Not enough history to assess reliability yet ({n} documents over {m} periods)" — never a fake score.
Loading state: skeleton on the reliability panel + trend.
Error state: if history is incomplete, show what exists + the confidence caveat.
7.7 Actions
Purpose: track every recommended/created action to resolution — the closed loop.
Target user: accountant / CA (with owner assignment).
Primary question: "What's open, who owns it, and what's due?"
Key components: filterable list by type (follow-up / payment-timing-advisory / IMS-action / fix-record / notice-prep), state (open/in-progress/resolved/won't-fix), owner, linked entity, exposure impact, deadline; action detail with notes/history; pre-drafted messages for follow-ups.
Primary actions: create/assign action; change state; add note; send follow-up; snooze/remind.
Important data: type, state, owner, deadline, linked doc/supplier, exposure, timestamps (audit).
Empty state: "No open actions — you're on top of this period."
Loading state: skeleton list.
Error state: failed state-change surfaced without losing the note; retry with reference ID.
7.8 GST / period timeline
Purpose: orient all work around GST periods and deadlines.
Target user: accountant / CA.
Primary question: "What's due, for which period/GSTIN, and what's at exposure against each deadline?"
Key components: period-based calendar/list of relevant deadlines (GSTR-1/IFF, IMS/2B generation & recompute window, GSTR-3B, the FY ITC time-limit) with exposure and urgency mapped to each; per-GSTIN filter. All deadline dates are [CONFIRM-CA] and driven by the verified rule base — never hard-coded assumptions (§3.3, §12).
Primary actions: jump to the relevant Risk Center/Reconciliation view for a period; set reminders.
Important data: deadline dates, period, GSTIN, associated exposure/urgency.
Empty state: "No upcoming deadlines in this window."
Loading state: skeleton timeline.
Error state: if a rule/date is unconfirmed, show it flagged ("verify") rather than asserting it.
7.9 Reports
Purpose: produce shareable, client-ready and audit-ready outputs.
Target user: CA (for clients), accountant (for owner/finance head).
Primary question: "Can I show/keep a defensible summary of this period?"
Key components: period ITC summary (status/exposure buckets, recovered, urgency); supplier reliability report; action/resolution log (audit-friendly); export to PDF/Excel; optional firm branding for CAs.
Primary actions: configure → preview → export/download.
Important data: the same computed figures as on-screen, with ruleset/engine version stamped for defensibility.
Empty state: "Import and reconcile a period to generate a report."
Loading state: async generation with progress; notify on ready.
Error state: failed export retryable; never produce a partial file silently.
7.10 Settings
Purpose: manage org/GSTINs, team, ingestion, notifications, security, billing.
Target user: admin (firm or business).
Primary question: "How do I configure my account, team, and data?"
Key components: Org & GSTINs; Team & Roles (RBAC); Ingestion mappings (saved column maps); Notification preferences; Security (MFA, sessions, audit-log access); Billing/plan; Data (export/delete, retention).
Primary actions: add GSTIN, invite/assign roles, edit mappings, toggle MFA, export/delete data.
Important data: org/GSTIN records, memberships/roles, mappings, security settings.
Empty state: sensible defaults pre-filled.
Loading state: section-level skeletons.
Error state: permission errors explained ("only a firm admin can do this"); destructive actions confirmed.
7.11 CA Practice / Cockpit (immediate post-MVP, designed-for now)
Purpose: let a firm triage ITC risk across all clients in one place.
Target user: CA firm partner + seniors.
Primary question: "Which clients need attention first, and who on my team is handling them?"
Key components: client (GSTIN) roster sorted by Urgency then Exposure; per-client status chips; deadline pressure indicators; staff assignment; cross-client filters ("clients with time-critical exposure and a deadline in ≤3 days"); drill-through into that client's single-org experience; bulk client onboarding (CSV).
Primary actions: open a client; assign staff; bulk-onboard; export a practice roll-up.
Important data: per-client urgency/exposure roll-ups, assignments, deadlines.
Empty state: "Add your first clients (bulk import supported)."
Loading state: skeleton roster; roll-ups compute async for large practices.
Error state: partial roll-ups clearly marked "computing/failed for client X" — never silently omit a client.
7.12 Global UX conventions (apply to every screen)
Status system: one vocabulary (§1.1) everywhere; colour + icon + text label always (never colour alone — accessibility).
Money: integer paise internally; display in ₹ with lakh/crore grouping; right-aligned, tabular figures.
Period + GSTIN selectors are persistent, first-class controls (GST work is period-bound).
Tables (the primary UI): sticky headers, sort, multi-select, saved filters, density toggle, virtualised for large sets, CSV export.
Async work (reconciliation, reports) uses progress + completion notification, not blocking spinners.
Every computed figure links to its explanation. No unexplained numbers.
Accessibility: WCAG 2.1 AA target (contrast, keyboard nav, focus, ARIA, reduced-motion).
Aesthetic: precise fintech/accounting, not generic "AI SaaS" (apply the frontend-design skill at build).
8. Dashboard specification (the 30-second screen)
The dashboard answers five questions in order, top to bottom. No decorative charts above the fold — the first fold is numbers, reasons, and actions.

8.1 The five questions → the layout
How much ITC needs attention? → Hero band. The headline is not one scary number; it's the Exposure breakdown: a prominent "Requires attention: ₹{X}" with an immediate sub-split into Not-yet-reflected / Under-review / Potentially-ineligible (review) / Time-critical, alongside a calmer "Available (reflected & matched): ₹{Y}" and "Recovered this period: ₹{Z}". Uses §1 language (never "loss").
Why? → Reason tiles (3–5): the drivers behind the exposure (e.g. "Suppliers not yet filed", "Discrepancies to review", "In-2B-not-in-books", "Potentially ineligible — review"), each with ₹ + count, click-through to a filtered Risk Center.
What should I do? → Top actions (3–5): the highest-impact recommended actions, each with exposure impact + deadline + one-click start (follow-up, review, IMS action, payment-timing advisory).
What is urgent? → Urgency strip / "Act now" list: items at Critical/Soon urgency with their deadlines, separated from the merely-Monitor items so urgency isn't drowned out.
What changed since the previous period? → Change summary: deltas vs last period — exposure moved, newly reflected/recovered (₹), newly not-reflected, new discrepancies, suppliers whose reliability shifted. This is the retention hook and the "is it getting better?" answer.
8.2 Component hierarchy (top → bottom)
Top bar: org/GSTIN switcher · period selector · global search · notifications · account.
Fold 1 (no scroll): Hero exposure band (Q1) → Reason tiles (Q2) → Top actions (Q3). These three must fit without scrolling on a typical laptop.
Fold 2: Urgency "act now" list (Q4) + Change-since-last-period summary (Q5).
Fold 3 (optional, supporting): a single modest trend (exposure/recovery over recent periods) — the only chart, and it lives below the fold.
(CA mode): above Fold 1, a compact Practice roll-up (top at-risk clients) that links into §7.11.
8.3 States
Empty (no data): guided import CTA (mirrors onboarding), not an empty grid.
All-clear: a confident positive state — "₹0 requires attention this period across {N} documents; ₹{Y} available." Reassurance is a feature.
Loading: skeletons for each band; if reconciliation is running, a progress banner with "results will update automatically."
Error/partial: show what's computed, mark what failed with a reference ID and a recompute action; never present stale or partial figures as final.
9. Reconciliation engine (deterministic, explainable)
Absolute rule: no LLM anywhere in the reconciliation decision. Matching must be deterministic, reproducible, and explainable — a user or a tax officer must see exactly why two documents did or didn't match. This engine's output feeds ITC Status (§10.1).

9.1 Pipeline (ordered stages)
Normalization. Canonicalise both sides before comparison: uppercase/trim GSTINs; strip formatting from invoice numbers (spaces, separators, leading zeros) into a canonical key while retaining the original; normalise dates → periods; convert all amounts to integer paise; standardise tax splits (IGST/CGST/SGST/cess). Most "mismatches" are formatting noise; eliminate it here, deterministically.
Exact matching. Match on a strong identity key — (supplier_gstin + canonical_invoice_no + financial_year) — then confirm value/tax within zero/near-zero tolerance. Highest confidence.
Duplicate detection. Within the buyer's books and within the filing data: flag exact-key duplicates and near-duplicates (same supplier+value+date with different invoice-no formatting) before matching, so duplicates don't create phantom matches or double-counted exposure.
Tolerance matching. Identity matches but amounts differ: within a configurable rounding tolerance → "matched (rounding difference)"; beyond → value mismatch. Tax-amount mismatches classified separately from taxable-value mismatches.
Candidate / fuzzy matching (deterministic scoring). For still-unmatched items, generate candidates and score similarity deterministically: normalised edit-distance on invoice number, GSTIN exact/near, date proximity, value proximity. Produce a similarity score; auto-accept only above a high threshold; the middle band becomes UNDER_REVIEW ("probable match — confirm"). Any future "learned similarity" is a ranking aid for human review only, never an auto-accept authority.
Mismatch taxonomy (fixed). Every unmatched/partial item gets exactly one primary reason code: VALUE_MISMATCH · TAX_MISMATCH · GSTIN_MISMATCH · INVOICE_NO_VARIANCE · PERIOD_DATE_DIFF · MISSING_IN_2B · MISSING_IN_BOOKS · DUPLICATE · CREDIT_NOTE_ISSUE.
Confidence. A deterministic function of which fields matched and how closely; drives auto-resolve vs review-queue vs flag.
Human review. Anything below the auto-accept threshold enters a review queue; a human confirms/overrides. Every override is logged (who/when/why) and may optionally inform future threshold tuning — but never silently changes past results.
9.2 Engineering rules
Tolerances/thresholds are explicit, versioned config, shown to the user ("matched within ₹1 rounding tolerance"). No magic numbers.
Deterministic + reproducible: same inputs + same engine version → identical output. Store the engine/ruleset version on every result.
Explainable by construction: the result is its explanation (field-level diffs). This also makes reports/notice-prep trivial.
Idempotent re-runs: a new run supersedes the prior one (new run row); history is preserved.
The only LLM role near this is turning an already-computed result into a plain sentence (§11) — grounded in the structured result, generating no new judgement.
10. Risk engine (derives the four layers, transparently)
Principle: transparent rules/statistics first. No invented ML training requirements. Every output carries explainable reasons and, where data is thin, an "insufficient data" state. Nothing here is a black box.

10.1 ITC Status (categorical) — derivation
A deterministic mapping from the reconciliation result, then eligibility rule checks that can downgrade it:

Reconciliation outcome → base status: exact/tolerance match & in 2B → REFLECTED_MATCHED; in books, not in 2B → NOT_YET_REFLECTED; in 2B with value/tax diff → REFLECTED_DISCREPANCY; probable/ambiguous → UNDER_REVIEW; in 2B, no book match → IN_2B_NOT_IN_BOOKS; duplicate → flagged duplicate.
Eligibility rule overlay (each an explicit, versioned, CA-reviewed rule — [CONFIRM-CA] §12): if the credit falls in a blocked category, or the supplier GSTIN is inactive/cancelled, or the period is beyond the ITC time-limit → set/raise to POTENTIALLY_INELIGIBLE (a review prompt, not a verdict), with the specific rule cited.
Recovery detection: an item previously NOT_YET_REFLECTED/UNDER_REVIEW/REFLECTED_DISCREPANCY that becomes reflected & matched in a later period → RESOLVED_RECOVERED.
Output: status + the reason(s) + the underlying documents. Always explainable.
10.2 ITC Exposure (money) — derivation
Deterministic sum of the tax amount of documents in each status bucket (§1.3), in integer paise.
Time-critical exposure = the subset whose relevant deadline (period filing / recompute window / FY time-limit) is within a configured threshold (e.g. ≤ N days) — deadline logic driven by the verified rule base, never hard-coded (§3.3, §12).
Exposure is always presented bucketed and labelled (§1.3); the engine never emits a single "loss" figure.
10.3 Action Urgency (ordinal) — derivation
A transparent rule table over (deadline proximity, status, amount, delayed-reflection risk). Illustrative rules (final thresholds are config + CA-informed):

NOT_YET_REFLECTED and FY ITC time-limit within the danger window → Critical.
NOT_YET_REFLECTED with a high Delayed-Reflection Risk (risky supplier) and period deadline near → Soon.
REFLECTED_DISCREPANCY / UNDER_REVIEW, no near deadline → Monitor.
POTENTIALLY_INELIGIBLE → at least Soon (needs review), Critical if also near a hard limit.
No exposure / all reflected → None. Every item shows why it got its urgency (the triggering rule + the deadline).
Delayed-Reflection Risk (the "may be delayed" qualifier) = a transparent function of Supplier Reliability + how overdue the supplier's filing is; expressed in words ("supplier filed late in 4 of last 6 periods"), not a spurious percentage.

10.4 Supplier Reliability (band + confidence) — derivation
Transparent weighted model over observable, per-(supplier, buyer-org) metrics:

Filing punctuality — how often the supplier's documents appear in the buyer's 2B on time (core signal).
Historical delay magnitude — typical lateness when late.
Mismatch frequency — how often their documents mismatch the buyer's records.
Recency-weighting — recent periods weigh more (captures improving/worsening trends).
Volume / relationship depth — more documents → more signal → more confidence.
Data sufficiency / confidence — an explicit companion metric: how many periods/documents underlie the score.
Output: band Reliable / Watch / Risky / Insufficient-data, plus a coarse 0–100 only for sorting, always shown with confidence and with its components ("Filed late in 4 of last 6 months; 2 value mismatches; based on 22 documents"). Below a data-sufficiency threshold → Insufficient-data, never a fake number.

10.5 Evolution to ML (only when earned)
Add ML (e.g. predicting next-period filing behaviour) only once enough labelled history exists and it measurably beats the transparent rules on held-out data. Keep it explainable (feature contributions), keep the confidence/insufficient-data discipline, version models, and never silently swap the logic behind a score users rely on. No ML in the MVP.

11. AI boundaries (deterministic vs ML vs LLM)
The dividing lines are hard and non-negotiable.

11.1 Deterministic rules — the spine (authoritative)
All of: reconciliation decisions (§9), ITC Status, Exposure, Urgency, deadline logic, duplicate detection, and the rules-based Supplier Reliability. Auditable, reproducible, defensible. Never delegated to an LLM.

11.2 Traditional ML — narrow, advisory, later
Predictive-only, non-authoritative signals where data exists: predicting a supplier's next-period filing; ranking fuzzy-match candidates for human review; (optionally) OCR extraction confidence. Always explainable, always advisory, always human-in-the-loop before anything affects money. Not in MVP.

11.3 LLM — assistive layer only
The LLM MAY:

Explain already-computed structured results in plain language ("why is ₹42,000 under review this period?").
Answer grounded questions about the user's own data via read-only, tenant-scoped tool calls (e.g. get_exposure(period), list_risky_suppliers()), citing the underlying records.
Draft supplier follow-up messages and first-draft notice-response narratives — the human reviews and sends.
Assist navigation (translate "show my time-critical items" into filters).
The LLM MUST NOT:

Calculate ITC, exposure, or urgency.
Determine reconciliation or matching outcomes.
Invent or state GST rules from its own memory — regulatory statements come only from a curated, versioned, CA-reviewed knowledge base, or are declined.
Make authoritative tax/legal decisions — for "is this legally claimable?" it explains the computed status + factors and defers the final call to the CA.
Automatically move money or trigger payment actions (§2).
Override deterministic results — ever.
11.4 Grounding & guardrails (for the "Ask KarSetu" layer, which is post-MVP §16)
Retrieval over structured data, not free association. Answers come from tool calls that return the org's real, tenant-scoped, read-only data; every quantitative claim links to its source.
Tenant scope enforced in the tools themselves, not via the prompt.
Refusal behaviour for authoritative tax/legal rulings and for anything it can't ground.
Prompt-injection defence: treat all ingested document text as untrusted; document content can never change tool permissions or scope.
Data minimisation: send computed structured facts to the model, not raw financial documents/PII where avoidable; prefer no-training-on-data providers; log all assistant Q&A for audit (§15).
12. Regulatory accuracy register
Verification method for this pass: NONE against live authoritative sources. As noted up top, web access is blocked in this environment, so I could not consult the GST portal, CBIC, GST Council, or official notifications. Everything below is model knowledge to ~May 2025 and must be confirmed with a practising CA / official source before it drives a shipped feature. This register is a worklist, not proof. Do not rely on generic blogs; confirm against primary sources.

12.1 Register
#	Claim / rule	Classification	Note / what to confirm
R1	GSTR-2A is dynamic; GSTR-2B is a static, auto-drafted monthly ITC statement.	[VERIFIED-TO-MEMORY]	Confirm no structural change to 2B under current IMS regime.
R2	GSTR-2B is generated ~14th and can be recomputed via IMS actions until GSTR-3B is filed (i.e. not "permanently locked on the 14th").	[CORRECTED] + [CONFIRM-CA]	V1 said "locked on 14th" — retracted. Confirm exact recompute window & any hard-lock in 2026.
R3	ITC is tied to the recipient's 2B via Section 16(2)(aa) (invoice furnished by supplier & communicated).	[VERIFIED-TO-MEMORY]	Confirm section wording/number unchanged.
R4	Provisional ITC was effectively removed from 1 Jan 2022 (Rule 36(4)); the "tightened 2026 rules" framing in the original doc is misdated.	[CORRECTED] + [CONFIRM-CA]	Confirm no new 2025–26 ITC-matching change exists; do not invent one.
R5	Section 16(4) sets a time limit to avail ITC (broadly, up to ~30 Nov of the following FY).	[VERIFIED-TO-MEMORY] + [CONFIRM-CA]	Exact current cut-off drives Urgency/Critical logic — confirm precisely.
R6	E-invoicing threshold ₹5 crore aggregate turnover (since ~Aug 2023).	[VERIFIED-TO-MEMORY] + [CONFIRM-CA]	Confirm no further reduction by 2026.
R7	IMS (accept/reject/pending; no-action = deemed accepted) feeds 2B; live since Oct 2024.	[VERIFIED-TO-MEMORY] + [CONFIRM-CA]	Confirm current defaults, mandatory-vs-optional status, credit-note handling in 2026.
R8	Auto ITC-mismatch intimation (Rule 88D / DRC-01C, 2B-vs-3B) and GSTR-1-vs-3B (Rule 88C / DRC-01B) response windows are ~7 days; ASMT-10 scrutiny ~30 days. Original doc's blanket "15–30 days" is imprecise.	[CORRECTED] + [CONFIRM-CA]	Confirm current form names & exact windows.
R9	Section 17(5) blocked-credit categories (ineligible ITC).	[VERIFIED-TO-MEMORY] + [CONFIRM-CA]	Needed for the POTENTIALLY_INELIGIBLE overlay (§10.1) — confirm current list.
R10	Rule 37 ITC reversal if supplier not paid within the prescribed period (~180 days).	[VERIFIED-TO-MEMORY] + [CONFIRM-CA]	Powers the REVERSED status; confirm mechanics.
R11	Supplier GSTIN status / return-filing status is checkable (portal exposes some of this).	[CONFIRM-CA] / [FUTURE-INTEGRATION]	Confirm what's freely available vs needs GSP; used in reliability + ineligibility flags.
R12	Live GSTR-2A/2B/IMS data via GSP/GSTN APIs requires a GSP relationship (ASP model), business KYC, and cost.	[FUTURE-INTEGRATION] + [CONFIRM-CA]	The core demo→product gate. Confirm current GSP onboarding, fees, timelines.
R13	DPDP Act 2023 governs handling of this personal/financial data.	[CONFIRM-CA/legal]	Confirm current obligations (consent, retention, breach, data-residency) as rules roll out.
R14	Reconciliation figures, scores, deadlines shown in MVP on user-uploaded/synthetic data.	[SIMULATED-MVP]	Must be disclosed in-product; never presented as live official data.
12.2 Standing rule for the build
No GST rule ships from model memory. Each rule that drives logic (time limits, blocked credits, notice windows, IMS mechanics) must be entered into a versioned, CA-reviewed rule base with a citation, and the UI must degrade to "verify with your CA" where a rule is unconfirmed.
KarSetu provides decision support, not tax/legal advice — stated in-product and in Ts&Cs.
13. Technical architecture
Principle: a boring, proven, modular monolith a small team can build reliably. No microservices for their own sake. The hard problems here are correctness, tenant isolation, and (later) data access — not scale.

Frontend: React + TypeScript (Vite or Next.js). A headless component approach + your own design tokens (so it reads as fintech, not a generic theme); a strong data-grid (e.g. TanStack Table) for the table-heavy UI; server-driven pagination/filtering for large registers.
Backend: Python + FastAPI, structured as a modular monolith with clear internal module boundaries (auth, ingestion, reconciliation, risk, suppliers, actions, reporting, notifications, ai). One deployable service; split a module into its own service only when a concrete scaling reason appears.
Database: PostgreSQL as system of record — relational core + JSONB for raw payloads + strong constraints for correctness. Money in integer paise.
Background jobs: a task queue (Celery/RQ/Dramatiq + Redis, or a Postgres-backed queue) for reconciliation runs, ingestion parsing, report/exports, notifications. Long jobs are async with progress + completion events.
Caching: Redis for sessions, rate-limiting, job brokering, and cached read-model aggregates (dashboard roll-ups). Never cache money figures without safe invalidation; correctness > speed.
Object storage: S3-compatible (AWS S3 / MinIO) for uploaded files & generated reports — encrypted at rest, private buckets, short-lived signed URLs. Never serve documents from app-server disk.
Authentication: email/password + TOTP MFA; Google/Microsoft SSO; short-lived access tokens + refresh; lockout/brute-force protection. Use a vetted library; no hand-rolled crypto. (Details §15.)
Authorization (RBAC): enforced at the service/query layer, scoped tenant → firm → org → GSTIN → role (firm-admin, senior, junior, client-viewer, owner). Deny-by-default.
Tenant isolation: app-layer scoping plus Postgres Row-Level Security (RLS) as defence-in-depth (§15).
Audit logging: append-only log of security- and money-relevant events (§15) — a product feature for CAs/finance teams, not just compliance.
Notifications: in-app + email for MVP (deadlines, completed jobs, new high-urgency items); WhatsApp/SMS later behind a provider abstraction.
API: REST, versioned (/v1), OpenAPI-documented, tenant-scoped by construction. GraphQL only if a later partner/ERP need justifies it.
Deployment: Docker containers on a managed platform (managed Postgres + a container host); host in an India region for data-residency/DPDP comfort. CI/CD with automated tests as a release gate; IaC once past prototype.
Explicitly avoided for now: microservices, Kubernetes, event sourcing, data lake, feature store, vector DB (until grounded "Ask KarSetu" is real), multi-region.
14. Database (core MVP entities)
Money is integer paise everywhere. Multi-tenant from day one: every tenant-owned table carries the tenant key and is protected by RLS (§15). Store the engine/ruleset version on every computed row for reproducibility.

14.1 Tenancy model
Shared DB, shared schema, mandatory organization_id (and gst_registration_id where relevant) on every tenant table; hierarchy Firm (optional) → Organization → GST Registration → data. A CA firm is a tenant owning many client Organizations (linked by firm_id); a single business is its own Organization.

14.2 Core entities & key relationships
Entity	Purpose	Key fields / notes	Relationships
firms	CA/consultancy tenant (optional)	name, status, plan	owns many organizations
organizations	tenant root / a firm's client	legal name, type, firm_id?, status, plan	has many gst_registrations, users (via memberships)
users	auth identity	email, auth, MFA state	member of firms/orgs via memberships
memberships	user↔scope↔role (RBAC)	scope (firm/org/gstin), role	joins users to firm/org/gstin
gst_registrations	a GSTIN under an org	gstin, legal/trade name, state, filing_frequency (monthly/QRMP), turnover_band, active	belongs to org; has invoices/filing records
suppliers	distinct supplier GSTIN per org	supplier_gstin, name, last_known_status	accrues supplier_reliability
invoices	buyer's inward/purchase documents	source (register/e-invoice/ocr), supplier_gstin, invoice_no (+canonical), date, period, taxable_value_paise, tax split, irn?, raw JSONB, extraction_confidence?	has invoice_line_items; matched in results
invoice_line_items	per-line detail	hsn, qty, rate, tax	belongs to invoice
gst_filing_records	rows parsed from 2A/2B (+IMS)	counterparty_gstin, doc_no (+canonical), date, values/tax, source (2A/2B), ims_status (accepted/rejected/pending/no_action), filing/ref dates, period	matched against invoices
reconciliation_runs	one recon execution	gstin, period, params, status, summary counts, engine_version, timestamps	has many reconciliation_results
reconciliation_results	per pair/unmatched item	match_type, confidence, reason_code, field diffs, review_state	links invoice ↔ filing_record
itc_status_records	per document per period	status enum (§1.1), reason codes, contributing rule refs, computed_at, ruleset_version	derived from recon + eligibility rules
itc_exposure_snapshots	per gstin per period	bucketed amounts (available / not-yet-reflected / under-review / potentially-ineligible / time-critical / recovered), computed_at, version	roll-up over itc_status_records
risk_factors	itemised reasons behind status/urgency	factor type, value, weight/contribution, deadline ref	attached to status/urgency outputs (explainability)
action_urgency	per item/period	level (critical/soon/monitor/none), triggering rule, deadline, computed_at	derived; explainable
supplier_reliability	per supplier per org over time	band, coarse score, components (punctuality/delay/mismatch/recency/volume), confidence/data_sufficiency, computed_at, version	belongs to supplier
actions	recommended/created tasks	type (follow-up/payment-timing-advisory/ims-action/fix-record/notice-prep), linked entity, exposure_impact_paise, deadline, state, owner, notes	links to invoice/supplier
notifications	per-user alerts	type, payload, read_state, channel	belongs to user
audit_logs	append-only security/money events	actor, scope, action, target, before/after, ts, ip/agent	immutable
uploaded_documents	file metadata	type, storage_key, checksum, uploaded_by, linkage, retention/expiry	referenced by invoices/reports
14.3 Key constraints & indexes
Every tenant table: organization_id NOT NULL + RLS policy; composite indexes leading with tenant/GSTIN + period.
Duplicate defence: unique on (organization_id, gst_registration_id, supplier_gstin, canonical_invoice_no, financial_year) for invoices; fuzzy dupes flagged by the engine, not the DB.
Matching performance: index gst_filing_records and invoices on (gst_registration_id, period, supplier_gstin, canonical_doc_no, value_paise).
Immutability/versioning: filing records & recon/risk results are append-per-run; every computed row stamps engine_version/ruleset_version.
Money: integer paise columns only; never floats.
Soft-delete + retention on tenant data; hard-delete on retention expiry / account deletion per policy (§15).
15. Security (minimum bar for a financial/compliance SaaS)
This holds third parties' financial data (a CA holds many clients' data). Security is the licence to operate. DPDP Act 2023 applies [CONFIRM-CA/legal].

Authentication: strong password policy; MFA (TOTP) ready and enforced for firm/admin roles; Google/Microsoft SSO; secure sessions; short-lived tokens + refresh; lockout/brute-force protection. No hand-rolled crypto.
Authorization (RBAC): enforced at service/query layer, scoped tenant→firm→org→GSTIN→role; deny-by-default; a junior sees only assigned clients; automated per-role authorization tests.
Tenant isolation: app-layer scoping plus Postgres RLS; a dedicated test suite that attempts cross-tenant access and must fail. Highest-consequence bug class — treat as release-blocking.
RLS: policies on the tenant key for every tenant table (defence-in-depth behind app scoping).
File security: malware/type/size validation on upload; defensive parsing (malicious XLSX/JSON); private object storage outside web root; signed, expiring URLs; never execute uploaded content.
Encryption: TLS 1.2+ in transit; AES-256 at rest (DB + object storage); encrypt sensitive fields; expiring signed URLs for documents.
Audit logging: append-only, tamper-evident logs for auth, imports, recon runs, status/risk overrides, actions, exports, permission changes, and AI queries — actor/scope/timestamp; retained per policy.
Rate limiting: per-user/IP/endpoint (esp. auth, ingestion, and any AI endpoint) to prevent abuse and cost blow-ups.
Backups: automated encrypted DB backups, tested restores, point-in-time recovery, documented RTO/RPO.
Secrets: in a managed secrets manager/vault; never in repo/env-in-code; rotated; per-environment.
AI data handling: minimise data sent to third-party models (structured facts, not raw docs/PII); no-training-on-data terms; treat ingested document text as untrusted (prompt-injection); log AI Q&A.
Data retention & deletion: explicit per-type retention; user-initiated export + account deletion; hard-delete on expiry (mindful of any tax-record retention expectations [CONFIRM-CA]).
Compliance posture: defensible baseline now (least privilege, encryption, audit, DPDP alignment); architect so SOC 2 / ISO 27001 is achievable when selling upmarket (later).
16. Development plan (Codex-ready phases)
Each phase is small enough to implement, review, test, and commit independently. No phase merges without its tests green. Order is deliberate: trustworthy deterministic foundations before any AI. Phases P0–P9 assume [SIMULATED-MVP]/user-supplied data; live GSTN/GSP integration is deferred to P10+ (the demo→product gate).

P0 — Foundations & tenancy
Objective: deployable skeleton with auth, multi-tenant foundation, CI.
Scope: repo + Docker; FastAPI modular-monolith skeleton; Postgres + migrations; React+TS shell with nav + period/GSTIN selectors; email/pw auth; org + GSTIN; RBAC scaffold (admin/member); RLS enabled; audit-log table; CI (lint + tests).
Dependencies: none.
Acceptance: sign up → create org+GSTIN → log in/out; tenant B cannot read tenant A (RLS proven); CI blocks on failing tests.
Tests: auth unit; tenant-isolation suite (must pass); migration up/down.
Git checkpoint: feat: foundations, auth, multi-tenant + RLS.
P1 — Purchase register ingestion
Objective: import books cleanly.
Scope: Excel/CSV upload; column mapping (saved maps); row-level validation; persist invoices + invoice_line_items (paise); uploaded_documents; error report.
Dependencies: P0.
Acceptance: a real register imports with correct mapping; bad rows reported with row numbers (not dropped); amounts in paise.
Tests: parser fixtures (valid/malformed/edge: missing cols, odd GSTINs, credit-note rows); idempotent re-import.
Git checkpoint: feat: purchase register ingestion + validation.
P2 — GSTR-2B (+IMS status) ingestion
Objective: import filing data + IMS state.
Scope: GSTR-2B JSON/Excel parser → gst_filing_records incl. ims_status; optional 2A; period handling.
Dependencies: P1.
Acceptance: a real 2B export imports; IMS status captured when present; periods correct.
Tests: 2B parser fixtures; IMS-status mapping tests.
Git checkpoint: feat: GSTR-2B + IMS status ingestion.
P3 — Deterministic reconciliation engine
Objective: the trustworthy core (§9).
Scope: normalization → exact → duplicate → tolerance → deterministic fuzzy → taxonomy → confidence; reconciliation_runs/results; versioned config; review queue.
Dependencies: P1–P2.
Acceptance: exact matches 100% correct on labelled fixtures; formatting-only diffs match post-normalization; genuine mismatches get the right reason code; re-runs reproducible/idempotent; every result shows field diffs.
Tests: the most important suite — curated fixtures; golden-file reproducibility; property tests for normalization.
Git checkpoint: feat: deterministic reconciliation engine v1.
P4 — ITC Status + eligibility overlay
Objective: derive §1.1 status with the rule base.
Scope: map recon outcome → base status; versioned, CA-reviewed eligibility rule base scaffold (blocked-credit/inactive-supplier/time-limit → POTENTIALLY_INELIGIBLE); recovery detection; itc_status_records + risk_factors; "verify with CA" degradation where a rule is unconfirmed.
Dependencies: P3. Rule content is [CONFIRM-CA] (§12).
Acceptance: each document gets exactly one explainable status; unconfirmed rules render as "verify," not asserted.
Tests: status-derivation unit tests per scenario; rule-versioning test.
Git checkpoint: feat: ITC status + eligibility rule base.
P5 — Exposure + Urgency + Dashboard + Risk Center
Objective: money + urgency + the 30-second entry and hero worklist.
Scope: itc_exposure_snapshots (bucketed, paise); action_urgency rules over deadline/status/amount/delayed-reflection-risk; Dashboard (§8) and Risk Center (§7.3); basic GST timeline/deadline logic driven by the rule base.
Dependencies: P4.
Acceptance: exposure ties out to the sum of its documented factors (auditable); no single "loss" number anywhere; dashboard answers the 5 questions; "biggest thing to do" reachable in one screen.
Tests: exposure tie-out tests; urgency rule tests; dashboard 30-second-path UI test; copy-lint for banned loss-language.
Git checkpoint: feat: exposure, urgency, dashboard, risk center.
P6 — Supplier reliability + Supplier detail
Objective: transparent forward-looking supplier signal (§10.4).
Scope: supplier_reliability (components + confidence + insufficient-data); Supplier detail (§7.6); feed Delayed-Reflection Risk into urgency.
Dependencies: P3–P5 history.
Acceptance: score fully explainable from shown components; thin-data → "Insufficient data" (never fake); risky supplier raises their items' urgency.
Tests: scoring unit tests incl. low-data/edge; determinism tests.
Git checkpoint: feat: transparent supplier reliability.
P7 — Actions, resolution, Payment Timing Advisory, IMS prompts
Objective: close the loop; safe advisories.
Scope: actions + states/owner/notes; recommended actions from status/urgency; Payment Timing Advisory (§2, recommendation-only, disclaimers); IMS action prompts (§3); pre-drafted follow-up messages; resolution → recovery on next import; in-app + email deadline notifications.
Dependencies: P4–P6.
Acceptance: every high-urgency item yields a concrete action; advisories never say "don't pay" and always show rationale; state changes audited; recovery reflected next period.
Tests: action lifecycle; advisory copy/guardrail tests; notification triggers.
Git checkpoint: feat: actions, resolution, payment-timing advisory, IMS prompts.
P8 — Reports + audit surfacing
Objective: shareable, defensible outputs.
Scope: period ITC summary (buckets/recovered/urgency) PDF/Excel; supplier report; action/resolution log; ruleset/engine version stamped; CA branding option; audit-log viewer.
Dependencies: P5–P7.
Acceptance: exports match on-screen figures; version stamped; audit log complete.
Tests: export snapshot tests; audit completeness tests.
Git checkpoint: feat: reports + audit surfacing.
P9 — CA Practice cockpit + RBAC hardening
Objective: unlock the test segment's efficiency layer (§7.11).
Scope: firm→many clients; client roster by urgency/exposure; staff assignment; cross-client filters; bulk GSTIN CSV onboarding; junior/senior/client-viewer roles.
Dependencies: P0–P8; RBAC solid.
Acceptance: CA sees all clients ranked; junior sees only assigned (authorization tests pass); 50-GSTIN CSV onboarding works; cross-tenant isolation re-verified.
Tests: RBAC matrix per role; scale test (many orgs); isolation suite re-run.
Git checkpoint: feat: CA practice cockpit + multi-client RBAC.
P10+ — LATER (gated by PMF + resources)
Each its own small phased plan, same rigor: live GSP/GSTN + IMS + IRP integration (KYC/contract — the demo→product gate); grounded read-only "Ask KarSetu" (with jailbreak/tenant-scope/refusal test suites); ML supplier prediction (only if it beats rules on held-out data); WhatsApp/SMS notifications; OCR-assisted ingestion (off-the-shelf + human-verify); ERP/Tally connectors; SOC 2 track.

17. Final decision
KEEP
The core problem (buyer's ITC hostage to supplier filing behaviour) — real, recurring, monetisable.
The spine Ingest → Reconcile → Status/Exposure/Urgency → Action → Resolution.
Deterministic, explainable reconciliation (no LLM in the decision).
Transparent supplier reliability with confidence + insufficient-data.
Modular monolith (React/TS + FastAPI + Postgres, Docker), multi-tenant + RLS from day one.
CHANGE
Language: enforce the §1 vocabulary; ban "loss/lost/guaranteed." Exposure is always bucketed, never a single loss number.
Payment intervention: "hold payment" → Payment Timing Advisory (recommendation-only, §2).
IMS: from footnote → first-class workflow (§3); retract "locked on the 14th."
Intelligence: four separate, explainable layers, not one AI score (§4).
Buyer: CA-firm from "likely primary" → hypothesis to validate (§5).
Regulatory claims: correct the misdated "2026 rules" and the "15–30 day" notice window; route everything through a CA-reviewed rule base (§12).
REMOVE
Any implication of live GSTN data in MVP (it's [SIMULATED-MVP] — disclose).
Payment-gateway auto-hold/release and any autonomous money movement.
NBFC/lender scoring, proprietary OCR, generic AI chatbot, native mobile, multi-language — out of MVP.
The "tightened 2026 ITC rules" claim as written.
ADD
The controlled ITC vocabulary + copy guardrails (§1) as an enforced spec.
IMS status modelling and IMS action prompts (§3).
The CA-reviewed, versioned regulatory rule base with "verify" degradation (§12).
Insufficient-data / "verify with CA" as first-class states across the product.
MVP success criteria + a validation plan with design-partner CAs (§5, §6).
VALIDATE BEFORE BUILD
Willingness-to-pay and the CA-first segment bet (§5) — interviews + design partners, in parallel with MVP.
The regulatory rule base — every logic-driving rule confirmed with a CA / official source (§12): IMS/2B mechanics, ITC time-limit, blocked credits, notice windows, e-invoice threshold.
GSP/GSTN access cost/timeline/KYC (§12 R12) — the demo→product gate.
Reconciliation correctness on messy real registers — test on design-partner data before trusting outputs.
BUILD LATER
Live GSP/GSTN + IMS + IRP integration; grounded "Ask KarSetu"; ML supplier prediction; WhatsApp/SMS; OCR-assisted ingestion; ERP/Tally connectors; finance-team approvals/SSO; SOC 2/ISO; mobile; multi-language; any cross-tenant supplier-data product.

Revised positioning
KarSetu is the ITC status, exposure & next-action layer for GST-registered buyers and their CAs — it sits on top of reconciliation and tells you what's happening with your credit, how much is affected, and what to do next, before you file and before you pay. Reconciliation is the input; decisions and trust are the product.

Revised one-line value proposition
"Know your Input Tax Credit — its status, what's at exposure, and your next action — before you file and before you pay."

Primary MVP user hypothesis (to validate, not assume)
A small/mid CA practice (≈20–150 client GSTINs) will identify and resolve meaningful ITC issues faster and more reliably with KarSetu than with their current Excel/Tally/Clear workflow — and will pay per-GSTIN/seat for it.

Hero feature
The prioritised ITC-attention experience — Dashboard + Risk Center powered by the four layers — that turns a period's imported data into a ranked, explained, actionable list in ~30 seconds ("what needs attention, why, how urgent, what to do"). Not the AI assistant.

10/10 product principles
Trust over AI-feature-count — reliability and explainability are the moat.
Deterministic where it touches money; AI only assists.
Never guarantee loss — precise, honest ITC language (§1).
Recommend, don't automate money decisions (§2).
Verify, don't assert regulation — CA-reviewed rule base, "verify" states (§12).
30-second clarity — status, exposure, urgency, action, change — up front.
No fake precision — confidence + insufficient-data everywhere (§10).
Tenant isolation is sacred — app scoping + RLS + tests (§15).
Audit everything — defensible, reproducible, versioned outputs.
Built around the real CA/accountant workflow, not a generic AI-SaaS demo.
Biggest remaining risks
Differentiation in a crowded market (Clear/Zoho/Tally/IRIS/GSTHero) — win on the pre-decision layer + CA cockpit + UX/price, not on "reconciliation."
GSP/GSTN data-access gate — real cost/time between [SIMULATED-MVP] and production.
GSTN building it natively (IMS) — integrate and sit above it, don't duplicate.
Unproven willingness-to-pay — the §5 validation must produce evidence early.
Regulatory-accuracy dependency — a wrong rule is a liability; the rule base + CA review is non-negotiable.
Reconciliation correctness on messy real data — the make-or-break engineering risk.
Prepared for KarSetu (Spec V2). Regulatory statements reflect model knowledge to ~May 2025 and were NOT live-verified against authoritative sources in this environment; Section 12 is the verification worklist and must be completed with a CA / official GSTN/CBIC sources before these claims drive shipped features.

