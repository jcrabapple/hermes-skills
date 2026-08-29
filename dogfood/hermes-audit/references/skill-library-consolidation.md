# Skill Library Consolidation and Retirement

Use this procedure when retiring a project, collapsing overlapping skills, or moving oversized skill bodies into references.

## Project retirement

1. Inventory every surface before deleting:
   - project directories and build artifacts
   - active skill directories
   - support files under surviving skills
   - cron job prompts and skill lists
   - MEMORY/USER entries and usage caches
   - services, scripts, containers, checkpoints, and published artifacts
2. Separate reusable class-level knowledge from project-only detail.
   - Keep protocol, API, framework, and general build knowledge.
   - Remove project names, package IDs, paths, screenshots, evaluation fixtures, and historical examples that only make sense for the retired project.
3. Fold reusable material into the nearest umbrella skill before deleting narrow skills.
4. Delete the project-specific skills and artifacts.
5. Search the entire skill tree, including `references/`, scripts, templates, and `.usage.json`, for retired names and aliases.
6. Verify active cron jobs have no missing or retired skill references.
7. Re-run the registered skill inventory. A session may retain a stale cached skill list until reset, so verify against live files and a fresh session rather than trusting the current prompt alone.

## Overlap consolidation

1. Pick one canonical keeper whose description can serve as the routing contract.
2. Copy unique specialist material into `references/<specialization>.md` under the keeper.
3. Add a short index in the keeper explaining when each reference should be loaded.
4. Rewrite the keeper description to state what it owns and which neighboring skills handle different intents.
5. Update orchestrators and cron jobs before deleting the old skill directories.
6. Delete narrow skills only after their unique content is preserved.
7. Validate frontmatter, linked files, cron references, and registered skill count.

## Oversized skills

Target fewer than 500 lines in `SKILL.md`, but do not truncate blindly.

1. Keep routing, prerequisites, common workflow, safety rules, and verification in `SKILL.md`.
2. Move advanced recipes, long examples, historical incidents, API tables, and rare failure modes into `references/`.
3. Split only at semantic heading boundaries.
4. Add a section that names the support file and lists what it contains.
5. Preserve frontmatter byte-for-byte unless intentionally improving routing.
6. Validate every active SKILL.md after the batch:
   - valid YAML frontmatter
   - `name` and `description` present
   - body non-empty
   - no file above the target line limit
   - every linked support file exists
7. Spot-check the largest and most frequently used skills with `skill_view`; line-count success alone does not prove the operational path remained coherent.

## Final verification checklist

- [ ] Retired project directory is gone
- [ ] Retired project name has zero unintended hits across skills and support files
- [ ] Reusable generic functionality still has a canonical skill
- [ ] No active cron job references a removed skill
- [ ] No malformed frontmatter
- [ ] No oversized active SKILL.md files
- [ ] Keeper skills load and expose their new references
- [ ] Usage cache and memory no longer advertise retired workflows
- [ ] Registered skill inventory reflects the intended reduced count
