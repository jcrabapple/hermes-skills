---
name: github-workflow-auth
description: "GitHub auth setup: HTTPS tokens, SSH keys, gh CLI login."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [GitHub, Authentication, Git, gh-cli, SSH, Setup]
    related_skills: [github-workflow]
---

# GitHub Authentication Setup

This skill sets up authentication so the agent can work with GitHub repositories, PRs, issues, and CI. It covers two paths:

- **`git` (always available)** — uses HTTPS personal access tokens or SSH keys
- **`gh` CLI (if installed)** — richer GitHub API access with a simpler auth flow

## Detection Flow

When a user asks you to work with GitHub, run this check first:

```bash
# Check what's available
git --version

# Find gh: PATH first, then common non-PATH linuxbrew locations
# (linuxbrew on immutable distros installs gh to
# ~/.linuxbrew/Cellar/gh/<version>/bin/gh without symlinking it
# into a PATH directory, and the linuxbrew binary still reads the
# system keyring for auth — so calling it directly works fine).
GH_BIN=""
for _candidate in \
    "$(command -v gh 2>/dev/null)" \
    "$(ls -d /var/home/linuxbrew/.linuxbrew/Cellar/gh/*/bin/gh 2>/dev/null | head -1)" \
    "$(ls -d /home/linuxbrew/.linuxbrew/Cellar/gh/*/bin/gh 2>/dev/null | head -1)" \
    "$(ls -d /opt/homebrew/Cellar/gh/*/bin/gh 2>/dev/null | head -1)"; do
  if [ -x "$_candidate" ]; then GH_BIN="$_candidate"; break; fi
done
unset _candidate

if [ -n "$GH_BIN" ]; then
  "$GH_BIN" --version 2>/dev/null
  "$GH_BIN" auth status 2>/dev/null && export GH_BIN
else
  echo "gh not installed (and not found in linuxbrew Cellar)"
fi

git config --global credential.helper 2>/dev/null || echo "no git credential helper"
```

**Decision tree:**
1. If `$GH_BIN auth status` shows authenticated → you're good, use `"$GH_BIN"` (or just `gh` if it's in PATH) for everything
2. If `gh` is installed but not authenticated → use "gh auth" method below
3. If `gh` is not installed → use "git-only" method below (no sudo needed)

---

## Method 1: Git-Only Authentication (No gh, No sudo)

This works on any machine with `git` installed. No root access needed.

### Option A: HTTPS with Personal Access Token (Recommended)

This is the most portable method — works everywhere, no SSH config needed.

**Step 1: Create a personal access token**

Tell the user to go to: **https://github.com/settings/tokens**

- Click "Generate new token (classic)"
- Give it a name like "hermes-agent"
- Select scopes:
  - `repo` (full repository access — read, write, push, PRs)
  - `workflow` (trigger and manage GitHub Actions)
  - `read:org` (if working with organization repos)
- Set expiration (90 days is a good default)
- Copy the token — it won't be shown again

**Step 2: Configure git to store the token**

```bash
# Set up the credential helper to cache credentials
# "store" saves to ~/.git-credentials in plaintext (simple, persistent)
git config --global credential.helper store

# Now do a test operation that triggers auth — git will prompt for credentials
# Username: <their-github-username>
# Password: <paste the personal access token, NOT their GitHub password>
git ls-remote https://github.com/<their-username>/<any-repo>.git
```

After entering credentials once, they're saved and reused for all future operations.

**Alternative: cache helper (credentials expire from memory)**

```bash
# Cache in memory for 8 hours (28800 seconds) instead of saving to disk
git config --global credential.helper 'cache --timeout=28800'
```

**Alternative: set the token directly in the remote URL (per-repo)**

```bash
# Embed token in the remote URL (avoids credential prompts entirely)
git remote set-url origin https://<username>:<token>@github.com/<owner>/<repo>.git
```

**Step 3: Configure git identity**

```bash
# Required for commits — set name and email
git config --global user.name "Their Name"
git config --global user.email "their-email@example.com"
```

**Step 4: Verify**

```bash
# Test push access (this should work without any prompts now)
git ls-remote https://github.com/<their-username>/<any-repo>.git

# Verify identity
git config --global user.name
git config --global user.email
```

### Option B: SSH Key Authentication

Good for users who prefer SSH or already have keys set up.

**Step 1: Check for existing SSH keys**

```bash
ls -la ~/.ssh/id_*.pub 2>/dev/null || echo "No SSH keys found"
```

**Step 2: Generate a key if needed**

```bash
# Generate an ed25519 key (modern, secure, fast)
ssh-keygen -t ed25519 -C "their-email@example.com" -f ~/.ssh/id_ed25519 -N ""

# Display the public key for them to add to GitHub
cat ~/.ssh/id_ed25519.pub
```

Tell the user to add the public key at: **https://github.com/settings/keys**
- Click "New SSH key"
- Paste the public key content
- Give it a title like "hermes-agent-<machine-name>"

**Step 3: Test the connection**

```bash
ssh -T git@github.com
# Expected: "Hi <username>! You've successfully authenticated..."
```

**Step 4: Configure git to use SSH for GitHub**

```bash
# Rewrite HTTPS GitHub URLs to SSH automatically
git config --global url."git@github.com:".insteadOf "https://github.com/"
```

**Step 5: Configure git identity**

```bash
git config --global user.name "Their Name"
git config --global user.email "their-email@example.com"
```

---

## Method 2: gh CLI Authentication

If `gh` is installed, it handles both API access and git credentials in one step.

### Interactive Browser Login (Desktop)

```bash
gh auth login
# Select: GitHub.com
# Select: HTTPS
# Authenticate via browser
```

### Token-Based Login (Headless / SSH Servers)

```bash
echo "<THEIR_TOKEN>" | gh auth login --with-token

# Set up git credentials through gh
gh auth setup-git
```

### Verify

```bash
gh auth status
```

---

## Using the GitHub API Without gh

When `gh` is not available, you can still access the full GitHub API using `curl` with a personal access token. This is how the other GitHub skills implement their fallbacks.

### Setting the Token for API Calls

```bash
# Option 1: Export as env var (preferred — keeps it out of commands)
export GITHUB_TOKEN="<token>"

# Then use in curl calls:
curl -s -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/user
```

### Extracting the Token from Git Credentials

If git credentials are already configured (via credential.helper store), the token can be extracted:

```bash
# Read from git credential store
grep "github.com" ~/.git-credentials 2>/dev/null | head -1 | sed 's|https://[^:]*:\([^@]*\)@.*|\1|'
```

### Helper: Detect Auth Method

Use this pattern at the start of any GitHub workflow:

```bash
# Find gh: PATH first, then common non-PATH linuxbrew install locations.
# On immutable distros (Aurora / Silverblue / Kinoite), linuxbrew is
# commonly installed under /var/home/linuxbrew/.linuxbrew/ but its bin
# directory may not be in the user's PATH. The linuxbrew `gh` reads
# the system keyring for auth, so calling it directly works just as
# well as a PATH-discovered one.
GH_BIN=""
for _gh_candidate in \
    "$(command -v gh 2>/dev/null)" \
    "$(ls -d /var/home/linuxbrew/.linuxbrew/Cellar/gh/*/bin/gh 2>/dev/null | head -1)" \
    "$(ls -d /home/linuxbrew/.linuxbrew/Cellar/gh/*/bin/gh 2>/dev/null | head -1)" \
    "$(ls -d /opt/homebrew/Cellar/gh/*/bin/gh 2>/dev/null | head -1)"; do
  if [ -x "$_gh_candidate" ]; then
    GH_BIN="$_gh_candidate"
    break
  fi
done
unset _gh_candidate

# Try gh first, fall back to git + curl
if [ -n "$GH_BIN" ] && "$GH_BIN" auth status &>/dev/null; then
  echo "AUTH_METHOD=gh"
  export GH_BIN
elif [ -n "$GITHUB_TOKEN" ]; then
  echo "AUTH_METHOD=curl"
elif [ -f ~/.hermes/.env ] && grep -q "^GITHUB_TOKEN=" ~/.hermes/.env; then
  export GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" ~/.hermes/.env | head -1 | cut -d= -f2 | tr -d '\n\r')
  echo "AUTH_METHOD=curl"
elif grep -q "github.com" ~/.git-credentials 2>/dev/null; then
  export GITHUB_TOKEN=$(grep "github.com" ~/.git-credentials | head -1 | sed 's|https://[^:]*:\([^@]*\)@.*|\1|')
  echo "AUTH_METHOD=curl"
else
  echo "AUTH_METHOD=none"
  echo "Need to set up authentication first"
fi
```

---

## Toolbox + Keyring Pitfall (Aurora / Immutable Distros)

On immutable distros, `gh` is often only available inside a Fedora toolbox. The toolbox shares `~/.config/gh/` and the system keyring, so `gh auth status` works. However, **`git push` cannot read the keyring** from inside the toolbox — it falls back to credential-helper prompts that hang with `fatal: could not read Username`.

**Root cause:** `gh auth setup-git` configures a credential helper that reads from the system keyring, but inside a toolbox the keyring D-Bus session may not be available to git's spawned subprocess.

**Workaround — embed the token in the remote URL:**

```bash
# Extract token from gh and embed in remote URL
cd /path/to/repo
toolbox run --container <name> bash -c '
  TOKEN=$(gh auth token)
  git remote set-url origin "https://x-access-token:${TOKEN}@github.com/<owner>/<repo>.git"
  git push origin main
  # Clean the token from the URL after push
  git remote set-url origin https://github.com/<owner>/<repo>.git
'
```

**Key points:**
- `gh auth token` prints the OAuth token from the keyring — this works even when git can't read it directly
- The token is embedded only for the duration of the push, then cleaned from the remote URL
- The `x-access-token` username is required for token-based HTTPS auth with GitHub
- Always clean the URL after — leaving tokens in git remotes is a security risk

**Alternative if the toolbox has a known name:**
```bash
# One-liner for a specific toolbox
toolbox run --container cicada bash -c '
  TOKEN=$(gh auth token) &&
  git remote set-url origin "https://x-access-token:${TOKEN}@github.com/owner/repo.git" &&
  git push &&
  git remote set-url origin https://github.com/owner/repo.git
'
```

**Detection:** If you see `fatal: could not read Username for 'https://github.com': No such device or address` after `gh auth status` shows authenticated, you're hitting this pitfall.

**Same root cause, different context: agent sandbox / headless CI sessions.** In any environment without a human-present terminal (Hermes agent runs inside a sandbox, CI jobs, tmux without PTY), `git push` invokes `GIT_ASKPASS` (typically `/usr/bin/ksshaskpass`), which dies with `signal 6` or returns empty — yielding the same `unable to read askpass response` / `could not read Username`. The fix is identical: extract the token and embed it in the remote URL, pushing without triggering any interactive prompt:

```bash
TOKEN=$(gh auth token)
git remote set-url origin "https://x-access-token:${TOKEN}@github.com/<owner>/<repo>.git"
GIT_ASKPASS= git push origin main
git remote set-url origin https://github.com/<owner>/<repo>.git
```

The `GIT_ASKPASS=` empty prefix unsets it for that command only; otherwise `git` still forks `ksshaskpass` even with credentials in the URL.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `git push` asks for password | GitHub disabled password auth. Use a personal access token as the password, or switch to SSH |
| `remote: Permission to X denied` | Token may lack `repo` scope — regenerate with correct scopes |
| `fatal: Authentication failed` | Cached credentials may be stale — run `git credential reject` then re-authenticate |
| HTTPS push returns `400 Bad Request` even with token in URL | The embedded-token approach can fail when the remote URL contains special characters or the token has expired. **Switch to SSH:** `git remote set-url origin git@github.com:<owner>/<repo>.git` then push. If SSH key is on the account, this bypasses all HTTPS credential issues. See the Toolbox + Keyring Pitfall section for the full pattern. |
| `unable to access 'https://github.com/...'` with `ksshaskpass` in the error | Agent/headless environments trigger `GIT_ASKPASS` which fails without a display. Fix: `GIT_ASKPASS= git push origin main` (empty prefix unsets it for that command). If that still fails, switch to SSH. |
| HTTPS push hangs/times out (no error, just no response) | Common in agent/sandbox environments. HTTPS can hang indefinitely when credential helper or proxy is misconfigured. **Fix: switch to SSH:** `git remote set-url origin git@github.com:<owner>/<repo>.git` then push. If SSH key is on the account, this bypasses all HTTPS credential issues entirely. This is more reliable than debugging the HTTPS hang. |
| `ssh: connect to host github.com port 22: Connection refused` | Try SSH over HTTPS port: add `Host github.com` with `Port 443` and `Hostname ssh.github.com` to `~/.ssh/config` |
| Credentials not persisting | Check `git config --global credential.helper` — must be `store` or `cache` |
| Multiple GitHub accounts | Use SSH with different keys per host alias in `~/.ssh/config`, or per-repo credential URLs |
| `gh: command not found` + no sudo | Use git-only Method 1 above — no installation needed. **Warning:** `pip install gh` installs the *wrong* package (a defunct 0.0.4 PyPI package, not the GitHub CLI). Download the real binary from `github.com/cli/cli/releases` — the tarball contains a static binary. |
| `gh: command not found` on immutable distro (Aurora, Silverblue, Kinoite) | `gh` can't be rpm-ostree installed without sudo. Use a Fedora toolbox instead: `toolbox run --container <name> sudo dnf install -y gh`. The toolbox shares `~/.config/gh/` and the system keyring, so tokens authenticate seamlessly. See the **Toolbox + Keyring Pitfall** section below for `git push` workarounds. |
| `gh: command not found` but `gh` is actually installed via linuxbrew | linuxbrew installs to `~/.linuxbrew/Cellar/gh/<version>/bin/gh` (no symlink into a PATH dir by default on immutable hosts). Find it: `ls -d /var/home/linuxbrew/.linuxbrew/Cellar/gh/*/bin/gh`. Call it directly — linuxbrew `gh` reads the system keyring the same way a PATH-discovered one does. The Detection Flow at the top of this file and the snippets in `pr-workflow.md` / `code-review.md` all handle this automatically. |
