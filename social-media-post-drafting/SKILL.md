---
name: social-media-post-drafting
description: Draft short-form social media posts (Mastodon, X, LinkedIn, Bluesky, Threads, etc.) for the user. Covers platform identification, char-limit verification, topic research, and character-count validation. Triggers on "write a post about X", "make a social post", "post about Y", "toot about W", "tweet about Z", "linkedin post about...".
---

# Drafting Social Media Posts

Use when the user asks for a short-form social media post — anything from a single toot/tweet to a longer Mastodon or LinkedIn-formatted post. **Not** for blog posts (use `article-writing` + `pico-sh`), cover letters (use `cover-letter-generator`), or other long-form content.

## Critical pitfalls

### 1. Don't default to a platform's "famous" char limit
Platforms are configurable. Guessing the default is the most common failure mode:
- **Mastodon** default is 500, but admins set `MAX_TOOT_CHARS` per instance. Jason's instance is 1989.
- **X/Twitter** default is 280 (free) or 4000 (Premium). Don't assume 280.
- **LinkedIn** posts: 3000 chars. Comments: 1250.
- **Bluesky**: 300. **Threads**: 500. **Facebook**: effectively no limit.

If the user says "my instance" or "my account," ask for the actual cap. See `references/char-limits.md` for the full table and verification commands.

### 2. Verify the char count programmatically
Don't eyeball. Use `execute_code` (or `terminal` running `python3 << 'EOF'` if `execute_code` is restricted in the context) with programmatic length checking and iterate. Eyeballing produced four over-shoot drafts in one session — `len()` would have caught each one in milliseconds.

Note for **Mastodon**: Mastodon normalizes all URLs to 23 characters regardless of raw length. Account for this in the calculation:

```python
import re
post = """..."""
urls = re.findall(r'https?://\S+', post)
weighted_len = len(post) + sum(23 - len(u) for u in urls)
print(f"raw: {len(post)}, weighted: {weighted_len} / {LIMIT} (headroom: {LIMIT - weighted_len})")
```

Iterate until the count is where you want it (at the cap, below the cap with headroom for tweaks, etc.).

When the target is your-instance.example, the posting helper's dry run is authoritative: write the draft to a file and run `python3 ~/.hermes/skills/social-media/mastodon/scripts/mastodon_post.py --status-file /tmp/post.txt --dry-run`. It prints the normalized count plus the visibility and posts nothing. Prefer it over maintaining a second counter, and quote the number it printed when reporting to the user so the two counts cannot disagree.

### 3. Research before drafting
If the topic is a software release, version, company news, or anything fact-checkable, web-search the primary source (release notes, official blog, changelog). Read it — don't paraphrase from a single search snippet. Synthesized features harden into confident hallucination.

**Handling paywalled URLs:** If a user supplies an article URL behind a paywall (e.g., Financial Times, WSJ, NYT) and direct extraction (`web_extract` / browser) returns a subscription wall, use `web_search` with the exact article headline or URL slug to find secondary reporting and syndication (e.g., Reuters, CNA, Cybernews). Synthesize the core facts and figures from those sources to ensure the draft is accurate.

**Prefer sources that resolve, and reserve one search for staleness.** Before a URL goes in the post, confirm it answers a curl 200 and that you read its body; substitute a journal landing page, newsroom post, or abstract page for a bot-walled publisher DOI. And when the post names a company or mission whose latest coverage is a roadmap, spend a query on its current status first. Status-code triage lives in the `link-verification` skill.

### 4. Don't add CTA / "Like and share" filler
Unless the platform's culture uses it (LinkedIn does, Mastodon generally doesn't). Platform-agnostic posts read better without it.

## Humanizer Pass (Required Before Delivering)

After drafting the post and before showing it to the user, load the `humanizer` skill and apply a focused anti-AI check. Social posts are short, so a full 31-pattern audit is overkill — focus on the patterns that hit hardest at post length:

- **AI vocabulary** — strip "crucial", "delve", "pivotal", "showcasing", "landscape", "vibrant", etc.
- **Copula avoidance** — "is/has" not "serves as/boasts"
- **Significance inflation** — cut "pivotal moment", "enduring testament", "evolving landscape"
- **Negative parallelisms** — "it's not just X, it's Y" → just say what it is
- **Em dash overuse** — commas or periods instead
- **Signposting** — "let's dive in", "here's what you need to know" have no place in social posts
- **Collaborative artifacts** — "I hope this helps!", "Let me know if..." do not belong in posts
- **Sycophantic tone** — "Great question!", "You're absolutely right!"

After the pass, do a quick self-check: "Does this sound like something a real person would post, or does it sound like an LLM pretending to be casual?" Fix if it's the latter.

## Drafting Steps

1. **Identify the platform.** If not specified, ask one question (multiple-choice). Default to Mastodon if the topic is fediverse-related. If the user is on the fediverse and the topic is a fediverse release, Mastodon is the obvious target.
2. **Determine the char limit.** Known per-platform (see `references/char-limits.md`). If the user mentions "my instance" or "my X account," ask. For Mastodon, the compose box counter shows the live cap; for X, check the account tier.
3. **Research the topic.** Web-search the primary source. If the user supplied URLs or a topic they want summarized, read those.
4. **Draft within the limit.** Use the full length if the user explicitly asked for "longer" or "use the cap." Otherwise leave 10–20% headroom so they can tweak without a forced trim.
5. **Verify with `len()`.** Run `terminal` with `python3` (or `execute_code`) to count. If over, trim a sentence from a less essential paragraph (e.g. admin/upgrade notes, accessibility, citation). If well under, expand with the next-highest-value point.
6. **Offer follow-up tweaks.** When posting without the exact platform target, state the assumption ("I optimized this for Mastodon") and offer to adapt length/format/tone for others.

## Output conventions
- Single post unless the user asks for a thread.
- Hashtags only at the end — functional on Mastodon (shows up in hashtag feeds), optional on X/LinkedIn, near-useless on Threads.
- No emoji unless the user uses them or the topic warrants it. Don't sprinkle them in to "add personality."
- When the post quotes real numbers, features, or specs, cite the source URL at the end (or in a "Learn more:" prefix line). The link doesn't have to be a full clickable anchor — a plain URL is fine.
- Match the user's existing voice. If they post casually, write casually. If they post formally, write formally. Default to warm-but-direct for Jason.

### Standalone non-TIL / analytical Mastodon posts
When the user asks for a standalone Mastodon post about research/data and specifies a non-TIL format ("not TIL style", "write an analysis"):
- Use the full character capacity of the instance (up to 1989 chars on your-instance.example) for a structured breakdown.
- Multi-paragraph structure:
  1. Hook + headline finding
  2. Data breakdown & trends (specific stats/surveys)
  3. Historical context / long-term trajectory
  4. Root causes & drivers (housing market, economic factors)
  5. Critical analysis / synthesis (evaluating creator commentary vs. systemic reality)
  6. Source links (`Sources:` section with primary URLs)
  7. Hashtags
- Adhere to all hard style rules (no emdashes, plain text, sentence capitalization, URL normalization).

### Hard style rules (apply to ALL platforms, not just Mastodon)
- When drafting posts about market share, developer usage, or API statistics, be precise about the metric source (e.g. "developer API router token volume on OpenRouter" vs "global AI market share across all cloud providers").
- No em dashes (—). Use regular dashes (-), commas, colons, or parentheses. This is a hard rule for all social media drafts, not just Mastodon posts. Apply it during drafting, not just before posting.
- **Capitalize the first letter of every sentence.** Jason's casual tone means lowercase starts can slip in — don't let them. Even in a casual voice, sentence capitalization is required.
- **Always include source links for factual/news posts.** When drafting posts about research, trivia, news, or scientific findings, always include at least one source URL. Account for platform URL length normalization (e.g., Mastodon counts URLs as 23 chars).
- **Short-paragraph layout with strict whitespace formatting.** Break posts into short body paragraphs (1–3 sentences) separated by blank lines (`\n\n`). Keep source URLs on their own line with blank lines before/after, and hashtags on the very final line with a blank line before. Never produce a single dense block ("wall of text") — two-stage pipelines validate and reject unstructured text before posting.
- **Distinguish PR/marketing pilots from permanent infrastructure.** When drafting posts about green tech, urban innovation, or energy harvesting, verify if the project was a short-term PR pilot (e.g. 2-day marketing event) or permanent infrastructure. Avoid presenting PR stunt numbers (e.g. 2,200 Wh/day) as ongoing utility capacity, and watch for 1,000x unit inflation (e.g. Wh mislabeled as kW/day).
- **Distinguish hardware design vs sales volume in robotics claims.** When drafting posts or analysis about robotics leadership, don't assume "US designs, foreign country manufactures" implies US market/design superiority. Foreign makers (especially in China) often lead in both design and sales volume by orders of magnitude (e.g., ~12,900 humanoids sold by Chinese makers in 2025 vs ~450 by US firms).
- **Verify scientific/optical mechanism claims before summarizing.** Popular science coverage often oversimplifies mechanism details (e.g., conflating scalar parameters like wavelength/color that *enable* quantum effects with vector parameters like polarization that *steer* or *direct* them). When drafting posts about physics/breakthroughs, verify the physical mechanism in the paper abstract/PR so the post correctly identifies what enables the effect vs what steers it.
- **Shell escaping, multiline text, and dollar signs ($) in CLI posting commands.** Passing post text with dollar signs (e.g. `$250`, `$10k`, `$350 kW`) or multiline text directly via bash command line flags (like `python3 scripts/mastodon_post.py --status "..."` or inline `curl`) causes bash escaping and expansion issues. **For any post containing multiline text or dollar signs/prices, use `write_file` to save the post to a text file (e.g. `/tmp/post.txt`) and pass `--status-file /tmp/post.txt` to the posting helper script**, or use a Python script to post it. Never attempt to pass complex multiline text as a direct shell string argument.
- **Synchronize character limits between generators and posting scripts.** When social media post generation is split into a two-stage pipeline (e.g., an LLM generating a payload file and a separate script posting it), ensure any validation check in the posting script matches the target platform limit (e.g. 1989 chars for your-instance.example). A hardcoded check in the posting script that uses a lower default (like 500) will cause script failures even if the LLM followed the prompt's limit.

## Reference
- `references/char-limits.md` — per-platform limits table, how to verify a Mastodon instance's `MAX_TOOT_CHARS`, X tier detection.
