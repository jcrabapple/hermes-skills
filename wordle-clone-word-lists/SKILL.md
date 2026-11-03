---
name: wordle-clone-word-lists
description: Fix or set up proper answer and valid-guess word lists for a Wordle clone using official Wordle word sources.
---

# Wordle Clone Word Lists

Fix or set up proper word lists for a Wordle clone. The #1 mistake is using the full Scrabble dictionary as answer words, which includes obscure/non-English entries (PUTZA, AAPAS, ABMHO, etc.).

## Architecture

A proper Wordle clone needs TWO separate word lists:

1. **ANSWERS** — ~2,315 common English words that can be the daily answer. These are words an average English speaker would know.
2. **VALID** — ~12,972 total valid guess words (answers + ~10,657 additional words). Players can type any of these as guesses, but the game only picks answers from the smaller list.

## Source: Official Wordle Lists

GitHub repo: `Kinkelin/WordleCompetition` (most reliable)

```
# Answers (2315 words, alphabetical)
https://raw.githubusercontent.com/Kinkelin/WordleCompetition/main/data/official/shuffled_real_wordles.txt

# Valid guesses that are NEVER answers (10657 words)
https://raw.githubusercontent.com/Kinkelin/WordleCompetition/main/data/official/official_allowed_guesses.txt

# Combined (12972 words)
https://raw.githubusercontent.com/Kinkelin/WordleCompetition/main/data/official/combined_wordlist.txt
```

Note: The shuffled list has a comment line starting with `#` — filter those out.

## Implementation Pattern

```js
// ANSWERS: 2315 common words (uppercase for display)
const ANSWERS = ["ABACK","ABASE","ABATE",...,"ZESTY","ZONAL"];

// VALID: all 12972 valid guess words (lowercase for lookup)
const VALID = new Set(["aahed","aalii",...,"zymic"]);

// Pick random answer
function getRandomWord() {
  return ANSWERS[Math.floor(Math.random() * ANSWERS.length)].toUpperCase();
}

// Validate guess
if (!VALID.has(guess.toLowerCase())) { /* invalid */ }
```

## Common Mistakes

- Using full Scrabble/NASPA dictionary as answers (14K+ words, many non-English)
- Making VALID identical to ANSWERS (too restrictive — players can't guess valid but uncommon words)
- Using cfreshman/wordle-lexicon repo (URLs often 404)
- Forgetting to strip `#` comment lines from the Kinkelin files
