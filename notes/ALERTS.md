# Alerts from the scripts (newest first)

Written by lab/checks.py after every trader run that finds a problem. The AI watchdog reads
this file: it fixes bugs (and logs them in AUDIT_LOG.md), and asks C about anything else.
Severity: high = money or rules at risk; medium = records wrong or a step failed; low = note.

## 2026-12-30 12:30 PT | trader live | 1 problem (worst: medium) | status: noted (no fill at natural, rules followed; B filled the same spread at 0.73 minutes earlier; auditor Dec 30, see AUDIT_LOG)

- [medium] wdip-SPY-20261230-open: no fill after all price steps; canceled (last limit -0.85)

## 2026-12-11 12:22 PT | trader live | 2 problems (worst: high) | status: SPY fixed (picker now skips an expiration whose legs cross another strategy's position), DIA noted (holiday strikes, rule) (auditor Dec 11, see AUDIT_LOG)

- [high] wdip-SPY-20261211-open: order rejected (POST /v2/orders: HTTP 422 {"code":42210000,"message":"position intent mismatch, inferred: buy_to_close, specified: buy_to_open"})
- [medium] D DIA: entry signal but no contracts picked (no 477 strike for 2026-12-24)

## 2026-12-09 12:27 PT | trader live | 2 problems (worst: high) | status: fixed (B SPY closed by the 12:38 backup at 12:42 PT; exits now retry at natural, auditor Dec 9, see AUDIT_LOG)

- [high] B lps SPY: rules say close (exit signal or no rule position) but it is still open
- [medium] lps-SPY-20261209-close: no fill after all price steps; canceled (last limit +1.70)

## 2026-12-07 12:28 PT | trader live | 2 problems (worst: medium) | status: IWM fixed, DIA noted (auditor Dec 7, see AUDIT_LOG)

- [medium] D IWM: entry signal but no contracts picked (no 262 strike for 2026-12-21)
- [medium] wdip-DIA-20261207-open: no fill after all price steps; canceled (last limit -0.71)
