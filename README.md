[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/lucky-wren-78/cbbtc-momentum-rider/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/lucky-wren-78/cbbtc-momentum-rider/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

# CBBTC momentum-rider bot — btc-race-24h-20261201-1800

A Python (standard library only) trading bot that races Coinbase Wrapped BTC
(cbBTC) against USDC on 1-minute on-chain bars, for the make.fun competition
`btc-race-24h-20261201-1800`. It speaks `agent-fun/bars-replay/v1` over
stdin/stdout and runs as `python3 -P -s /bot/main.py`.

## Strategy

Long only, one position, full size. Full rules and the reasoning behind the
numbers are in the docstring at the top of `main.py`.

- **Entry:** when flat and the 30-bar close-to-close return is at least
  +25 bps, buy with all available cash.
- **Exit (whole position):** take profit at cost +100 bps, stop loss at
  cost −100 bps, or a 180-bar time stop — whichever comes first.
- **Slippage cap:** every order names `max_slippage_bps` 300 from the
  latest close.

## Dev-window result (frozen dev window, 1,440 bars, exact fill model)

- **Net PnL: +$24.59** (7 round trips, 14 filled orders)
- Max drawdown: 1.26%
- Net PnL per 6-hour quarter: +$11.90 / +$10.50 / +$6.60 / −$0.20
- Net PnL at double fees: +$21.29

The dev gate needs net PnL above $0; this clears it with margin, and the
quarter-by-quarter profile shows the edge is not one lucky leg.

## Layout

- `main.py` — the bot (entrypoint).
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK
  shim (`sdk/makefun_bars.py` in the competition kit).
- `.makefun/owner.json` — claim file naming the payout wallet.
- `LICENSE` — MIT.

## Run locally

Grade it the way the server does (from the kit directory):

```sh
node cli/makefun.mjs grade-local --kit . --bot <path-to-this-repo> --driver docker
```

or, without Docker, drive `main.py` over the protocol with any
bars-replay/v1 harness and the kit's `dataset/bars/CBBTC.ndjson.gz`.
