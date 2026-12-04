"""Phone alerts (ntfy) and GitHub job summaries.

Phone alerts: install the free ntfy app, subscribe to a private topic name, and save that
name as the GitHub repo secret NTFY_TOPIC. No topic set = alerts are skipped (never an error).
"""
import os

import requests


def push(title, message, priority="default", tags=None):
    """Send a phone notification. Returns True if sent."""
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print(f"[ntfy skipped: no NTFY_TOPIC] {title}")
        return False
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    headers = {"Title": title.encode("ascii", "replace").decode(), "Priority": priority}
    if tags:
        headers["Tags"] = ",".join(tags)
    try:
        r = requests.post(f"{server}/{topic}", data=message.encode("utf-8"), headers=headers, timeout=15)
        r.raise_for_status()
        return True
    except requests.RequestException as e:
        print(f"[ntfy failed: {type(e).__name__}] {title}")
        return False


def summary(markdown):
    """Print, and add to the GitHub Actions run page when running there."""
    print(markdown)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a") as f:
            f.write(markdown + "\n\n")
