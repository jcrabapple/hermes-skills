#!/usr/bin/env python3
"""
Fetch titles for Overseerr requests.
Usage: python3 fetch_overseerr_titles.py <env_file>

Reads OVERSEERR_URL and OVERSEERR_API_KEY from ~/.hermes/.env by default.
Fetches /api/v1/request?take=20&sort=added&filter=available, then resolves all tmdbIds to titles.
"""
import json, os, sys

def load_env(path=os.path.expanduser("~/.hermes/.env")):
    with open(path) as f:
        for line in f:
            k, _, v = line.partition("=")
            if k.strip() in ("OVERSEERR_URL", "OVERSEERR_API_KEY"):
                os.environ[k.strip()] = v.strip().strip("'\"")

def main():
    load_env()
    base = os.environ.get("OVERSEERR_URL", "")
    key = os.environ.get("OVERSEERR_API_KEY", "")
    if not base or not key:
        print("Missing OVERSEERR_URL or OVERSEERR_API_KEY", file=sys.stderr)
        sys.exit(1)

    # Fetch available requests
    import urllib.request
    req = urllib.request.Request(
        f"{base}/api/v1/request?take=20&sort=added&filter=available",
        headers={"X-Api-Key": key}
    )
    with urllib.request.urlopen(req) as r:
        data = json.loads(r.read())

    results = data.get("results", [])
    if not results:
        print("No results found.")
        return

    print(f"Found {len(results)} items:")
    for item in results:
        media = item.get("media", {})
        tmdb_id = media.get("tmdbId")
        media_type = media.get("mediaType", "?")
        status = item.get("status", "?")
        if tmdb_id:
            # Try movie endpoint first, then tv
            title = None
            for endpoint in ("movie", "tv"):
                try:
                    r2 = urllib.request.Request(
                        f"{base}/api/v1/{endpoint}/{tmdb_id}",
                        headers={"X-Api-Key": key}
                    )
                    with urllib.request.urlopen(r2) as r3:
                        d2 = json.loads(r3.read())
                    title = d2.get("title") or d2.get("name")
                    if title:
                        print(f"  [{media_type}] {title} — status={status}")
                        break
                except Exception:
                    pass
            if not title:
                print(f"  [{media_type}] tmdbId={tmdb_id} (could not resolve title) — status={status}")
        else:
            print(f"  No tmdbId for item: {item.get('id')}")

if __name__ == "__main__":
    main()
