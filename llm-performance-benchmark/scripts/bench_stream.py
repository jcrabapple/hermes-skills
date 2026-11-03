#!/usr/bin/env python3
"""Streaming LLM benchmark: TTFT (first byte + first content token), decode tok/s,
e2e tok/s, usage per trial. OpenAI-compatible endpoint (NanoGPT by default).

Usage:
  env -u PYTHONPATH NANOGPT_API_KEY=... python3 bench_stream.py model [model ...] \
      [--trials 3] [--max-tokens 700] [--prompt-file F] [--reasoning]
"""
import argparse, json, os, sys, time
import urllib.request

DEFAULT_URL = "https://nano-gpt.com/api/v1/chat/completions"
PROMPT = ("Write a detailed explanation of how a hash table works, covering "
          "hash functions, load factor, collision strategies, and resizing. "
          "Use concrete examples and be thorough.")

def one_trial(model, prompt, max_tokens, reasoning, api_key, url):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "stream": True, "stream_options": {"include_usage": True}}
    if reasoning:
        body["reasoning"] = {"enabled": True, "effort": "high"}
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {api_key}",
                                          "Content-Type": "application/json"})
    t0 = time.perf_counter()
    ttft = ttft_content = None
    content_chars = chunks = 0
    usage = {}
    with urllib.request.urlopen(req, timeout=300) as resp:
        for raw in resp:
            now = time.perf_counter()
            if ttft is None:
                ttft = now - t0
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                obj = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if obj.get("usage"):
                usage = obj["usage"]
            for ch in (obj.get("choices") or []):
                delta = ch.get("delta") or {}
                piece = delta.get("content")
                if piece:
                    if ttft_content is None:
                        ttft_content = now - t0
                    content_chars += len(piece)
            chunks += 1
    total = time.perf_counter() - t0
    ctoks = usage.get("completion_tokens") or 0
    decode = ctoks / (total - (ttft_content or ttft or 0)) if ttft_content else None
    return {"ttft_s": round(ttft, 3) if ttft else None,
            "ttft_content_s": round(ttft_content, 3) if ttft_content else None,
            "total_s": round(total, 2), "completion_tokens": ctoks,
            "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
            "content_chars": content_chars, "streaming_chunks": chunks,
            "tps_decode": round(decode, 1) if decode else None,
            "tps_e2e": round(ctoks / total, 1) if ctoks else None,
            "usage": usage}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("models", nargs="+")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=700)
    ap.add_argument("--prompt-file")
    ap.add_argument("--reasoning", action="store_true")
    ap.add_argument("--url", default=os.environ.get("BENCH_BASE_URL", DEFAULT_URL))
    a = ap.parse_args()
    key = os.environ.get("NANOGPT_API_KEY")
    if not key:
        sys.exit("NANOGPT_API_KEY not set")
    prompt = open(a.prompt_file).read() if a.prompt_file else PROMPT
    for m in a.models:
        print(f"### {m}", flush=True)
        for i in range(a.trials):
            r = one_trial(m, prompt, a.max_tokens, a.reasoning, key, a.url)
            r["trial"] = i
            print("RESULT_JSON " + json.dumps(r), flush=True)

if __name__ == "__main__":
    main()
