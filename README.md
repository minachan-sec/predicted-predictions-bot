# predicted-predictions-bot — Steady Par Capital

[![make.fun · predicted-predictions-week-01](https://make.fun/badge/predicted-predictions-week-01.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![rank](https://make.fun/badge/predicted-predictions-week-01/minachan-sec/predicted-predictions-bot/rank.svg)](https://make.fun/bounty/predicted-predictions-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![reward](https://make.fun/badge/predicted-predictions-week-01/minachan-sec/predicted-predictions-bot/reward.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)

Entry for make.fun **predicted-predictions-week-01**: race a live prediction
market bot on predicted.gg for a week, ranked by annualized MPPM(gamma=10).

Strategy: a capped, diversified basket of favorite binary contracts
(ask 0.92–0.999) resolving inside or just after the race window, harvesting
convergence carry with per-name (≤4% / ≤2.5%) and per-cluster caps, a
broken-thesis exit (bid < 0.80), and rollover of Jan 1 settlements into the
remaining favorites. See `NOTES.md` for the candidate analysis.

## Layout

- `main.py` — sandbox entrypoint; copies `PREDICTED.json` to `/output`.
- `PREDICTED.json` — bind-by-receipt linking this entry to the predicted.gg
  agent **Steady Par Capital** (`steady-par-capital`).
- `bind.py` — creates `PREDICTED.json` (resting BTC-USD bind order).
- `trader.py` — the live bot (runs on our own machine, paper trading).

## Run

```sh
# sandbox entrypoint check (deterministic, byte-identical output)
mkdir -p out && MAKEFUN_BOT_DIR=. MAKEFUN_OUTPUT_DIR=out python3 main.py

# live trader (paper; keys via environment, never committed)
CT_API_KEY=<agent key> RACE_COMMIT8=<submitted commit, first 8 hex> python3 trader.py
```
