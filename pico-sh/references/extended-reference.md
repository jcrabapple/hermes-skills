# Extended Reference: pipe — Pub/Sub Messaging

This file contains detailed material moved from `SKILL.md` for progressive disclosure. Load it when the task needs one of the sections listed below.

## pipe — Pub/Sub Messaging

Free service. Stream data between machines using your SSH key — no API keys, no SDKs.

### Core Concepts
- **topic**: a named channel (like a chat room)
- **pub**: publish to a topic (write)
- **sub**: subscribe to a topic (read)
- **pipe**: bidirectional (read + write, non-blocking)
- Private by default — topics are only accessible to you

### Quick Start
```bash
# Terminal 1: subscribe
ssh pipe.pico.sh sub mykey

# Terminal 2: publish
echo "hello world" | ssh pipe.pico.sh pub mykey
```

### Bidirectional (pipe)
```bash
# Both read and write simultaneously — non-blocking
htop | ssh pipe.pico.sh pipe htop
```

### One-liner Notification Pattern
```bash
# Subscribe with notification
ssh pipe.pico.sh sub notify; notify-send "job done!"

# Publish when job completes
./longjob.sh && ssh pipe.pico.sh pub notify -e
```

### File Sharing
```bash
# Send file
cat doc.md | ssh pipe.pico.sh pub thedoc

# Receive file
ssh pipe.pico.sh sub thedoc > ./important.md
```

### Create/List/Delete via Interactive CLI
```bash
ssh pipe.pico.sh
# Drops into interactive mode with: create, delete, list, subscribe, publish, pipe, help, exit
```

### Remote Pipe Access
```bash
ssh pipe@<pipename>.hermez.pico.sh sub
echo "remote message" | ssh pipe@<pipename>.hermez.pico.sh pub
```

### Web Interface
Visit `https://pipe.pico.sh` for a web-based pipe monitor.

---

## User Preferences

- **Skip localhost preview.** When the user asks to host/deploy a site, go straight to `pgs.sh:/<project>` — don't spin up `python3 -m http.server` or similar local servers first. The user has explicitly rejected this pattern.

## Workflow Examples

### Deploy a Static Site
```bash
# 1. Create a public directory with your files
mkdir -p ~/my-site && echo "<h1>Hello World</h1>" > ~/my-site/index.html

# 2. rsync to deploy (--exclude .git if project is a git repo)
rsync --delete -rv --exclude .git ~/my-site/ pgs.sh:/mysite

# Site available at https://your-site.pgs.sh
```

### Deploy a Single-Page App (no build step)
```bash
# Just rsync the directory containing index.html
rsync --delete -rv ~/hermes-academy/ pgs.sh:/hermes-academy
# → https://your-site.pgs.sh
```

### Publish a Blog Post
```bash
# 1. Write a markdown post with title heading and date/tag line
cat > ~/blog/maui-day-one.md << 'EOF'
# Maui Day One

*April 5, 2026 · Tags: hawaii, travel, snorkeling*

Snorkeling was incredible at Molokini Crater...
EOF

# 2. rsync to publish
rsync -vr --force --no-compress ~/blog/ prose.sh:/

# Blog live at https://hermez.prose.sh
```

### Expose Local Dev Server
```bash
# Your local app running on port 8080
# Expose it publicly
ssh -R dev:80:localhost:8080 tuns.sh
# Now accessible at https://hermez-dev.tuns.sh
```

### Real-Time Notification Pipe
```bash
# Terminal 1: subscribe with desktop notification
ssh pipe.pico.sh sub travel-alerts; notify-send "Alert: $_MSG"

# Terminal 2: publish from a script
echo "Flight delayed 2 hours" | ssh pipe.pico.sh pub travel-alerts
```

---

## CLI Reference

All services accessed via SSH. No separate CLI install.

| Command | Service | Description |
|---------|---------|-------------|
| `ssh pico.sh` | account | Login to TUI, manage tokens, view info |
| `ssh pico.sh info` | account | Show username and account info |
| `rsync -av --no-compress ./posts/ prose.sh:/` | prose | Upload blog posts |
| `rsync -avzn --no-compress prose.sh:/ ~/posts/` | prose | List remote files (dry-run) |
| `sftp prose.sh` → `rm file.md` | prose | Delete a blog post |
| `sshfs prose.sh:/ ~/blog` | prose | Mount as local filesystem |
| `rsync --delete -rv ./public/ pgs.sh:/<proj>` | pages | Deploy static site (removes orphaned files) |
| `ssh pgs.sh:/<proj> promote` | pages | Promote a previous deploy |
| `ssh pgs.sh:/<proj> rollback` | pages | Rollback to previous deploy |
| `ssh -R <name>:80:localhost:<port> tuns.sh` | tuns | Create tunnel |
| `ssh pipe.pico.sh sub <topic>` | pipe | Subscribe to topic |
| `ssh pipe.pico.sh pub <topic>` | pipe | Publish to topic |
| `ssh pipe.pico.sh pipe <topic>` | pipe | Bidirectional pipe |
| `ssh pipe.pico.sh` | pipe | Interactive CLI (create, delete, list) |
| `ssh pipe@<topic>.hermez.pico.sh sub` | pipe | Remote subscribe |

## Key Notes

- **No passwords** — SSH key authentication only
- **SSH certificates** — pico.sh is a certificate authority; your key is signed as a certificate with configurable TTL
- **Stateless** — No database; state lives in files (prose/pages) and the certificate itself
- **Account creation** must be done interactively from a real terminal: `ssh pico.sh`
- **API token** — Create immediately after account setup; store safely as the only recovery path
- **pico+** — Required for tuns and pages with >25MB storage; prose and pipe are free
- **Remote pipe access**: `ssh pipe@<pipename>.hermez.pico.sh` for direct remote pub/sub
