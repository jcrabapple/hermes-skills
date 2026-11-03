#!/usr/bin/env python3.14
"""
Create a Deezer playlist from a list of tracks.

Uses deezer-python-gql (ARL cookie auth) for playlist creation + search.

Input: JSON with {"title": "...", "description": "...", "tracks": [{"title": "...", "artist": "..."}, ...]}
Output: Playlist URL and match summary.

Usage:
  echo '{"title":"My Mix","description":"","tracks":[{"title":"Get Lucky","artist":"Daft Punk"}]}' | DEEZER_ARL="..." python3.14 scripts/deezer_create_playlist.py

Or with Infisical:
  infisical run --projectId <YOUR_PROJECT_ID> --env dev -- python3.14 scripts/deezer_create_playlist.py
"""

import asyncio
import json
import os
import sys
from difflib import SequenceMatcher
from pathlib import Path

# ── Jev match verification ───────────────────────────────────────────
# The SequenceMatcher prefilter below is recall-tuned and famously lands
# wrong-artist matches (documented: "Paradise" -> I Prevail, "Echoes" ->
# Pink Floyd). Jev re-judges the viable candidates: same track, right
# primary artist, original version — or NONE, which makes the track a MISS
# instead of a wrong entry. Fail-open: on any Jev error/ambiguity the old
# argmax pick stands. Kill switch: JEV_DEEZER_RANK=off.

JEVRANK_ENABLED = os.environ.get("JEV_DEEZER_RANK", "on").strip().lower() not in {"off", "0", "false"}
JEVRANK_MIN_PROB = float(os.environ.get("JEV_DEEZER_RANK_MIN_PROB", "0.6"))
JEVRANK_TIMEOUT_S = float(os.environ.get("JEV_DEEZER_RANK_TIMEOUT_S", "10.0"))
JEVRANK_MAX_CANDIDATES = 6
JEVRANK_LOG = Path.home() / ".hermes" / "jev" / "deezer-match.jsonl"

_JEVRANK_RULES = """Pick the Deezer track that is the intended recording. Signals:
1. The performing artist must be the intended artist as the PRIMARY artist —
   not another artist with the intended one only as a featured credit, and
   not a cover, tribute, or karaoke version by anyone else.
2. Version wording: if the intended track does not specify Live, Remix,
   Acoustic, or Instrumental, prefer the candidate without those words.
   If the intended track DOES specify a version, match it.
3. Title should match the intended title; parenthesized extras that name a
   different song context (radio edit is fine) count against.
If no candidate is the intended recording, answer NONE rather than the
least-bad candidate."""

_jevrank_client = None


def _get_jevrank_client():
    global _jevrank_client
    if _jevrank_client is not None:
        return _jevrank_client
    plugin_dir = Path.home() / ".hermes" / "plugins" / "hermes-jev"
    if str(plugin_dir) not in sys.path:
        sys.path.insert(0, str(plugin_dir))
    from hermes_jev.client import JevClient  # type: ignore

    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        env_path = Path.home() / ".hermes" / ".env"
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith("OPENROUTER_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip("\"'")
                    break
    _jevrank_client = JevClient(api_key=key, timeout=JEVRANK_TIMEOUT_S)
    return _jevrank_client


def _log_jevrank(entry: dict) -> None:
    import time

    try:
        JEVRANK_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(JEVRANK_LOG, "a") as fh:
            fh.write(json.dumps({**entry, "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}) + "\n")
    except OSError:
        pass


def jev_pick_match_sync(candidates: list[dict], title: str, artist: str) -> tuple:
    """Sync Jev judgment over prefiltered candidates.

    Returns (kind, payload) where kind is:
      'pick'    — payload = candidate index in `candidates` (Jev-confident)
      'miss'    — payload = (choice, prob): NONE or too-unclear; treat as no match
      'fallback'— payload = reason: Jev unavailable/failed; caller uses old argmax
    """
    try:
        client = _get_jevrank_client()
        criteria = {}
        for i, c in enumerate(candidates):
            contributors = c.get("contributors") or []
            artist_str = c["artist"] or "unknown"
            if len(contributors) > 1:
                artist_str += f" (all contributors: {', '.join(contributors[:5])})"
            criteria[str(i + 1)] = f"{c['title']} — artist: {artist_str}"
        criteria["NONE"] = "None of these is the intended recording."
        result = client.system_one(
            state={"intended_track": {"title": title, "artist": artist}},
            questions={"match": {
                "type": "choice",
                "criteria": criteria,
                "instructions": {
                    "goal": f"Find the recording of '{title}' by {artist} among these Deezer search results.",
                    "rules": _JEVRANK_RULES,
                },
            }},
        )
        answer = result.answers["match"]
        choice = str(answer["choice"])
        probs = answer.get("probabilities") if isinstance(answer.get("probabilities"), dict) else {}
        prob = float(probs.get(choice, 0.0))
        if choice == "NONE":
            if prob >= JEVRANK_MIN_PROB:
                return "miss", {"choice": choice, "prob": prob}
            return "fallback", {"reason": f"NONE prob {prob:.2f} < {JEVRANK_MIN_PROB}"}
        index = int(choice) - 1
        if not 0 <= index < len(candidates):
            raise ValueError(f"choice out of range: {choice!r}")
        if prob < JEVRANK_MIN_PROB:
            return "fallback", {"reason": f"pick prob {prob:.2f} < {JEVRANK_MIN_PROB}"}
        return "pick", {"index": index, "choice": choice, "prob": prob}
    except Exception as e:  # noqa: BLE001 - fail open to the fuzzy argmax
        return "fallback", {"reason": f"jev error: {type(e).__name__}: {e}"}


async def jev_pick_match(candidates: list[dict], title: str, artist: str) -> tuple:
    return await asyncio.wait_for(
        asyncio.to_thread(jev_pick_match_sync, candidates, title, artist),
        timeout=JEVRANK_TIMEOUT_S + 5.0,
    )

# ── end Jev match verification ───────────────────────────────────────


def get_arl():
    """Get Deezer ARL from env (Infisical injection) or secrets file."""
    arl = os.environ.get("DEEZER_ARL")
    if arl:
        return arl
    # Fallback: read from secrets file
    secret_path = os.path.expanduser("~/.hermes/secrets/deezer_arl")
    if os.path.exists(secret_path):
        with open(secret_path) as f:
            return f.read().strip()
    raise RuntimeError(
        "DEEZER_ARL not found. Set via env (Infisical) or ~/.hermes/secrets/deezer_arl"
    )


def parse_input() -> dict:
    """Read playlist spec from stdin or --input file."""
    if len(sys.argv) > 1 and sys.argv[1] == "--input":
        with open(sys.argv[2]) as f:
            return json.load(f)
    return json.load(sys.stdin)


def score_match(query_title, query_artist, result_title, result_artist):
    """Score a search result against the query. Returns 0-1."""
    # Normalize
    def norm(s):
        return s.lower().strip()

    qt = norm(query_title)
    qa = norm(query_artist)
    rt = norm(result_title)
    ra = norm(result_artist)

    title_score = SequenceMatcher(None, qt, rt).ratio()
    artist_score = SequenceMatcher(None, qa, ra).ratio()

    # Heavy weight on title match, artist is secondary
    return 0.7 * title_score + 0.3 * artist_score


def get_artist_name(node) -> str:
    """Extract primary artist name from a track node's contributors."""
    if hasattr(node, "contributors") and node.contributors:
        for edge in node.contributors.edges:
            if hasattr(edge.node, "name"):
                return edge.node.name
    return ""


def get_contributors(node) -> list[str]:
    """All contributor names, in order — gives Jev the primary-vs-feature signal."""
    names = []
    if hasattr(node, "contributors") and node.contributors:
        for edge in node.contributors.edges:
            if hasattr(edge.node, "name") and edge.node.name:
                names.append(edge.node.name)
    return names


async def find_best_match(client, title, artist) -> dict | None:
    """Search Deezer for the best matching track. Returns {id, title, artist, link} or None."""
    query = f"{title} {artist}"
    try:
        results = await client.search(query=query)
    except Exception as e:
        print(f"  ⚠️  Search error for '{title} - {artist}': {e}", file=sys.stderr)
        return None

    # Search returns results.results.tracks.edges (GraphQL connection pattern)
    if not hasattr(results, "results"):
        return None
    sr = results.results
    if not hasattr(sr, "tracks") or not hasattr(sr.tracks, "edges"):
        return None

    edges = sr.tracks.edges
    if not edges:
        return None

    # Score all candidates
    scored = []
    for edge in edges:
        node = edge.node
        if node is None:
            continue
        r_title = node.title
        r_artist = get_artist_name(node)
        r_id = node.id
        s = score_match(title, artist, r_title, r_artist)
        scored.append(
            {
                "id": r_id,
                "title": r_title,
                "artist": r_artist,
                "contributors": get_contributors(node),
                "score": s,
                "link": f"https://www.deezer.com/track/{r_id}",
            }
        )

    if not scored:
        return None

    # Sort by score descending
    scored.sort(key=lambda x: x["score"], reverse=True)
    best = scored[0]

    if best["score"] < 0.5:
        return None  # Too low confidence

    # Jev match verification: re-judge the viable candidates (same track, right
    # primary artist, right version) — or call it a miss. Fail-open to the
    # fuzzy argmax on any error or ambiguous verdict.
    viable = [c for c in scored if c["score"] >= 0.5][:JEVRANK_MAX_CANDIDATES]
    if JEVRANK_ENABLED and viable:
        try:
            kind, payload = await jev_pick_match(viable, title, artist)
        except Exception as e:  # noqa: BLE001 - timeout etc.
            kind, payload = "fallback", {"reason": f"jev wait failed: {type(e).__name__}: {e}"}
        if kind == "pick":
            pick = viable[payload["index"]]
            pick["match_method"] = "jev"
            _log_jevrank({"query": f"{title} — {artist}", "action": "jev-pick",
                          "picked": f"{pick['title']} — {pick['artist']}",
                          "prob": payload["prob"], "fuzzy_best": f"{best['title']} — {best['artist']}"})
            return pick
        if kind == "miss":
            _log_jevrank({"query": f"{title} — {artist}", "action": "jev-miss",
                          "choice": payload["choice"], "prob": payload["prob"],
                          "fuzzy_best": f"{best['title']} — {best['artist']}"})
            return None  # wrong match refused: report as a miss, not a wrong entry
        _log_jevrank({"query": f"{title} — {artist}", "action": "fallback",
                      "reason": payload.get("reason", "")})

    return best


async def create_playlist(arl: str, spec: dict):
    """Main flow: search tracks, create playlist, add matches."""
    from deezer_python_gql import DeezerGQLClient

    client = DeezerGQLClient(arl=arl)
    try:
        title = spec["title"]
        description = spec.get("description", "")
        tracks = spec["tracks"]

        print(f"🎵 Creating playlist: **{title}**")
        print(f"   {len(tracks)} tracks to find...")
        print()

        # Step 1: Search for all tracks
        matches = []
        misses = []
        for i, track in enumerate(tracks):
            t_title = track["title"]
            t_artist = track["artist"]
            print(f"   [{i+1}/{len(tracks)}] Searching: {t_title} — {t_artist}...", end=" ")

            match = await find_best_match(client, t_title, t_artist)
            if match:
                print(f"✅ {match['title']} — {match['artist']} (score: {match['score']:.2f})")
                matches.append(match)
            else:
                print("❌ No match found")
                misses.append(track)

            # Rate limiting: small delay between searches
            await asyncio.sleep(0.2)

        if not matches:
            print("\n❌ No tracks could be matched. Aborting.")
            return None

        # Step 2: Create the playlist
        print(f"\n📝 Creating playlist '{title}'...")
        playlist_result = await client.create_playlist(
            title=title,
            description=description or f"Created by Hermes Agent — {len(matches)} tracks",
            is_private=False,
            is_collaborative=False,
        )
        playlist_id = playlist_result.playlist.id
        print(f"   Playlist ID: {playlist_id}")

        # Step 3: Add tracks in batches
        track_ids = [m["id"] for m in matches]
        batch_size = 50
        for i in range(0, len(track_ids), batch_size):
            batch = track_ids[i : i + batch_size]
            print(f"   Adding tracks {i+1}-{min(i+batch_size, len(track_ids))}...")
            await client.add_tracks_to_playlist(playlist_id, batch)

        playlist_url = f"https://www.deezer.com/playlist/{playlist_id}"

        # Summary
        print(f"\n{'='*50}")
        print(f"✅ Playlist created: {playlist_url}")
        print(f"   Matched: {len(matches)} tracks")
        if misses:
            print(f"   Missed:  {len(misses)} tracks")
            for m in misses:
                print(f"     • {m['title']} — {m['artist']}")

        return {
            "playlist_url": playlist_url,
            "playlist_id": playlist_id,
            "matched": len(matches),
            "missed": len(misses),
            "missed_tracks": misses,
            "tracks": [
                {"title": m["title"], "artist": m["artist"], "link": m["link"]}
                for m in matches
            ],
        }

    finally:
        await client.close()


def main():
    spec = parse_input()

    if not spec.get("title"):
        print("❌ Missing 'title' in input", file=sys.stderr)
        sys.exit(1)
    if not spec.get("tracks"):
        print("❌ Missing 'tracks' in input", file=sys.stderr)
        sys.exit(1)

    arl = get_arl()
    result = asyncio.run(create_playlist(arl, spec))

    if result:
        # Output JSON result for programmatic use
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
