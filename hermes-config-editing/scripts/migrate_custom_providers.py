#!/usr/bin/env python3
"""Migrate legacy custom_providers -> providers: (keep NanoGPT + Crusoe Cloud, drop the rest).

Surgical text edit (no YAML round-trip of the whole file):
  * delete the top-level `custom_providers:` block,
  * insert providers.nanogpt / providers.crusoe-cloud under the existing `providers:` map,
    with key_env instead of inline api_key (NANOGPT_API_KEY already in .env; CRUSOE_API_KEY appended),
Usage: migrate_custom_providers.py <hermes_home> [--apply]   (default: dry run on a temp copy)
"""
import hashlib
import os
import re
import sys

import yaml

KEEP = {"NanoGPT": ("nanogpt", "NANOGPT_API_KEY"), "Crusoe Cloud": ("crusoe-cloud", "CRUSOE_API_KEY")}


def h(v):
    return hashlib.sha256(v.encode()).hexdigest()[:8]


def env_map(path):
    d = {}
    if os.path.exists(path):
        for line in open(path):
            m = re.match(r"^\s*(?:export\s+)?([A-Za-z_]\w*)=(.*)$", line.rstrip("\n"))
            if m:
                d[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return d


def migrate(home):
    cfg_path, env_path = f"{home}/config.yaml", f"{home}/.env"
    text = open(cfg_path).read()
    cfg = yaml.safe_load(text)
    legacy = cfg.get("custom_providers") or []
    assert isinstance(cfg.get("providers"), dict), "providers: must already be a map"
    env = env_map(env_path)

    new_entries, env_add = {}, {}
    for entry in legacy:
        if entry.get("name") not in KEEP:
            continue
        key, env_var = KEEP[entry["name"]]
        assert key not in cfg["providers"], f"providers.{key} already exists"
        secret = entry.get("api_key", "")
        if env_var in env:
            assert h(env[env_var]) == h(secret), f"{env_var} in {env_path} differs from the inline key"
        else:
            env_add[env_var] = secret
        e = {"name": entry["name"], "api": entry["base_url"], "key_env": env_var}
        if entry.get("model"):
            e["default_model"] = entry["model"]
        for f in ("context_length", "models_discovered", "models"):
            if f in entry and entry[f] is not None:
                e[f] = entry[f]
        new_entries[key] = e
    assert len(new_entries) == 2, f"expected NanoGPT + Crusoe Cloud, got {list(new_entries)}"

    lines = text.split("\n")
    # 1. drop the custom_providers block (header .. next top-level key)
    s = next(i for i, l in enumerate(lines) if l.startswith("custom_providers:"))
    e = next(i for i in range(s + 1, len(lines)) if lines[i] and not lines[i][0] in " -#")
    removed = e - s
    lines = lines[:s] + lines[e:]
    # 2. insert new entries at the end of the providers: block
    p = next(i for i, l in enumerate(lines) if l == "providers:")
    pe = next(i for i in range(p + 1, len(lines)) if lines[i] and not lines[i][0] in " #")
    block = yaml.safe_dump(new_entries, sort_keys=False, default_flow_style=False, width=10_000)
    block_lines = ["  " + l if l else l for l in block.rstrip("\n").split("\n")]
    lines = lines[:pe] + block_lines + lines[pe:]
    out = "\n".join(lines)

    new_cfg = yaml.safe_load(out)
    assert "custom_providers" not in new_cfg
    assert set(new_cfg["providers"]) == set(cfg["providers"]) | set(new_entries)
    for k in cfg:  # every other top-level key identical
        if k not in ("custom_providers", "providers"):
            assert new_cfg[k] == cfg[k], f"top-level {k} changed"
    assert "api_key" not in out.split("providers:", 1)[1].split("\nfallback_providers:", 1)[0]
    return out, env_add, removed, len(block_lines)


def write_env(env_path, env_add):
    if not env_add:
        return
    with open(env_path, "a") as f:
        for k, v in env_add.items():
            f.write(f"\n# Crusoe Cloud direct inference (providers.crusoe-cloud key_env)\n{k}={v}\n")
    os.chmod(env_path, 0o600)


if __name__ == "__main__":
    home = sys.argv[1]
    out, env_add, removed, added = migrate(home)
    if "--apply" in sys.argv:
        open(f"{home}/config.yaml", "w").write(out)
        write_env(f"{home}/.env", env_add)
    print(f"{home}: removed {removed} legacy lines, added {added} provider lines, "
          f"env vars appended: {list(env_add)} {'(APPLIED)' if '--apply' in sys.argv else '(dry run)'}")
