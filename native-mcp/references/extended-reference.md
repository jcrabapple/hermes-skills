# Extended Reference: Related: mcporter for ad-hoc CLI use

This file contains detailed material moved from `SKILL.md` for progressive disclosure. Load it when the task needs one of the sections listed below.

## Related: mcporter for ad-hoc CLI use

The native MCP client above is for **persistent, always-on** MCP integrations you want configured in `config.yaml`. For **ad-hoc** MCP tool calls from the terminal — discovering servers, calling tools once, generating CLI wrappers, or running without any config — use the `mcporter` CLI.

`mcporter` runs via `npx` (no install required if you have Node.js), or install globally with `npm install -g mcporter`.

### Quick start

```bash
# List MCP servers already configured on this machine
mcporter list

# List tools for a specific server with schema details
mcporter list <server> --schema

# Call a tool
mcporter call <server.tool> key=value
```

### Discovering MCP servers

mcporter auto-discovers servers configured by other MCP clients (Claude Desktop, Cursor, etc.) on the machine. To find new servers to use, browse registries like [mcpfinder.dev](https://mcpfinder.dev) or [mcp.so](https://mcp.so), then connect ad-hoc:

```bash
# Connect to any MCP server by URL (no config needed)
mcporter list --http-url https://some-mcp-server.com --name my_server

# Or run a stdio server on the fly
mcporter list --stdio "npx -y @modelcontextprotocol/server-filesystem" --name fs
```

### Calling tools

```bash
# Key=value syntax
mcporter call linear.list_issues team=ENG limit:5

# Function syntax
mcporter call "linear.create_issue(title: \"Bug fix needed\")"

# Ad-hoc HTTP server (no config needed)
mcporter call https://api.example.com/mcp.fetch url=https://example.com

# Ad-hoc stdio server
mcporter call --stdio "bun run ./server.ts" scrape url=https://example.com

# JSON payload
mcporter call <server.tool> --args '{"limit": 5}'

# Machine-readable output (recommended for Hermes)
mcporter call <server.tool> key=value --output json
```

### Auth and config

```bash
# OAuth login for a server
mcporter auth <server | url> [--reset]

# Manage config
mcporter config list
mcporter config get <key>
mcporter config add <server>
mcporter config remove <server>
mcporter config import <path>
```

Config file location: `./config/mcporter.json` (override with `--config`).

### Daemon

For persistent server connections:

```bash
mcporter daemon start
mcporter daemon status
mcporter daemon stop
mcporter daemon restart
```

### Code generation

```bash
# Generate a CLI wrapper for an MCP server
mcporter generate-cli --server <name>
mcporter generate-cli --command <url>

# Inspect a generated CLI
mcporter inspect-cli <path> [--json]

# Generate TypeScript types/client
mcporter emit-ts <server> --mode client
mcporter emit-ts <server> --mode types
```

### mcporter notes

- Use `--output json` for structured output that's easier to parse
- Ad-hoc servers (HTTP URL or `--stdio` command) work without any config — useful for one-off calls
- OAuth auth may require interactive browser flow — use `terminal(command="mcporter auth <server>", pty=true)` if needed
- The native MCP client and `mcporter` are independent — you can use both simultaneously

## Notes

- MCP tools are called synchronously from the agent's perspective but run asynchronously on a dedicated background event loop
- Tool results are returned as JSON with either `{"result": "..."}` or `{"error": "..."}`
- The native MCP client and mcporter are independent -- you can use both simultaneously
- Server connections are persistent and shared across all conversations in the same agent process
- Adding or removing servers requires restarting the agent (no hot-reload currently)
- The `sys.reload-mcp` slash command (CLI) or `/reload-mcp` (gateway) reloads MCP servers without a full restart — useful after editing `mcp_servers` in config.yaml without needing to restart the gateway

## Pitfall: Third-party `--target hermes` installers corrupt config.yaml

Some MCP tools ship their own Herm...

self-hosted installer (`<tool> install --target hermes`).
These installers read config.yaml as **plain lines** and rewrite it, losing
YAML indentation depth for nested structures. Known affected tools:

- **CodeGraph** (`codegraph install --target hermes`) — GitHub issues #456, #368.
  Drops existing `platform_toolsets.cli` entries (e.g. `hermes-cli`) and corrupts
  nested indentation.

**Safe pattern — use `--print-config` + manual config:**

```bash
# 1. Get the intended config snippet without writing it
<tool> install --print-config hermes

# 2. Add the MCP server block manually
hermes config set mcp_servers.<name>.command "<command>"

# 3. For args (list), use Python yaml — hermes config set stores strings, not lists:
python3 -c "
import yaml
with open('$HOME/.hermes/config.yaml', 'r') as f:
    config = yaml.safe_load(f)
config['mcp_servers']['<name>']['args'] = ['arg1', 'arg2']
with open('$HOME/.hermes/config.yaml', 'w') as f:
    yaml.dump(config, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
"

# 4. Add the toolset to platform_toolsets
# (same Python yaml approach for list appends)

# 5. Test
hermes mcp test <name>
```

Always check GitHub issues for the tool's `install --target hermes` command
before running it — if there are open issues about YAML corruption, use the
`--print-config` + manual approach instead.
