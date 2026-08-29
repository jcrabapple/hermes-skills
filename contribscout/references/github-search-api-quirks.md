# GitHub Search API Quirks

Discovered while building ContribScout's `discover.sh`. These are durable API behaviors, not transient issues.

## Star Filtering

### `stars:<N` qualifier is unreliable in `gh search repos`

```bash
# This does NOT filter by stars — returns 380k-star repos:
gh search repos "topic:ai language:TypeScript stars:<500" --limit 5
```

The `stars:<N` qualifier in `gh search repos` (which wraps the Search API) does not reliably filter. It returns the same results as without the qualifier.

### `stars:N..M` range syntax works

```bash
# This DOES work — returns repos with 1-500 stars:
gh api "/search/repositories?q=mcp+server+stars:1..500&sort=stars&order=asc&per_page=5"
```

Use the `stars:N..M` range syntax via `gh api` (not `gh search repos`) for reliable star filtering.

### Sort order matters for finding small repos

`gh search repos` sorts by relevance (effectively popularity) by default. To surface low-star repos:

```bash
# Use gh api with sort=stars&order=asc
gh api "/search/repositories?q=KEYWORD+language:LANG+stars:1..500&sort=stars&order=asc&per_page=10"
```

`gh search repos --sort stars` sorts descending (most stars first). There is no `--sort stars-asc` option. Use `gh api` with `order=asc` directly.

## Topic vs Keyword Search

`topic:ai` returns massive repos (100k+ stars) because it matches every repo with the "ai" topic. Keyword search (`"mcp server"` without `topic:`) returns a broader star distribution and is better for discovering small repos.

## Effective Discovery Pattern

```bash
# Combine multiple keyword searches, filter stars server-side, sort ascending
CREATED_AFTER=$(date -d '120 days ago' +%Y-%m-%d)
PUSHED_AFTER=$(date -d '30 days ago' +%Y-%m-%d)

gh api "/search/repositories?q=KEYWORD+language:LANG+stars:5..2000+created:>${CREATED_AFTER}+pushed:>${PUSHED_AFTER}&sort=stars&order=asc&per_page=10"
```

Run multiple keyword+language combos and deduplicate with jq. See `scripts/discover.sh` for the full implementation.

## Rate Limits

Each `gh api` search call counts as 1 against the 30/min search rate limit (and 10/min for authenticated users on the search subdomain). Enrichment calls (`gh api repos/{owner}/{repo}/...`) count against the 5,000/hr core limit. With 20 searches + 6 enrichment calls × 10 repos = 80 calls, this is fine for weekly runs but would hit search limits if run more than ~2x/hour.