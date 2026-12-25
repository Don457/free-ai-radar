#!/usr/bin/env python3
"""Daily verification for Free AI Radar.

Checks every tool URL is alive and flags offers that are expired or
expiring within 14 days. Read-only: it never edits data/tools.json;
it prints a report (and optionally writes report.md) so a human can
delist or update entries.

Usage:
    python3 scripts/verify.py [--write-report]
Exit code 1 if any link is dead or any offer already expired.
"""
import argparse
import json
import sys
import urllib.request
import urllib.error
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "tools.json"


def check_url(url: str) -> tuple[bool, str]:
    req = urllib.request.Request(
        url, method="HEAD",
        headers={"User-Agent": "free-ai-radar-verify/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status < 400, str(resp.status)
    except urllib.error.HTTPError as e:
        # Some sites reject HEAD; retry with GET before declaring dead.
        if e.code in (403, 405):
            return check_url_get(url)
        return False, f"HTTP {e.code}"
    except Exception as e:  # DNS, TLS, timeout...
        return False, type(e).__name__


def check_url_get(url: str) -> tuple[bool, str]:
    req = urllib.request.Request(
        url, headers={"User-Agent": "free-ai-radar-verify/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read(1024)
            return resp.status < 400, str(resp.status)
    except Exception as e:
        return False, type(e).__name__


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-report", action="store_true",
                    help="also write report.md in the repo root")
    ap.add_argument("--skip-links", action="store_true",
                    help="only check expiry dates (offline)")
    args = ap.parse_args()

    data = json.loads(DATA.read_text(encoding="utf-8"))
    today = date.today()
    lines = [f"# Free AI Radar verification — {today.isoformat()}", ""]
    problems = 0

    for tool in data["tools"]:
        name, url, expiry = tool["name"], tool["url"], tool.get("expiry")
        notes = []
        if expiry:
            days = (date.fromisoformat(expiry) - today).days
            if days < 0:
                notes.append(f"EXPIRED {expiry} ({-days}d ago) — delist or update")
                problems += 1
            elif days <= 14:
                notes.append(f"expiring in {days}d ({expiry})")
        if not args.skip_links:
            alive, info = check_url(url)
            if not alive:
                notes.append(f"LINK DEAD ({info}) {url}")
                problems += 1
        status = "; ".join(notes) if notes else "ok"
        lines.append(f"- {name}: {status}")

    lines += ["", f"Tools: {len(data['tools'])} · Problems: {problems}"]
    report = "\n".join(lines)
    print(report)
    if args.write_report:
        (ROOT / "report.md").write_text(report + "\n", encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
