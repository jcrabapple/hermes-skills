# Reading Fediverse Posts and Explaining a Shared Link

## Pull the post itself (no auth, no scraper)

Every public Mastodon-compatible status is readable straight from its own instance:

```bash
curl -s 'https://<instance>/api/v1/statuses/<numeric_id>' -H 'User-Agent: hermes'
```

URL to ID mapping: `https://floss.social/@user/117249731458350202` → instance `floss.social`, id `117249731458350202`.

The JSON gives `content` (HTML body), `created_at`, `account.note` (bio, often carries the affiliation that makes the post legible), `reblog`, `in_reply_to_id`, and reply/boost/favourite counts.

Pitfalls:
- Parse with `json.loads(raw, strict=False)`. Mastodon `content` frequently contains raw control characters, and strict parsing dies with `Invalid control character at: line 1 column N`. This is the number one failure when batch-fetching timelines.
- Write the response to a file (`curl -o /tmp/x.json`) and parse the file; parsing captured stdout invites truncation and shell mangling.
- Strip markup before printing: `html.unescape(re.sub(r'<[^>]+>', ' ', content))`, then collapse whitespace.

## Thread and author context

- `https://<instance>/api/v1/statuses/<id>/context` → `{ancestors, descendants}`. `descendants: []` means no replies visible to that instance yet, not that none exist anywhere.
- Author timeline, the highest-value call for interpreting a terse post: `https://<instance>/api/v1/accounts/<account_id>/statuses?limit=30&exclude_replies=false`. Include replies and boosts (`reblog` field carries the boosted post) so you can see what the author was reacting to. Get `account_id` from the status JSON (`account.id`).
- When walking a thread, fetch each post from the instance in its own URL, which may differ from the instance you started on.

## Grounding an interpretation

1. Identify the author from `account.note` (role, employer, project maintainership). Terse posts from maintainers are only interpretable in light of what they maintain.
2. Read the last ~30 statuses for the immediate trigger, boosts included.
3. Find earlier public statements by the same person on the same topic (`web_search` for their name plus the topic, then open the source). A stance they have repeated pins the reading far better than the sentence alone.
4. If the post concerns their own project, quote primary artifacts, not summaries:
   - policy / template files: `https://raw.githubusercontent.com/<org>/<repo>/<branch>/<path>` (PR template, CONTRIBUTING, AI policy).
   - recent activity: `https://api.github.com/search/issues?q=org:<org>+<keyword>+created:%3E<YYYY-MM-DD>&sort=created&order=desc&per_page=15`
5. Check what the live discourse says (`web_search` with a recency phrase). Knowledge cutoffs make the argument of the moment invisible otherwise.
6. Note counts (`replies_count`, `reblogs_count`) to judge whether a post is a vent or an announcement.

## Answer shape

- Primary reading first, in plain terms, then the evidence for it, one line per claim.
- If the sentence is genuinely ambiguous, give the alternative reading briefly and say which one you would bet on and why. Readable ambiguity is not a licence to answer with a wall of possibilities.
- No hedge opening, no recap of the question, no restating the post.

## Do not use web_extract for a Mastodon status

The HTML page's `og:description` truncates mid-sentence (returns something like "...nuanced stanc…"), so `web_extract` yields a headline fragment instead of the post body. Go to the instance API.
