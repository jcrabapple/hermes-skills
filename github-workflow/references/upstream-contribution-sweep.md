# Upstream contribution sweep

For "study this repo and contribute" requests against a repo the user doesn't own: fork, hunt bugs, ship independent fixes as separate PRs, then propose features grounded in the project's real contract surface.

## Procedure

1. **Clone upstream (or the user's fork if they have one) and read for structure**: build files, CI workflow definitions, the test tree, and any roadmap/issues marked planned. The CI workflow file tells you exactly which checks a PR must pass — run those same targets locally, not a subset you picked.
2. **Establish a green baseline first**: run the full test suite on untouched code and record the pass count. A later "new test fails" claim is only honest against a baseline you actually ran.
3. **Hunt bugs by reading, not guessing**: pick one subsystem at a time, trace a real code path end to end, and look for the gap between what the client assumes and what the backend sends. For a client-of-a-server project, diff the server's contract surface against what the client handles (see "Contract-surface diff" below).
4. **Verify each suspect against the dependency's source before calling it a bug.** A behavior that looks wrong in the client is often correct handling of a backend event you haven't read the producer of. Grep the backend repo for the event/method producer and read the lifecycle before writing a repro.
5. **One branch and one PR per independent fix.** Squashing unrelated fixes into one PR blocks the whole review; a maintainer can merge one clean fix and sit on another. Branch names `fix/<short-slug>`.
6. **Repro test first**: write a test that fails on the current code for the right reason, then fix, then confirm the test passes. If the project can't run a targeted test locally (heavy toolchain), state which checks were run and which weren't in the PR body — never imply full coverage.
7. **Run the project's own CI targets locally across all branches combined before pushing** — a build/lint failure on a combination of branches burns a push cycle per fix.
8. **Open the PRs with the project's PR style** (check recently merged PRs for body format), then check `gh pr checks`. See the first-contribution gate below before interpreting the result.
9. **Feature proposals after the fixes**: ground every idea in the backend's actual capabilities (grep the contract/method catalogs), check the project's roadmap and open/draft PRs so you don't propose what's already in flight, and rank by effort vs. user value. Offer to open a design issue for anything large rather than PR-ing it cold.

## Reporting findings as issues (no PR requested)

When the user asks to "file the issues" for a reviewed repo — either instead of PRs or before attempting fixes:

- **One issue per root cause, never one mega-issue.** A maintainer closes or fixes each independently; multiple unrelated bugs in one body get partially addressed and lose the rest. Link related issues to each other.
- **Lead every issue with an exact file+line reference and a runnable repro** (clone/install commands plus the observed error output, verbatim). An issue the maintainer can paste into a shell gets triaged first; prose-only bug descriptions get triaged never.
- **Include the version/commit, environment, and a suggested fix** pointing at the mechanism (which call, which flag), not a full patch — a suggested-fix paragraph shows the root cause was traced, not guessed. Close by offering a PR.
- **Draft long issue bodies in a scratch file and pass `--body-file`**; verify creation with `gh issue list` (or `gh issue view`) before telling the user the issue exists — a failed `gh issue create` prints the error inline and a summary without it looks like success.

## Keeping an eye on a studied repo

After filing issues or evaluating a repo the user wants tracked:

- **`gh` has no `watch` porcelain — subscribe via the REST API**: `gh api -X PUT repos/OWNER/REPO/subscription -f subscribed=true`. Verify by re-running without `-X PUT` (GET returns the subscription state). This routes issue/PR notifications to the user's GitHub email.
- **Rate the repo in GitRadar** (`cd ~/workspace/gitradar-hermes && python3 scripts/gitradar-feedback.py rate OWNER/REPO useful`) so it re-surfaces in future repo-discovery runs, and record the evaluation outcome (issues filed, subscribe state) in Mnemosyne for the follow-up check.

## Feature-proposal issues (before opening one)

When proposing a feature to an upstream (issue-first, per the big-feature-pr-sequence pattern), the proposal must read the upstream's actual code, not just its UI or docs:

- **Verify the feature's prerequisites in the server/contract layer before writing.** An "already exists" assumption that is wrong (e.g. a per-surface behavior hook that only fires for one client mode, a config key you can't name yet) forces maintainer corrections and redraws. Mark every unverified integration point explicitly "to check" in the issue rather than asserting it.
- **Check open PRs and other contributors, not just the roadmap.** If a maintainer pointed another contributor at an overlapping piece (e.g. audio focus, a shared settings toggle), frame your proposal as building on that work and coordinate in the issue — don't duplicate it; two people writing the same setting is the failure mode.
- **Prefer reuse of the project's own extension surface** (bot/profile/plugin mechanisms, existing editor UI, single config write instead of N toggle calls) over proposing new UI or endpoints. State what each setup step reuses and what's genuinely new.
- **Propose PR boundaries that match the project's contributing rules** (one feature per PR, test gates, screenshot requirements) and sequence the PRs by dependency, flagging any that must wait on another contributor's in-flight work.
- **Flag boundary decisions as questions for the maintainer** (naming/visibility of new entities, strictness of default permission sets, shared vs. separate settings) rather than silently picking; end the issue with a short question list.

## First-contribution CI gate

On repos where the (or a) author has no prior merged contributions, GitHub Actions does not run on their PRs until a maintainer approves the workflow run. `gh pr checks` shows "no checks reported on the branch" — this is the gate, not a CI failure. Do not re-push or retry to trigger CI; tell the user CI awaits maintainer approval and verify the checks appear later if asked.

## Contract-surface diff (client-of-a-server feature gaps)

To find features a client is missing (and to ground feature proposals):

- Extract the server's full method/event catalog from its contract-definition files (the client typically has a generated mirror; both work). List every method and event name.
- Grep the client source for each name. The names with zero client hits are the feature-gap candidates; for each, read the server-side doc string to learn what it does.
- Filter candidates through: the project's own roadmap/draft PRs (already in flight), capabilities the platform can't support, and vendor-specific features with no audience outside the vendor's hosted service.

A full catalog dump is a session artifact, not a deliverable — the deliverable is the ranked gap list with a one-line capability note per item.
