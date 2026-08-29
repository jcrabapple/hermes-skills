# Deep Audit Scoring Rubric

Use this rubric during weekly deep audits of the skill library.
Score each skill 1-5 on each dimension, for a max of 50 points.

## Dimensions

### 1. Accuracy (1-5)
Do the commands, API calls, and examples in the skill actually work?
- 5: All examples verified working in recent sessions
- 3: Most work, some have minor issues
- 1: Fundamental examples are broken or outdated

### 2. Completeness (1-5)
Does the skill cover the full happy path and common variants?
- 5: All common use cases documented with examples
- 3: Main path covered, edge cases missing
- 1: Gaping holes in coverage

### 3. Pitfall Coverage (1-5)
Are known failure modes documented as explicit warnings?
- 5: Every friction signal from sessions is already a documented pitfall
- 3: Some pitfalls documented, agents still discover new ones
- 1: No pitfalls section at all

### 4. Step Ordering (1-5)
Is the sequence of operations logical and correct?
- 5: Steps flow naturally, prerequisites before usage
- 3: Mostly logical but some reordering needed
- 1: Steps are out of order or contradictory

### 5. Toolset Efficiency (1-5)
Does the skill use the right tool for the job?
- 5: Optimal tool choices, no unnecessary steps
- 3: Works but could be more efficient
- 1: Wrong tools causing extra workarounds

### 6. Trigger Precision (1-5)
Does the description fire at the right times and not fire at wrong times?
- 5: Precise triggers, never misfires
- 3: Usually right, sometimes triggered inappropriately
- 1: Vague description, constant misfires

### 7. Verification (1-5)
Does the skill include "how to check it worked" steps?
- 5: Every operation has a verification step
- 3: Some verifications, some missing
- 1: No way to confirm success

### 8. Error Recovery (1-5)
Does the skill document what to do when things fail?
- 5: Clear recovery paths for all documented failures
- 3: Some recovery guidance
- 1: "Figure it out yourself"

### 9. Freshness (1-5)
Is the information current? (versions, endpoints, flags)
- 5: Everything up-to-date
- 3: Mostly current, some stale details
- 1: API versions, endpoints, or flags are outdated

### 10. Reusability (1-5)
Does the skill work across contexts, not just one specific task?
- 5: Broadly reusable, not tied to one session
- 3: Reusable within its domain
- 1: Hard-coded to one specific use case

## Score Interpretation

| Score | Rating | Action |
|-------|--------|--------|
| 40-50 | Production-ready | Minor tweaks only |
| 30-39 | Good foundation | Target specific dimension gaps |
| 20-29 | Needs work | Significant patching required |
| 10-19 | Fundamental issues | Consider rewrite |
| Below 10 | Broken | Deprecate or rebuild |

## Auto-Patch Threshold

Skills scoring ≤ 3 on **any** dimension are auto-patch candidates.
Skills scoring ≤ 2 on **any** dimension are urgent.
