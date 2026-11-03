# Kimi K3 review round 2 — voice router, content gate, Discogs ranker, Deezer matcher (2026-09-18)

moonshotai/kimi-k3 via Nous Portal, 2 batches, ~$0.10. Triage by Damien: every
finding checked against code before action.

## Applied

- A-H1 HIGH: weekly_stock_scan post-gate prints ("Sending email...", "Email sent
  successfully!", "Email send failed") went to STDOUT = delivered by the no-agent
  cron on every SEND week, including failure announcements. Moved to stderr.
- A-M1 MEDIUM: gate CLI printed decision JSON to stdout — unsafe if ever wired
  directly into a no-agent cron. JSON now on stderr; exit codes carry the decision.
- A-M2 MEDIUM: gate probability lookup now normalizes key casing ("Send"/"Skip"
  drift would silently fall back to the unreliable `confidence` field).
- A-M3 MEDIUM: bridge `_get_jev()` lazy init raced across to_thread executor
  threads (concurrent Wyoming connections). Now lock-protected.
- A-L1 LOW: bridge hermes_chat error text no longer interpolates the raw httpx
  exception (contained internal URLs; it gets SPOKEN by TTS). Fixed apology text.
- A-L2 LOW: bridge read_event caps wire-declared data/payload lengths at 10 MB.
- B-M1 MEDIUM: jev_discogs_rank mutated the caller's candidate dicts (stale
  jev_prob/jev_rank_winner on re-rank). Now ranks copies.
- B-L2 LOW: <2-candidates path no longer claims margin 1.0/fail_open=False;
  reports margin 0.0 + fail_open=True (nothing was ranked).
- B-L3 LOW: margin now = winner vs best OTHER REAL candidate (NONE excluded);
  added `none_prob` field for refusal pressure. Docstring semantics honored.
- B-L4 LOW: Discogs API strings sanitized (120-char cap, pipes/newlines
  stripped) before entering the Jev prompt.
- B-L6 LOW: deezer criteria now include ALL contributors ("all contributors: ...")
  so the primary-vs-feature rule has real signal; get_contributors() added.
- Suggestion: voice router jsonl logs the canned `reply` for CHAT routes.

## Rejected / not applied (with reasons)

- A-L3 "empty key adds timeout latency" — WRONG: JevClient.__init__ raises
  before any network call; retry is cheap and allows .env fixes without restart.
- A-L4 double timeout (wait_for + client timeout) — kept: outer wait_for bounds
  the await if the client timeout itself stalls; thread leak is bounded.
- B-M2 same double-timeout point in deezer — same reasoning, kept.
- A-L5 scan() failure-count logging — pre-existing behavior, deferred.
- B-L7 no log line when ranker disabled — intentional silence.
- B-L8 .env parsing duplicated across scripts — plugin is third-party/pinned;
  accepted duplication.

## Own error caught during fix application

The margin refactor initially shipped a dangling `prob_choice` NameError; the
fail-open path caught it (ranker returned original order with the reason) and
the regression test surfaced it immediately. Fail-open isn't just for prod.

## Verification after fixes

- Discogs: eden NONE 0.88 (correct refusal), justice winner 0.95 margin 0.90
  none_prob 0.0, caller dicts unmutated.
- Deezer A/B: all four cases still correct with contributors in criteria.
- Bridge: restarted, CHAT route 218ms, reply logged.
- Gate CLI: stdout silent, exit codes intact (0 SEND / 3 SKIP).
