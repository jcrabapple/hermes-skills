---
name: gitradar-rate
description: Rate a GitRadar-discovered repo as useful, noise, or duplicate to train the scoring system
trigger: rate|gitradar rate|gitradar-rate
---

# GitRadar Rate

Rate a repository discovered by GitRadar to train the discovery scoring system.

## Usage

From any Hermes chat, say:
```
/rate owner/repo useful
/rate owner/repo noise
/rate owner/repo duplicate
```

### Digest label to rating mapping

The daily GitRadar digest uses ADOPT/EXTRACT labels (not user-action verbs).
When a user replies to the digest with a natural action like "adopt X" or "note
X", map it to the closest rating category:

| User says | Digest label | Rate as |
|-----------|-------------|---------|
| "adopt", "useful", "keep this one" | ADOPT | `useful` |
| "extract", "interesting", "save for later" | EXTRACT | `useful` |
| "noise", "junk", "not relevant" | (n/a) | `noise` |
| "duplicate", "fork of X" | (n/a) | `duplicate` |

Both ADOPT and EXTRACT repos the user expresses interest in should be rated
`useful` - the distinction is the scoring system's, not the user's. The user
expressing "adopt this" or "this is useful" is binary signal: positive or
negative.

## Workflow

1. When the user says "rate" followed by a repo name and rating category
2. Run the feedback script:
   ```bash
   cd ~/workspace/gitradar-hermes && python3 scripts/gitradar-feedback.py rate <repo> <useful|noise|duplicate>
   ```
3. Confirm the rating with the user: "✓ Rated owner/repo as useful"
4. Mention: "Ratings affect future scoring: useful +15, noise -20, duplicate -10"

## Rating Effects

- **useful** → +15 score boost. Similar repos get weighted higher in future runs
- **noise** → -20 score drop. Patterns from this repo are de-prioritized
- **duplicate** → -10 score drop. Marks known forks/duplicates

## Viewing Ratings

When the user asks "what have I rated" or "show ratings":
```bash
cd ~/workspace/gitradar-hermes && python3 scripts/gitradar-feedback.py list
```

For statistics: use `python3 scripts/gitradar-feedback.py stats`
