---
name: craft-anything
description: Study any app, site, or game and rebuild it.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [ReverseEngineering, Rebuild, Rust, CLI, MCP]
---

# Craft Anything

Craft Anything (ArtCraft, `storytold/craft-anything`, MIT OR Apache-2.0) is a pure-Rust
inspection engine with three front ends: a desktop app (egui), `craft-anything-cli`, and an MCP
server. Every one of its 298 engine tools is, at once, a CLI subcommand and an MCP tool, and tool
results are evidence records with confidence, coverage and limitations. It does not
bypass DRM, logins or anti-cheat, and inspections need no AI: only the rebuild step requires a
coding agent signed in on the machine. Early alpha (0.3.0 as of this skill).

Do not confuse this with the `reverse-engineer-anything` skill, which drives a different engine
(REA/MCP). This skill is the Craft Anything CLI/MCP workflow.

## When to Use

- "What is this binary/APK/Electron app built with?" Triage and study it without decompiling by hand.
- "Rebuild this website / port this game's mechanics / make my own version of that app."
- "Capture this site at three widths and tell me what its layout and tokens are."
- "Write me an evidence-backed report on how this program works."
- "Wire Craft Anything's tools into Hermes (or Claude Code / Codex)."

## Prerequisites

- Linux x86_64/aarch64, macOS (universal), Windows, or FreeBSD. Verified here on Fedora
  (Aurora/Silverblue) x86_64.
- **Prebuilt (no Rust needed).** Tarball installs cleanly and needs no reboot:

```bash
V=0.3.0
curl -LO https://github.com/storytold/craft-anything/releases/download/v$V/craft-anything-$V-linux-x86_64.tar.gz
mkdir -p ~/.local/opt && tar -xzf craft-anything-$V-linux-x86_64.tar.gz -C ~/.local/opt
ln -sf ~/.local/opt/craft-anything-$V-linux-x86_64/bin/craft-anything-cli ~/.local/bin/
ln -sf ~/.local/opt/craft-anything-$V-linux-x86_64/bin/craft-anything    ~/.local/bin/
```

  The tarball puts both binaries under `bin/`. Desktop app on an immutable Fedora host:
  `sudo rpm-ostree install ./craft-anything-$V-linux-x86_64.rpm` then reboot. The Flatpak build is
  sandboxed; prefer the tarball or RPM when agents and files on the host are involved.
- **From source** needs Rust **1.97+** (`rustup update`; a host at 1.93 fails the build) and on
  Debian/Ubuntu the GUI dev packages (`libxkbcommon-dev libwayland-dev libx11-dev
  libxrandr-dev libxi-dev libgl1-mesa-dev libgtk-3-dev`):
  `cargo install --path apps/craft-anything-cli`.
- A coding agent only for rebuilding: Claude Code on PATH (`claude`; check `claude auth status`,
  sign in with `claude auth login`). Codex works but is unverified upstream.
- Optional engines, all second opinions: Ghidra (Deep mode decompiling), adb, JADX, Apktool, Java,
  Frida, tshark, rizin, mitmdump, binwalk/unblob, ILSpy, LLDB.
- Config lives at `~/.config/craft-anything/config.toml`; new projects default to
  `~/Documents/Craft Anything`.

## How to Run

Invoke through the `terminal` tool. Two shapes matter:

1. **One-shot CLI.** Every `craft-anything-cli <tool>` invocation is its own session. Nothing
   carries over (no open target, no open browser); pass the path or URL to each command.
2. **MCP session.** `craft-anything-cli mcp` keeps state (open target, browser, evidence) for the
   whole session. Use it for multi-step browsing or any open-then-capture flow.

```bash
craft-anything-cli doctor                 # install, agent app registrations, engines, MCP self-test
craft-anything-cli commands               # every tool as a command
craft-anything-cli capabilities           # toolsets, availability, engine paths, mode
```

## Quick Reference

```text
craft-anything-cli [--format json|jsonl|md|text|csv|tsv] [--project P.cany] [--deep|--clean-room] [--allow-run] <command>

doctor | commands | capabilities | setup | uninstall | mcp
ai list | ai detect | ai add | ai remove
rebuild <target|-> "<request>" [--rounds N] [--build-with rust|unity|unreal|godot|<stack>]
triage <path>                      first look at a file, app bundle or folder
chat "<question>" [--target P]     ask the agent about a target, no build
report [PATH] [--html] [--out f]   Markdown/HTML report from recorded findings

web-site-open <url>                load a page in a private browser (needs --allow-run)
web-site-capture --output-directory <abs-new-folder>
web-page-show | web-page-watch | web-page-screenshot-take | web-page-states-capture

core-session-show | core-target-open <path> | core-evidence-show | core-unknowns-show
core-brief-write --question "..." | core-finding-record --statement "..." --evidence-ids ev_...

native-functions-list | native-strings-find <path> --pattern "..." | native-function-pseudocode
js-app-map <path> | android-package-show <apk> | managed-assembly-show <dll> | app-folder-explain <dir>
project-list | project-show | project-inbox-answer | rebuild-status | rebuild-activity-show
settings-show | settings-set deep_mode true
```

Full toolset-by-toolset list: `references/tool-catalog.md`.

`web-site-open` and `web-site-capture` only work inside one session, and on the CLI each command is
its own session. Drive them through `mcp` or through `rebuild`.

## Procedure

### 1. Install and prove it works

```bash
craft-anything-cli doctor
```

Read `healthy` and the per-check `status`/`remediation`. A healthy install with no engines beyond
`objdump`/`gdb`/chromium is normal: every other engine is optional.

### 2. Study something and write it up (no AI, no build)

Decide the mode first. Clean room is the default and refuses every tool that reads inside the
original. Deep allows them. Pick Deep explicitly when the question needs code.

```bash
P=~/Documents/"Craft Anything"/study.cany
craft-anything-cli --project "$P" --deep --format text triage /usr/bin/true
# prints: "true is a program for Linux, built for x86_64 ... stripped" plus [ev_<sha>; observed]

craft-anything-cli --project "$P" --deep --format text native-strings-find /usr/bin/true --pattern error
craft-anything-cli --project "$P" --deep core-brief-write \
  --question "What does this program do and what does it link against?" \
  --purpose "interoperability" --done-when "Every claim cites evidence."
craft-anything-cli --project "$P" --deep core-finding-record \
  --statement "true is a stripped x86_64 Linux ELF linked against libc." \
  --confidence observed --evidence-ids ev_5d62d5a5af64d8...
craft-anything-cli --project "$P" --deep report --out /tmp/true-report.md
```

Evidence and findings persist in the `.cany` folder across separate CLI invocations, so a project
folder is what makes a multi-command study possible without MCP.

### 3. Study a website

Browser state does not survive a CLI command boundary. Drive it as one MCP session (script it via
the `terminal` tool, e.g. JSON-RPC over stdio), calling in order:

```text
initialize → notifications/initialized → tools/call web_site_open {url}
          → tools/call web_site_capture {output_directory: "/abs/new/folder"} → web_site_close
```

Clean-room capture of `https://example.com` produced `screenshot-1440.png`, `screenshot-390.png`,
`capture.json` (design tokens, per-width layout, outline, visible text) and `README.md`, with
limitations `visitor_view` and `one_state` recorded honestly. Needs `--allow-run` on the server
because the page's scripts execute.

### 4. Rebuild

```bash
craft-anything-cli rebuild https://example.com "Recreate this website" --rounds 2
craft-anything-cli rebuild - "A snake game in Rust" --rounds 1
craft-anything-cli rebuild https://example.com "Make the header blue" --continue-in "<project folder>"
craft-anything-cli rebuild https://example.com "Make the header blue" --continue-in "<folder>" --resume
```

`--rounds` defaults to 2 on the CLI, 6 max in the app. `--unattended` answers questions with the
first choice and refuses approvals. Details, checks and failure rules: `references/rebuild-workflow.md`.

### 5. Connect the engine to an agent

```bash
craft-anything-cli setup --client hermes --dry-run   # exact paths, backups, skill files
craft-anything-cli setup --client hermes --yes       # writes config + installs its skill
craft-anything-cli setup --all-detected --yes
```

Always dry-run first: `setup` writes other apps' config files (Codex `config.toml`, Claude MCP
configs) and installs a skill into `~/.claude/skills`, `~/.agents/skills`, `~/.hermes/skills` and
similar. Session model, the 29-vs-298 tool split and approval behaviour: `references/mcp-and-agents.md`.

## References

Load one on demand with `skill_view(name="craft-anything", file_path="references/<file>")`; they
cost nothing until a question needs them.

- `references/tool-catalog.md`: every tool by toolset, and which tool to start with for each target
  kind. Load when choosing or checking an exact command id.
- `references/rebuild-workflow.md`: kinds, stacks, what Study/Build/Check each capture and compare,
  likeness scoring, rounds, `mechanics.json`/self-test/credits, autonomy and asset budget. Load before
  a rebuild, or when a check fails and you need to know what "good enough" means.
- `references/mcp-and-agents.md`: MCP session model, the 29-tool default and `enable_toolset`,
  `setup --client` ids, approvals/inbox, the Claude Code adapter's flags, Codex's approval wall,
  AI backends. Load when wiring the engine to an agent or debugging a refused tool call.

## Pitfalls

- **Clean room refuses everything inside the target.** The error is literal:
  `This looks inside the original (its code, files or page source), which Clean room never does.`
  Turn on Deep for the run with `--deep`, not by editing the tool call.
- **A CLI command is a whole session.** A site opened by `web-site-open` is closed when that
  command exits; a follow-up command says `no website is open` and tells you to use MCP or
  `rebuild`. Same for open targets: pass the path to each command.
- **`--format` misplaced.** After a tool name it goes to the tool (e.g. a tool's own `--format`);
  use `--output-format`, or put `--format` before the tool name.
- **`report` reports what a project recorded.** Without `--project` it emits an empty skeleton
  ("No findings have been recorded yet"). Findings must cite evidence ids already in that project's
  ledger; `core-finding-record` returns `fnd_N`.
- **`web-site-capture` requires `--output-directory`** pointing at a folder that does not exist yet.
- **No builder, no build.** `rebuild` needs a signed-in coding agent; `ai detect` finds Claude Code
  and any API key in the environment. Install with no backend still inspects fine.
- **MCP lists 29 tools by default** (Essentials + enabled toolsets). Call `list_toolsets` then
  `enable_toolset`, or start with `mcp --all-tools`.
- **Approvals.** Tools that run code or touch a device ask; on the CLI `--allow-run` is the blanket
  yes. An MCP entry created by `setup` has no inbox attached, so such calls return
  `consent_required` unless you add `--allow-run` to its args.
- **Early alpha.** Some engine tools are tested against stand-ins (Frida session tools partly
  simulated). Trust the evidence record's `coverage` and `limitations`, not the headline.
- **Flatpak is sandboxed**; host paths and host agent CLIs are the friction. Tarball/RPM avoid it.

## Verification

```bash
craft-anything-cli doctor && craft-anything-cli --deep --format text triage /usr/bin/true | head -3
```

Pass = `"healthy":true` with `mcp:self-test` ok, and triage printing a plain-English verdict plus
an `[ev_<sha>; observed]` evidence id. If triage instead prints the Clean room refusal, the binary
is fine and only the mode is wrong.
