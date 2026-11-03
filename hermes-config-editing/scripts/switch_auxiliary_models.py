#!/usr/bin/env python3
"""Surgically switch provider/model/base_url/api_key on a config section's
sub-blocks in ~/.hermes/config.yaml WITHOUT a YAML round-trip (round-trips
re-flow long quoted scalars like the persona system_prompt and re-indent
lists, producing huge noisy diffs and risking subtle corruption).

Line-based edit scoped by indentation:
  section header  : '<section>:'        at column 0
  sub-block header: '  <name>:'         at 2 spaces
  field lines     : '    <field>: ...'  at 4 spaces

Usage:
  python3 switch_auxiliary_models.py --provider deepseek --model deepseek-v4-flash \
      --api-key-env DEEPSEEK_API_KEY --skip vision
  python3 switch_auxiliary_models.py --provider openrouter --model google/gemini-3.5-flash-lite

Behavior:
  * Backs up config to config.yaml.bak (one copy, overwritten).
  * Sets provider/model on every sub-block except --skip names.
  * Sets base_url to '' (provider default) unless --base-url given.
  * api_key: with --api-key-env, reads the LITERAL value from ~/.hermes/.env
    and writes it into each sub-block. Otherwise api_key is left UNCHANGED and
    a warning is printed. Do NOT clear api_key expecting env fallthrough: the
    auxiliary router does not fall through to .env (unlike the main model) and
    errors with "No LLM provider configured". An old-provider key left in place
    while switching provider yields 401s instead.
  * Prints a per-block change list; finish with:
    diff ~/.hermes/config.yaml.bak ~/.hermes/config.yaml
"""
import argparse
import os
import re
import shutil
import sys

CONFIG = os.path.expanduser("~/.hermes/config.yaml")
ENV = os.path.expanduser("~/.hermes/.env")


def read_env_key(name):
    """Read KEY=value from .env without echoing it (scrubber-safe: no literal
    env var name construction tricks needed, we only match the prefix)."""
    if not os.path.exists(ENV):
        return None
    for line in open(ENV):
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--section", default="auxiliary")
    ap.add_argument("--provider", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--skip", default="vision",
                    help="comma-separated sub-block names to leave untouched")
    ap.add_argument("--api-key-env", default=None,
                    help="env var name in .env whose literal value becomes api_key")
    ap.add_argument("--clear-api-key", action="store_true",
                    help="set api_key to '' (NOTE: auxiliary router does NOT "
                         "fall through to env vars)")
    args = ap.parse_args()

    skip = {s.strip() for s in args.skip.split(",") if s.strip()}

    with open(CONFIG) as f:
        lines = f.readlines()

    start = end = None
    for i, line in enumerate(lines):
        if line.rstrip("\n") == f"{args.section}:":  # section header (col 0)
            start = i
        elif start is not None and i > start:
            s = line.rstrip("\n")
            if s and not line[0].isspace() and s.endswith(":"):  # next top-level key
                end = i
                break
    if start is None or end is None:
        sys.exit(f"section '{args.section}' not found (start={start}, end={end})")

    key = read_env_key(args.api_key_env) if args.api_key_env else None
    if args.api_key_env and not key:
        sys.exit(f"--api-key-env {args.api_key_env}: key not found in {ENV}")

    sub_re = re.compile(r"^  ([A-Za-z_][A-Za-z0-9_]*):\s*$")
    current = None
    changed = {}
    for i in range(start, end):
        line = lines[i]
        m = sub_re.match(line)
        if m:
            current = m.group(1)
            continue
        if current is None or current in skip:
            continue
        if line.startswith("    provider: "):
            lines[i] = f"    provider: {args.provider}\n"
            changed.setdefault(current, []).append("provider")
        elif line.startswith("    model: "):
            lines[i] = f"    model: {args.model}\n"
            changed.setdefault(current, []).append("model")
        elif line.startswith("    base_url: "):
            lines[i] = f"    base_url: '{args.base_url}'\n"
            changed.setdefault(current, []).append("base_url")
        elif line.startswith("    api_key: "):
            if key is not None:
                lines[i] = f"    api_key: {key}\n"
                changed.setdefault(current, []).append("api_key")
            elif args.clear_api_key:
                lines[i] = "    api_key: ''\n"
                changed.setdefault(current, []).append("api_key")

    if not changed:
        print("No changes made.")
        return

    shutil.copy2(CONFIG, CONFIG + ".bak")
    with open(CONFIG, "w") as f:
        f.writelines(lines)

    for k, v in sorted(changed.items()):
        print(f"{k} -> {','.join(v)}")
    print(f"TOTAL: {len(changed)} blocks changed.")
    print(f"Verify: diff {CONFIG}.bak {CONFIG}")
    if key is None and not args.clear_api_key:
        print("WARNING: api_key left unchanged. If it belonged to the old "
              "provider, re-run with --api-key-env (e.g. DEEPSEEK_API_KEY) — "
              "the auxiliary router does NOT fall through to .env.")
    elif args.clear_api_key:
        print("WARNING: api_key cleared to ''. The auxiliary router does NOT "
              "fall through to .env — expect 'No LLM provider configured' "
              "unless the provider resolves its own default key.")


if __name__ == "__main__":
    main()
