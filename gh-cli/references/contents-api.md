# GitHub Contents API via `gh api`

Create or update files in a GitHub repo without cloning — useful when the agent needs to push a file programmatically.

## Pattern

```bash
# 1. Write the content locally (e.g. via write_file or echo)
echo "Hello, world!" > /tmp/myfile.md

# 2. Base64-encode it (strip newlines with -w0)
CONTENT=$(cat /tmp/myfile.md | base64 -w0)

# 3. Push via Contents API
gh api repos/{owner}/{repo}/contents/{path} -X PUT \
  -f message="Commit message" \
  -f content="$CONTENT"

# For a specific branch:
gh api repos/{owner}/{repo}/contents/{path} -X PUT \
  -f message="Commit message" \
  -f content="$CONTENT" \
  -f branch="main"
```

## Key Details

- **`base64 -w0`** is critical — `-w0` prevents line wrapping (default is 76 chars), which would break the API payload. Without it, the API returns a 400 error.
- The `content` field is the **raw base64 string** — no padding, no prefix.
- Returns the commit SHA and content SHA on success. Save the `content.sha` if you need to update the same file later (required by API for updates).
- To **update** an existing file, add `-f sha="<existing_sha>"` (the API returns this when the file was created).
- Default branch is the repo's default (usually `main`). Explicitly pass `branch` to target another.

## Example: Full Workflow

```bash
# Write README to a repo from scratch
cat > /tmp/README.md << 'EOF'
# My Project
Description here.
EOF

gh api repos/jcrabapple/my-project/contents/README.md -X PUT \
  -f message="Add README" \
  -f content="$(base64 -w0 /tmp/README.md)"
```

## When to Use vs. Cloning

| Approach | When |
|----------|------|
| `gh api` + Contents API | Single file, no local working tree needed, no dependencies |
| `git clone` + `git push` | Multiple files, need a working tree, running scripts that expect a full checkout |
| `gh repo sync` | Syncing forks (already has a local clone) |
