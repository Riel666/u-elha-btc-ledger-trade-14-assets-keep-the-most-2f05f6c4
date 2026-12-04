#!/usr/bin/env python3
"""BTC Ledger bot: EMA trend-following on 15-minute candles quoted in BTC.

Strategy (see STRATEGY.md): per asset, track a fast EMA (8 candles = 2h) and a
slow EMA (32 candles = 8h) of the BTC-quoted close. Buy 30% of total holdings
when the fast EMA sits more than 0.4% above the slow EMA and the slow EMA
itself is still rising (an uptrend is under way); sell the whole position when the fast EMA falls more than 0.1% below the
slow EMA (the trend has turned). Otherwise hold. One decision per line, no
network, no randomness, standard library only.
"""

import json
import sys
from collections import deque

STEP_MS = 15 * 60_000
FAST_PERIOD = 8
SLOW_PERIOD = 32
RISE_LOOKBACK = 8
ENTRY_THRESHOLD = 0.004
EXIT_THRESHOLD = 0.001
BUY_PCT = 30
SELL_PCT = 100
HOLD = {"action": "hold"}

K_FAST = 2.0 / (FAST_PERIOD + 1)
K_SLOW = 2.0 / (SLOW_PERIOD + 1)


def new_view():
    return {"n": 0, "ema_fast": None, "ema_slow": None,
            "slow_hist": deque(maxlen=RISE_LOOKBACK + 1),
            "held": False, "pending": None}


VIEWS = {}


def decide(line):
    """The decision for one candle line: buy, sell or hold for that asset."""
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t = c.get("asset"), c.get("t")
    open_, close = c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    view = VIEWS.setdefault(asset, new_view())
    # An order decided on this asset's previous line filled at this candle's
    # open only when this is the very next step; a later line means the asset
    # had no candle at the next step and the order was rejected.
    pending = view["pending"]
    if pending is not None and t == pending[1] + STEP_MS:
        view["held"] = pending[0] == "buy"
    view["pending"] = None
    k = int(close)
    if view["ema_fast"] is None:
        view["ema_fast"] = float(k)
        view["ema_slow"] = float(k)
    else:
        view["ema_fast"] = k * K_FAST + view["ema_fast"] * (1.0 - K_FAST)
        view["ema_slow"] = k * K_SLOW + view["ema_slow"] * (1.0 - K_SLOW)
    view["slow_hist"].append(view["ema_slow"])
    view["n"] += 1
    if view["n"] < SLOW_PERIOD + RISE_LOOKBACK + 1:
        return HOLD
    ratio = view["ema_fast"] / view["ema_slow"]
    if view["held"]:
        if ratio < 1.0 - EXIT_THRESHOLD:
            view["pending"] = ("sell", t)
            return {"action": "sell", "pct": SELL_PCT}
        return HOLD
    # Not held: enter only while the slow EMA itself is still rising, so a
    # bounce inside a downtrend does not trigger a buy.
    if view["ema_slow"] <= view["slow_hist"][0]:
        return HOLD
    if ratio > 1.0 + ENTRY_THRESHOLD:
        view["pending"] = ("buy", t)
        return {"action": "buy", "pct": BUY_PCT}
    return HOLD


def main():
    """Answer every line on stdin with one decision line on stdout, flushed at
    once, until end of input."""
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
