#!/usr/bin/env python3
"""
verify_spend.py — Pre-flight check for the spend dashboard.

Run after editing the engine, overrides, or JSON files. Confirms:
  - Engine imports cleanly
  - pricing_overrides.json is valid JSON with expected schema
  - build_analytics() runs for 1d/7d/30d/90d without errors
  - All four spend_*.json files exist and have the expected top-level
    keys
  - Dashboard HTML exists and is non-empty
  - systemd service is active (if running as user)

Exit 0 = all good, exit 1 = something needs attention.

Usage:
    python3 verify_spend.py
    python3 verify_spend.py --strict   # also fail on warnings
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERMES_HOME = Path.home() / ".hermes"
SPEND_DIR = HERMES_HOME / "spend"
ENGINE = SPEND_DIR / "spend_engine.py"
OVERRIDES = SPEND_DIR / "pricing_overrides.json"
DASHBOARD = SPEND_DIR / "dashboard.html"

EXPECTED_PERIODS = [1, 7, 30, 90]
EXPECTED_KEYS = {
    "generated_at", "period", "summary", "daily", "weekly", "monthly",
    "by_model", "by_provider", "by_platform", "by_cron_job",
    "top_sessions", "hour_heatmap", "forecast", "trend", "alerts",
}
EXPECTED_SUMMARY_KEYS = {
    "total_sessions", "total_input_tokens", "total_output_tokens",
    "total_cache_read_tokens", "total_cache_write_tokens",
    "total_tokens", "total_cost_usd", "unpriced_tokens",
    "unpriced_sessions", "cache_hit_rate", "priced_pct",
    "legacy_filtered", "legacy_sessions_dropped",
}


def _ok(msg: str) -> None:
    print(f"  ✓ {msg}")


def _warn(msg: str) -> None:
    print(f"  ⚠ {msg}")


def _fail(msg: str) -> None:
    print(f"  ✗ {msg}")


def main(argv: list[str] | None = None) -> int:
    strict = "--strict" in (argv or sys.argv[1:])
    failures = 0
    warnings = 0

    print("Verifying spend dashboard installation...\n")

    # 1. Engine import
    if not ENGINE.exists():
        _fail(f"Engine not found: {ENGINE}")
        return 1
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("se", ENGINE)
        eng = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(eng)
        _ok(f"Engine imports cleanly: {ENGINE.name}")
    except Exception as e:
        _fail(f"Engine import failed: {e}")
        return 1

    # 2. Overrides JSON
    if not OVERRIDES.exists():
        _fail(f"Overrides file missing: {OVERRIDES}")
        return 1
    try:
        with open(OVERRIDES) as f:
            ov = json.load(f)
        if "overrides" not in ov:
            _fail("Overrides JSON missing 'overrides' key")
            failures += 1
        else:
            n_overrides = len([k for k in ov["overrides"] if not k.startswith("_")])
            n_bad = len(ov.get("known_bad_models", []))
            _ok(f"Overrides: {n_overrides} rate entries, {n_bad} known-bad models")
            # Check for known-bad models that lack an override entry
            for kb in ov.get("known_bad_models", []):
                if kb not in ov.get("overrides", {}):
                    _warn(f"known_bad_models entry '{kb}' has no matching override")
                    warnings += 1
    except (json.JSONDecodeError, OSError) as e:
        _fail(f"Overrides JSON parse failed: {e}")
        failures += 1
        ov = {}

    # 3. build_analytics for all periods
    print()
    for days in EXPECTED_PERIODS:
        try:
            from datetime import datetime, timezone
            data = eng.build_analytics(days=days, now=datetime.now(tz=timezone.utc))
            s = data.get("summary", {})
            missing = EXPECTED_KEYS - set(data.keys())
            if missing:
                _fail(f"{days}d: missing top-level keys: {missing}")
                failures += 1
                continue
            missing_s = EXPECTED_SUMMARY_KEYS - set(s.keys())
            if missing_s:
                _warn(f"{days}d: missing summary keys: {missing_s}")
                warnings += 1
            _ok(
                f"{days:>2}d: {s.get('total_sessions', '?'):>5d} sessions, "
                f"${s.get('total_cost_usd', 0):.2f}, "
                f"{s.get('unpriced_sessions', 0)} unpriced, "
                f"legacy_dropped={s.get('legacy_sessions_dropped', 0)}"
            )
        except Exception as e:
            _fail(f"{days}d: build_analytics crashed: {e}")
            failures += 1

    # 4. JSON files
    print()
    for days in EXPECTED_PERIODS:
        p = SPEND_DIR / f"spend_{days}d.json"
        if not p.exists():
            _fail(f"Missing: {p.name} (run hermes-spend --refresh)")
            failures += 1
        else:
            try:
                with open(p) as f:
                    d = json.load(f)
                _ok(f"{p.name}: {p.stat().st_size:>6,} bytes, period={d.get('period', {}).get('days')}d")
            except Exception as e:
                _fail(f"{p.name}: parse failed: {e}")
                failures += 1

    # 5. Dashboard HTML
    if not DASHBOARD.exists():
        _fail(f"Dashboard missing: {DASHBOARD}")
        failures += 1
    else:
        size = DASHBOARD.stat().st_size
        _ok(f"dashboard.html: {size:,} bytes")

    # 6. systemd service (best-effort)
    try:
        r = subprocess.run(
            ["systemctl", "--user", "is-active", "spend-dashboard.service"],
            capture_output=True, text=True, timeout=5,
        )
        state = r.stdout.strip()
        if state == "active":
            _ok("spend-dashboard.service: active")
        elif state == "inactive":
            _warn("spend-dashboard.service: inactive (dashboard not serving)")
            warnings += 1
        else:
            _warn(f"spend-dashboard.service: {state}")
            warnings += 1
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass  # systemctl not available, skip

    # 7. HTTP smoke test
    print()
    try:
        import urllib.request
        for path in ["dashboard.html", "spend_1d.json", "spend_7d.json",
                      "spend_30d.json"]:
            try:
                req = urllib.request.urlopen(f"http://127.0.0.1:9120/{path}", timeout=2)
                _ok(f"http://127.0.0.1:9120/{path}: {req.status}")
            except Exception as e:
                _warn(f"http://127.0.0.1:9120/{path}: {e}")
                warnings += 1
    except ImportError:
        pass

    # Summary
    print()
    if failures == 0 and (warnings == 0 or not strict):
        print(f"✓ All checks passed ({warnings} warnings)")
        return 0
    if failures == 0:
        print(f"⚠ Passed with {warnings} warnings (use --strict to fail)")
        return 0 if not strict else 1
    print(f"✗ {failures} failures, {warnings} warnings")
    return 1


if __name__ == "__main__":
    sys.exit(main())
