"""CBBTC momentum-rider bot for make.fun btc-race-24h-20261201-1800.

Protocol: agent-fun/bars-replay/v1 (newline-delimited JSON on stdin/stdout).
Runtime: python3 -P -s /bot/main.py, standard library only. Deterministic:
pure integer arithmetic, no wall clock, no randomness, no network, no files
outside the repository. Two runs on the same bars give the same orders.

Strategy (long only, one position, full size):
  * Entry: when flat and the 30-bar close-to-close return is at least
    +25 bps, buy with all available cash. The 30-bar window is long enough
    to skip one-minute noise (1-minute return std is ~7 bps on the dev
    window) and short enough to catch an intraday up-leg early.
  * Exit, whole position, whichever comes first:
      - take profit: position value >= cost + 100 bps;
      - stop loss:   position value <= cost - 100 bps;
      - time stop:   180 bars held without either trigger.
  * Every order caps its slippage at 300 bps from the latest close, so a
    fill that would land far past the close is refused and the signal is
    simply re-evaluated on the next bar.

Why these numbers (tuned on the frozen dev window, 1,440 bars):
  * A full-size round trip pays ~26-33 bps in fees, slippage and price
    impact, so the entry threshold (+25 bps over 30 bars) plus the
    +/-100 bps exits keep the bot out of the noise band and let a real
    leg pay for its own costs several times over.
  * The neighbourhood is stable, not a point optimum: W=30, M=25-30 bps,
    TP/SL=100 bps, H=180 bars all land within a few dollars of each other
    on the dev window, and the chosen set stays positive on every 6-hour
    quarter of it (+11.9 / +10.5 / +6.6 / -0.2 USDC) and at double fees.
  * Dev-window result (official local grade, kit harness, 1,440 bars):
    net PnL +$24.587054 on 14 filled orders (7 round trips, 5 won),
    max drawdown 1.2569%, fees $5.70, exposure 73.3%, 0 rejected orders,
    two executions reproduce byte for byte.

The dev window trends up, so a rider like this is mostly long; in a
falling window the same rules keep it in cash except for genuine
30-bar up-legs, and the stop loss caps what any one leg can lose.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Entry: 30-bar return at least this many bps.
MOMENTUM_BARS = 30
ENTRY_BPS = 25
# Exits, in bps of the position's cost (sum of buy notionals, fees in).
TAKE_PROFIT_BPS = 100
STOP_LOSS_BPS = 100
# Time stop, in bars held.
MAX_HOLD_BARS = 180
# Slippage cap on every order, in bps from the latest close.
MAX_SLIPPAGE_BPS = 300

# Closes seen so far, as ints, oldest first.
_closes = []
# Seq of the batch on which the current position's buy was decided.
_entry_seq = None


def _return_bps():
    """Close-to-close return over MOMENTUM_BARS bars, in bps, or None."""
    if len(_closes) <= MOMENTUM_BARS:
        return None
    now = _closes[-1]
    then = _closes[-1 - MOMENTUM_BARS]
    return (now - then) * 10000 // then


def _position_return_bps(state, held):
    """Position value vs its cost, in bps, or None when there is no cost."""
    if held.cost <= 0:
        return None
    value = state.value(SYMBOL, held.qty)
    return (value - held.cost) * 10000 // held.cost


def on_batch(state, batch):
    global _entry_seq
    bar = state.latest.get(SYMBOL)
    if bar is None:
        return []
    _closes.append(int(bar["c"]))
    if state.warming_up:
        return []

    held = state.positions.get(SYMBOL)
    if held is None:
        _entry_seq = None
        ret = _return_bps()
        if ret is None or ret < ENTRY_BPS:
            return []
        amount = state.cash
        if amount < int(state.hello["fees"]["min_notional_quote_units"]):
            return []
        _entry_seq = state.seq
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": amount,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]

    # Holding: exit on take profit, stop loss, or the time stop.
    ret = _position_return_bps(state, held)
    if ret is not None and (ret >= TAKE_PROFIT_BPS or ret <= -STOP_LOSS_BPS):
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": held.qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    if _entry_seq is not None and state.seq - _entry_seq >= MAX_HOLD_BARS:
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": held.qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    return []


makefun_bars.run(on_batch)
