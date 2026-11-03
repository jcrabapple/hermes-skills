#!/usr/bin/env python3
"""
Template pre-run script using OpenRouter Advisor tool.
Gathers input data, passes to cheap model + Opus advisor, prints analysis to stdout,
and logs execution cost to ~/.hermes/spend/fusion_costs.jsonl. Includes robust NDJSON fallback parsing.
"""
import json, os, datetime, urllib.request

API_URL = "https://openrouter.ai/api/v1/chat/completions"
PRIMARY_MODEL = "deepseek/deepseek-v4-flash"
ADVISOR_MODEL = "anthropic/claude-opus-4.8"
LOG_FILE = os.path.expanduser("~/.hermes/spend/fusion_costs.jsonl")

def log_cost(cost_usd, input_tokens, output_tokens):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "feature": "advisor",
        "model": f"{PRIMARY_MODEL}+openrouter:advisor",
        "cost_usd": cost_usd,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

def parse_response(raw_bytes):
    raw_text = raw_bytes.decode("utf-8", errors="replace")
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        # Fallback for NDJSON / streamed multi-line JSON responses
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        for line in reversed(lines):
            try:
                data = json.loads(line)
                if "choices" in data or "usage" in data:
                    return data
            except json.JSONDecodeError:
                continue
        raise ValueError(f"Could not parse valid JSON from response (length {len(raw_text)})")

def main():
    # Read API key
    with open("/var~.hermes/secrets/openrouter_api_key") as f:
        api_key = f.read().strip()

    input_data = "..." # Gather input

    body = {
        "model": PRIMARY_MODEL,
        "messages": [
            {"role": "system", "content": "Analyze the data. Use the advisor tool for ambiguous cases."},
            {"role": "user", "content": input_data}
        ],
        "tools": [{
            "type": "openrouter:advisor",
            "parameters": {
                "model": ADVISOR_MODEL,
                "instructions": "Evaluate ambiguity and give a clear verdict.",
                "forward_transcript": False
            }
        }]
    }

    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    )

    with urllib.request.urlopen(req, timeout=300) as resp:
        data = parse_response(resp.read())
        
        # Log cost if usage & cost data returned by OpenRouter
        usage = data.get("usage", {})
        cost = usage.get("cost", 0.0)
        in_tok = usage.get("prompt_tokens", 0)
        out_tok = usage.get("completion_tokens", 0)
        if cost > 0:
            log_cost(cost, in_tok, out_tok)
            
        print(data["choices"][0]["message"]["content"])

if __name__ == "__main__":
    main()
