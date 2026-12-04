# Lab journal (newest first)

Each run adds a dated entry: what it did, what it found, what it changed, what the next run should look at.

## 2026-12-04 (setup, in chat with C)
- Round 1: 222 versions of 9 strategy types on SPY/QQQ. Only RSI-2 dip buying held up on unseen data
  (all versions profitable on SPY, QQQ, IWM, DIA, 2024-2026). First-hour breakout: weak pass. Video retest setup: failed.
- Options model: plain calls lose on RSI-2 dips (option prices deflate after the bounce); put credit spreads best.
- Sizing study: trading costs are per contract, so $1 spreads lose most of the edge; $5 spreads keep it.
- Test round trip on Alpaca paper: -$22 on a $1 SPY put spread. Mid-price limits did not fill; fills came near the natural price.
- Fixed: rsi2 state flags missed same-day entries/exits (verified on 380 replayed days).
- Live from today: A Small ($1, $2k), B Loose ($5, $5k), C Big ($5, $5k). See README.
- Next: re-test RSI-2 put spreads with REAL historical option prices (Alpaca option bars since Feb 2024) instead of the model.
