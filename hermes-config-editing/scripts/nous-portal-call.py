#!/usr/bin/env python3
"""Ask any model served by Nous Portal for a completion, using the Hermes OAuth store.

Why a script: reasoning models (Kimi K3 and friends) run well past execute_code's 300s
kernel cap, so the call belongs in a background terminal process that writes its result to
a file. Credentials come from ~/.hermes/auth.json (providers.nous) -- no API key env var,
nothing to export, nothing to find in Infisical.

Usage:
  python3 nous-portal-call.py --list-models
  python3 nous-portal-call.py --model moonshotai/kimi-k3 --prompt-file /tmp/brief.txt \
      --max-tokens 16000 --out /tmp/kimi-result.json [--fenced]

Run it as terminal(command="python3 <path> ...", background=True, notify=True), then read
--out when it finishes. stdout carries a one-line metadata summary (and the first fenced
code block with --fenced); the JSON at --out carries {meta, content, fenced}.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

AUTH_PATH = os.path.expanduser("~/.hermes/auth.json")


def load_nous():
    with open(AUTH_PATH) as fh:
        nous = json.load(fh)["providers"]["nous"]
    expires_at = nous.get("expires_at")
    if expires_at:
        try:
            when = dt.datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if when < dt.datetime.now(dt.timezone.utc):
                print(
                    "WARNING: Nous access token expired at %s -- make any Hermes model call to "
                    "let the runtime refresh it, then retry." % expires_at,
                    file=sys.stderr,
                )
        except ValueError:
            pass
    return nous["access_token"], nous["inference_base_url"].rstrip("/")


def list_models(token, base):
    req = urllib.request.Request(
        base + "/models", headers={"Authorization": "Bearer " + token}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return [m["id"] for m in json.load(resp).get("data", [])]


def complete(token, base, model, prompt, max_tokens, temperature, timeout):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
        },
        data=json.dumps(body).encode(),
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def first_fenced(text):
    m = re.search(r"```(?:[A-Za-z0-9_+-]+)?\s*\n(.*?)```", text, re.S)
    return m.group(1).strip() if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="moonshotai/kimi-k3")
    ap.add_argument("--prompt-file")
    ap.add_argument("--prompt")
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--out", default="/tmp/nous-model-result.json")
    ap.add_argument(
        "--fenced", action="store_true", help="also print the first fenced code block"
    )
    ap.add_argument("--list-models", action="store_true")
    args = ap.parse_args()

    token, base = load_nous()

    if args.list_models:
        for mid in list_models(token, base):
            print(mid)
        return 0

    if args.prompt_file:
        with open(args.prompt_file) as fh:
            prompt = fh.read()
    elif args.prompt:
        prompt = args.prompt
    else:
        ap.error("give --prompt-file or --prompt")

    data = complete(
        token, base, args.model, prompt, args.max_tokens, args.temperature, args.timeout
    )
    choice = data["choices"][0]
    content = choice["message"].get("content") or ""
    fenced = first_fenced(content)
    meta = {
        "model": args.model,
        "finish_reason": choice.get("finish_reason"),
        "content_chars": len(content),
        "fenced_chars": len(fenced),
        "usage": data.get("usage", {}),
    }
    with open(args.out, "w") as fh:
        json.dump({"meta": meta, "content": content, "fenced": fenced}, fh, indent=1)
    print(json.dumps(meta))
    if meta["finish_reason"] == "length":
        print(
            "finish_reason=length: the budget went to reasoning and content may be empty -- "
            "raise --max-tokens and retry.",
            file=sys.stderr,
        )
    if args.fenced and fenced:
        print(fenced)
    return 0


if __name__ == "__main__":
    sys.exit(main())
