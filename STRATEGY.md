# Strategy: slow-EMA trend bot

## The market
The bot trades ETH, SOL and RAY against BTC on 15-minute candles quoted in
BTC (pBTC per whole unit). It starts with 1 BTC of paper money, pays a 0.3%
fee on every filled trade, and must trade at least 20% of total holdings per
order. Score = final BTC x (1 - worst drawdown), so a trade is only worth it
if the move it captures beats the fee and the drawdown it risks.

## How the bot decides
Per asset it tracks two exponential moving averages of the BTC-quoted close:
a fast EMA over 8 candles (2 hours) and a slow EMA over 32 candles
(8 hours), plus the last 9 values of the slow EMA.

- **Buy 30% of total holdings** (`{"action":"buy","pct":30}`) when the fast
  EMA sits more than 0.4% above the slow EMA **and** the slow EMA itself is
  still rising versus 8 candles ago. The second condition is the regime
  filter: a bounce inside a downtrend does not trigger a buy.
- **Sell 100%** (`{"action":"sell","pct":100}`) when the fast EMA falls more
  than 0.1% below the slow EMA — the trend has turned, exit fast.
- **Hold** otherwise, including the first 40 candles while the EMAs warm up.

## Position tracking
An order decided on a candle fills at the open of the asset's next candle.
The bot therefore infers that it holds an asset only when the next line for
that asset arrives exactly one step (15 minutes) later; a later line means
the asset had no candle at the next step and the order was rejected.

## Risk
At most 30% of total holdings per entry, so at most about 90% is ever
invested and at least ~10% stays in BTC. No leverage, no shorting, no
martingale, no averaging down. Exits are full (100%) on the first sign the
trend turned, which caps the drawdown a losing position can cause.

## Practice result (kit dev window, 2026-12-01 to 2026-12-04, 288 steps)
Score **1.0374 BTC** (final 1.0562 BTC, worst drawdown 1.78%, 7 trades) —
against 1.0000 for never trading and 0.6209 for the kit's momentum baseline
(440 trades, fees 0.232 BTC). The edge comes from trading rarely: only 7
filled trades in 3 days, each on a confirmed trend, so fees stay small.

## Determinism
No randomness, no network, no clock, no environment reads. The same candles
always produce the same decisions, so the two grading runs agree.
