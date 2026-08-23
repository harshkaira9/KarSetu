KarSetu — UX Architecture (V1)

Prepared as: senior fintech SaaS UX designer. Scope: the interaction and information architecture for KarSetu V1 — the nine core screens, their states, and the reasoning behind each major decision. This is a UX/IA specification, not code and not a pixel-perfect visual comp. Companion to: KarSetu — Product Specification V2 (product/technical source of truth). This document assumes V2's controlled vocabulary (ITC Lifecycle Status, Exposure buckets, Action Urgency, Supplier Reliability) and its four-layer intelligence model, and designs the human surface on top of them. Date: 2026-08-22

0. Design thesis (read this first)

KarSetu V1 is a tool a CA or accountant opens under monthly deadline pressure, often with 40+ client GSTINs in flight, to answer one question: "where is my Input Tax Credit at risk, and what do I do about it?" Everything in this architecture is bent toward answering that in ~30 seconds and then getting the user into a defensible action as fast as possible.

Three convictions shape every screen:

Attention is the product, not data. Competitors (Clear, Zoho, Tally, IRIS, GSTHero) already show reconciliation tables. KarSetu's job is not to show more data — it is to rank, explain, and route to action. The UI is a triage instrument, not a report viewer.
Trust is a UI property, not a marketing claim. In a compliance tool, a confidently-wrong number is worse than no number. So every figure is traceable to its cause, every risk is explainable on the surface it appears, and "insufficient data" is a designed state, never a fabricated score. This is where most fintech UIs quietly cheat; KarSetu must not.
Calm density. Accountants are not intimidated by dense tables — they live in them. The failure mode here is not "too much data," it is undifferentiated data with no hierarchy. The design uses restraint, typographic hierarchy, and one meaningful data object (the Exposure Bar, §2.3) instead of a wall of decorative charts.
0.1 What "avoid generic AI-dashboard aesthetics" means concretely — and why

The generic AI dashboard is recognisable and it actively hurts a compliance product: glowing gradient cards, one giant hero number with a sparkle, emoji status, purple-on-dark, rounded-everything, and three decorative donut charts above the fold. It signals "consumer toy," and it hides hierarchy behind ornament. It also tends to present one big number — exactly the "you will lose ₹X" framing V2 forbids.

KarSetu instead adopts the visual language of instruments that professionals trust with money — think the restraint of a settlement statement or a trading blotter, not a marketing dashboard:

Information density with strict hierarchy over spacious, sparse cards.
Tabular, monospaced numerals so money columns align to the paisa — a subject-true choice (accountants read down columns, not across cards).
Semantic colour used only to carry meaning (status/urgency), never for decoration. Red is rationed; if everything is red, nothing is urgent.
Exactly one signature data object — the Exposure Bar (§2.3) — reused at every altitude, always meaning the same thing. No decorative charts above the fold, on any screen.
Copy that names what the user controls, in the interface's voice: "Not yet reflected," "Follow up with supplier," "Recompute" — never "ITC loss," never a cheerful mascot.

The critical point: the aesthetic is downstream of the trust requirement. We are not choosing "serious" because it looks premium; we are choosing it because a CA is putting their professional name on the output, and the interface has to look like it was built by people who understand that.

1. Information architecture — the two-altitude model

The single most important IA decision in V1 is recognising that the target user (a small/mid CA practice) works at two altitudes, and the product must make moving between them frictionless:

   PRACTICE ALTITUDE                         CLIENT ALTITUDE
   (across all clients)                      (inside one client + period)
   ┌───────────────────────┐   drill in     ┌────────────────────────────┐
   │  1. Practice Cockpit   │ ─────────────▶ │  2. Client Dashboard       │
   │  "which clients        │                │  3. Risk Center            │
   │   need me first?"      │ ◀───────────── │  4. Reconciliation         │
   └───────────────────────┘   zoom out      │  5. Invoice detail         │
                                             │  6. Supplier detail        │
                                             │  7. Action Center          │
                                             │  8. Reports                 │
                                             └────────────────────────────┘
        9. Onboarding / import  ── feeds both altitudes (data entry point)

Why two altitudes and not one flat list of clients: a practice partner triages across clients (portfolio view); a preparer works within a client for a period (deep view). Collapsing these into one screen forces one of the two users to wade through the other's noise. Keeping them distinct — but one click apart — is what lets the partner answer "who needs me first?" in seconds and the preparer answer "what's wrong in this return?" without portfolio clutter.

Navigation model. A persistent left rail (primary sections) + a persistent context bar at the top of every client-altitude screen carrying the Client and GST Period selectors. GST work is period-bound and client-bound; making these two selectors ambient (always visible, always editable, never buried in a screen body) is a foundational decision — it prevents the single most dangerous class of error in this domain: acting on the wrong client or the wrong period.

┌──────────────────────────────────────────────────────────────────────┐
│  CONTEXT BAR:  [◀ Practice]   Client: ▾ Acme Traders (27AAB…1Z5)       │
│                Period: ▾ Aug 2026   • Data as of: 22 Aug 14:20  ⟳       │
├───────────┬──────────────────────────────────────────────────────────┤
│ LEFT RAIL │                                                            │
│ • Cockpit │   SCREEN BODY                                              │
│ • Dashbd  │                                                            │
│ • Risk    │                                                            │
│ • Recon   │                                                            │
│ • Suppliers                                                            │
│ • Actions │                                                            │
│ • Reports │                                                            │
│ • Import  │                                                            │
└───────────┴──────────────────────────────────────────────────────────┘

Data-freshness stamp. The context bar always shows "Data as of {timestamp}" plus a [SIMULATED-MVP / imported by file] marker in V1. In a domain where the underlying figures come from user-uploaded files (not a live GSTN feed yet), silently implying real-time data would be a trust violation. The stamp is a permanent, deliberate piece of honesty.

2. Visual language (the design tokens)

A compact, opinionated system, chosen for this brief — a trustworthy Indian GST-compliance instrument — and deliberately not any of the three AI-generated default looks.

2.1 Palette — "ink & ledger"
Token	Hex	Role	Rationale
ink	
#141A22	Primary text, structure	Near-black with a cool cast — reads as printed ledger ink, not pure black (less harsh in dense tables).
paper	
#F7F8FA	App background	A faintly cool off-white ("ledger paper"). Deliberately not the warm cream (
#F4F1EA) of the AI-default look.
surface	
#FFFFFF	Cards, tables, sheets	Clean white worktop for data; hierarchy comes from spacing + rules, not drop-shadow soup.
line	
#E3E7ED	Hairline dividers, table rules	Structure is drawn with thin rules, the way real financial statements are.
trust	
#0F5C4C	"Available / matched / recovered" (positive)	A deep, calm GST-green (not neon). Signals healthy credit without shouting.
review	
#B5761E	"Under review / discrepancy" (amber)	Warm ochre — attention, not alarm.
critical	
#A3232B	Genuine urgency only	A restrained oxblood red. Rationed — used only for Critical urgency and true errors.
accent	
#1F5FA8	Interactive / links / primary buttons	A serious institutional blue for actions, kept distinct from every status colour so "clickable" is never confused with "risky."

Critical decision: status colours (trust/review/critical) are reserved exclusively for meaning and never reused for buttons, charts, or branding. The interactive colour (accent blue) is a fourth, separate hue. This one rule prevents the most common compliance-UI confusion — a user reading a coloured element as a risk signal when it's actually just a button.

2.2 Typography
UI + display: IBM Plex Sans (heavy weights for headings, regular for UI). Engineered, neutral-but-characterful, and — usefully for an Indian product — ships with Devanagari for future regional support. Deliberately not a high-contrast serif display (an AI-default tell).
Numerals + reconciliation columns: IBM Plex Mono (or Plex Sans tabular figures) for every money value, GSTIN, and invoice number. This is the signature typographic move: money and identifiers live in a monospaced, tabular face so columns align to the paisa and the eye can scan down a ledger. It is the single most subject-true decision in the type system.
Type scale: a restrained scale (e.g. 12 / 13 / 14 / 16 / 20 / 28 / 40). Boldness is spent on numbers and status, not on oversized marketing headlines.

Why restraint in type: the personality of this product should come from the precision of its data treatment, not a loud display face. A flashy serif on a compliance tool reads as costume.

2.3 The signature element — the Exposure Bar

One memorable, reusable data object instead of a scatter of charts. The Exposure Bar is a single horizontal, proportional, segmented bar showing the composition of a period's ITC by status bucket:

 ITC Exposure — Aug 2026 · ₹ in lakhs
 ┌──────────────────────────────────────────────────────────────┐
 │███████████████████│▒▒▒▒▒▒▒▒│░░░░░░│▓▓│                        │
 └──────────────────────────────────────────────────────────────┘
   Available 62.4      Not-yet   Under  Pot.
   (reflected&matched) reflected review inelig.        ⚑ 3.1 time-critical
   ▏trust             ▏neutral  ▏review ▏critical(review)
Segments map one-to-one to the V2 Exposure buckets (Available / Not-yet-reflected / Under-review / Potentially-ineligible / Recovered), in trust/neutral/review/critical tones.
A ⚑ time-critical marker overlays whichever portion sits against a near deadline (cross-cutting subset, per V2 §1.3).
It is never a single "loss" number — it is always a composition. This is the visual embodiment of V2's terminology discipline.
It appears at three altitudes, always meaning the same thing: per-client roll-up (Cockpit), per-period (Client Dashboard), and per-supplier (Supplier detail). Reuse builds a mental model: the user learns to read one object once.

Why this is the signature (and why it's the only chart above the fold): it encodes the product's core truth — credit has states, not a single fate — in one glanceable object, and it does so honestly. Everything else stays quiet so this reads instantly.

2.4 Shared component vocabulary

These components appear across screens and behave identically everywhere (learn once, use everywhere):

Status pill — the ITC Lifecycle Status (§V2 1.1). Always colour + icon + text label together (never colour alone — accessibility and print/greyscale). E.g. ● Not yet reflected.
Exposure figure — a ₹ amount in tabular mono, right-aligned, with lakh/crore grouping; hover/press reveals the paise-exact value and its composition.
Urgency badge — ordinal Critical / Soon / Monitor / —. Critical uses critical red sparingly; "Monitor" and "None" are deliberately quiet so urgency stands out.
Reliability chip — Reliable / Watch / Risky / Insufficient data, always paired with a confidence/coverage note ("based on 22 docs, 6 periods"). Never a bare decimal.
Explainability popover ("Why?") — a consistent affordance attached to every computed value. Opens a plain-language, sourced explanation: which rule, which documents, which engine/ruleset version. This is the trust workhorse and it is non-optional on any number.
Provenance tag — [Imported file] / [Simulated-MVP] / [Verify with CA] markers, so the user always knows what's fact, what's estimate, and what needs professional confirmation.
2.5 Cross-cutting state doctrine (applies to all nine screens)

Rather than re-inventing states per screen, four state patterns are defined once:

Empty — never a blank grid. It is an instruction: what to import or do next, with the primary action inline. "An empty screen is an invitation to act."
Loading — skeletons that preserve layout, plus, for long async jobs (reconciliation, reports), a determinate progress banner ("Matching 1,240 documents… you can keep working") and a completion notification. Never a full-screen blocking spinner — the user should be able to move on.
Error — states what happened and the next step, in the interface's voice, with a reference ID for support. A failed run never overwrites the last good result, and stale figures are never shown as current.
Insufficient data — a first-class, honest state (not an error, not a fake zero). "Not enough history to assess reliability yet (4 documents, 1 period)." This is a product principle rendered as UI: the tool would rather say "I don't know yet" than invent precision.
The nine screens

Each screen is specified against the same thirteen dimensions: primary user question · why it exists (critical) · information hierarchy · layout · components · primary action · secondary actions · filters · tables/charts · empty · loading · error · responsive. Where a decision is contentious, the why names the trade-off rather than hiding it.

3. Practice Cockpit (practice altitude)

Primary user question: "Across all my clients, which ones need me first — and why?"

Why this screen exists (critical). This is the screen that makes KarSetu a practice tool rather than a single-company tool, and it is the strongest reason a CA firm would pay per-seat. The failure mode to design against is the vanity dashboard: big totals ("₹4.2 Cr ITC managed!"), client counts, and pretty charts that look impressive and help no one. The Cockpit must instead be a triage queue — a ranked list of clients by who is closest to a costly deadline with the most unresolved exposure. If it doesn't change what the partner does in the next hour, it has failed. I am deliberately making it a worklist first, metrics second.

Information hierarchy (top → bottom).

This period's pressure line — a single row: current GST period, days to the nearest hard deadline, and count of clients with Critical/Soon urgency. Orientation in one glance.
The client triage table — the heart of the screen: every client ranked by urgency, then time-critical exposure.
Team load / assignment (secondary) — who owns what, where work is piling up.
Practice roll-up strip (lowest) — portfolio composition via a small multiple of Exposure Bars — supporting, not hero.

Layout.

┌ CONTEXT: Practice ▾ (all clients)   Period: ▾ Aug 2026   Data as of 22 Aug 14:20 ⟳ ┐
├────────────────────────────────────────────────────────────────────────────────┤
│ ⚑ Aug 2026 · GSTR-3B due in 6 days · 7 clients Critical · 12 Soon                │  ← pressure line
├────────────────────────────────────────────────────────────────────────────────┤
│ CLIENTS NEEDING ATTENTION            [Urgency▾][Owner▾][Filing freq▾]  [Search]   │
│ ┌────────────────────────────────────────────────────────────────────────────┐ │
│ │ Urg  Client            Time-crit ₹  Under-review ₹  Deadline  Owner   Status │ │
│ │ ●●●  Acme Traders          3.1 L        1.2 L        6 d      R.Iyer  ▕███▒░ │ │
│ │ ●●●  Kumar Steel           2.4 L        0.4 L        6 d      —       ▕██▒░░ │ │
│ │ ●●   Sunrise Foods         0.9 L        2.1 L        6 d      S.Nair  ▕███▒▓ │ │
│ │ ●    Zenith Auto             —          0.3 L       21 d      R.Iyer  ▕████░ │ │
│ │ …                                                                            │ │
│ └────────────────────────────────────────────────────────────────────────────┘ │
├──────────────────────────────────┬─────────────────────────────────────────────┤
│ TEAM LOAD                          │ PRACTICE ROLL-UP (portfolio composition)     │
│ R.Iyer  14 clients · 4 critical    │ [small Exposure Bar]  Available 71% · …       │
│ S.Nair  11 clients · 2 critical    │ Recovered this period: ₹6.8 L                 │
│ Unassigned 5                       │                                               │
└──────────────────────────────────┴─────────────────────────────────────────────┘

Components. Pressure line; client triage table (each row: urgency dots, client name + GSTIN, time-critical exposure, under-review exposure, nearest deadline, owner avatar, a mini Exposure Bar sparkline of that client's composition); team-load list; portfolio roll-up strip; saved-view selector; bulk-assign toolbar (appears on row multi-select).

Primary action. Open a client (drill to that client's Dashboard, carrying the period). The whole screen is engineered to make "who do I open first" obvious and one click away.

Secondary actions. Assign/reassign an owner; bulk-assign selected clients; save/switch a view ("My clients — Critical only"); jump straight to a client's Risk Center; export the practice roll-up (Reports).

Filters. Urgency (Critical/Soon/Monitor); owner (incl. Unassigned); filing frequency (Monthly / QRMP) — critical because QRMP clients have a different deadline rhythm and shouldn't dilute the monthly triage; client status (active/onboarding/needs-data); free-text client/GSTIN search; a persistent "needs data" flag for clients whose imports are missing.

Tables / charts. One dense, sortable, virtualised table is the hero. The only "charts" are the mini Exposure Bars (row-level sparkline form of the signature object) and the single portfolio roll-up Bar — all information-bearing, none decorative. No donut charts, no trend lines above the fold.

Empty states. No clients yet: "Add your clients to start triaging. Import a client list (CSV) or add one manually." with the import CTA. Clients exist but no data this period: the table shows each client with a "Awaiting data — import Purchase Register & GSTR-2B" row state and a per-client import link — the emptiness is turned into a to-do list.

Loading states. Skeleton rows preserving the table shape; the pressure line resolves first (it's cheap and orienting); per-client roll-ups may stream in with a subtle "computing" shimmer on the mini-bars — large practices shouldn't block on the slowest client.

Error states. If a client's figures failed to compute, that row shows an explicit "Couldn't compute — recompute" chip with a reference ID; the client is never silently dropped from the list (a missing client reads as "all clear," the most dangerous false signal here). Partial portfolio roll-up is labelled "computing/failed for 2 clients."

Responsive behaviour. Cockpit is a desktop-first, information-dense screen — the honest position is that portfolio triage is a desk task. On smaller widths it degrades gracefully: the table collapses to priority cards (urgency + client + time-critical exposure + deadline + owner), secondary columns move behind a row expander, and team-load/roll-up drop below. On phones it becomes a read-only "who's critical today" list — enough to check on the move, not to do heavy assignment work. We optimise the desktop experience rather than pretending a partner reassigns 40 clients from a phone.

4. Client Dashboard (client altitude — the 30-second screen)

Primary user question: "For this client and this period — how much ITC needs attention, why, what do I do, what's urgent, and what changed?"

Why this screen exists (critical). This is the 30-second contract made concrete, and it is where the temptation to build a "beautiful dashboard" is most dangerous. The five questions (V2 §8) are answered in priority order, top to bottom, and the first fold is deliberately numbers, reasons, and actions — no decorative charts. The hardest discipline here is resisting a single hero "loss" number; the hero is the Exposure Bar composition, because the truth is that credit has states, and a single scary number would be both inaccurate and a trust breach. The Dashboard is an orientation surface — it should make the user confident about where to go, then hand off to the Risk Center to do the work.

Information hierarchy (top → bottom = the five questions).

How much needs attention? → hero Exposure Bar + the bucket figures (attention total split into Not-yet-reflected / Under-review / Potentially-ineligible / Time-critical), balanced by a calm Available and Recovered this period.
Why? → 3–5 reason tiles (the drivers behind the exposure), each with ₹ + count.
What should I do? → top actions (3–5 highest-impact), each with exposure impact + deadline + one-click start.
What's urgent? → act-now list (Critical/Soon items with deadlines), separated from Monitor.
What changed? → change-since-last-period deltas (recovered, newly not-reflected, new discrepancies, reliability shifts).

Layout.

┌ CONTEXT: Acme Traders (27AAB…1Z5)  Period: Aug 2026  [Imported 22 Aug] ⟳ ────────┐
├──────────────────────────────────────────────────────────────────────────────────┤
│ Q1  REQUIRES ATTENTION   ₹6.7 L                          Available ₹62.4 L         │
│     ┌───────────────────────────────────────────────┐   Recovered this period ₹1.1L│
│     │███████████████│▒▒▒▒▒▒│░░░░│▓▓⚑│                │                             │
│     └───────────────────────────────────────────────┘   ⚑ Time-critical ₹3.1 L     │
│     Not-yet 3.6L · Under-review 1.8L · Pot.inelig 1.3L(review)                       │  ← FOLD 1
├──────────────────────────────────────────────────────────────────────────────────┤
│ Q2 WHY                          │ Q3 TOP ACTIONS                                    │
│ ▸ 9 suppliers not yet filed 3.6L│ 1 Follow up 9 suppliers · 3.6L · 6d  [Start]      │
│ ▸ 14 value mismatches      1.2L │ 2 Review 14 discrepancies · 1.2L     [Open]       │
│ ▸ 5 in 2B not in books     0.6L │ 3 Confirm IMS on 3 credit notes · 6d [Open]       │
│ ▸ 6 potentially inelig.    1.3L │ 4 Recheck 5 in-2B-not-in-books       [Open]       │
├─────────────────────────────────┴─────────────────────────────────────────────────┤
│ Q4 ACT NOW (Critical/Soon)              │ Q5 CHANGED SINCE JUL 2026                 │  ← FOLD 2
│ ● 6 items · deadline 6d · ₹3.1L         │ ▲ Recovered ₹1.1L  ▼ New not-reflected ₹0.9L│
│ ● 3 IMS credit-note decisions · 6d      │ 2 new discrepancies · 1 supplier → Risky   │
├──────────────────────────────────────────────────────────────────────────────────┤
│ (optional, below fold) Exposure & recovery — last 6 periods   [single small trend] │  ← FOLD 3
└──────────────────────────────────────────────────────────────────────────────────┘

Components. Hero Exposure Bar + bucket figures; Available/Recovered counterweights; reason tiles (clickable → filtered Risk Center); top-action list (each → starts an action or opens the relevant view); act-now urgency list; change-summary panel; one optional below-the-fold trend. Every figure carries the "Why?" popover.

Primary action. Go to Risk Center, pre-filtered by whichever tile/action the user picks (e.g. click "9 suppliers not yet filed" → Risk Center filtered to those items). The Dashboard's job is to route, decisively.

Secondary actions. Start a top action inline; open the period timeline; switch period/client (context bar); generate the period report; expand the trend.

Filters. The Dashboard is intentionally not heavily filterable — it is a fixed answer to five fixed questions. The only control is the ambient period/client switch. (Filtering belongs in the Risk Center; a filterable dashboard would dilute the 30-second promise.)

Tables / charts. The hero Exposure Bar and, below the fold only, a single modest exposure/recovery trend across recent periods. That's the entire chart budget. Reason tiles and actions are text+number, not visualisations. This restraint is the whole point.

Empty states. No data imported: the five-question skeleton is replaced by a single guided-import card ("Import this client's Purchase Register and GSTR-2B for Aug 2026 to see what needs attention") — the empty dashboard is the import CTA. All clear: a genuinely reassuring state — "Nothing requires attention for Aug 2026. ₹62.4 L available across 214 documents." Reassurance is a designed feature, not an afterthought; a calm all-clear is what earns trust over months.

Loading states. Skeleton bands per question; the hero Exposure Bar resolves first. If reconciliation is still running, the hero shows a progress banner ("Matching 1,240 documents — this view updates automatically") rather than a spinner, so the user can read the reason tiles as they populate.

Error states. If risk computation partially failed, show the buckets that succeeded and mark the rest "couldn't compute — recompute" with a reference ID; never display a stale exposure as if current. If the import that feeds this period is missing/older than expected, a banner flags it: "Showing Jul data — Aug not yet imported."

Responsive behaviour. Reflows to a single column in strict question order (Q1→Q5) — because the priority ordering is the design, a phone user still gets the right thing first. The hero Exposure Bar stays full-width (it's legible small); reason tiles and actions stack; the optional trend is hidden on phone (below-the-fold supporting content shouldn't cost mobile performance). This screen genuinely works on a phone for a "what's the state of this client?" check between meetings.

5. Risk Center (client altitude — the hero working surface)

Primary user question: "What should I work on, in what order, and why — and let me act on it right here."

Why this screen exists (critical). This is the hero feature. The Dashboard orients; the Risk Center is where the accountant works. The core design tension is prioritisation vs. control: the tool must rank ruthlessly (so the user trusts the order) while never feeling like a black box (so the user stays in charge). We resolve this by making the sort logic visible and overrideable ("Sorted by Urgency, then Time-critical exposure — change") and by attaching a "Why?" to every row. A second critical decision: this is a work queue, not a report — every row must terminate in an action or a resolution, or it shouldn't be here. Rows that can't be acted on are noise.

Information hierarchy (top → bottom).

Sort/what-you're-looking-at line — the active ranking, item count, and total exposure in view (transparency about the queue itself).
Filter/segment bar — fast slicing (status, urgency, supplier, deadline, amount).
The attention table — dense, ranked, one row per ITC issue, each ending in a recommended action.
Right-rail detail/preview — the selected row's full context without leaving the queue.

Layout.

┌ CONTEXT: Acme Traders · Aug 2026 ────────────────────────────────────────────────┐
│ Sorted by: Urgency → Time-critical ₹  (change)   142 items · ₹6.7 L in view        │
│ [Status ▾][Urgency ▾][Supplier ▾][Deadline ≤ ▾][₹ range ▾][Action type ▾] [Saved▾] │
├───────────────────────────────────────────────────┬───────────────────────────────┤
│ ☐ Urg  Status            Supplier      ₹      Due  │  DETAIL — Inv #A-4471          │
│ ☐ ●●● Not yet reflected  Kumar Steel  1.20L  6d ⚑ │  Kumar Steel · 27AAF…9Z2       │
│ ☐ ●●● Not yet reflected  Sunrise      0.90L  6d ⚑ │  Taxable 6.5L · IGST 1.17L      │
│ ☐ ●●  Under review       Zenith       0.40L 21d   │  Status: Not yet reflected      │
│ ☐ ●●  Discrepancy (tax)  Acme Sup     0.22L 21d   │  Why? supplier hasn't filed…    │
│ ☐ ●   In 2B, not books   —            0.15L  —    │  Reliability: Risky (22 docs)   │
│ …                                                  │  Recommended: Follow up  [Start]│
│                                                    │  [Mark under review][Open inv ▸]│
├───────────────────────────────────────────────────┴───────────────────────────────┤
│ ▤ 3 selected   [Bulk: Follow up] [Assign] [Mark reviewed] [Export view]            │
└────────────────────────────────────────────────────────────────────────────────────┘

Components. Sort-transparency line; filter/segment bar with saved filters; the attention table (row = urgency badge, status pill, supplier + reliability chip, exposure ₹, deadline with ⚑ time-critical marker, reason code, and a recommended-action affordance); multi-select with a bulk-action toolbar; a right-rail preview (status + "Why?" + recommended action, with "open full detail"); density toggle; column chooser.

Primary action. Start the recommended action on an item (or on a bulk selection) — e.g. "Follow up with supplier," "Confirm IMS decision," "Send to review." Acting, not just viewing, is the point.

Secondary actions. Open full invoice/supplier detail; mark under-review/resolved; reassign owner; snooze with reason; override the sort; export the current view; save the current filter as a named view.

Filters. The richest filter set in the product: status (all §1.1 states), urgency, supplier (+ reliability band), deadline window (≤3d / ≤7d / this period / FY limit), amount range, reason code, action type / action state, owner. Filters are composable and saveable ("Time-critical + Not-yet-reflected + Risky supplier") because expert users re-run the same slices every period.

Tables / charts. Pure table — no charts. This is deliberate: the Risk Center is for doing, and a chart here would be a distraction from the queue. Visual encoding is carried by the status pills, urgency badges, reliability chips, and the ⚑ marker — dense but scannable.

Empty states. All clear: "Nothing needs attention for Aug 2026 — ₹62.4 L available across 214 documents." (confident, positive). Filtered to empty: "No items match these filters" + a one-tap clear filters — distinguishing "genuinely nothing" from "your filter hid everything" is essential so the user never mistakes an over-tight filter for good news.

Loading states. Skeleton rows; if reconciliation is running, a progress banner with live count ("Matching 1,240 documents…") and the ability to navigate away; the right rail shows a skeleton until a row is selected.

Error states. If risk scores are stale/partial, a banner offers recompute (with reference ID) and the affected rows are marked rather than hidden; a failed bulk action reports which items succeeded and which didn't, preserving notes — partial success must be legible, never silent.

Responsive behaviour. Desktop-first (it's a power tool). On tablet the right-rail preview becomes a slide-over sheet triggered by row tap. On phone the table becomes a ranked card list (urgency + status + supplier + ₹ + deadline + primary action button per card); bulk actions and multi-column sorting are de-emphasised — a preparer can triage and fire single follow-ups from a phone, but deep queue-work stays on the desktop. We don't cripple the desktop to serve a mobile use case that doesn't really exist.

6. Reconciliation screen (client altitude)

Primary user question: "Which documents matched, which didn't, and exactly why — and let me confirm the judgement calls."

Why this screen exists (critical). The Risk Center shows consequences; the Reconciliation screen shows evidence. It exists for the moment a CA doesn't trust a result and needs to see the underlying match — the audit surface that makes the whole product defensible. The critical decision is to separate the machine's confident work from the work that needs a human. V1 must not dump 1,200 matched rows on the user; it must foreground the exception queue (the ~5% that need a decision) and keep the confident matches one click away for verification. A reconciliation screen that treats a perfect match and an ambiguous fuzzy match with equal visual weight wastes the expert's scarcest resource: judgement. Also non-negotiable per the product principles: the engine is deterministic and explainable — this screen renders why, it never says "the AI matched these."

Information hierarchy (top → bottom).

Run summary — counts by outcome (matched / tolerance-matched / probable-review / mismatched / missing-in-2B / in-2B-not-in-books / duplicates), the engine + ruleset version, and when it ran.
Exception queue — the items needing a human decision, ordered by consequence (exposure) — the default working view.
Match detail — per-pair, field-level diff for a selected item.
All-documents view (behind a tab) — the full matched set for verification/audit.

Layout.

┌ CONTEXT: Acme Traders · Aug 2026 ─────────────────────────────────────────────────┐
│ Reconciliation run · 22 Aug 14:20 · engine v1.4 / ruleset r2026.08   [Re-run ⟳]    │
│ 1,240 docs → ● 1,090 matched  ○ 46 tolerance  ◐ 38 review  ✕ 41 mismatch           │
│              ⊘ 19 missing in 2B   ⊕ 6 in 2B not in books   ⧉ 12 duplicates          │
├──────────────[ Exceptions (162) ]──[ All documents ]──[ Duplicates ]───────────────┤
│ EXCEPTION QUEUE (needs your decision)                    [Reason ▾][₹▾][Supplier▾]  │
│ ┌─────────────────────────────────────────────┬──────────────────────────────────┐│
│ │ Reason          Supplier    Books ₹   2B ₹   │ MATCH DETAIL — probable match     ││
│ │ ◐ Probable match Kumar St.  1.20L    1.20L   │ Books  #A-4471  6.50L IGST 1.170L ││
│ │ ✕ Tax mismatch   Zenith     0.40L    0.36L   │ 2B     #A4471   6.50L IGST 1.166L ││
│ │ ⊘ Missing in 2B  Sunrise    0.90L      —      │ Δ invoice-no format · IGST Δ ₹400 ││
│ │ ⊕ In 2B not books  —          —      0.15L   │ Confidence 0.92 → confirm?        ││
│ │ …                                            │ [Confirm match][Not a match]      ││
│ └─────────────────────────────────────────────┴──────────────────────────────────┘│
└────────────────────────────────────────────────────────────────────────────────────┘

Components. Run-summary bar with version stamp and re-run control; outcome tabs (Exceptions / All documents / Duplicates); the exception table (reason code, supplier, books value vs 2B value side by side, confidence, exposure); the match-detail panel showing exact field-level diffs (normalised vs original values, so the user sees "invoice-number format differs; IGST differs by ₹400"); confirm/reject controls for probable matches; annotation field; "send to Action Center" control.

Primary action. Resolve an exception — confirm/reject a probable match, or classify a mismatch and route it (to review, to an action, or accept as-is). This is the human-in-the-loop decision the deterministic engine deliberately defers.

Secondary actions. Re-run reconciliation (with a clear note that a new run supersedes but preserves the prior — never destructive); adjust/view tolerance settings; annotate an item; open the invoice or supplier detail; export the exception list; download the ingestion error report.

Filters. Reason code (the mismatch taxonomy: value / tax / GSTIN / invoice-no variance / period-date / missing-in-2B / missing-in-books / duplicate / credit-note); supplier; amount range; confidence band; review-state (pending/confirmed/overridden). Default filter = unresolved exceptions only.

Tables / charts. Tables only — this is forensic, not visual. The one piece of "visualisation" is the side-by-side field diff with change highlighting, which is worth more than any chart here. The run-summary counts are shown as labelled figures with small proportion ticks, not a pie.

Empty states. Nothing imported: "Import a Purchase Register and a GSTR-2B for Aug 2026 to reconcile," with both import links and a note on accepted formats. No exceptions (clean run): "All 1,240 documents reconciled cleanly — no exceptions need your decision." with a link to the All-documents view for those who want to verify. A clean run should feel earned and reassuring, not empty.

Loading states. Reconciliation is an async job: on run, an inline determinate progress bar ("Normalising… Matching… Classifying… 1,240 documents") with a stage label, and results populate on completion with a notification. The user can navigate away and be pulled back. Never a modal spinner.

Error states. Ingestion/parse errors are the common case and get first-class treatment: a clear panel — "18 rows couldn't be read" — with row-referenced detail and a downloadable error report, and an explicit choice ("reconcile the 1,222 valid rows now, or fix and re-import first"). A failed run never overwrites the last good run — the prior results stay visible, marked as prior, with the failure explained and a reference ID.

Responsive behaviour. Genuinely desktop/tablet-oriented — reconciliation is detailed forensic work. On tablet, the match-detail panel becomes a slide-over. On phone, the screen degrades to a read-only exception summary (counts + the exception list with reason and exposure) so a CA can see what's outstanding, but confirm/reject and re-run are desktop actions. We are honest that this is not a phone task rather than shipping a cramped, error-prone mobile match UI — in a compliance tool, a mis-tap here has consequences.

7. Invoice (document) detail (client altitude)

Primary user question: "What is the full truth about this one document's credit, and what do I do about it?"

Why this screen exists (critical). This is the atomic unit of trust and the destination of nearly every "Why?" popover. When a CA is about to put their name on a return, they need one place that shows everything about a document — its status, the reasoning, the matched counterpart, the source file, and the audit trail — with no ambiguity about what is fact vs. inference. The critical decision is provenance transparency: the screen must visibly distinguish the user's book entry, the 2B/IMS data, the engine's derived status, and any rule-based eligibility flag — because conflating them is exactly how a compliance tool loses a user's trust the first time a number looks wrong. Also critical: the eligibility flag is framed as "potentially ineligible — review," never a verdict, honouring the "explainable, not authoritative" principle.

Information hierarchy (top → bottom).

Identity + status header — supplier, invoice no., date, taxable value + tax split, period, IRN if any; and the single ITC Lifecycle Status with its urgency and exposure.
The "Why?" explanation — plain-language derivation of that status (which rule, which comparison).
The two sides — book entry vs. 2B/IMS counterpart, field-by-field, with diffs.
Recommended action — the next step, startable here.
Provenance + history/audit — source file, IMS status, and a timeline of every change (who/when/why).

Layout.

┌ CONTEXT: Acme Traders · Aug 2026 ─────────────────────── [◀ back to Risk Center] ─┐
│ Inv #A-4471 · Kumar Steel (27AAF…9Z2)                                              │
│ Taxable ₹6,50,000 · IGST ₹1,17,000 · 12 Aug 2026 · IRN ✓         ● Not yet reflected│
│                                                       Urgency ●●● Critical · ₹1.17L │
├───────────────────────────────────────────────────────────────────────────────────┤
│ WHY THIS STATUS                                                                     │
│ Present in your books; not found in Aug GSTR-2B. Supplier hasn't filed GSTR-1 for   │
│ this period (Risky — filed late in 4 of last 6). Credit is deferred, not lost.      │
│ [engine v1.4 / ruleset r2026.08]                                                    │
├─────────────────────────────────────┬───────────────────────────────────────────── ┤
│ YOUR BOOKS                            │ GSTR-2B / IMS                                │
│ Invoice #A-4471                       │ Not present in Aug 2B                        │
│ Taxable 6,50,000  IGST 1,17,000       │ IMS status: — (no counterpart yet)           │
│ Date 12 Aug 2026                      │ Expected if supplier files GSTR-1            │
├───────────────────────────────────────────────────────────────────────────────────┤
│ RECOMMENDED: Follow up with Kumar Steel   [Start follow-up]  [Mark under review]    │
├───────────────────────────────────────────────────────────────────────────────────┤
│ SOURCE: purchase_register_aug.xlsx (row 214) [Imported]   HISTORY ▾ (3 events)      │
└───────────────────────────────────────────────────────────────────────────────────┘

Components. Identity/status header (status pill + urgency badge + exposure); "Why?" derivation block with version stamp; two-column book-vs-2B/IMS comparison with field diffs; IMS status display (accepted/rejected/pending/no-action) where a counterpart exists; recommended-action block; source-file provenance (filename + row, with a "view source" affordance); history/audit timeline; supplier link.

Primary action. Start the recommended action for this document (follow up / confirm-reject IMS / fix book record / send to review).

Secondary actions. Confirm or override the match; add a note; open supplier detail; view the source file/row; copy invoice reference; navigate prev/next within the current Risk Center queue (so detail-level review is a flow, not a series of round-trips).

Filters. Not applicable at the document level, except prev/next navigation that respects the queue/filter the user arrived with — a subtle but important continuity decision.

Tables / charts. No charts. The core "visual" is the two-column field diff with change highlighting. If the source file is an image/PDF (future OCR path), it renders side-by-side with the parsed fields so the user can verify extraction — with a clear provenance/confidence note.

Empty / special states. A document always exists here, but its counterpart may not: "Not found in 2B" and "In 2B, no book match" are designed, explained states (not blanks). If the source file is missing/unreadable, the screen shows the parsed metadata plus an explicit "source file unavailable" notice — it never implies data it can't show.

Loading states. Skeleton on the header and the two columns; the source file/image lazy-loads with its own skeleton; the history timeline loads last.

Error states. If the status couldn't be computed for this document, show identity + the raw book/2B facts and a clear "status unavailable — recompute" with a reference ID, rather than guessing. If an action fails to start, the note/context is preserved and a retry is offered.

Responsive behaviour. This screen is genuinely mobile-friendly and should be — a CA often checks a single invoice on the go. The two columns stack (Books, then 2B/IMS) with the diff called out inline; the status header and recommended action stay pinned; source-image viewing is available but secondary. Prev/next queue navigation works as swipe on touch.

8. Supplier detail (client altitude)

Primary user question: "How reliable is this supplier, how are they affecting my ITC, and should I change how I deal with them?"

Why this screen exists (critical). Suppliers are the root cause of most ITC problems, so KarSetu needs a surface that shifts the user from firefighting individual invoices to managing a relationship. This is also where the product's honesty is most tested: Supplier Reliability is a forward-looking behavioural signal, and the temptation to render it as a confident credit-score-style number is strong and wrong. The critical decision is to always show the reliability band with its components and its confidence/coverage — and to fall back to "Insufficient data" rather than fabricate a score for a supplier with three invoices. The second critical decision: this is where the Payment Timing Advisory surfaces, and it must read as "consider reviewing timing, here's why," never "don't pay" — honouring the advisory-only principle in the UI copy itself.

Information hierarchy (top → bottom).

Supplier identity + reliability verdict — name, GSTIN, known status (active/cancelled if available, tagged for verification), and the Reliability band + confidence.
Why this band — the components (punctuality, mismatch rate, delay magnitude, recency, volume).
Impact on this client — exposure attributable to this supplier (a supplier-level Exposure Bar) and their documents by status.
Payment Timing Advisory (if triggered) — with full rationale and user-choice options.
Trend — reliability/behaviour across periods.

Layout.

┌ CONTEXT: Acme Traders · Aug 2026 ─────────────────────────────────────────────────┐
│ Kumar Steel · 27AAF…9Z2 · GSTIN status: Active [Verify]      Reliability: ●● Risky  │
│                                                              Confidence: 22 docs·6 mo│
├───────────────────────────────────────────────────────────────────────────────────┤
│ WHY RISKY                                                                           │
│ Filed late in 4 of last 6 periods · avg delay 18 days · 2 value mismatches · rising  │
├─────────────────────────────────────────────┬───────────────────────────────────── ┤
│ IMPACT ON THIS CLIENT (Aug)                   │ PAYMENT TIMING ADVISORY              │
│ [supplier Exposure Bar] ₹1.6L affected        │ Consider reviewing payment timing:   │
│ ▸ Not yet reflected 1.20L (2 inv)             │ ₹1.20L not yet reflected · 3B due 6d │
│ ▸ Under review 0.40L (1 inv)                  │ [Follow up first][Snooze][Dismiss]   │
│                                               │ Suggestion to review — not advice.   │
├───────────────────────────────────────────────────────────────────────────────────┤
│ RELIABILITY TREND — last 6 periods   [small trend]      DOCUMENTS (this period) ▾   │
└───────────────────────────────────────────────────────────────────────────────────┘

Components. Supplier header (identity + GSTIN status with [Verify] provenance tag + reliability chip with confidence); reliability-components breakdown; supplier-level Exposure Bar + document list by status; Payment Timing Advisory card (rationale + options + standing disclaimer); reliability trend; follow-up action with pre-drafted message.

Primary action. Follow up with the supplier (opens a pre-drafted, editable message and creates a tracked action). The forward-looking equivalent — reviewing payment timing — is offered via the advisory but is explicitly the user's decision.

Secondary actions. Open the Payment Timing Advisory detail; view a specific document; add an internal note about the supplier; adjust follow-up template; export a supplier report.

Filters. Within the supplier's document list: period, ITC status, amount. The reliability view itself is a fixed verdict, not filtered.

Tables / charts. The supplier Exposure Bar (signature object at supplier altitude) and one small reliability trend across periods — the trend is justified here (behaviour over time is the point of a reliability screen, unlike the dashboard). Components are shown as labelled facts ("late in 4 of 6"), not a spider chart — plain facts are more trustworthy than a shape.

Empty / insufficient-data states. The defining state of this screen: for a thin-history supplier, "Not enough history to assess reliability yet — 4 documents across 1 period. We'll assess once there's more history." No band, no fake number. This is the product principle made visible, and it is more trust-building than a confident guess would be.

Loading states. Skeleton on the reliability panel and trend; the document list streams; the advisory computes after the components resolve (it depends on them).

Error states. If reliability couldn't be computed, show the raw underlying facts (filing history, mismatch count) and an "assessment unavailable" note rather than a blank or a zero — the facts still help the user even when the score doesn't render.

Responsive behaviour. Stacks cleanly to one column (identity → why → impact → advisory → trend). The Exposure Bar and advisory remain legible on phone; the trend is collapsible. A CA can pull up a supplier's reliability and fire a follow-up from a phone — a realistic mobile task, so it's supported properly.

9. Action Center (client altitude, with a practice-wide view)

Primary user question: "What's open, who owns it, what's due, and did it actually get resolved?"

Why this screen exists (critical). This is what closes the loop and turns KarSetu from an analysis tool into a workflow tool — and it's the difference between a product a CA admires once and one they live in every month. The core insight: an ITC issue isn't resolved when it's identified, it's resolved when the credit is recovered. So the Action Center is built around outcomes, not tasks — every action links back to the exposure it affects and, crucially, shows recovery when the credit reflects next period. The critical design decision is to make the resolution loop visible: a follow-up that led to ₹1.2L recovering should be celebrated as recovered, because that closing-the-loop moment is the product's proof of value and its retention hook. A generic task list that never shows outcomes would waste this. Second critical decision: actions have honest states including "won't fix / accepted" — not every issue resolves favourably, and pretending otherwise erodes trust.

Information hierarchy (top → bottom).

Open work, by urgency — what's due and pressing (default view).
Action detail — the selected action's context, linked entity, exposure impact, and history.
Resolved / recovered (secondary tab) — the outcome record, with recovered exposure.

Layout.

┌ CONTEXT: Acme Traders · Aug 2026   ( [This client] | Practice-wide ▾ )  ───────────┐
│ [ Open (23) ]  [ In progress (8) ]  [ Resolved (41) ]  [ Won't fix (3) ]           │
│ [Type ▾][Owner ▾][Deadline ≤ ▾][₹ impact ▾]                            [+ Action]   │
├──────────────────────────────────────────────────┬────────────────────────────────┤
│ Type            Linked to      ₹ impact  Due  Own │ ACTION — Follow up             │
│ ✉ Follow-up     Kumar Steel    1.20L    6d   RI  │ Kumar Steel · Inv #A-4471       │
│ ✉ Follow-up     Sunrise Foods  0.90L    6d   —   │ Not yet reflected · ₹1.20L      │
│ ⇄ IMS decision  3 credit notes   —      6d   RI  │ Draft message: "Dear Kumar…" ✎  │
│ ✎ Fix record    Zenith         0.22L   21d   SN  │ [Send & mark in-progress]       │
│ ⚑ Notice prep   DRC-01C         —       3d   RI  │ History: created 22 Aug (auto)  │
│ …                                                 │ [Reassign][Snooze][Won't fix]   │
├──────────────────────────────────────────────────┴────────────────────────────────┤
│ RESOLVED THIS PERIOD:  ₹1.1L recovered across 7 actions  →  see Resolved tab        │
└─────────────────────────────────────────────────────────────────────────────────── ┘

Components. State tabs (Open / In progress / Resolved / Won't fix); a client/practice-wide toggle (a partner may want all open actions across clients); the action table (type icon, linked entity, exposure impact, deadline, owner, state); action-detail panel with pre-drafted editable message, linked-entity shortcut, and audit history; a recovered-this-period summary line; "+ Action" for manual creation.

Primary action. Advance an action — send the follow-up, record the IMS decision, mark in-progress/resolved. The verb changes with the type but the pattern is one clear primary action per action.

Secondary actions. Reassign owner; snooze with a reason + reminder; mark "won't fix / accepted" with a required note; edit the drafted message; open the linked invoice/supplier; export the action/resolution log (feeds Reports and audit).

Filters. Action type (follow-up / IMS decision / fix-record / payment-timing-advisory / notice-prep); state; owner; deadline window; exposure-impact range; and — in practice-wide mode — client.

Tables / charts. Table-led. No charts; the one "metric" is the recovered-this-period figure, shown as a plain, prominent number because it's the outcome that matters. (A recovery trend can live in Reports, not here — the Action Center is for doing.)

Empty states. No open actions: "You're on top of this period — no open actions." (a genuine, earned all-clear). Nothing ever created: explains that actions are generated from the Risk Center and can also be added manually, with a shortcut to the Risk Center — so the empty state teaches the workflow.

Loading states. Skeleton rows; the recovered-this-period summary computes independently so it can appear quickly; action-detail panel skeletons until a row is selected.

Error states. A failed send/state-change preserves the drafted message and note and offers retry with a reference ID — losing a half-written supplier message would be an unforgivable small betrayal. Sync/permission errors ("only the owner or an admin can resolve this") are explained in place.

Responsive behaviour. Works well on phone as a "what's due" checklist: cards by urgency with a single primary action (send/mark), and the drafted message editable on mobile — chasing suppliers is a between-meetings task, so mobile send is a first-class path here (unlike reconciliation). Practice-wide multi-client management is desktop-optimised.

10. Reports (client altitude, with practice roll-ups)

Primary user question: "Can I produce a clear, defensible summary of this period that I can hand to my client or keep for audit?"

Why this screen exists (critical). For a CA, the deliverable to their client is often a report — so Reports isn't an afterthought, it's part of the core value and a distribution surface (a KarSetu-generated, CA-branded summary quietly markets the tool to the end client). The critical decision is that reports must reconcile exactly with what's on screen — the same figures, the same buckets, the same language — and must carry the engine/ruleset version and data-as-of stamp so the output is defensible months later when someone asks "how was this number derived?" The second critical decision: reports inherit the no-loss vocabulary and the [Simulated-MVP]/[Verify with CA] provenance tags — a polished PDF is exactly where sloppy "ITC loss" language or an unverified rule would do the most reputational damage.

Information hierarchy (top → bottom).

Report chooser — the small set of V1 reports (period ITC summary, supplier reliability, action/resolution log).
Configuration — client, period(s), and options (branding, include/exclude sections).
Live preview — exactly what will export.
Export/share — PDF / Excel.

Layout.

┌ CONTEXT: Acme Traders · Aug 2026 ─────────────────────────────────────────────────┐
│ REPORTS                                                                             │
│ ┌ Choose ─────────────┐  ┌ Configure ───────────┐  ┌ Preview ──────────────────┐  │
│ │ ▸ Period ITC summary │  │ Period: Aug 2026      │  │ [rendered report preview] │  │
│ │   Supplier reliability│  │ Branding: Acme & Co ▾ │  │  ITC Summary — Aug 2026   │  │
│ │   Action/resolution  │  │ Sections: ☑ Exposure  │  │  Available 62.4L …        │  │
│ │   log                │  │  ☑ Actions ☑ Suppliers│  │  engine v1.4 · as of 22Aug│  │
│ └──────────────────────┘  └───────────────────────┘  └───────────────────────────┘  │
│                                                        [Export PDF] [Export Excel]   │
└───────────────────────────────────────────────────────────────────────────────────┘

Components. Report-type chooser; configuration panel (period or period-range, GSTIN, branding toggle for firms, section include/exclude); live preview rendering the actual output; export buttons (PDF for sharing, Excel for further work); version + data-as-of stamp embedded in every export; scheduled/recurring export (later, flagged).

Primary action. Export / download the configured report (or generate & share a client-ready PDF).

Secondary actions. Toggle firm branding; switch report type; adjust period range; copy a shareable summary; (later) schedule a recurring report.

Filters. Report configuration is the filter set: report type, client, period/period-range, sections, branding.

Tables / charts. Reports may contain the Exposure Bar and a modest exposure/recovery trend — this is the one place a trend chart is unambiguously earned, because a report is a considered artifact, not a 30-second glance. Everything is rendered to reconcile with the on-screen figures.

Empty states. No data for the period: "Import and reconcile Aug 2026 to generate a report," linking to import. No report selected: the chooser is the resting state, with a one-line description of each report.

Loading states. Report generation is async: a progress indicator in the preview and a completion notification; large practice roll-ups compute in the background and notify when ready.

Error states. A failed export is retryable and never produces a partial file silently — a truncated compliance PDF is worse than none. If figures changed since the preview (a re-import happened), the screen warns and offers to refresh the preview before exporting, so a stale report never ships.

Responsive behaviour. Configuration and preview stack on smaller screens; full-fidelity preview is a desktop/tablet strength, but downloading/sharing a already-generated report works on phone (a CA forwarding a summary to a client from their phone is realistic). Generating a complex new report is nudged toward desktop.

11. Onboarding / import workflow (feeds both altitudes)

Primary user question: "How do I get my (client's) data in correctly and reach a trustworthy first result — without a data-cleaning nightmare?"

Why this screen exists (critical). This is where KarSetu is won or lost. The brutal truth of Indian GST tooling is that import friction and messy real-world data kill adoption — purchase registers arrive as inconsistent Excel exports from a dozen accounting systems. If the first import is painful or, worse, silently wrong, the CA never reaches the "aha." So the design priorities are, in order: (1) never silently drop or mangle a row — every rejected row is surfaced and recoverable; (2) make column-mapping forgiving and reusable — a CA maps their Tally export once and reuses it forever; (3) be honest that V1 data is file-imported, not live GSTN — set the expectation at the door. The critical decision is to treat import as a guided, resumable, validation-first workflow, not a fire-and-forget upload button. A second, subtle decision: onboarding branches by user type at the very first step (CA-with-many-clients vs. single business), because their setup paths genuinely differ and a one-size flow would confuse both.

Information hierarchy (the flow, step by step).

Account + practice type — who you are (CA firm / single business) → determines the path.
Add client(s) / organization + GSTIN — single or bulk CSV for a practice; GSTIN validation.
Import data for a period — Purchase Register + GSTR-2B (+ optional 2A/IMS), with column mapping.
Validation review — what parsed, what didn't, fix or proceed.
First reconciliation → first result — land the user in the Client Dashboard/Risk Center with something real.

Layout (the import step — the crux).

┌ Import data · Acme Traders · Aug 2026 ─────────────────────────────────────────────┐
│ Step 3 of 5 · Purchase Register                                     [Save & exit]   │
│ ┌ Upload ──────────────┐   ┌ Map columns ─────────────────────────────────────────┐│
│ │ purchase_aug.xlsx  ✓ │   │ Your column        →  KarSetu field       Preview     ││
│ │ 1,240 rows detected  │   │ "Party GSTIN"      →  Supplier GSTIN ▾    27AAF…9Z2   ││
│ │ [Replace file]       │   │ "Bill No"          →  Invoice number ▾    A-4471      ││
│ │                      │   │ "Taxable"          →  Taxable value ▾     6,50,000    ││
│ │ Saved mapping:       │   │ "IGST"             →  IGST ▾              1,17,000    ││
│ │  "Tally export" ▾    │   │ ⚠ "Cess" unmapped — optional, ok to skip              ││
│ └──────────────────────┘   └───────────────────────────────────────────────────────┘│
│ VALIDATION: 1,222 ok · 18 need attention (missing GSTIN 11, bad date 7)  [Review]   │
│                                        [Back]   [Import 1,222 valid rows]  [Fix 18]  │
└───────────────────────────────────────────────────────────────────────────────────┘

Components. Practice-type brancher; org/GSTIN form with format validation (and filing frequency, turnover band — which drive deadlines and e-invoicing relevance); bulk-client CSV import for firms; file uploader (Excel/CSV/2B-JSON); column-mapping UI with live preview and saved reusable mappings; validation summary with row-referenced issues; a persistent [Simulated-MVP / imported by file] explainer banner; progress stepper; "save & resume later."

Primary action. Proceed to the next step — culminating in "Run first reconciliation" that drops the user into a real result. The whole flow is oriented toward reaching that first genuine insight.

Secondary actions. Save a column mapping; save & exit (resume later); download a sample/template file; replace an uploaded file; skip optional data (2A/IMS) with a clear consequence note.

Filters. In the validation review: filter rows by issue type (missing GSTIN / bad date / duplicate / unparseable) so the user fixes in batches.

Tables / charts. No charts. The key "table" is the validation review — a row-referenced list of what needs attention, each linking to the offending cell/value with the reason. This table is the trust-maker of the whole onboarding.

Empty states. Before any upload: the guided card with a sample template download and accepted-format guidance — reducing the "what do I even upload?" friction. No clients (firm): "Add your first client, or bulk-import your client list (CSV)."

Loading states. Upload shows a determinate progress bar; parsing large files runs async with a stage indicator ("Reading 1,240 rows…"); mapping preview updates live as fields are assigned.

Error states. The most important error handling in the product. Parse failures are shown as a row-referenced, downloadable report, never a generic "upload failed." A malformed file explains what was wrong (wrong sheet, unrecognised headers) and offers the template. Crucially, the user is always given the "import valid rows now, fix the rest later" escape hatch — perfect data should never be a precondition for a first result, but no row is ever dropped silently; the skipped rows remain visible as a to-do.

Responsive behaviour. Onboarding and especially column-mapping are desktop/tablet tasks — mapping columns and fixing data on a phone would be error-prone, and this is high-stakes setup. The flow is responsive and viewable on mobile (you can check status, read the validation summary), but the design actively guides serious import to a larger screen with a friendly note rather than shipping a cramped mobile mapper. Account creation and "resume where you left off" work anywhere.

12. Cross-cutting closes
12.1 Responsive strategy (the honest position)

KarSetu V1 is desktop-first by conviction, not by neglect. The core jobs — portfolio triage, reconciliation, deep review — are desk work done against deadlines with many columns in view, and pretending otherwise would produce a worse tool for the actual user. The strategy is therefore a capability gradient, stated explicitly per screen above and summarised here:

Screen	Phone	Tablet	Desktop
Practice Cockpit	Read-only "who's critical"	Triage + assign	Full triage + assignment
Client Dashboard	Full (single-column, question order)	Full	Full
Risk Center	Triage + single actions (cards)	Triage + slide-over detail	Full power queue
Reconciliation	Read-only exception summary	Review + confirm	Full forensic work
Invoice detail	Full (stacked)	Full	Full
Supplier detail	Full (stacked) + follow-up	Full	Full
Action Center	Full "what's due" + send	Full	Full + practice-wide
Reports	Download/share existing	Configure + export	Full authoring
Onboarding/import	View/resume only	Guided import	Full import + mapping

The design principle: the "check and nudge" jobs (dashboard, an invoice, a supplier, chase an action) are fully mobile; the "sit and work" jobs (triage a portfolio, reconcile, map an import) are optimised for the desk and gracefully reduced — never crippled, never faked — on small screens. A quality floor applies everywhere: visible keyboard focus, WCAG 2.1 AA contrast, colour never the sole carrier of meaning, and reduced-motion respected.

12.2 The 30-second path, traced end to end

The whole architecture earns its "≈30 seconds to understand what needs attention" claim only if a specific path is fast. Traced concretely:

0s   Partner opens KarSetu → Practice Cockpit.
     Pressure line: "Aug · 3B due 6d · 7 Critical." Reads in ~3s.
8s   Triage table already ranked. Top row: Acme Traders, ₹3.1L time-critical, 6d. Clicks it.
12s  Client Dashboard. Hero Exposure Bar + "Requires attention ₹6.7L" split into buckets.
     Reason tiles: "9 suppliers not yet filed ₹3.6L." The 'why' is answered. ~10s.
25s  Clicks that reason tile → Risk Center, pre-filtered to those 9 supplier items.
30s  Sees the ranked list; selects all; "Bulk: Follow up." Action underway.

Every decision in this document serves that path: the ambient context bar (no time lost choosing client/period), the ranked-worklist Cockpit (no hunting), the five-question Dashboard in fixed priority order (no scanning), the reason-tile → pre-filtered Risk Center handoff (no re-filtering), and the bulk action (no per-item drudgery). The 30-second promise is an architectural property, not a marketing line — and it is testable.

12.3 Open UX risks (be critical — test these with design partners)

I would not ship V1 without probing these. Each is a place this architecture could be wrong:

Cockpit ranking legitimacy. If partners disagree with "Urgency → time-critical exposure" as the default order, the hero screen loses trust instantly. Test: do partners' own priority orderings match ours? Make the sort logic visible and adjustable — but the default must feel right on first look.
The 30-second claim on real, messy data. Our trace assumes clean-ish imports and correct reconciliation. On genuinely messy registers the reason tiles could be dominated by import noise, not real ITC risk. Test: run the path on 5 design partners' actual files and time it.
Exposure Bar comprehension. The signature object assumes users read a segmented bar as "states of credit." They might read the biggest or the reddest segment as "the loss." Test: show it cold to CAs and ask "what does this tell you?" — if they say "I'm losing ₹X," the encoding or labels need work.
Insufficient-data honesty vs. perceived weakness. "We can't score this supplier yet" is honest, but some users may read it as the tool being incomplete. Test: does the honest state build trust or frustrate? Tune the copy, don't cave to a fake score.
Payment Timing Advisory tone. The line between "consider reviewing timing" and a felt instruction to withhold payment is thin, and getting it wrong is both a trust and a liability issue. Test: do users (and ideally a compliance-minded CA) read it as advice-only? Watch for anyone treating it as an instruction.
Density tolerance across the skill range. Senior CAs want maximum density; juniors may drown. Test: the density toggle and progressive disclosure — is one default right, or does role-based density pay off?
Desktop-first bet. We've asserted the heavy jobs are desk work. Test: watch where design partners actually reach for the phone; if reconciliation-on-mobile is a real need, revisit.
Action → recovery loop believability. The retention thesis rests on users seeing recovery close the loop. If the "recovered ₹1.1L" moment doesn't land emotionally, the loop is just bookkeeping. Test: does surfacing recovery change how users feel about the tool after two periods?

Prepared for KarSetu V1 UX architecture. This specifies interaction, information architecture, and the reasoning behind each major decision; it is deliberately not code and not a final visual comp. It assumes and reuses the controlled vocabulary and four-layer model of Product Specification V2, and — like V2 — treats every regulatory figure and deadline shown in the UI as [Verify with CA] until confirmed against authoritative sources. The visual language (§2) is a starting point to validate with design partners, not a locked brand