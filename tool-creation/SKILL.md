---
name: tool-creation
description: "Build custom CLI tools in Rust when existing tools don't cover a need. Covers project setup, implementation, compilation, installation, testing, and skill documentation."
tags: [rust, cli, tooling, custom-tools, cargo]
triggers:
  - "I need a tool that..."
  - "There's no tool for..."
  - "I wish I had a command that..."
  - "Build me a tool to..."
  - Repeated multi-step terminal workflows that could be a single command
  - API integrations not covered by existing skills
  - Data processing pipelines used more than once
---

# Tool Creation Skill

Build custom CLI tools in Rust when no existing tool, skill, or MCP server covers the need.

## When to Build vs. When Not To

**Build a tool when:**
- The task requires repeated multi-step terminal workflows (3+ commands chained)
- You're wrapping an API that has no CLI client
- You need fast, reliable data processing (JSON, CSV, text transformation)
- The tool will be reused across sessions or cron jobs
- Performance matters (binary is faster than Python for heavy iteration)
- You want a single static binary with no runtime dependencies

**Don't build a tool when:**
- A one-liner shell command or short Python script suffices
- An existing CLI tool (jq, curl, ripgrep, etc.) already does it
- An MCP server or skill covers the use case
- The task is truly one-off and won't recur

## Project Setup

Always use a standard Cargo project structure:

```bash
# Create project under ~/projects/tools/
mkdir -p ~/projects/tools/<tool-name>
cd ~/projects/tools/<tool-name>
cargo init --name <tool-name>
```

### Standard Dependencies (Cargo.toml)

Add only what's needed. Start minimal:

```toml
[dependencies]
# CLI argument parsing (nearly always needed)
clap = { version = "4", features = ["derive"] }

# Error handling
anyhow = "1"

# Serde for JSON/data (add when needed)
serde = { version = "1", features = ["derive"] }
serde_json = "1"

# HTTP client (add when calling APIs)
reqwest = { version = "0.12", features = ["json", "rustls-tls"], default-features = false }

# Async runtime (add with reqwest)
tokio = { version = "1", features = ["full"] }

# CLI output formatting
colored = "2"
tabled = "0.16"

# File/path handling (usually free via std)
# Prefer std::fs and std::path over external crates
```

## Implementation Pattern

### Minimal CLI Tool Skeleton

```rust
use anyhow::Result;
use clap::Parser;

#[derive(Parser, Debug)]
#[command(name = "tool-name", about = "What this tool does")]
struct Args {
    /// Input file or data source
    #[arg(short, long)]
    input: String,

    /// Output format
    #[arg(short, long, default_value = "text")]
    format: String,

    /// Verbose output
    #[arg(short, long, default_value_t = false)]
    verbose: bool,
}

fn main() -> Result<()> {
    let args = Args::parse();

    if args.verbose {
        eprintln!("Debug: args = {:?}", args);
    }

    // Tool logic here

    Ok(())
}
```

### For API-Wrapping Tools

```rust
use anyhow::{Context, Result};
use clap::Parser;
use reqwest::Client;
use serde::Deserialize;

#[derive(Parser)]
#[command(name = "api-tool")]
struct Args {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Parser)]
enum Commands {
    /// Fetch a resource
    Get {
        /// Resource ID
        id: String,
    },
    /// List resources
    List {
        #[arg(short, long, default_value_t = 10)]
        limit: u32,
    },
}

#[derive(Deserialize, Debug)]
struct Resource {
    id: String,
    name: String,
}

#[tokio::main]
async fn main() -> Result<()> {
    let args = Args::parse();
    let client = Client::new();
    let base_url = std::env::var("API_URL")
        .unwrap_or_else(|_| "https://api.example.com".to_string());

    match args.command {
        Commands::Get { id } => {
            let resp: Resource = client
                .get(format!("{}/resources/{}", base_url, id))
                .send()
                .await?
                .error_for_status()?
                .json()
                .await
                .context("Failed to parse response")?;
            println!("{}", serde_json::to_string_pretty(&resp)?);
        }
        Commands::List { limit } => {
            let resp: Vec<Resource> = client
                .get(format!("{}/resources", base_url))
                .query(&[("limit", limit)])
                .send()
                .await?
                .error_for_status()?
                .json()
                .await?;
            for r in &resp {
                println!("{}: {}", r.id, r.name);
            }
        }
    }

    Ok(())
}
```

## Build and Install

```bash
# Build release binary
cd ~/projects/tools/<tool-name>
cargo build --release

# Install to ~/.local/bin (always in PATH)
cp target/release/<tool-name> ~/.local/bin/

# Verify
which <tool-name>
<tool-name> --help
```

**Always use `--release` for installed tools.** Debug builds are slow and large.

## Testing

### Inline Tests

Add tests in the same file for pure logic:

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_output() {
        let result = parse_data("{\"key\": \"value\"}");
        assert!(result.is_ok());
    }
}
```

Run with:
```bash
cargo test
```

### Integration Test

Always do a smoke test after installation:
```bash
# Basic functionality
<tool-name> --help
<tool-name> <subcommand> --help

# Actual run with test data (if applicable)
echo '{"test": true}' | <tool-name> --input -
```

## Error Handling Rules

1. **Use `anyhow::Result`** for the main function — no raw `unwrap()` in production code
2. **Use `.context("description")`** on fallible operations so errors are actionable
3. **Exit codes:** return `Ok(())` on success, let `anyhow` handle error exit
4. **User-facing errors:** print to stderr with `eprintln!`, not stdout
5. **API errors:** always call `.error_for_status()` on HTTP responses
6. **Missing env vars:** check with `std::env::var()` and give a clear message

## Environment Variables

For secrets and config, use env vars — never hardcode:

```rust
fn get_api_key() -> Result<String> {
    std::env::var("TOOL_API_KEY").context(
        "Set TOOL_API_KEY environment variable"
    )
}
```

Document required env vars in the tool's `--help` and in the skill.

## After Building — Create a Skill

Every tool gets a companion skill so future sessions know it exists:

```bash
skill_manage(action='create', name='<tool-name>', content='''
---
name: <tool-name>
description: "<one-line description>"
tags: [<relevant-tags>]
---

# <tool-name>

<What it does and when to use it>

## Usage

\`\`\`
<tool-name> <subcommand> [options]
\`\`\`

## Examples

<2-3 concrete examples>

## Environment Variables

- `TOOL_API_KEY`: <description>

## Location

Binary: `~/.local/bin/<tool-name>`
Source: `~/projects/tools/<tool-name>`
''')
```

## Pitfalls

- **Don't over-engineer.** Start with the simplest working version. Add features when you actually need them.
- **Don't use nightly Rust features.** Stable only — the system Rust version may be older.
- **Check Rust is installed** before starting: `rustc --version && cargo --version`. If missing, install via `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh`.
- **Avoid C dependencies** when possible. Prefer pure-Rust crates (e.g., `rustls` over `openssl`).
- **Static linking:** if the binary needs to work across systems, consider `cargo build --release --target x86_64-unknown-linux-musl`.
- **Don't duplicate.** Check `~/.local/bin/`, `cargo install --list`, and existing skills before building.

## Checklist for New Tools

1. [ ] Checked no existing tool/skill/MCP covers this
2. [ ] Created cargo project under `~/projects/tools/`
3. [ ] Implemented with minimal dependencies
4. [ ] Proper error handling (anyhow, no unwrap in prod)
5. [ ] Built with `cargo build --release`
6. [ ] Installed to `~/.local/bin/`
7. [ ] Smoke tested (`--help` + actual run)
8. [ ] Created companion skill documenting usage
9. [ ] Added to PATH verification (`which <tool-name>`)
