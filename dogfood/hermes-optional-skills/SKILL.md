---
name: hermes-optional-skills
description: Discover, inspect, evaluate, and install optional Hermes Agent skills that aren't bundled by default. Use when the user mentions a skill they heard about (often from Teknium's X announcements), wants to browse available optional skills, or needs to research/install a skill from the Hermes repo.
---

# Hermes Optional Skills

Optional skills are **not bundled** with Hermes by default — they live in the source repository at `optional-skills/<category>/<name>/` and must be discovered and installed separately. The user often discovers them from Teknium's announcements on X, community posts, or the Hermes docs.

## When to Use

- User shares a link to an announcement about a new Hermes skill
- User mentions a skill by name that isn't in the installed skills list (`skills_list`)
- User wants to browse available optional skills
- After a Hermes update, checking what new optional skills exist

## Discovering

### GitHub Repository (authoritative source)

Optional skills live in the `optional-skills/` directory of `NousResearch/hermes-agent`, organized by category (e.g. `security/unbroker/`).

**List optional skill categories:**
```bash
curl -fsSL "https://api.github.com/repos/NousResearch/hermes-agent/contents/optional-skills" | python3 -c "import sys,json; [print(f'{x[\"type\"]:<4} {x[\"name\"]}') for x in json.load(sys.stdin)]"
```

**List skills in a category:**
```bash
curl -fsSL "https://api.github.com/repos/NousResearch/hermes-agent/contents/optional-skills/<category>" | python3 -c "import sys,json; [print(f'{x[\"type\"]:<4} {x[\"name\"]}') for x in json.load(sys.stdin)]"
```

**Inspect a skill's SKILL.md (raw URL pattern):**
```
https://raw.githubusercontent.com/NousResearch/hermes-agent/main/optional-skills/<category>/<name>/SKILL.md
```

Use `web_extract` on the raw URL, or `curl -fsSL` in terminal. The full SKILL.md can be long — `web_extract` returns head+tail with the full text saved to disk for pagination.

**List a skill's files** (to find `scripts/`, `references/`, `templates/`, `tests/`):
```bash
curl -fsSL "https://api.github.com/repos/NousResearch/hermes-agent/contents/optional-skills/<category>/<name>" | python3 -c "import sys,json; [print(f'{x[\"type\"]:<4} {x[\"name\"]}') for x in json.load(sys.stdin)]"
```

### Hermes CLI

```bash
hermes skills browse --source official    # Browse official optional skills
hermes skills search <name>               # Search by keyword
hermes skills inspect <source/path>       # Preview before installing
```

If the CLI is unavailable, the GitHub repo approach above is the fallback.

## Evaluating

When researching an optional skill for the user, check:

1. **SKILL.md frontmatter** — description, version, author, license, platforms, prerequisites
2. **Prerequisites** — required commands, API keys, credentials (in `prerequisites.commands` field)
3. **Script structure** — `scripts/`, `references/`, `templates/` directories
4. **Security** — data handling, external APIs, what credentials it needs, where data is stored, encryption
5. **Test suite** — `tests/` or `scripts/run_tests.sh`
6. **Autonomy model** — is it hands-off, does it require human-in-the-loop steps, what are the human touchpoints?

Summarize for the user: what it does, prerequisites, key commands, how to run, and any cost/security considerations.

## Installing

```bash
hermes skills install official/<category>/<name>
```

Or manually: copy the skill directory to `~/.hermes/skills/`.

After installation, verify with `skills_list` or `skill_view(name='<skill-name>')`.

## Researching from a tweet

When the user shares an X/Twitter link about a Hermes skill:

1. Use `nanogpt_x_search` or `browser_navigate` to read the tweet content
2. Look for a GitHub URL in the tweet or quoted tweet — it often points to `github.com/NousResearch/hermes-agent/tree/main/optional-skills/<category>/<name>`
3. Extract the category and skill name from the URL path
4. Fetch the raw SKILL.md via `web_extract` on the raw.githubusercontent.com URL
5. List the skill directory via GitHub API to find scripts/references/templates
6. Summarize findings and ask if the user wants to install

## When the Official Tree Has No Match

If the user is looking for a skill the official `optional-skills/` tree doesn't have (e.g. third-party memory tools, Discord-announced plugins, experimental work not yet merged), they are often looking for community-built skills which live outside NousResearch/hermes-agent. Load `hermes-community-registry` instead — it searches the babylondreams.de community registry (490+ entries synced from Discord, covering skills/plugins/tools/agents that aren't in the official tree). Cross-check there before telling the user "nothing exists."

## See Also

- `references/known-optional-skills.md` — Notes on researched optional skills
- `hermes-community-registry` skill — broader community registry at babylondreams.de (490+ entries from Discord). Use as fallback when the official tree has no match.
- Hermes Agent docs: https://hermes-agent.nousresearch.com/docs
- Skills catalog: https://github.com/NousResearch/hermes-agent/blob/main/website/docs/reference/skills-catalog.md
- Hermes docs `/llms.txt` endpoint: https://hermes-agent.nousresearch.com/docs/llms.txt
