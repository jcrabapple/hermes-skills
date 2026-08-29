---
name: skill-cluster-consolidation
description: >-
  Audit and consolidate a cluster of overlapping skills. Use when the user asks
  to "clean up skills", "consolidate", "deduplicate", "rationalize", or "too many
  skills". Produces a trigger collision map, overlap analysis, unique-content
  preservation plan, and exact delete/merge/keep mapping. Triggers on: consolidate
  skills, skill audit, too many skills, deduplicate, clean up skills, rationalize.
---

# Skill Cluster Consolidation

Audit a group of related skills for overlap, trigger collisions, and consolidation opportunities. Produce a concrete plan identifying keepers, merges, and deletes — with exact absorbed-into mappings.

## When to Use

- User says "consolidate", "deduplicate", "clean up", or "too many skills"
- Skills share trigger keywords (e.g., 10 skills all fire on "resume")
- An orchestrator/routing skill exists that only points at siblings
- User installs a large batch and wants to rationalize

## Audit Procedure

### Phase 1: Inventory

1. List candidate skills via `skills_list(category=X)` or manual directory scan
2. For each skill, record: name, path, SKILL.md byte size, subdirectories (`references/`, `scripts/`, `templates/`), pinned status, linked files
3. Check cron: `grep "skill-name" ~/.hermes/cron/jobs.json` — **never delete a skill with active cron references**

### Phase 2: Content Overlap Analysis

For each pair:
1. Load both via `skill_view()`
2. Compare trigger keywords, content sections, unique assets
3. Categorize: IDENTICAL (absorb subset into superset), OVERLAPPING (merge or clarify triggers), COMPLEMENTARY (add cross-references), UNIQUE (keep standalone)

### Phase 3: Trigger Collision Map

Build a table of which skills fight each other for activation:

```
| Collision Group         | Skills           | Overlap Description |
|-------------------------|------------------|---------------------|
| "user intent phrase"    | skill-a, skill-b | What they share     |
```

### Phase 4: Unique Content Audit

For skills being absorbed/deleted, identify scripts, reference files, frameworks, templates, and case-study learnings that must be preserved in the absorbing skill.

### Phase 5: Classify Each Skill

Assign: KEEP, MERGE INTO (absorbed into keeper), DELETE (low-value/pruned), or PATCH (keep but fix frontmatter).

### Phase 6: Execution Plan

1. Patch keepers with cross-references and improved descriptions
2. Delete absorbed skills (`absorbed_into="keeper-name"`)
3. Delete pruned skills (`absorbed_into=""`)
4. Update all frontmatter descriptions to eliminate trigger collisions

## Frontmatter Collision Avoidance

- One sentence: what it does + when to use it
- Include concrete trigger phrases the user would actually say
- Differentiate from siblings — if two skills both say "help with resume", one should say "generate tailored resumes from job descriptions" and the other should say "analyze job postings for match score and gaps"
- Avoid generic verbs ("help with", "assist with") — use specific verbs ("generate", "analyze", "optimize", "compare")

## Pitfalls

- **Don't delete a skill with active cron references.** Check `~/.hermes/cron/jobs.json` first. Update the cron job's `skills` array before deleting.
- **Don't merge skills with fundamentally different triggers** even if content overlaps. Merge the content into references/, keep distinct triggers in SKILL.md.
- **Don't create a mega-skill.** If merging produces >15KB SKILL.md, move absorbed content into `references/` sub-files.
- **Orchestrator skills are often deletable.** A skill that only routes to siblings adds overhead without unique content. After consolidation reduces sibling count, the orchestrator becomes trivial.
- **Check for reference files and scripts before deleting.** A small SKILL.md might have 7 reference files with deep domain knowledge. `skill_view` shows `linked_files`.
- **Mandatory passes are a missed opportunity.** A consolidation audit that finds "nothing to do" almost always reveals at least frontmatter description improvements or cross-reference gaps.

## Output Format

```markdown
# SKILL CLUSTER CONSOLIDATION — [Cluster Name]

## Inventory (N skills, ~XXX KB total)
| # | Skill | Size | Pinned | Cron Refs |

## Trigger Collision Map
| Group | Skills | Overlap |

## Unique Content to Preserve
| Skill | Assets |

## Recommended Plan
### KEEPERS (N)
### MERGES (N → into M)
### DELETES (N)

## Execution Sequence

## Final Count: N before → M after
```

## Example: Resume Cluster (2026-07-10)

- 24 skills, ~254 KB → 13 skills, ~155 KB
- 6 skills fully subsumed by `tailored-resume-generator` (bullet-writer, quantifier, ATS optimizer, career-change translator, tech optimizer, executive writer)
- 5 low-value skills deleted (formatter, section-builder, version-manager, reference-list-builder, orchestrator)
- Zero cron references to any of the 24 skills
- 6 trigger collision groups eliminated
