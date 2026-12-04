# Audit log (newest first)

Format: date | severity (high/medium/low) | what was wrong | evidence | status (open/fixed) | fix.

2026-12-04 | low | trader report "Max risk" showed risk at the limit price, not the fill ($422/$406 vs $410/$399) | runs/2026-12-04-trader.md vs ledger | fixed | report uses the fill price (ledger was already right)

2026-12-04 | high | rsi2 state flags never fired for same-day entries/exits | replay of 380 days | fixed | entry/exit flags read from the rule path
2026-12-04 | medium | replace_order_by_id drops the strategy tag | test order | fixed | jobs pass client_order_id + "-r1"
2026-12-04 | medium | paper fills at mid never happen | test trade | fixed | close check steps price toward natural
