---
name: github-workflow-code-review
description: "Review PRs: diffs, inline comments via gh or REST."
version: 1.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [GitHub, Code-Review, Pull-Requests, Git, Quality]
    related_skills: [github-workflow]
---

# GitHub Code Review

Perform code reviews on local changes before pushing, or review open PRs on GitHub. Most of this skill uses plain `git` — the `gh`/`curl` split only matters for PR-level interactions.

## Prerequisites

- Authenticated with GitHub (see [auth.md](auth.md))
- Inside a git repository

### Setup (for PR interactions)

```bash
if command -v gh &>/dev/null && gh auth status &>/dev/null; then
  AUTH="gh"
else
  AUTH="git"
  if [ -z "$GITHUB_TOKEN" ]; then
    if [ -f ~/.hermes/.env ] && grep -q "^GITHUB_TOKEN=" ~/.hermes/.env; then
      GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" ~/.hermes/.env | head -1 | cut -d= -f2 | tr -d '\n\r')
    elif grep -q "github.com" ~/.git-credentials 2>/dev/null; then
      GITHUB_TOKEN=$(grep "github.com" ~/.git-credentials 2>/dev/null | head -1 | sed 's|https://[^:]*:\([^@]*\)@.*|\1|')
    fi
  fi
fi

REMOTE_URL=$(git remote get-url origin)
OWNER_REPO=$(echo "$REMOTE_URL" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
OWNER=$(echo "$OWNER_REPO" | cut -d/ -f1)
REPO=$(echo "$OWNER_REPO" | cut -d/ -f2)
```

---

## 1. Reviewing Local Changes (Pre-Push)

This is pure `git` — works everywhere, no API needed.

### Get the Diff

```bash
# Staged changes (what would be committed)
git diff --staged

# All changes vs main (what a PR would contain)
git diff main...HEAD

# File names only
git diff main...HEAD --name-only

# Stat summary (insertions/deletions per file)
git diff main...HEAD --stat
```

### Review Strategy

1. **Get the big picture first:**

```bash
git diff main...HEAD --stat
git log main..HEAD --oneline
```

2. **Review file by file** — use `read_file` on changed files for full context, and the diff to see what changed:

```bash
git diff main...HEAD -- src/auth/login.py
```

3. **Check for common issues:**

```bash
# Debug statements, TODOs, console.logs left behind
git diff main...HEAD | grep -n "print(\|console\.log\|TODO\|FIXME\|HACK\|XXX\|debugger"

# Large files accidentally staged
git diff main...HEAD --stat | sort -t'|' -k2 -rn | head -10

# Secrets or credential patterns
git diff main...HEAD | grep -in "password\|secret\|api_key\|token.*=\|private_key"

# Merge conflict markers
git diff main...HEAD | grep -n "<<<<<<\|>>>>>>\|======="
```

4. **Present structured feedback** to the user.

### Review Output Format

When reviewing local changes, present findings in this structure:

```
## Code Review Summary

### Critical
- **src/auth.py:45** — SQL injection: user input passed directly to query.
  Suggestion: Use parameterized queries.

### Warnings
- **src/models/user.py:23** — Password stored in plaintext. Use bcrypt or argon2.
- **src/api/routes.py:112** — No rate limiting on login endpoint.

### Suggestions
- **src/utils/helpers.py:8** — Duplicates logic in `src/core/utils.py:34`. Consolidate.
- **tests/test_auth.py** — Missing edge case: expired token test.

### Looks Good
- Clean separation of concerns in the middleware layer
- Good test coverage for the happy path
```

---

## 2. Reviewing a Pull Request on GitHub

### View PR Details

**With gh:**

```bash
gh pr view 123
gh pr diff 123
gh pr diff 123 --name-only
```

**With git + curl:**

```bash
PR_NUMBER=123

# Get PR details
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER \
  | python3 -c "
import sys, json
pr = json.load(sys.stdin)
print(f\"Title: {pr['title']}\")
print(f\"Author: {pr['user']['login']}\")
print(f\"Branch: {pr['head']['ref']} -> {pr['base']['ref']}\")
print(f\"State: {pr['state']}\")
print(f\"Body:\n{pr['body']}\")"

# List changed files
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER/files \
  | python3 -c "
import sys, json
for f in json.load(sys.stdin):
    print(f\"{f['status']:10} +{f['additions']:-4} -{f['deletions']:-4}  {f['filename']}\")"
```

### Check Out PR Locally for Full Review

This works with plain `git` — no `gh` needed:

```bash
# Fetch the PR branch and check it out
git fetch origin pull/123/head:pr-123
git checkout pr-123

# Now you can use read_file, search_files, run tests, etc.

# View diff against the base branch
git diff main...pr-123
```

**With gh (shortcut):**

```bash
gh pr checkout 123
```

### Leave Comments on a PR

**General PR comment — with gh:**

```bash
gh pr comment 123 --body "Overall looks good, a few suggestions below."
```

**General PR comment — with curl:**

```bash
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/issues/$PR_NUMBER/comments \
  -d '{"body": "Overall looks good, a few suggestions below."}'
```

### Leave Inline Review Comments

**Single inline comment — with gh (via API):**

```bash
HEAD_SHA=$(gh pr view 123 --json headRefOid --jq '.headRefOid')

gh api repos/$OWNER/$REPO/pulls/123/comments \
  --method POST \
  -f body="This could be simplified with a list comprehension." \
  -f path="src/auth/login.py" \
  -f commit_id="$HEAD_SHA" \
  -f line=45 \
  -f side="RIGHT"
```

**Single inline comment — with curl:**

```bash
# Get the head commit SHA
HEAD_SHA=$(curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['head']['sha'])")

curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER/comments \
  -d "{
    \"body\": \"This could be simplified with a list comprehension.\",
    \"path\": \"src/auth/login.py\",
    \"commit_id\": \"$HEAD_SHA\",
    \"line\": 45,
    \"side\": \"RIGHT\"
  }"
```

### Submit a Formal Review (Approve / Request Changes)

**With gh:**

```bash
gh pr review 123 --approve --body "LGTM!"
gh pr review 123 --request-changes --body "See inline comments."
gh pr review 123 --comment --body "Some suggestions, nothing blocking."
```

**With curl — multi-comment review submitted atomically:**

```bash
HEAD_SHA=$(curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['head']['sha'])")

curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER/reviews \
  -d "{
    \"commit_id\": \"$HEAD_SHA\",
    \"event\": \"COMMENT\",
    \"body\": \"Code review from Hermes Agent\",
    \"comments\": [
      {\"path\": \"src/auth.py\", \"line\": 45, \"body\": \"Use parameterized queries to prevent SQL injection.\"},
      {\"path\": \"src/models/user.py\", \"line\": 23, \"body\": \"Hash passwords with bcrypt before storing.\"},
      {\"path\": \"tests/test_auth.py\", \"line\": 1, \"body\": \"Add test for expired token edge case.\"}
    ]
  }"
```

Event values: `"APPROVE"`, `"REQUEST_CHANGES"`, `"COMMENT"`

The `line` field refers to the line number in the *new* version of the file. For deleted lines, use `"side": "LEFT"`.

---

## 3. Review Checklist

When performing a code review (local or PR), systematically check:

### Correctness
- Does the code do what it claims?
- Edge cases handled (empty inputs, nulls, large data, concurrent access)?
- Error paths handled gracefully?

### Security
- No hardcoded secrets, credentials, or API keys
- Input validation on user-facing inputs
- No SQL injection, XSS, or path traversal
- Auth/authz checks where needed

### Code Quality
- Clear naming (variables, functions, classes)
- No unnecessary complexity or premature abstraction
- DRY — no duplicated logic that should be extracted
- Functions are focused (single responsibility)

### Testing
- New code paths tested?
- Happy path and error cases covered?
- Tests readable and maintainable?

### Performance
- No N+1 queries or unnecessary loops
- Appropriate caching where beneficial
- No blocking operations in async code paths

### Documentation
- Public APIs documented
- Non-obvious logic has comments explaining "why"
- README updated if behavior changed

---

## 4. Pre-Push Review Workflow

When the user asks you to "review the code" or "check before pushing":

1. `git diff main...HEAD --stat` — see scope of changes
2. `git diff main...HEAD` — read the full diff
3. For each changed file, use `read_file` if you need more context
4. Apply the checklist above
5. Present findings in the structured format (Critical / Warnings / Suggestions / Looks Good)
6. If critical issues found, offer to fix them before the user pushes

---

## 5. PR Review Workflow (End-to-End)

When the user asks you to "review PR #N", "look at this PR", or gives you a PR URL, follow this recipe:

### Step 1: Set up environment

```bash
source "${HERMES_HOME:-$HOME/.hermes}/scripts/gh-env.sh"
# Or run the inline setup block from the top of this skill
```

### Step 2: Gather PR context

Get the PR metadata, description, and list of changed files to understand scope before diving into code.

**With gh:**
```bash
gh pr view 123
gh pr diff 123 --name-only
gh pr checks 123
```

**With curl:**
```bash
PR_NUMBER=123

# PR details (title, author, description, branch)
curl -s -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$GH_OWNER/$GH_REPO/pulls/$PR_NUMBER

# Changed files with line counts
curl -s -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$GH_OWNER/$GH_REPO/pulls/$PR_NUMBER/files
```

### Step 3: Check out the PR locally

This gives you full access to `read_file`, `search_files`, and the ability to run tests.

```bash
git fetch origin pull/$PR_NUMBER/head:pr-$PR_NUMBER
git checkout pr-$PR_NUMBER
```

### Step 4: Read the diff and understand changes

```bash
# Full diff against the base branch
git diff main...HEAD

# Or file-by-file for large PRs
git diff main...HEAD --name-only
# Then for each file:
git diff main...HEAD -- path/to/file.py
```

For each changed file, use `read_file` to see full context around the changes — diffs alone can miss issues visible only with surrounding code.

### Step 5: Run automated checks locally (if applicable)

```bash
# Run tests if there's a test suite
python -m pytest 2>&1 | tail -20
# or: npm test, cargo test, go test ./..., etc.

# Run linter if configured
ruff check . 2>&1 | head -30
# or: eslint, clippy, etc.
```

### Step 6: Apply the review checklist (Section 3)

Go through each category: Correctness, Security, Code Quality, Testing, Performance, Documentation.

### Step 7: Post the review to GitHub

Collect your findings and submit them as a formal review with inline comments.

**With gh:**
```bash
# If no issues — approve
gh pr review $PR_NUMBER --approve --body "Reviewed by Hermes Agent. Code looks clean — good test coverage, no security concerns."

# If issues found — request changes with inline comments
gh pr review $PR_NUMBER --request-changes --body "Found a few issues — see inline comments."
```

**With curl — atomic review with multiple inline comments:**
```bash
HEAD_SHA=$(curl -s -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$GH_OWNER/$GH_REPO/pulls/$PR_NUMBER \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['head']['sha'])")

# Build the review JSON — event is APPROVE, REQUEST_CHANGES, or COMMENT
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$GH_OWNER/$GH_REPO/pulls/$PR_NUMBER/reviews \
  -d "{
    \"commit_id\": \"$HEAD_SHA\",
    \"event\": \"REQUEST_CHANGES\",
    \"body\": \"## Hermes Agent Review\n\nFound 2 issues, 1 suggestion. See inline comments.\",
    \"comments\": [
      {\"path\": \"src/auth.py\", \"line\": 45, \"body\": \"🔴 **Critical:** User input passed directly to SQL query — use parameterized queries.\"},
      {\"path\": \"src/models.py\", \"line\": 23, \"body\": \"⚠️ **Warning:** Password stored without hashing.\"},
      {\"path\": \"src/utils.py\", \"line\": 8, \"body\": \"💡 **Suggestion:** This duplicates logic in core/utils.py:34.\"}
    ]
  }"
```

### Step 8: Also post a summary comment

In addition to inline comments, leave a top-level summary so the PR author gets the full picture at a glance. Use the review output format from `references/review-output-template.md`.

**With gh:**
```bash
gh pr comment $PR_NUMBER --body "$(cat <<'EOF'
## Code Review Summary

**Verdict: Changes Requested** (2 issues, 1 suggestion)

### 🔴 Critical
- **src/auth.py:45** — SQL injection vulnerability

### ⚠️ Warnings
- **src/models.py:23** — Plaintext password storage

### 💡 Suggestions
- **src/utils.py:8** — Duplicated logic, consider consolidating

### ✅ Looks Good
- Clean API design
- Good error handling in the middleware layer

---
*Reviewed by Hermes Agent*
EOF
)"
```

### Step 9: Clean up

```bash
git checkout main
git branch -D pr-$PR_NUMBER
```

### Decision: Approve vs Request Changes vs Comment

- **Approve** — no critical or warning-level issues, only minor suggestions or all clear
- **Request Changes** — any critical or warning-level issue that should be fixed before merge
- **Comment** — observations and suggestions, but nothing blocking (use when you're unsure or the PR is a draft)

---

## 6. Second-Opinion Review (User Shares a PR Link)

When the user drops a PR URL — "look at this", "what do you think?", "should I push back?" — they are usually asking you to **react to existing reviewer feedback**, not to be the primary reviewer. The workflow differs from Section 5 in three ways:

1. **Read the existing review thread first.** The maintainer has already done work; you don't want to re-litigate points they covered well, and you want to find gaps they missed.
2. **Form an independent verdict.** Don't rubber-stamp. Call out where you agree, where you disagree, and where the reviewer over-reached.
3. **Verify reviewer claims against the actual code.** A reviewer's "this column is unconstrained" is much sharper when you can quote the file and line where the unconstrained column lives.

### Step 1: Read the existing review thread

```bash
# Public repos: no auth needed
curl -fsSL "https://api.github.com/repos/$OWNER/$REPO/issues/$PR_NUMBER/comments" \
  | python3 -c "
import sys, json
for c in json.load(sys.stdin):
    print('---', c['user']['login'], '---')
    print(c['body'])
    print()
"
```

The `/issues/N/comments` endpoint returns top-level PR conversation comments **including formal reviews** (their `body` contains the review verdict + inline-comment text). The `/pulls/N/comments` endpoint is for *posted* inline review comments. Different endpoints, both useful — the existing skill's POST examples use the inline-comments one, but for *reading* the existing review verdict you want the issues-comments one.

### Step 2: Grab the raw diff (no auth needed for public repos)

```bash
curl -fsSL "https://patch-diff.githubusercontent.com/raw/$OWNER/$REPO/pull/$PR_NUMBER.patch" -o /tmp/pr$N.patch
```

This is a clean unified diff, no API pagination, no rate limit, and `git am`-able. On machines without `gh` installed, it's the fastest path to a real diff.

### Step 3: Verify reviewer claims against the local code

If the local repo is checked out, fetch the PR branch and read the actual code the reviewer is talking about. Quote the line in your response — "Reviewer said `source TEXT` is unconstrained — verified, `store.py:282-295` defines `health_sources.source_slug` but the new tables don't reference it" is actionable; "the schema is bad" is not.

```bash
cd ~/projects/<repo>
git fetch origin pull/$PR_NUMBER/head:pr-$PR_NUMBER
git checkout pr-$PR_NUMBER
# Now use search_files / read_file to verify reviewer claims
```

### Step 4: Categorize each review point

For every issue the existing reviewer raised (and every issue they *missed*):

- ✅ **Agree — must fix in code.** (e.g. composite PK bug, FK missing)
- 🟡 **Agree — must fix, but it's a docs/contract issue, not a code one.** (e.g. "synthetic ID recipe for unidentified datapoints is undocumented")
- 🟢 **Agree — nice to have, defer to follow-up PR.** (e.g. "rename `google_health_samples` to `health_samples`")
- 🟣 **Disagree — reviewer is over-reaching.** (e.g. "raw payloads should not bypass raw_records" when the right answer is lineage, not banning `metadata_json`)

The 🟣 bucket is the most valuable. It defends the author's autonomy against scope creep while still respecting the reviewer's valid points.

### Step 5: Identify gaps the reviewer missed

Common misses on schema/contract/foundation PRs:

- **Tests that don't exercise the risky contracts.** "Test passed" but no test for duplicate IDs across sources, no test for empty `name` fields, no test for unknown-source rejection.
- **Migration pattern.** Will *this* PR's view/table changes apply to existing user DBs? `CREATE VIEW IF NOT EXISTS` does **not** update existing views — a future PR that changes the view will need a versioned migration runner.
- **Source-row seeding.** If the new tables reference `health_sources` but the source rows aren't seeded in the new tables' default definitions, the migration breaks fresh installs while passing CI.
- **Future PRs in the series.** The PR claims "PR #5 will extend this" — does the current code path make that extension clean, or does PR #5 have to do a destructive migration?

### Step 6: Foundation-locking review lens

For PRs that are the first in a multi-PR series, schema contracts, or public API surfaces, the standard Section 3 checklist (Correctness/Security/Quality/Testing/Performance/Documentation) is necessary but not sufficient. Add a **future-coupling lens**:

- Will this PK/constraint still work when source #4 lands?
- Will this table/column name still make sense if a new provider joins?
- Is the migration pattern additive-only, or does it require destructive ops later?
- If a synthetic ID is used, is the recipe documented in code/tests (not just in the PR description)?

### Step 7: Deliver the verdict

Same review-output template as Section 5 (Critical / Warnings / Suggestions / Looks Good), but add a leading line: **"My verdict: agree with reviewer / agree in part / disagree on the following."** Then the categorized list. End with a recommended path forward ("Land as revised PR fixing #1, #2, #3, and #5 in code; document #4 and #6; defer #8").

### Step 8: Produce the revised patch (when the user says "yes, draft it")

When the verdict is "agree on most points, here's the path forward" and the user wants a concrete revised version, the workflow is:

1. **Apply edits to the working copy** — `patch` / `write_file` on the local clone (the repo is usually already checked out at the PR branch). The user's local branch is the review surface; don't write to `/tmp` files they can't `git diff`.
2. **Run the test suite** to confirm fixes work and the suite is still green. Record the before/after counts.
3. **Capture the diff** for sharing:
   ```bash
   git diff -- <changed_files> > /tmp/prN_revised.patch
   ```
   Filter to just the files you touched — exclude pre-existing dirty files that were dirty before you started (`git status` first; if `.githooks/pre-commit` or similar was already modified, leave it out of the patch).
4. **Verify the patch is self-contained and applies cleanly** from a clean HEAD:
   ```bash
   git checkout -- <files>
   git apply --check /tmp/prN_revised.patch
   git apply /tmp/pr10_revised.patch
   python -m pytest tests/ -q
   ```
   If `git apply` fails, the patch has stale-context issues — fix them in the source, regenerate. Never hand a user a patch that doesn't apply.
5. **Leave the working copy in the revised state** so the user can `git diff` the three files directly. They'll review the diff before committing.
6. **Deliver** with: patch path + size, stat summary, test count delta, validation matrix, and an explicit "what is NOT addressed" list (anything the verdict deferred to follow-up PRs).

### Pitfalls

- **Don't read the existing review first then pretend to have an independent opinion.** That's just summarising. Your job is to add signal — what they missed, where they overreached, what's actually blocking vs nice-to-have.
- **The PR description and the reviewer's framing may not match.** The PR says "additive only" — the reviewer found a non-additive case. The PR says "covered by tests" — the reviewer found a missing test. Read both, then verify against the code.
- **Don't take sides reflexively.** The author and the reviewer can both be right. The author might be missing a real blocker; the reviewer might be asking for things that belong in a follow-up PR. The point of a second opinion is to judge the *substance*, not to defend either party.
- **SQLite FK enforcement is per-connection.** When a schema declares `REFERENCES ... ON DELETE CASCADE`, the FK is only enforced on connections that have `PRAGMA foreign_keys = ON`. A common bug pattern: a migration module sets the pragma on its own connection inside `_configure()`, but the public `connect()` API opens a *different* connection and never sets the pragma. The result: FKs are silently bypassed in production code paths, even though the schema looks correct and the migration path "works." If the new tables introduce FKs, verify the pragma is set on the connection that callers actually use. Schema-review catch: ask the reviewer (or yourself) to write a test that confirms the FK fires — if FK-violating inserts are accepted, the pragma is off in that connection.
