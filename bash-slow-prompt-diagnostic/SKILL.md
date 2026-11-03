---
name: bash-slow-prompt-diagnostic
description: Diagnose and resolve slow bash prompt/login shell issues (10+ second delays)
category: devops
triggers:
  - bash prompt slow
  - shell startup slow
  - starship took
  - login shell delay
---
# Bash Slow Prompt Diagnostic

Diagnose and resolve slow bash prompt/login shell issues (10+ second delays).

## When to Use

Use this skill when:
- Bash prompt takes 5+ seconds to appear
- `took Xs` timing appears in prompt (Starship's built-in timer)
- Login shell is noticeably slower than expected
- Need to identify which startup file or command is causing the delay

## Diagnostic Methodology

### 1. Identify the Prompt Framework

First, determine what's rendering your prompt:

```bash
echo "PS1: $PS1"
echo "PROMPT_COMMAND: $PROMPT_COMMAND"
type -a starship 2>/dev/null
```

Common frameworks:
- **Starship** — cross-shell prompt, shows `took Xs` when timing enabled
- **Pure** — for bash/zsh
- **Custom PS1** — direct prompt string
- **VTE integration** — Konsole/GNOME Terminal shell integration

### 2. Isolate: Prompt Rendering vs Shell Startup

The prompt itself may be fast; the delay may be in shell initialization:

```bash
# Test Starship prompt rendering directly (bypasses shell startup)
time starship prompt

# Test full login shell startup
time bash --login -i -c 'echo "ready"'
```

If `starship prompt` is fast (<100ms) but login shell is slow (10s+), the bottleneck is in startup files, not prompt rendering.

### 3. Time Individual Startup Files

Source each file independently to find the slow one:

```bash
time bash -c 'source /etc/profile'
time bash -c 'source ~/.profile'
time bash -c 'source ~/.bashrc'
```

Also test profile.d scripts:
```bash
for f in /etc/profile.d/*.sh; do
  echo -n "$f: "
  time bash -c "source $f" 2>&1 | grep real
done
```

### 4. Trace the Startup Sequence

Understand the order of execution:

**Login shell (`bash -l`):**
1. `/etc/profile`
   - Sets PATH, USER, HOSTNAME
   - Sources all `/etc/profile.d/*.sh`
   - Sources `/etc/bashrc` at the end (if bash)
2. `~/.profile` (or `~/.bash_profile`, `~/.bash_login`)
   - Often sources `~/.bashrc`
3. `~/.bashrc` (for interactive non-login shells, but often sourced from `~/.profile`)
   - Sources `/etc/bashrc` (with `BASHRCSOURCED` guard to prevent double-sourcing)
   - Sets aliases, functions, prompt

**Non-login interactive shell (`bash`):**
1. `~/.bashrc`
2. `/etc/bashrc` (with guard)

### 5. Check for Common Culprits

#### Double-Sourcing
If `~/.profile` sources `~/.bashrc` AND `/etc/profile` sources `/etc/bashrc`, profile.d scripts may run twice. The `BASHRCSOURCED` guard in `/etc/bashrc` should prevent this, but verify it's set:

```bash
grep BASHRCSOURCED /etc/bashrc
```

#### Slow Commands in profile.d
Look for commands that may hang:
- `brew shellenv` — if Homebrew is slow/unavailable
- `rpm-ostree status` — on immutable distros (can be 1-2s)
- `docker context` / `podman` — if daemon is down
- `git` commands — in large repos
- `systemctl` — if systemd is busy
- `jq` — on large JSON payloads

Check each `/etc/profile.d/*.sh` for external commands.

#### Node Version Managers
nvm, asdf, fnm, etc. add 1-3 seconds each time they initialize. They're often sourced from `~/.bashrc` or `~/.profile`.

#### Cargo/Rustup
`~/.cargo/env` is usually fast, but can be slow if network-dependent.

#### Shell Integration
VTE scripts (`/etc/profile.d/vte.sh`) are standard for Konsole but shouldn't cause 10s delays.

### 6. Profile with Execution Tracing

Use bash's execution tracing to see what runs:

```bash
# Time each command with PS4 timestamp
PS4='+ $(date "+%s.%N") ' bash -l -c 'exit 0' 2>&1 | head -100
```

Or use `strace` to see system calls:
```bash
strace -f -e trace=execve -s 200 -o /tmp/trace.log bash -l -c 'exit 0'
grep -E "execve|rpm-ostree|brew|git|jq" /tmp/trace.log | head -30
```

## Common Fixes

### Disable Slow Modules
For Starship, disable modules that run external commands:
```toml
# ~/.config/starship.toml
[git_branch]
disabled = true

[git_commit]
disabled = true

[custom.update]
disabled = true  # rpm-ostree check
```

### Defer Node Version Manager
Load nvm/asdf only when needed:
```bash
# In ~/.bashrc, replace direct source with lazy loading
nvm() {
  export NVM_DIR="$HOME/.nvm"
  [ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"
  nvm "$@"
}
```

### Fix Double-Sourcing
Ensure `~/.profile` doesn't redundantly source files already loaded by `/etc/profile`:
```bash
# In ~/.profile, guard against double-sourcing
if [ -z "$BASHRCSOURCED" ]; then
  source ~/.bashrc
fi
```

### Disable Starship Timing
If you don't need the `took Xs` display:
```bash
# Unset in ~/.profile or ~/.bashrc
unset STARSHIP_*_TIMER
# Or in starship.toml
[profile]
disable = true
```

## Quick Checklist

- [ ] `starship prompt` is fast (<100ms) → problem is shell startup, not Starship
- [ ] Time `/etc/profile`, `~/.profile`, `~/.bashrc` individually
- [ ] Check `/etc/profile.d/*.sh` for slow commands (brew, rpm-ostree, docker)
- [ ] Verify `BASHRCSOURCED` guard is preventing double-sourcing
- [ ] Look for nvm/asdf/fnm in startup files
- [ ] Consider disabling Starship modules one by one to isolate

## Notes

- On **immutable distros** (Aurora, Fedora Silverblue), `rpm-ostree status` can add 1-2s per call
- **Konsole** loads VTE integration by default — standard, not usually a bottleneck
- Starship's `took Xs` is controlled by `STARSHIP_*_TIMER` env vars or `[profile]` section in config
