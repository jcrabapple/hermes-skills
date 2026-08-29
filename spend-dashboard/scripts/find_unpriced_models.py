#!/usr/bin/env python3
"""
find_unpriced_models.py — Scan state.db for models with no usable pricing.

A model is "unpriced" if EITHER:
  - Stored cost is 0 across all its sessions (pricing engine never
    returned a rate), AND there's no override in pricing_overrides.json
  - Stored cost-per-million is wildly out-of-band for the model's
    expected class (see references/pricing-rates.md)

Prints a sorted table by token volume so you know which models to add
to pricing_overrides.json next. Designed to be run after upgrading
Hermes or after a new model appears in the wild.

Usage:
    python3 scripts/find_unpriced_models.py
    python3 scripts/find_unpriced_models.py --days 30
    python3 scripts/find_unpriced_models.py --min-sessions 5
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

HERMES_HOME = Path.home() / ".hermes"
STATE_DB = HERMES_HOME / "state.db"
OVERRIDES_PATH = HERMES_HOME / "spend" / "pricing_overrides.json"


def load_known_models() -> set[str]:
    """Model names that already have either an override or are in
    known_bad_models. Returned as exact-match strings."""
    if not OVERRIDES_PATH.exists():
        return set()
    try:
        with open(OVERRIDES_PATH) as f:
            data = json.load(f)
        return (set(data.get("overrides", {}).keys())
                | set(data.get("known_bad_models", [])))
    except (json.JSONDecodeError, OSError):
        return set()


def scan(days: int, min_sessions: int) -> list[dict]:
    """Query state.db for per-model cost stats. Returns list of dicts
    sorted by total tokens descending."""
    con = sqlite3.connect(f"file:{STATE_DB}?mode=ro", uri=True, timeout=10)
    cur = con.execute(
        """
        SELECT model,
               COUNT(*) AS sessions,
               SUM(COALESCE(input_tokens, 0)
                   + COALESCE(output_tokens, 0)
                   + COALESCE(cache_read_tokens, 0)
                   + COALESCE(cache_write_tokens, 0)) AS tok,
               SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) AS stored_cost,
               SUM(CASE WHEN COALESCE(actual_cost_usd, estimated_cost_usd) > 0
                        THEN 1 ELSE 0 END) AS priced_sessions,
               SUM(CASE WHEN COALESCE(actual_cost_usd, estimated_cost_usd) = 0
                        THEN 1 ELSE 0 END) AS zero_sessions
        FROM sessions
        WHERE started_at > strftime('%s', 'now', ?) AND model != ''
        GROUP BY model
        HAVING sessions >= ?
        ORDER BY tok DESC
        """,
        (f"-{days} days", min_sessions),
    )
    rows = []
    for model, sess, tok, stored, priced, zeros in cur.fetchall():
        tok = tok or 0
        stored = stored or 0.0
        per_m = stored * 1e6 / tok if tok else 0.0
        rows.append({
            "model": model,
            "sessions": sess,
            "tokens": tok,
            "stored_cost": stored,
            "stored_per_m": per_m,
            "priced_sessions": priced,
            "zero_sessions": zeros,
            "priced_pct": 100 * priced / sess if sess else 0.0,
        })
    con.close()
    return rows


def classify(row: dict, known: set[str]) -> str:
    """Return a one-letter status code for the model."""
    if row["model"] in known:
        return "ok"
    if row["stored_per_m"] == 0 and row["zero_sessions"] > 0:
        return "U"  # unpriced, needs override
    if row["stored_per_m"] > 50:
        return "H"  # suspiciously high — likely bad burst
    if row["stored_per_m"] < 0.01 and row["stored_cost"] > 0:
        return "L"  # suspiciously low — could be a free tier or a bad rate
    return "?"


def fmt_int(x: int) -> str:
    if abs(x) < 1000:
        return str(x)
    if abs(x) < 1_000_000:
        return f"{x/1000:.1f}k"
    return f"{x/1_000_000:.2f}M"


def fmt_money(x: float) -> str:
    if abs(x) < 1:
        return f"${x:.4f}"
    return f"${x:,.2f}"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[1].strip())
    p.add_argument("--days", type=int, default=30,
                   help="scan window in days (default 30)")
    p.add_argument("--min-sessions", type=int, default=3,
                   help="ignore models with fewer than N sessions (default 3)")
    p.add_argument("--unpriced-only", action="store_true",
                   help="only show models with 0% priced sessions")
    args = p.parse_args()

    known = load_known_models()
    rows = scan(args.days, args.min_sessions)

    if args.unpriced_only:
        rows = [r for r in rows if r["priced_pct"] < 10]

    print(f"\n  Model cost scan — last {args.days}d, {len(rows)} models with ≥{args.min_sessions} sessions")
    print(f"  Overrides known: {len(known)} model(s) in pricing_overrides.json")
    print()
    print(f"  {'STATUS':<7s} {'MODEL':<45s} {'SESS':>6s} {'TOKENS':>12s} "
          f"{'STORED $':>10s} {'$/M':>8s} {'PRICED':>7s}")
    print(f"  {'─'*7} {'─'*45} {'─'*6} {'─'*12} {'─'*10} {'─'*8} {'─'*7}")

    issues = 0
    for r in rows:
        status = classify(r, known)
        flag = {"U": "❌ UNPRICED", "H": "⚠ HIGH $/M",
                 "L": "⚠ LOW $/M", "?": "?  check", "ok": "ok"}.get(status, "?")
        print(f"  {flag:<7s} {r['model'][:45]:<45s} {r['sessions']:>6d} "
              f"{fmt_int(r['tokens']):>12s} {fmt_money(r['stored_cost']):>10s} "
              f"${r['stored_per_m']:>7.4f} {r['priced_pct']:>6.0f}%")
        if status in ("U", "H", "L"):
            issues += 1

    print()
    if issues:
        print(f"  ⚠ {issues} model(s) need attention. Add to pricing_overrides.json:")
        print("    ~/.hermes/spend/pricing_overrides.json → overrides.<model> = {input, output}")
        print("    Use https://openrouter.ai/<provider>/<model> for current rates.")
        print("    See references/pricing-rates.md for known rates.")
    else:
        print("  ✓ No unpriced or out-of-band models detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
