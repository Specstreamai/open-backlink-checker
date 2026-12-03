#!/usr/bin/env python3
"""open-backlink-checker: Domain Authority, backlinks, anchor texts and live badges from the command line.

Powered by the SpecStream Link Graph API (https://specstream.ai/backlinks-api), which scores
223.9 million domains from SpecStream's own web index. Zero dependencies: Python 3.8+ standard library.

    python3 check_authority.py authority stripe.com notion.so
    python3 check_authority.py authority github.com --offline-sample
    python3 check_authority.py backlinks stripe.com --limit 20
    python3 check_authority.py anchors stripe.com
    python3 check_authority.py site-intel stripe.com
    python3 check_authority.py badge stripe.com --format markdown
    python3 check_authority.py bulk --csv domains.csv --out report.csv

Live calls read the key from SPECSTREAM_API_KEY (or --api-key). Get one with $2 of free credit,
no card: https://specstream.ai/workspace
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

__version__ = "1.0.0"

API_BASE = os.environ.get("SPECSTREAM_API_BASE", "https://api.specstream.ai/v1")
BADGE_URL = "https://api.specstream.ai/v1/badge/authority"
SIGNUP_URL = "https://specstream.ai/workspace"
CHECKER_URL = "https://specstream.ai/tools/backlink-checker"
SAMPLE_PATH = Path(__file__).resolve().parent / "sample_top_500.csv"
BULK_BATCH = 100  # one /v1/authority call takes up to 100 domains
USER_AGENT = f"open-backlink-checker/{__version__}"

_DOMAIN_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")


class CheckerError(Exception):
    """A failure worth one clear line on stderr."""


def clean_domain(raw: str) -> str:
    """'https://www.Stripe.com/pricing' -> 'stripe.com'. Raises CheckerError on junk."""
    text = (raw or "").strip().lower()
    if "://" not in text:
        text = "//" + text
    host = urllib.parse.urlsplit(text).hostname or ""
    host = host.strip(".")
    if host.startswith("www."):
        host = host[4:]
    if not _DOMAIN_RE.match(host):
        raise CheckerError(f"not a domain: {raw!r}")
    return host


# Offline sample ---------------------------------------------------------------------------------


def load_sample(path: Path = SAMPLE_PATH) -> dict[str, dict]:
    """The bundled top 500 of the CC BY 4.0 open-web-authority-10k dataset, keyed by domain."""
    rows: dict[str, dict] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["domain"]] = {
                "domain": row["domain"],
                "known": True,
                "domain_authority": float(row["authority_0_100"]),
                "global_rank": int(row["authority_rank"]),
                "authority_raw": int(row["authority_score"]),
                "country": row.get("country") or None,
                "source": "offline-sample",
            }
    return rows


def offline_authority(domains: list[str], sample: dict[str, dict] | None = None) -> list[dict]:
    sample = sample if sample is not None else load_sample()
    out = []
    for d in domains:
        row = sample.get(d)
        out.append(dict(row) if row else {"domain": d, "known": False, "domain_authority": None,
                                          "global_rank": None, "source": "offline-sample"})
    return out


# Live API ---------------------------------------------------------------------------------------


def api_get(path: str, params: dict, api_key: str | None, timeout: float = 30.0) -> dict:
    """GET {API_BASE}{path}?params with the Bearer key; returns the parsed JSON body."""
    if not api_key:
        raise CheckerError(
            "no API key: set SPECSTREAM_API_KEY or pass --api-key "
            f"(free $2 credit, no card: {SIGNUP_URL}), or try --offline-sample"
        )
    url = f"{API_BASE}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        if e.code == 401:
            raise CheckerError(f"401: the API key was refused. New key: {SIGNUP_URL}") from None
        if e.code == 402:
            raise CheckerError(f"402: the balance is used up. Top up at {SIGNUP_URL}") from None
        raise CheckerError(f"HTTP {e.code} on {path}: {detail}") from None
    except urllib.error.URLError as e:
        raise CheckerError(f"network error on {path}: {e.reason}") from None


def _data(body: dict) -> dict:
    return body.get("data", body) if isinstance(body, dict) else {}


def live_authority(domains: list[str], api_key: str | None) -> list[dict]:
    rows: list[dict] = []
    for i in range(0, len(domains), BULK_BATCH):
        chunk = domains[i:i + BULK_BATCH]
        data = _data(api_get("/authority", {"domains": ",".join(chunk)}, api_key))
        found = {r.get("domain"): r for r in data.get("results") or []}
        for d in chunk:
            r = found.get(d) or {"domain": d, "known": False, "domain_authority": None, "global_rank": None}
            rows.append({**r, "source": "live"})
    return rows


def backlinks(target: str, api_key: str | None, limit: int = 50) -> dict:
    return _data(api_get("/backlinks", {"target": target, "limit": limit}, api_key))


def anchors(target: str, api_key: str | None, limit: int = 50) -> dict:
    return _data(api_get("/anchors", {"target": target, "limit": limit}, api_key))


def site_intel(domain: str, api_key: str | None) -> dict:
    return _data(api_get("/site-intel", {"domain": domain}, api_key))


# Badge ------------------------------------------------------------------------------------------


def badge_url(domain: str, style: str | None = None) -> str:
    params = {"domain": clean_domain(domain)}
    if style:
        params["style"] = style
    return f"{BADGE_URL}?{urllib.parse.urlencode(params)}"


def badge_snippet(domain: str, fmt: str = "markdown", style: str | None = None) -> str:
    """A live, keyless SpecStream DA badge for a README or a web page."""
    img = badge_url(domain, style)
    link = f"{CHECKER_URL}?domain={urllib.parse.quote(clean_domain(domain))}"
    if fmt == "markdown":
        return f"[![SpecStream DA]({img})]({link})"
    if fmt == "html":
        return f'<a href="{link}"><img src="{img}" alt="SpecStream DA"></a>'
    if fmt == "rst":
        return f".. image:: {img}\n   :target: {link}\n   :alt: SpecStream DA"
    if fmt == "url":
        return img
    raise CheckerError(f"unknown badge format: {fmt}")


# Bulk -------------------------------------------------------------------------------------------

REPORT_FIELDS = ["domain", "known", "domain_authority", "global_rank", "referring_domains", "source"]


def read_domains_csv(path: str) -> list[str]:
    """Domains from a CSV: the 'domain' (or 'url', 'website') column, else the first column."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        return []
    head = [h.strip().lower() for h in rows[0]]
    col = next((head.index(n) for n in ("domain", "url", "website", "site") if n in head), None)
    body = rows[1:] if col is not None else rows
    col = col or 0
    seen: dict[str, None] = {}
    for row in body:
        if len(row) > col and row[col].strip():
            try:
                seen.setdefault(clean_domain(row[col]), None)
            except CheckerError:
                print(f"skipped: {row[col]!r}", file=sys.stderr)
    return list(seen)


def write_report(rows: list[dict], out: str) -> None:
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REPORT_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in REPORT_FIELDS})


# Output -----------------------------------------------------------------------------------------


def format_table(rows: list[dict]) -> str:
    lines = [f"{'domain':<32} {'DA':>6} {'rank':>12}  source"]
    for r in rows:
        da = r.get("domain_authority")
        rank = r.get("global_rank")
        lines.append(
            f"{r['domain']:<32} {('%.1f' % da) if isinstance(da, (int, float)) and r.get('known') else '-':>6} "
            f"{('#{:,}'.format(rank)) if rank else '-':>12}  {r.get('source', '')}"
        )
    return "\n".join(lines)


def _emit(obj, as_json: bool) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False) if as_json or not isinstance(obj, list) else format_table(obj))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="check_authority", description="Bulk Domain Authority, backlinks, "
                                "anchor texts and live badges, powered by the SpecStream Link Graph API.")
    p.add_argument("--version", action="version", version=__version__)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--api-key", default=os.environ.get("SPECSTREAM_API_KEY"))
    common.add_argument("--json", action="store_true", help="print raw JSON")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("authority", parents=[common], help="Domain Authority (0 to 100) and global rank")
    a.add_argument("domains", nargs="+")
    a.add_argument("--offline-sample", action="store_true", help="use the bundled top 500, no key")

    for name, text in (("backlinks", "referring domains"), ("anchors", "anchor texts")):
        s = sub.add_parser(name, parents=[common], help=text)
        s.add_argument("target")
        s.add_argument("--limit", type=int, default=50)

    si = sub.add_parser("site-intel", parents=[common], help="full site profile")
    si.add_argument("domain")

    b = sub.add_parser("badge", help="live SVG authority badge snippet (free, no key)")
    b.add_argument("domain")
    b.add_argument("--format", choices=["markdown", "html", "rst", "url"], default="markdown")
    b.add_argument("--style", help="badge shape, e.g. flat or for-the-badge")

    k = sub.add_parser("bulk", parents=[common], help="CSV of domains in, authority report CSV out")
    k.add_argument("--csv", required=True, dest="csv_in")
    k.add_argument("--out", default="report.csv")
    k.add_argument("--offline-sample", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "authority":
            domains = list(dict.fromkeys(clean_domain(d) for d in args.domains))
            rows = offline_authority(domains) if args.offline_sample else live_authority(domains, args.api_key)
            _emit(rows, args.json)
        elif args.cmd == "backlinks":
            _emit(backlinks(clean_domain(args.target), args.api_key, args.limit), True)
        elif args.cmd == "anchors":
            _emit(anchors(clean_domain(args.target), args.api_key, args.limit), True)
        elif args.cmd == "site-intel":
            _emit(site_intel(clean_domain(args.domain), args.api_key), True)
        elif args.cmd == "badge":
            print(badge_snippet(args.domain, args.format, args.style))
        elif args.cmd == "bulk":
            domains = read_domains_csv(args.csv_in)
            rows = offline_authority(domains) if args.offline_sample else live_authority(domains, args.api_key)
            write_report(rows, args.out)
            known = sum(1 for r in rows if r.get("known"))
            print(f"{len(rows)} domains, {known} scored -> {args.out}")
    except CheckerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
