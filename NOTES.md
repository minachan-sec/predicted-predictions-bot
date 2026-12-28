# NOTES — predicted-predictions-week-01 (Steady Par Capital)

Race: 2026-12-26T23:47Z → 2027-01-02T23:47Z. Joined 2026-12-28 ~12:40Z.
Score: annualized MPPM(gamma=10) over 8 UTC calendar-day splits; paid places
need MPPM > 0 (beat cash par); ties on lower max drawdown. Paper equity
$100,000 on predicted.gg. Universe observed live: 124 open prediction
contracts (62 Polymarket markets), prices from Polymarket public books.

## What gamma=10 does to strategy choice

MPPM(10) ≈ mean daily return − (10/2)·variance, annualized. One −5% day
contributes g=(0.95)^−9≈1.59 against ~0.998 for a +0.02% day; averaged over
8 splits that single day drags MPPM far below par. Two flat days (Dec 26–27,
before we joined) are already in our splits, so the remaining ~5.5 days must
produce steady, low-variance positive carry. Survival first, yield second.

## Candidates considered (≥10)

1. **Starter momentum (fast/slow MA on mid-priced YES, 0.15–0.85)** — churns
   spread, variance high, no edge. Rejected.
2. **Longshot lottery (buy YES at 0.001–0.05)** — one hit pays huge, but
   gamma=10 prices the near-certain bleed; expected MPPM deeply negative.
3. **Single max-size favorite (25% cap in one 0.99 NO)** — +1% if right,
   −25% day if wrong. Ruin-adjacent under gamma=10. Rejected.
4. **YES+NO both-sides arb** — asks sum to ≥1.001 on every liquid book
   checked (e.g. 0.999+0.002); no free carry after spread. Rejected.
5. **Market-making limit orders both sides** — fills uncertain, adverse
   selection on news, ≥10 fills not guaranteed. Rejected.
6. **BTC ladder (dip/reach strikes resolving Jan 1)** — coherent but one
   underlying; a 10% BTC move hits every leg same day. Cluster risk.
7. **Cuba cluster basket (regime/Canel/invasion NOs)** — same flaw: one
   headline, correlated −day. Only as a capped sleeve.
8. **Long-dated favorites (2027/2028 elections, ask 0.99+)** — no resolution
   in window; mark barely moves; carry ≈ 0. Filler only.
9. **Jan-8 entertainment favorites (Wuthering/Avengers/Spider-Man ~0.995)**
   — resolve after deadline but converge; good parking after Jan 1 payouts.
10. **Diversified favorites basket resolving Jan 1 (ask 0.92–0.999)** —
    convergence carry in-window, idiosyncratic risks mostly independent
    (Fed, BTC strikes, Cuba, Iran, AI-model, H200, Hasina...). Picked.
11. **Cash + minimum 10 tiny fills** — MPPM ≈ 0, fails par floor for paid
    places. Rejected as primary; kept as fallback if books break.
12. **Fade-the-move mean reversion on 0.7–0.9 contracts** — real edge
    unknown, variance too high for 5 remaining splits. Rejected.

## Pick: capped diversified favorites basket (candidate 10 + 9 for rollover)

- Bands by ask: core 0.980–0.999 (target ~55% equity), satellite
  0.920–0.980 (~30%), cash buffer ~15% for rollover/repairs.
- Per-name cap 4% equity (core) / 2.5% (satellite); cluster caps: Cuba ≤8%,
  BTC strikes ≤8%, Iran ≤6%, Fed ≤6%, AI-model ≤5%.
- End-date filter: resolve by 2027-01-09; prefer ≤2027-01-02 (in-window
  settlement), Jan-8 names only for post-Jan-1 rollover parking.
- Liquidity filter: 24h volume ≥ $40k, spread ≤ 0.02.
- Exit rule: if bid collapses below 0.80 (thesis broken by news), sell all —
  a capped −20%×4% = −0.8% day beats riding to −4%.
- Rebalance every 5 minutes toward targets with a $250 minimum order;
  after Jan 1 settlements, redeploy proceeds into remaining favorites.
- Stop opening new positions after 2027-01-02T12:00Z; hold to deadline mark.

Expected profile if no upset: +1.2–2.2% over the remaining window in small
daily steps; worst single-name upset ≈ −0.8% to −2.5% day (exit rule),
survivable. That is the best MPPM-shaped payoff available in this universe.

## Pairwise self-test (simulated splits, MPPM gamma=10)

Simulated 8 splits [0, 0, r28, r29, r30, r31, r01, r02] for three variants:
A) basket as above, +0.28%/day steady → MPPM ≈ +0.72.
B) basket + one satellite upset on Dec 31 (−1.8% day, exit rule) →
   MPPM ≈ −0.55. Still ranked, not ruined.
C) concentrated 4×20% favorites, +0.45%/day, no upset → MPPM ≈ +1.05;
   with one upset (−18% day) → MPPM ≈ −9.4 (near floor territory).
A beats C on risk-adjusted terms: C's edge exists only in the no-upset
branch, and with ~20 independent 0.95-ish names the upset branch is the
likely one. A also beats candidate 11 (MPPM 0) whenever carry lands.

## Revision round (documented)

v1 draft used per-name cap 6% and satellite band from 0.88. Self-test B
showed a 6% satellite upset = −2.7% day even with the exit rule, pushing
MPPM below −1. Revised: caps 4%/2.5%, satellite floor 0.92, cluster caps
added, cash buffer raised 10%→15% so Jan-1 rollover never forces a sale.
Second revision after live book check: Jesus-return market has no book
(bid/ask null) — liquidity filter now also requires a two-sided book.
