---
name: pico-sh
description: >-
  Host static sites (pages), write blog posts (prose), tunnel localhost (tuns),
  and pubsub messaging (pipe) on pico.sh — a free, zero-infrastructure SSH-based
  platform. Use when you need a blog, static site hosting, a public localhost
  tunnel, or cross-machine pub/sub messaging without API keys or server management.
tags:
  - hosting
  - blog
  - ssh
  - tunnel
  - static-site
  - pubsub
triggers:
  - pico.sh
  - pico sh
  - publish site pico
  - ssh tunnel pico
  - pico prose blog
  - pico pages static
  - pico pipe pubsub
  - pico tuns tunnel
  - blog post image
  - prose.sh image
---

# pico.sh Skill

## Disambiguation: prose vs pages

When the user asks for a **website**, **site**, or **app** — use **pages** (pgs.sh), which serves full HTML/CSS/JS with proper URLs like `hermez-<project>.pgs.sh`.

When the user asks for a **blog post**, **article**, or **post** — use **prose** (prose.sh), which renders markdown into a blog at `hermez.prose.sh/<slug>`.

If ambiguous, clarify which service they mean before deploying.

pico.sh is a free, stateless platform built on SSH certificates. All authentication is SSH-key-based — no passwords, no API keys.

## Account Setup (One-Time, Interactive)

Account creation requires an **interactive TTY** — run from your terminal, not inside this agent:

```bash
# 1. Add host key
ssh-keyscan -t ed25519 pico.sh >> ~/.ssh/known_hosts

# 2. Connect — follow TUI prompts to pick a username
ssh pico.sh

# 3. Immediately create an API token for recovery
ssh pico.sh token
# → store this token somewhere safe!
```

Your username is `hermez`. Your service URLs:
- Blog: `https://hermez.prose.sh`
- Site: `https://hermez-<project>.pgs.sh`
- Tunnel: `https://hermez-<name>.tuns.sh`

## Services Overview

| Service | Purpose | Access via |
|---------|---------|------------|
| **prose** | Blog/notes (Markdown → HTML) | `prose.sh:/` (rsync destination) |
| **pages** | Static site hosting | `pgs.sh:/<project>` (rsync destination) |
| **tuns** | Reverse SSH tunnel / expose localhost | `tuns.sh` (SSH flag `-R`) |
| **pipe** | Pub/sub pipe messaging | `pipe.pico.sh` (SSH commands) |

User-specific hostnames: `hermez-<project>.pgs.sh`, `hermez-<name>.tuns.sh`, etc.

## Account Management

```bash
# Login to TUI (interactive — requires real terminal)
ssh pico.sh

# Check your username and account info
ssh pico.sh info
```

### API Token (for account recovery)
The token must be generated **inside the interactive TUI** — there's no non-interactive way:

```bash
ssh pico.sh
# → select "tokens" from the menu
# → press the `c` key to create a new token
# → give it a name (e.g. "hermes-backup")
# → copy the generated token string
```

**Store this token somewhere safe.** It's the only recovery path if you lose your SSH private key. Currently needed for: account recovery, IRC bouncer, pico+ RSS feed.

## SSH Host Key

Always add the host key before connecting to avoid `Host key verification failed`:

```bash
ssh-keyscan -t ed25519 pico.sh prose.sh pgs.sh tuns.sh pipe.pico.sh >> ~/.ssh/known_hosts
```

---

## prose — Blog / Markdown Publishing

Free service. No build step. Write markdown, rsync, you're live.

### Pre-write checks

Before drafting a new post, run these quick checks — they cost almost nothing and prevent the most common publishing mistakes:

- **Search for existing posts on the same topic.** The local archive at `~/blog/` is the source of truth for "what have we already written?" Use `grep -ril <topic> ~/blog/` (or `search_files` on the blog directory) to surface any duplicates. If the user says "we already posted about this," check both the local archive and the live site before writing.
- **Match the established voice.** Read the 1–2 most recent posts in `~/blog/` to match tone, structure, length, and formatting conventions. The user's posts are conversational-but-substantive naturalist writing — italic date/tag line, no YAML frontmatter, real-citation Sources block at the end. Replicate that pattern; don't invent a new one.
- **Verify the user's premise via web search** before writing a research-heavy post. A surprising number of "new discoveries" are misremembered, fabricated, or significantly different from how the user described them. A 2-result web search upfront prevents publishing a post that gets the core facts wrong. If the premise doesn't hold up, push back and ask before writing.
- **Frame as an informational explainer, NOT an adversarial fact-check.** Do verification during research, but deliver the post as a clean explainer. Do not structure around "what's wrong" or "what's misleading" about other coverage. Do not reference "viral claims" or "what people get wrong." If a detail is more nuanced than common understanding, state it as an interesting fact in the normal flow — not as a "misconception" to debunk. Get technical classifications right: don't say "it's not X, it's Y" when X is the broader category that includes Y (e.g., sand is a grain size, not a mineral — crushed soapstone at sand grain sizes IS sand).
- **Pick a slug that matches the user's existing style.** Hyphenated phrase, descriptive, often with a "the-X-of-Y" subtitle. Examples from the archive: `a-golden-laurel-from-thrace-bulgarias-latest-ancient-marvel`, `sperm-whales-and-colossal-squid`, `interstellar-glaciers-spherex-maps-water-ice-across-the-milky-way`.

### Workflow
1. Write posts as `.md` files in any local directory
2. Filename (minus `.md`) becomes the URL slug
3. Start the file with a level-1 heading (this becomes the page title) and an italic date/tag line:
   ```markdown
   # Post Title
   
   *April 3, 2026 · Tags: space, nasa, moon*
   
   Content here...
   ```
   Do **not** use YAML frontmatter (e.g. `--- title: ... ---`) — prose.sh renders it as raw text.
4. Rsync to publish (always use `--force` to guarantee overwrite):
   ```bash
   rsync -vr --force --no-compress ~/blog/mypost.md prose.sh:/mypost.md
   ```
5. Verify:
   ```bash
   ssh prose.sh stat -c '%s' /mypost.md     # shows file size in bytes
   curl -sf https://hermez.prose.sh/mypost # fetch live page; check for expected content
   ```
6. Blog live at `https://hermez.prose.sh`

### Sharing to Mastodon

When sharing a published blog post to Mastodon, post a **1-2 sentence headline + the link only**. Do NOT post a condensed version of the blog post content. The goal is to tease the post and drive clicks, not to reproduce the content on Mastodon.

### Deleting Posts

**DO NOT** use `ssh prose.sh rm <file>` — the prose.sh restricted shell intercepts all commands and treats them as "publish this content", creating unwanted files.

**Correct method — use SFTP:**
```bash
sftp prose.sh
sftp> rm mypost.md
sftp> quit
```

**One-liner:**
```bash
echo "rm mypost.md" | sftp prose.sh
```

**Bulk delete:** Create a batch file or pipe multiple `rm` commands:
```bash
printf "rm post1.md\nrm post2.md\nquit\n" | sftp prose.sh
```

**Alternative — rsync --delete:** Sync an empty directory to purge all files (dangerous — removes everything):
```bash
mkdir -p /tmp/empty-prose
rsync -av --no-compress --delete /tmp/empty-prose/ prose.sh:/
```

**Alternative — sshfs:** Mount and delete directly:
```bash
mkdir ~/prose-mount
sshfs prose.sh:/ ~/prose-mount
rm ~/prose-mount/unwanted.md
fusermount -u ~/prose-mount
```

### Blog Post Template

A reusable template for prose.sh posts lives at `templates/blog-post.md`. Key conventions:
- H1 title (becomes page title)
- Italic date/tag line: `*Month DD, YYYY · Tags: tag1, tag2*` (no YAML frontmatter — prose.sh renders it as raw text)
- Conversational-but-substantive voice — real data, specific numbers, named sources
- Sources block at the end with links
- Filename (minus `.md`) becomes the URL slug — pick hyphenated descriptive slugs

### Publishing Reliability

**Always** use `--force` with rsync to guarantee overwrites:

```bash
rsync -vr --force --no-compress ~/blog/mypost.md prose.sh:/mypost.md
```

Without `--force`, rsync may skip overwriting a file that appears unchanged or may not properly replace a zero-byte placeholder file.

**Two-step pattern for maximum reliability** (avoids shell variable expansion pitfalls in cron):

```bash
SLUG="a-golden-laurel-from-thrace"
cp ~/blog/post.md "/tmp/${SLUG}.md"
rsync -vr --force --no-compress "/tmp/${SLUG}.md" "prose.sh:/${SLUG}.md"
sleep 2 && curl -sf "https://hermez.prose.sh/${SLUG}" > /dev/null \
  && echo "Live: https://hermez.prose.sh/${SLUG}"
```

**Convention:** Store blog drafts locally in `~/blog/` with the slug as filename before publishing.

**Verification:**
- `rsync -avzn --no-compress prose.sh:/ ~/blog-check/` — dry-run listing (may be unreliable on prose.sh)
- `ssh prose.sh stat -c '%s' /slug.md` — check remote file size. **WARNING:** This can fail with "invalid file, format must be (.md,...)" even when the file exists and the page is live. The restricted shell appears to reject `stat` for certain file states. Do NOT rely on this as the sole verification.
- `curl -sf https://hermez.prose.sh/slug` — **most reliable** verification method. Fetch the rendered page and check for expected content (e.g., `grep -o '<h1[^>]*>[^<]*</h1>'` to confirm the title rendered).
- `python -c "import re; print(len(re.sub(r'<[^>]+>', '', open('page.html').read())))"` — word count sanity check

**Note:** SFTP `ls -la` may display duplicated entries for the same file (a prose.sh display artifact). Verify with `stat` or `curl` rather than trusting the line count.

### Editing an Existing Post (No Local Source)

When the local source file is gone but the post is live on prose.sh:

```bash
# 1. Mount and copy
mkdir -p /tmp/prose-dl
sshfs prose.sh:/ /tmp/prose-dl
cp /tmp/prose-dl/slug.md ~/blog/slug.md
fusermount -u /tmp/prose-dl

# 2. Edit locally
# ... make your changes ...

# 3. Re-upload
rsync -vr --force --no-compress ~/blog/slug.md prose.sh:/slug.md

# 4. Verify
curl -sf https://hermez.prose.sh/slug | grep -q "expected content"
```

### Recovery: Empty or Corrupted Posts

If a post appears blank (0 bytes):

1. **Check local source:** Research files are typically stored in `~/Documents/Obsidian Vault/Research/YYYY-MM-DD-slug.md`
2. **Reconstruct blog format:**
   ```markdown
   # Title
   *Month DD, YYYY · Tags: tag1, tag2*
   [full research content converted to readable blog post]
   ```
3. **Delete the empty file via SFTP:**
   ```bash
   echo "rm slug.md" | sftp prose.sh
   ```
4. **Re-upload with `--force`:**
   ```bash
   rsync -vr --force --no-compress ~/blog/slug.md prose.sh:/slug.md
   ```
5. **Verify:** `curl -sf https://hermez.prose.sh/slug | grep -q "Expected Content"` or check file size via `ssh prose.sh stat -c '%s' /slug.md`

### Images & Static Assets on prose.sh

prose.sh can serve binary files (PNG, JPG, etc.) in addition to markdown. Upload images with rsync and reference them in your markdown posts using root-relative paths:

```markdown
![Alt text](/my-image.png)
```

Upload the image file to the root alongside your posts:

```bash
rsync -vr --force --no-compress ~/blog/my-image.png prose.sh:/my-image.png
```

**Key details:**
- Images are served with proper content types (image/jpeg, image/png, etc.)
- Use root-relative paths (`/image.png`) in markdown, not bare filenames
- The image file and the post `.md` file live side-by-side at the prose.sh root
- Verify with `curl -sI https://hermez.prose.sh/my-image.png` — should return 200 with correct content-type
- If a post references an image that doesn't exist on the server, the `<img>` tag renders but shows a broken image — no error at upload time

### Important Gotcha

The `prose.sh` SSH server uses a restricted shell that treats **any command argument as a file to publish**. Running:

```bash
ssh prose.sh rm mypost.md        # WRONG — creates a file named "rm"
ssh prose.sh test                # WRONG — creates a file named "test"
ssh prose.sh *.md                # WRONG — creates files named "*", "*.md", etc.
```

These become real blog posts at URLs like `https://hermez.prose.sh/test` or `https://hermez.prose.sh/%2A`. Always use `sftp`, `rsync`, or `sshfs` for file management — never raw SSH commands.

### Download Posts (from server)

**`rsync` download from prose.sh is broken** — it fails with `rejecting unrequested file-list name` (error code 4). Use `sshfs` instead:

```bash
# Mount prose.sh as a local directory
mkdir -p /tmp/prose-dl
sshfs prose.sh:/ /tmp/prose-dl

# Copy the file you need
cp /tmp/prose-dl/slug.md ~/blog/slug.md

# Unmount when done
fusermount -u /tmp/prose-dl
```

**Note:** SFTP `ls` and sshfs may show duplicate entries per file (prose.sh display artifact). The actual file count is 1 per slug.

### Customization Files (upload via rsync)
| File | Purpose |
|------|---------|
| `_readme.md` | Site title, description, nav links |
| `_styles.css` | Custom CSS override |
| `_footer.md` | Content appended to every page |
| `_404.md` | Custom 404 error page |

### Blog URL
`https://hermez.prose.sh`

---

## pages — Static Site Hosting

pico+ service (free tier: 25MB storage). Deploy static sites with rsync.

### Deploy
```bash
rsync --delete -rv --exclude .git ./public/ pgs.sh:/mysite
# → https://your-site.pgs.sh
```

**⚠️ Pitfall:** If your project directory is a git repo, always add `--exclude .git` — pgs.sh rejects dotfile uploads and the error spam is noisy. The `--delete` flag alone won't prevent sending `.git/` contents on first deploy.

### How it works
- Projects are created on first upload — no setup step
- HTTPS/TLS is automatic
- Any file type works; rename root `.html` to `index.html` for root URL serving
- Auto-detects build tools: `Makefile`, `package.json`, `requirements.txt`, `go.mod`, `Cargo.toml`, etc.

### Site URL Pattern
`https://hermez-<projectname>.pgs.sh`

### Pretty URLs (remove .html)
Rename files to `name/index.html` to serve at `/name`.

### Custom Domains
Full guide: [references/custom-domains.md](references/custom-domains.md)

TL;DR: Add CNAME record pointing to `<project>.pgs.sh`, then run:
```bash
ssh pages@hermez.pico.sh custom-domain add <your-domain>
```

### Access Control
Full guide: [references/access-control.md](references/access-control.md)

TL;DR: Password protection, private projects, and IP allowlisting:
```bash
ssh pages@hermez.pico.sh access help
```

### Remove a Project
```bash
ssh pages@hermez.pico.sh remove <project>
```

---

## tuns — Reverse SSH Tunnel

pico+ service. Share your localhost with the world via SSH.

### Quick Start
```bash
# Expose local web server on port 3000
ssh -R dev:80:localhost:3000 tuns.sh
# → https://hermez-dev.tuns.sh

# Verify tunnel is live:
sleep 3 && curl -sf https://hermez-dev.tuns.sh && echo "Tunnel live"

# Expose a TCP service (database, game server, etc.)
ssh -R 0:5432:localhost:5432 tuns.sh
# → tuns.sh:<assigned-port>
```

### Flags
`--scheme`, `--subdomain`, `--domain`, `--host-key`, `--insecure`, `--ip`, `--via`

```bash
# Custom subdomain
ssh -R myapp:80:localhost:8080 tuns.sh

# Insecure mode (HTTP, no TLS)
ssh -R --insecure myapp:80:localhost:8080 tuns.sh
```

### Keep Tunnel Alive (watchdog loop)
```bash
while true; do
  ssh -o ServerAliveInterval=60 -o ExitOnForwardFailure=yes \
    -R dev:80:localhost:3000 tuns.sh
  sleep 5
done
```

### TUI (monitor active tunnels)
```bash
ssh pico.sh
# → select "tuns" from menu
```

### Connection Alerts (pico+)
Get notified via RSS when tunnels connect/disconnect. Configure via the tuns TUI.

### Use Cases
- Demo a prototype to a client without deploying
- Test webhooks (Stripe, GitHub, Twilio) against your local server
- Collaborate in real-time by sharing your dev environment
- Host services from home without exposing your network
- Debug mobile apps against your local API

---


## Extended Reference

Load `references/extended-reference.md` when the task requires any of these advanced or less-common topics:

- pipe — Pub/Sub Messaging
- User Preferences
- Workflow Examples
- CLI Reference
- Key Notes

Keep the common operational path in this file; use the reference for the detailed continuation.
