---
name: build-your-own-x
description: Build tech from scratch using build-your-own-x tutorials.
---

# Build Your Own X

Turn "I should learn how X works" into a working implementation. Sources tutorials from the [build-your-own-x](https://github.com/codecrafters-io/build-your-own-x) repository (500K+ stars, CC0-licensed).

## Quick Start

When the user says "build my own X" (or similar):

1. **Clarify the target** — what technology? If ambiguous, ask. Examples: git, database, shell, docker, blockchain, neural network, programming language, OS, web server, text editor, regex engine, game, 3D renderer.

2. **Find the tutorial** — fetch the repo's README (raw):
   ```
   web_extract(urls=["https://raw.githubusercontent.com/codecrafters-io/build-your-own-x/master/README.md"])
   ```
   Search for the section matching the target tech. Identify the best tutorial for the user's preferred language (default: Python, then Rust, then Go).

3. **Confirm with the user** — present the tutorial link(s) found, the language, and estimated scope. Ask if they want to proceed.

4. **Scaffold the project** — create `~/projects/build-your-own-{x}/` with:
   - `README.md` linking to the tutorial source
   - Basic project structure for the language
   - Any dependencies pre-installed

5. **Work through it iteratively** — load each step of the tutorial, implement, verify. Keep each session scoped to one or two tutorial steps. Save progress with `mnemosyne_task_progress`.

## Tutorial Categories

The repo covers 29 categories across many languages. Key ones:

| Category | Best Starting Tutorial |
|---|---|
| 3D Renderer | Ray Tracing in One Weekend (C++) |
| AI / LLM | LLMs from Scratch by Sebastian Raschka (Python) |
| Blockchain | Learn Blockchains by Building One (Python) |
| Database | Build Your Own Database from Scratch (multiple) |
| Docker | Build Your Own Docker (Go, Python) |
| Game | Multiple per genre |
| Git | Write Yourself a Git (Python) |
| Network Stack | Let's code a TCP/IP stack (C) |
| Neural Network | Build a Neural Network from Scratch (Python) |
| OS | OS Tutorial (Rust, C) |
| Programming Language | Crafting Interpreters (Java, C) |
| Shell | Build Your Own Shell (C) |
| Text Editor | Build Your Own Text Editor (C) |
| Web Server | Let's Build a Web Server (multiple) |

## Workflow Pattern

```
User: "I want to build my own shell"
1. Fetch repo README
2. Find "Shell" section → "Build Your Own Shell" tutorial(s)
3. Confirm: "Build Your Own Shell in C? (~600 lines, step-by-step)"
4. Scaffold: ~/projects/build-your-own-shell/
5. Step 1: "Let's start with the REPL loop — here's the tutorial step..."
6. After each step: save progress via mnemosyne_task_progress
```

## Pitfalls

- Some tutorials are old — check the linked repo's last commit date. Prefer tutorials updated within the last 3 years.
- C tutorials often assume Linux. Verify build dependencies before starting.
- The repo README is massive (~47K chars). Use web_extract with char_limit to get it all, or grep for the specific section.
- Always read the actual tutorial page (not just the repo listing) before scaffolding — some are blog posts, some are GitHub repos, some are interactive.
- Don't try to do the entire project in one session. Scope to 1-2 tutorial steps per session.

## Progress Tracking

Use `mnemosyne_task_progress` with task ID `byox-{category}` (e.g., `byox-shell`, `byox-database`):
- `action='set'` with state describing current step and `metadata={"status": "in_progress", "next_step": "..."}` after each session
- `action='get'` to resume a project

## Verification

After each implementation step:
- Run the code to verify it works as the tutorial describes
- If tests are provided, run them
- If the step produces a binary/artifact, verify it functions
