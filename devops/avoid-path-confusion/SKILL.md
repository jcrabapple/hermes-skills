---
name: avoid-path-confusion
description: Never confuse API endpoint paths with filesystem paths when using the patch tool. Always use full filesystem paths for file operations.
---

# Don't Confuse API Paths with File Paths

## The Mistake
The `patch` tool operates on the **filesystem**. It expects file paths like:
- `~/Documents/Obsidian Vault/Hawaii/Packing List.md`
- `~/.hermes/skills/automation/weekly-blog/data/topics.txt`

It does NOT accept API endpoints like:
- `/api/v1/request`
- `/api/v1/search`

## Why This Happens
API endpoint knowledge (like Overseerr's `/api/v1/request`) can bleed into tool call generation when the context is fresh. The model sees "api/v1/request" in recent context and mistakenly substitutes it as a file path.

## Prevention
1. **Always verify the path** is a filesystem path before calling `patch`
2. **Check the Obsidian skill** for vault paths when editing notes
3. **If a patch fails** with "old_string and new_string required" on a non-existent path, stop and check the path
4. **Use the `read_file` skill** to get the exact file path before editing

## Obsidian Vault Path
- Full path: `~/Documents/Obsidian Vault/` or `~/Documents/Obsidian Vault/`
- Use `patch(path=...)` with this path, NOT `/api/v1/request` or any other API endpoint
