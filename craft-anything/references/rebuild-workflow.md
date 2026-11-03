# The rebuild workflow

Study → Build → Check → Refine, implemented in `crates/ai/src/rebuild/`. Kinds, checks and stacks
are pluggable (`docs/extending.md`); the same loop runs from the app, the CLI and MCP.

## Project folder

A rebuild project (created by `rebuild` or a chosen folder) holds:

```text
craft.json            request, target, status, history (MANIFEST_VERSION 2)
capture/              what was recorded from the target
app/                  the generated project (the builder's workspace)
checks/               one folder per round: round-N/, self-test.json, likeness notes
investigation.cany/   evidence records and unknowns
inbox/                open questions and approval cards
```

A study-only project (just `--project foo.cany`) keeps `evidence/`, `unknowns/`, `journal/`,
`annotations/`, `project.toml` instead, and evidence persists across separate CLI invocations.

## Three kinds

| Kind | Chosen when | Default stack |
|---|---|---|
| website | target is an http/https address | the original's own |
| app | a program, app bundle or folder | Rust + egui |
| game | a game target, or any project whose stack is a game engine | Unity |

A language, framework, engine or platform named in the request wins over the default: "a snake game
in Rust" builds Rust, "recreate this site with Next.js and Tailwind" builds that. With nothing
named, a website's stack is the builder's choice, told to match what the original uses; the stack it
actually used is recorded from `app/package.json`.

Games: 12 engines are detected (Unreal, Unity, Godot, Source, GameMaker, RPG Maker, Ren'Py,
MonoGame, LÖVE, CryEngine, Cocos, Cube) with versions. Unreal and Godot games are rebuilt in the
same engine; everything else in Unity. Installed engines are found, Godot installs itself, others
get guided installs; the install UI is desktop-app-only.

## Study

- **Website, Clean room:** private browser, screenshots at each width, visible text, measured layout,
  colours, fonts, spacing, menus opened on a desktop and a phone, up to 4 other pages of the site
  (`build.max_pages`). No HTML, CSS rules, scripts, requests or errors.
- **Website, Deep:** adds the page's JavaScript and a 10-second watch of the start page.
- **App or game, Clean room:** only the person's pictures and words, plus a picture of the window
  when runtime study is on. The builder's own reads and commands are confined by an approval rule
  that keeps it out of the original's folder and site.
- **App or game, Deep:** triage, engine detection, file inventory, JS app graph, Ghidra when
  installed. One shared Ghidra analysis of the main program (up to 8 h; Java gets half the machine's
  memory or `Settings → Engines`, 4–31 GB). The builder must decompile before the build is checked.

## Build

The builder is a coding agent. It leads: it studies, calls the tools for follow-ups, records what it
cannot find out as unknowns (`core_unknown_add`, reported at the end of the run), and tests its own
build mid-turn with `rebuild_check`, the same checks the loop runs, not counted as a round.

## Check

- **Website:** serves the build on loopback and compares every page at 1440, 768 and 390 px
  (`build.web_widths`). Likeness = mean of layout and perceptual detail (SSIM) averaged over pages,
  with the parts of the original that change by themselves excluded (found by photographing it three
  times). The note lists missed text, page structure, colours, fonts, sizes and spacing; per width,
  sideways scroll, heading sizes, and sections whose padding, items per row or content column differ;
  plus new errors, failed requests, accessibility gaps, and opened menus and pop-ups.
- **App:** whether it builds, plus its window and labelled controls against the person's pictures
  (and the original's window when runtime study is on).
- **Game:** whether it builds, the picture comparison, `app/mechanics.json` (readable and sourced;
  fails while a number found in the original is unused in the code; estimates may stay out), and its
  own `--self-test` (the build plays its core loop with scripted input and reports whether the
  player moved, acted and the HUD was drawn).
- **Deep-mode game using the original's files:** `app/CREDITS.md` and the private-use line in
  `app/README.md` are required; the builder never decrypts anything.

A check that has anything it could not compare, or any claim that fails, is not good enough: a page
that scrolls sideways, logs new errors, fails to load a file, lacks a landmark or whose menu will not
open; a game self-test step that fails; an original number in a Deep-mode sheet not used in code; a
console app with a different exit code or output than the original's run.

## Refine

Rounds after the first build: 2 on the CLI (`--rounds N`), up to 6 in the app (`build.max_rounds`),
stopping early when a website reaches `build.good_enough` (90.0 by default). A turn cut off by a time
limit, crash or dropped connection resumes (up to 3 times); builder turns may run 24 h.

```bash
craft-anything-cli rebuild <target> "<request>" --rounds 3
craft-anything-cli rebuild <target> "<follow-up>" --continue-in "<project folder>"
craft-anything-cli rebuild - "ignored" --continue-in "<folder>" --resume   # carry on where it stopped
craft-anything-cli rebuild - "<request>" --project-folder "<folder>" --existing edit        # files are the app
craft-anything-cli rebuild - "<request>" --project-folder "<folder>" --existing start-from  # build in app/
```

Watch and steer a running build with `rebuild_status`, `rebuild_activity_show` (every stage, command
and file, newest last), `rebuild_note` (tell the running builder something at its next step),
`rebuild_note_withdraw`, `rebuild_stop` (pauses; work is kept), `project_inbox_answer`, and
`rebuild_question_ask` (a question answered from a copy of the builder's session, costs money, changes
nothing).

## Autonomy and spending

- `auto_mode` (Settings → Safety, on by default): builder actions proceed without asking, except a
  fixed set never done unasked: deleting outside the project, system changes, publishing.
- `ask_before_running` (true by default) is the consent gate for tools that run code; `--allow-run`
  is the blanket yes for one CLI run, `--unattended` answers questions with the first choice and
  refuses approvals.
- Generated assets are off until enabled per game (`--generate-assets`, `project_assets_allow`) and
  need the person's own fal.ai key (`assets_key_set`). Per-project budget `[assets] budget_usd`, $5
  by default; every call reports its cost. Image model: Nano Banana Pro by default, FLUX dev or
  schnell selectable; 3D is picture → Tripo P1 low-poly GLB.
- `build.parallel` (2 by default) builds at once; more queue and start as places free, including
  builds started over MCP.

## Desktop-app-only flows

The project feed, game-engine and Ghidra installs, and launching a finished result exist only in the
app. The CLI can build, check and inspect, but cannot install engines for you.
