#!/usr/bin/env python3
"""Daily verification for Free AI Radar.

Validates the data/tools.json schema (required fields, known
categories, ISO dates, https URLs, no duplicate names/URLs), checks
every tool URL is alive, and flags offers that are expired or
expiring within 14 days. Read-only: it never edits data/tools.json;
it prints a report (and optionally writes report.md) so a human can
delist or update entries.

Usage:
    python3 scripts/verify.py [--write-report] [--skip-links]
                              [--today YYYY-MM-DD]
Exit code 1 if the schema is invalid, any link is dead, or any offer
has already expired. Stale data (not updated in 45+ days) and unknown
extra fields are warnings only and do not change the exit code.
"""
import argparse
import json
import sys
import urllib.request
import urllib.error
import urllib.parse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "tools.json"

STRING_FIELDS = ("name", "category", "quota", "quota_zh",
                 "claim", "claim_zh", "url")
KNOWN_FIELDS = set(STRING_FIELDS) | {"no_card", "expiry"}
STALE_AFTER_DAYS = 45
EXPIRING_SOON_DAYS = 14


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
        if e.code in (403, 405, 501):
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
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, type(e).__name__


def _normalized_url(url: str) -> str:
    """Canonical form for duplicate detection.

    Exact-string comparison misses the same site listed twice as
    e.g. https://Example.com and https://example.com:443/ .
    """
    parsed = urllib.parse.urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    port = parsed.port
    netloc = host if port in (None, 443) else f"{host}:{port}"
    path = parsed.path.rstrip("/") or "/"
    query = f"?{parsed.query}" if parsed.query else ""
    return f"https://{netloc}{path}{query}"


def _parse_date(value) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def validate_data(data, today: date) -> tuple[list[str], list[str]]:
    """Return (problems, warnings) for the parsed tools.json content.

    Pure and offline so it can be unit-tested; link liveness and
    expiry-vs-today are checked separately in main().
    """
    problems: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return ["top level must be a JSON object"], warnings

    updated = _parse_date(data.get("updated"))
    if updated is None:
        problems.append("top-level 'updated' must be an ISO date (YYYY-MM-DD)")
    elif updated > today:
        warnings.append(f"top-level 'updated' {updated} is in the future")
    elif (today - updated).days > STALE_AFTER_DAYS:
        warnings.append(
            f"data last updated {updated} ({(today - updated).days}d ago) "
            f"— quotas may be stale")

    categories = data.get("categories")
    category_ids: set[str] = set()
    if not isinstance(categories, list) or not categories:
        problems.append("'categories' must be a non-empty list")
        categories = []
    for i, cat in enumerate(categories):
        if not isinstance(cat, dict) or any(
                not isinstance(cat.get(k), str) or not cat[k].strip()
                for k in ("id", "en", "zh")):
            problems.append(f"categories[{i}] needs non-empty id/en/zh strings")
            continue
        if cat["id"] in category_ids:
            problems.append(f"duplicate category id: {cat['id']}")
        category_ids.add(cat["id"])

    tools = data.get("tools")
    if not isinstance(tools, list) or not tools:
        problems.append("'tools' must be a non-empty list")
        return problems, warnings

    seen_names: dict[str, int] = {}
    seen_urls: dict[str, int] = {}
    for i, tool in enumerate(tools):
        if not isinstance(tool, dict):
            problems.append(f"tools[{i}] must be an object")
            continue
        label = tool.get("name") if isinstance(tool.get("name"), str) \
            and tool["name"].strip() else f"tools[{i}]"
        for field in STRING_FIELDS:
            if not isinstance(tool.get(field), str) or not tool[field].strip():
                problems.append(f"{label}: '{field}' must be a non-empty string")
        if not isinstance(tool.get("no_card"), bool):
            problems.append(f"{label}: 'no_card' must be true or false")
        expiry = tool.get("expiry")
        if expiry is not None and _parse_date(expiry) is None:
            problems.append(
                f"{label}: 'expiry' must be null or an ISO date, got {expiry!r}")
        category = tool.get("category")
        if isinstance(category, str) and category_ids \
                and category not in category_ids:
            problems.append(f"{label}: unknown category {category!r}")
        url = tool.get("url")
        if isinstance(url, str) and url.strip():
            parsed = urllib.parse.urlparse(url)
            if parsed.scheme != "https" or not parsed.hostname:
                problems.append(f"{label}: 'url' must be an https URL, got {url!r}")
            elif parsed.username or parsed.password:
                # Credentials in a public listing are never intended.
                problems.append(f"{label}: 'url' must not embed credentials")
            elif any(ch.isspace() for ch in url.strip()):
                problems.append(f"{label}: 'url' must not contain whitespace")
            else:
                try:
                    key = _normalized_url(url)
                except ValueError:  # e.g. out-of-range port
                    problems.append(f"{label}: 'url' is malformed, got {url!r}")
                else:
                    if key in seen_urls:
                        problems.append(
                            f"{label}: duplicate url also used by "
                            f"tools[{seen_urls[key]}]")
                    seen_urls.setdefault(key, i)
        name = tool.get("name")
        if isinstance(name, str) and name.strip():
            key = name.strip().lower()
            if key in seen_names:
                problems.append(f"{label}: duplicate name also used by "
                                f"tools[{seen_names[key]}]")
            seen_names.setdefault(key, i)
        extra = sorted(set(tool) - KNOWN_FIELDS)
        if extra:
            warnings.append(f"{label}: unknown field(s) {', '.join(extra)} "
                            f"(typo? the site ignores them)")
    return problems, warnings


def expiry_note(expiry: str | None, today: date) -> tuple[str | None, bool]:
    """(note, is_problem) for one offer's expiry date."""
    if not expiry:
        return None, False
    parsed = _parse_date(expiry)
    if parsed is None:
        return None, False  # already reported by validate_data
    days = (parsed - today).days
    if days < 0:
        return f"EXPIRED {expiry} ({-days}d ago) — delist or update", True
    if days <= EXPIRING_SOON_DAYS:
        return f"expiring in {days}d ({expiry})", False
    return None, False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-report", action="store_true",
                    help="also write report.md in the repo root")
    ap.add_argument("--skip-links", action="store_true",
                    help="only check schema and expiry dates (offline)")
    ap.add_argument("--today", metavar="YYYY-MM-DD",
                    help="pretend today is this date (for testing)")
    args = ap.parse_args(argv)

    today = date.today()
    if args.today:
        parsed_today = _parse_date(args.today)
        if parsed_today is None:
            ap.error(f"--today must be an ISO date, got {args.today!r}")
        today = parsed_today

    lines = [f"# Free AI Radar verification — {today.isoformat()}", ""]
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        lines += [f"DATA UNREADABLE: {type(e).__name__}: {e}", "",
                  "Tools: 0 · Problems: 1"]
        print("\n".join(lines))
        return 1

    schema_problems, warnings = validate_data(data, today)
    problems = len(schema_problems)
    for problem in schema_problems:
        lines.append(f"- SCHEMA: {problem}")
    for warning in warnings:
        lines.append(f"- WARNING: {warning}")
    if schema_problems or warnings:
        lines.append("")

    tools = data.get("tools") if isinstance(data, dict) else None
    tools = tools if isinstance(tools, list) else []
    for tool in tools:
        if not isinstance(tool, dict):
            continue  # already reported by validate_data
        name = tool.get("name") or "(unnamed)"
        notes = []
        note, is_problem = expiry_note(tool.get("expiry"), today)
        if note:
            notes.append(note)
            problems += is_problem
        url = tool.get("url")
        if not args.skip_links and isinstance(url, str) and url.strip():
            alive, info = check_url(url)
            if not alive:
                notes.append(f"LINK DEAD ({info}) {url}")
                problems += 1
        status = "; ".join(notes) if notes else "ok"
        lines.append(f"- {name}: {status}")

    lines += ["", f"Tools: {len(tools)} · Problems: {problems}"]
    report = "\n".join(lines)
    print(report)
    if args.write_report:
        (ROOT / "report.md").write_text(report + "\n", encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
