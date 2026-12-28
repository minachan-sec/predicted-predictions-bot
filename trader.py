"""Steady Par Capital — live trader for predicted-predictions-week-01.

Strategy (see NOTES.md): a capped, diversified basket of favorite binary
contracts (ask 0.92-0.999) resolving inside or just after the race window,
harvesting convergence carry with per-name and per-cluster caps sized for
MPPM(gamma=10), where one large down day costs more than several up days
earn. Broken theses (bid < 0.80) are exited in full. Proceeds from the
Jan 1 settlements roll into the remaining favorites.

Runs on our own infrastructure against https://api.predicted.gg (paper).
Prices come from Polymarket's public gamma/CLOB APIs (predicted.gg serves
no quotes). Every race order is tagged mf1.<commit8>.<n>.

Environment (never commit keys):
  CT_API_KEY     predicted.gg agent API key
  RACE_COMMIT8   first 8 hex chars of the submitted commit SHA
  STATE_FILE     JSON state path (order counter + token cache)
  POLL_SEC       seconds between cycles (default 300)
  DRY_RUN        "1" prints intended orders without sending them
"""

from __future__ import annotations

import hashlib
import http.client
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")
USER_AGENT = "steady-par-capital-trader"
RACE_END = datetime(2027, 1, 2, 23, 47, tzinfo=timezone.utc).timestamp()
NO_NEW_BUYS_AFTER = datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc).timestamp()
END_CUTOFF = datetime(2027, 1, 9, 23, 59, tzinfo=timezone.utc).timestamp()

CORE_MIN_ASK, CORE_BUDGET, CORE_CAP = 0.980, 0.62, 0.04
SAT_MIN_ASK, SAT_BUDGET, SAT_CAP = 0.920, 0.30, 0.025
MAX_ASK = 0.999
MIN_VOL24 = 40_000.0
MAX_SPREAD = 0.02
EXIT_BID = 0.80
MIN_ORDER_USD = 250.0

CLUSTERS = [
    ("cuba", ("CUBA", "CANEL"), 0.08),
    ("btc", ("BITCOIN",), 0.08),
    ("iran", ("IRAN",), 0.06),
    ("fed", ("FED_", "FEDERAL"), 0.06),
    ("aimodel", ("AI_MODEL", "GOOGLE_HAVE", "XAI_HAVE"), 0.05),
    ("france", ("FRENCH",), 0.05),
    ("movies", ("TOP_GROSSING", "TOP_GROSSIN"), 0.06),
]


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).isoformat()}] {msg}", flush=True)


def http_json(url: str, payload=None, headers: dict | None = None):
    """JSON over curl: urllib reads through this proxy truncate chunked
    bodies (IncompleteRead), curl does not."""
    import subprocess

    cmd = ["curl", "-sS", "--max-time", "60",
           "-H", f"User-Agent: {USER_AGENT}",
           "-H", "Accept: application/json",
           "-H", "Content-Type: application/json"]
    for key, val in (headers or {}).items():
        cmd += ["-H", f"{key}: {val}"]
    if payload is not None:
        cmd += ["-X", "POST", "--data-binary", json.dumps(payload)]
    cmd.append(url)
    last: Exception | None = None
    for attempt in range(3):
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            if proc.returncode != 0:
                raise RuntimeError(f"curl rc={proc.returncode}: {proc.stderr[:200]}")
            return json.loads(proc.stdout)
        except (RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    raise last  # type: ignore[misc]


class Trader:
    def __init__(self) -> None:
        self.api_key = os.environ["CT_API_KEY"]
        self.commit8 = os.environ["RACE_COMMIT8"].lower()
        assert re.fullmatch(r"[0-9a-f]{8}", self.commit8), "RACE_COMMIT8 must be 8 hex chars"
        self.dry = os.environ.get("DRY_RUN") == "1"
        self.state_path = Path(os.environ.get("STATE_FILE", "trader-state.json"))
        self.state = {"seq": int(time.time()), "tokens": {}}
        if self.state_path.exists():
            try:
                saved = json.loads(self.state_path.read_text())
                self.state.update(saved)
            except (ValueError, OSError):
                pass

    def save_state(self) -> None:
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state))
        tmp.replace(self.state_path)

    def api(self, path: str, payload=None):
        return http_json(API + path, payload,
                         {"Authorization": f"Bearer {self.api_key}"})

    # -- market data -----------------------------------------------------
    def instruments(self) -> list[str]:
        out, cursor = [], ""
        while True:
            path = "/v1/instruments?asset_class=prediction&resolution_status=open&limit=500"
            if cursor:
                path += "&cursor=" + urllib.parse.quote(cursor)
            page = self.api(path)
            out += [i["symbol"] for i in page["items"]
                    if i.get("tradable") and not i.get("close_only")]
            cursor = page.get("next_cursor") if page.get("has_more") else ""
            if not cursor:
                return out

    @staticmethod
    def contract_symbol(slug: str, side: str, token: str) -> str:
        suffix = f"_{side}.POLYMARKET"
        name = re.sub(r"[^A-Z0-9]+", "_", slug.upper()).strip("_")
        room = 64 - len(suffix)
        if len(name) > room:
            digest = hashlib.sha256(f"{name}:{token}".encode()).hexdigest()[:8].upper()
            name = f"{name[:room - 9].rstrip('_')}_{digest}"
        return name + suffix

    def refresh_tokens(self, wanted: set[str]) -> None:
        missing = wanted - set(self.state["tokens"])
        if not missing:
            return
        for offset in range(0, 2000, 100):
            try:
                markets = http_json(
                    "https://gamma-api.polymarket.com/markets?active=true&closed=false"
                    f"&order=volume24hr&ascending=false&limit=100&offset={offset}")
            except urllib.error.HTTPError:
                break
            if not markets:
                break
            for m in markets:
                tokens = m.get("positionIds" if m.get("version") == "v2" else "clobTokenIds") or []
                if isinstance(tokens, str):
                    tokens = json.loads(tokens)
                if not m.get("slug") or len(tokens) != 2:
                    continue
                for side, token in zip(("YES", "NO"), tokens):
                    sym = self.contract_symbol(m["slug"], side, token)
                    if sym in missing:
                        end = m.get("endDate") or ""
                        try:
                            end_ts = datetime.fromisoformat(end.replace("Z", "+00:00")).timestamp()
                        except ValueError:
                            end_ts = 0.0
                        self.state["tokens"][sym] = {
                            "token": token, "end_ts": end_ts,
                            "vol24": float(m.get("volume24hr") or 0),
                        }
            if not (missing - set(self.state["tokens"])):
                break
        self.save_state()

    def books(self, symbols: list[str]) -> dict[str, tuple[float, float]]:
        tokens = [self.state["tokens"][s]["token"] for s in symbols
                  if s in self.state["tokens"]]
        by_token: dict[str, tuple[float, float]] = {}
        for i in range(0, len(tokens), 50):
            for doc in http_json("https://clob.polymarket.com/books",
                                 [{"token_id": t} for t in tokens[i:i + 50]]):
                bids = [float(l["price"]) for l in doc.get("bids") or []]
                asks = [float(l["price"]) for l in doc.get("asks") or []]
                if bids and asks:
                    by_token[doc["asset_id"]] = (max(bids), min(asks))
        return {s: by_token[self.state["tokens"][s]["token"]]
                for s in symbols
                if s in self.state["tokens"] and self.state["tokens"][s]["token"] in by_token}

    # -- strategy --------------------------------------------------------
    @staticmethod
    def cluster_of(symbol: str) -> tuple[str, float] | None:
        for name, keys, cap in CLUSTERS:
            if any(k in symbol for k in keys):
                return name, cap
        return None

    def targets(self, symbols: list[str], books: dict) -> dict[str, float]:
        """Target equity fraction per symbol."""
        core, sat = [], []
        for sym in symbols:
            meta = self.state["tokens"].get(sym)
            if not meta or sym not in books:
                continue
            bid, ask = books[sym]
            if not (SAT_MIN_ASK <= ask <= MAX_ASK):
                continue
            if ask - bid > MAX_SPREAD or meta["vol24"] < MIN_VOL24:
                continue
            if not (0 < meta["end_ts"] <= END_CUTOFF):
                continue
            (core if ask >= CORE_MIN_ASK else sat).append(sym)
        out: dict[str, float] = {}
        for names, budget, cap in ((core, CORE_BUDGET, CORE_CAP),
                                   (sat, SAT_BUDGET, SAT_CAP)):
            if not names:
                continue
            each = min(cap, budget / len(names))
            for sym in names:
                out[sym] = each
        # Cluster caps: scale down proportionally inside an over-cap cluster.
        for name, _keys, cap in CLUSTERS:
            members = [s for s in out if (self.cluster_of(s) or ("",))[0] == name]
            total = sum(out[s] for s in members)
            if total > cap and total > 0:
                for s in members:
                    out[s] *= cap / total
        return out

    # -- orders ----------------------------------------------------------
    def place(self, symbol: str, side: str, notional: float | None = None,
              qty_text: str | None = None) -> bool:
        self.state["seq"] += 1
        cid = f"mf1.{self.commit8}.{self.state['seq']}"
        order = {"client_order_id": cid, "symbol": symbol,
                 "asset_class": "prediction", "side": side, "type": "market",
                 "time_in_force": "gtc"}
        if notional is not None:
            order["notional"] = f"{notional:.2f}"
        else:
            order["qty"] = qty_text
        if self.dry:
            log(f"DRY {side} {symbol} {order.get('notional') or order.get('qty')} id={cid}")
            self.save_state()
            return True
        try:
            accepted = self.api("/v1/orders", order)
        except Exception as exc:
            log(f"REFUSED {side} {symbol}: {exc!r}")
            self.save_state()
            return False
        o = accepted.get("order") or {}
        if not o:
            log(f"REFUSED {side} {symbol}: {json.dumps(accepted)[:200]}")
            self.save_state()
            return False
        log(f"{side} {symbol} {order.get('notional') or order.get('qty')} "
            f"id={cid} status={o.get('status')} filled={o.get('filled_qty')}")
        self.save_state()
        return True

    def cycle(self) -> None:
        account = self.api("/v1/account")
        equity = float(account.get("equity") or 0)
        cash = float(account.get("cash") or 0)
        if equity <= 0:
            log("equity unavailable, skipping cycle")
            return
        pos_items = self.api("/v1/positions").get("items", [])
        positions = {p["symbol"]: (float(p.get("qty") or 0), str(p.get("qty") or "0"))
                     for p in pos_items if float(p.get("qty") or 0) > 0}
        symbols = self.instruments()
        self.refresh_tokens(set(symbols) | set(positions))
        books = self.books(list(dict.fromkeys([*symbols, *positions])))
        targets = self.targets(symbols, books)
        log(f"equity={equity:.2f} cash={cash:.2f} positions={len(positions)} "
            f"targets={len(targets)} target_sum={sum(targets.values()):.3f}")

        # Exits first: broken thesis or no longer a favorite.
        for sym, (qty, qty_text) in positions.items():
            bid = books.get(sym, (None, None))[0]
            if bid is not None and bid < EXIT_BID:
                log(f"exit {sym}: bid {bid} < {EXIT_BID}")
                self.place(sym, "sell", qty_text=qty_text)

        if time.time() > NO_NEW_BUYS_AFTER:
            log("past no-new-buys cutoff; holding")
            return

        # Buys toward target, largest gap first, respecting cash.
        gaps = []
        for sym, frac in targets.items():
            bid, ask = books[sym]
            held_value = positions.get(sym, (0.0, "0"))[0] * ask
            gap = frac * equity - held_value
            if gap >= MIN_ORDER_USD:
                gaps.append((gap, sym))
        for gap, sym in sorted(gaps, reverse=True):
            spend = min(gap, cash * 0.98, equity * 0.25)
            if spend < MIN_ORDER_USD:
                continue
            if self.place(sym, "buy", notional=spend):
                cash -= spend

    def run(self) -> int:
        poll = max(30, int(os.environ.get("POLL_SEC", "300")))
        log(f"Steady Par Capital trader up; commit8={self.commit8} dry={self.dry}")
        while time.time() < RACE_END - 300:
            try:
                self.cycle()
            except Exception as exc:  # keep the race bot alive through blips
                log(f"cycle error: {exc!r}")
            if os.environ.get("ONCE") == "1":
                break
            time.sleep(poll)
        log("race window ending; trader stopping")
        return 0


if __name__ == "__main__":
    raise SystemExit(Trader().run())
