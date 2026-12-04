# Alerts from the scripts (newest first)

Written by lab/checks.py after every trader run that finds a problem. The AI watchdog reads
this file: it fixes bugs (and logs them in AUDIT_LOG.md), and asks C about anything else.
Severity: high = money or rules at risk; medium = records wrong or a step failed; low = note.
