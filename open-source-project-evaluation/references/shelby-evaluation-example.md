# Example Evaluation: Shelby (sk16er/shelby)

**Session:** 2026-05-07
**Evaluated when user said:** "Tell me what you think about this AI terminal assistant"
**URL:** https://github.com/sk16er/shelby

## Project Profile

- **Stars:** 2 | **Forks:** 0 | **Watchers:** 0
- **Created:** 2026-05-07 (today — day of eval)
- **Contributors:** 1 (Shushank, solo dev)
- **Language:** Python | **License:** MIT
- **Version:** 0.1.1
- **Python:** 3.11+

## Architecture

Click-based CLI with Rich for formatting. Provider abstraction pattern supporting OpenAI, Anthropic, Google Gemini, and Ollama. Config stored in `~/.shelby/config.toml` (toml format), API keys in system keyring via `keyring` library. History as JSON file capped at 1000 entries.

## Strengths

1. **Good CLI design choices:** Click + Rich is the right stack. Colored risk panels, spinners, clear confirmation prompts. Good UX flow.
2. **Multi-provider from day one:** Not locked into one LLM. Setup wizard covers 4 providers with sensible defaults.
3. **Security-aware config:** API keys go to system keyring, `~/.shelby` chmod'd 700, config file chmod'd 600. Rare attention for v0.1.
4. **3-tier safety system:** Escalating confirmation — SAFE (Enter), CAUTION (type 'y'), DANGER (retype command). Forces deliberate action on destructive operations.
5. **Useful subcommands:** `explain` (break down any command), `fix` (last failed command), `history` (search past sessions).
6. **REPL with context persistence:** Remembers previous output for multi-turn interactions.
7. **Clean README:** Good demo GIFs, clear installation, well-organized docs.

## Weaknesses

1. **Safety is keyword-based, not semantic:** `classify_command` does `command.lower().startswith("rm -rf")` — no LLM classification, no context awareness. `DROP TABLE users` won't flag unless the SQL starts the command string. `rm ./-rf` bypasses.
2. **"Semantic search" is not semantic:** `semantic_search_history` dumps 50 history entries into the LLM prompt and asks it to find relevant ones. No embeddings. No vector index. It's expensive keyword matching via LLM.
3. **No streaming:** Long commands show a spinner then dump all output at once. No real-time progress.
4. **No shell integration:** No zsh/bash autocomplete, no shell hook, no alias. You type `shelby "do thing"` not just naturally in your terminal.
5. **Very early stage:** 2 stars, 0 forks, 1 contributor, created today. No test suite visible, no CI/CD. Competing with shell-gpt (well-established), Warp (well-funded), Fig (acquired).
6. **`pip install` is CAUTION tier:** Not wrong per se, but installing arbitrary packages is a real supply-chain risk. Could argue for DANGER.

## Verdict

"Well-executed MVP of a solved problem, not a novel breakthrough. Architecture is clean and UX decisions show someone who's used terminal tools. If Shushank sticks with it and adds embedding-based history, real semantic safety classification, and shell integration, it could carve a niche. As of today it's a nice alternative to shell-gpt with better safety UX."
