# Impeccable (pbakaus/impeccable) — evaluation example (2026-08-29)

63.7k-star design-language skill for AI coding agents: PRODUCT.md/DESIGN.md
context files, 23 slash commands, and a deterministic anti-pattern detector.
Evaluated via the standard flow: README → GitHub API metadata → npm stats →
read source → **run the detector against Jason's own projects** (rfeed, kageboard)
→ triage findings → file verified bug report upstream.

## Signals to reuse

- **Adoption stats:** 499k npm downloads in 30 days (`api.npmjs.org/downloads/point/last-month/impeccable`), 1,733 commits, 48 open / 214 closed issues. Strong maintenance signal: a 3-bug issue (#625) closed in ~2 days.
- **Architecture worth stealing:** one `skill/SKILL.src.md` compiled by `scripts/build.js` into per-harness provider bundles (.claude, .cursor, .hermes, .grok, ...). Each ~4.6MB; the SKILL.md itself stays slim and loads 30+ reference files on demand. **The `.hermes/` bundle is compiled output — never patch it; edit the source and rebuild.**
- **First-party Hermes support:** `.hermes/skills/impeccable/` v4.1.2 ships working `context.mjs`/`pin.mjs` scripts (66KB/8KB). Jason's local `impeccable-design` adaptation is v1.0.0 (May 2026, ~29 rules, stale `teach`/`craft` command set) — any refresh should build from upstream source, not re-adapt by hand.
- **Detector as the product:** running `npx -y impeccable detect` needs no API key. Findings split cleanly into true positives (genuine 4.1:1 low-contrast text, `transition: width` layout-thrash, the `.mirror-card::before` 3px side-stripe AI-tell — the exact pattern the tool exists to catch) and false positives (below).

## Detector false positives found (root-caused, with file:line)

1. **`overused-font` flags system font stacks — "Primary font: roboto" on rfeed.**
   rfeed's CSS is the canonical stack `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, ...`. Roboto is the 3rd fallback (renders only on Android); the primary is Segoe UI / -apple-system. Root cause: `cli/engine/rules/checks.mjs` `checkPageTypography()` — the static-HTML path regex-flattens the whole stack and flags *any* overused face as "Primary" (~L4192), while the browser path correctly resolves the first non-generic face with a 15% usage threshold (~L3934). Same site scanned as URL gives the opposite verdict. Fix drafted upstream: resolve primary per stack; skip stacks that open with a system-generic lead face.
2. **`flat-type-hierarchy` message contradicts its own threshold.** Rule fires on max/min ratio < 2.0, but prints "ratio N:1" against the *per-step* 1.25 guidance — a printed "ratio 1.8:1" looks compliant when the rule is complaining. Already filed upstream as issue #619 (3 defects: inherited sizes counted, frequency discarded, message vs code mismatch) — dedupe caught it, no duplicate filed.

## Workflow notes

- Static-html mode measures only DOM present in the HTML shell — client-rendered SPAs look flatter than they are. Browser mode (`detect <url>`) is ground truth for CSS-heavy apps.
- When a detector finding looks wrong, grep the engine source: the two engines (browser vs static-html) disagreeing on the same site is the tell that the finding is an engine artifact, not a site defect.
- Issue draft at `/tmp/imp_issue_systemstack.md` was prepared (repro file, root cause, suggested fix) but not filed — Jason's `gh` token was invalid in that shell (`gh auth status` → "token invalid"; re-auth needed). Filing is gated on the user anyway per the skill's "offer to file, don't auto-spam" rule.
