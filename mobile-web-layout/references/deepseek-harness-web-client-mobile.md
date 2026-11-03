# DeepSeek Harness web client — mobile pass (2026-09-03)

Context for future dsh web-UI work. The harness is a pnpm monorepo at
`~/projects/deepseek-harness` (Cordis plugin architecture). Web client under
`packages/client/*` (ui-conversation, ui-agent-preset, ui-sidebar, ...) —
React + CSS Modules. Slots compose the UI; the hero preset chip is the
`conversation.hero.agentPreset` seat (AgentPresetSeat in ui-agent-preset),
rendered in ConversationRoot's `.heroWorkspaceRow` beside the WorkspaceChip.

## Build / run loop
- Build: `pnpm run build` (tsdown lib build then vite web). CSS-only changes
  still need the FULL rebuild (~2 min) — CSS modules compile into the client
  libs first. Serve: systemd user unit `dsh-web.service`
  (`pnpm dsh web --no-open` on 127.0.0.1:3080), public through a cloudflared
  tunnel at your-instance.example.
- `systemctl --user restart dsh-web.service`, then wait ~8s before checking.

## Verification loop (screenshot at real widths)
- The per-launch token ROTATES on every service restart. Re-grab it each
  time: `journalctl --user -u dsh-web.service -n 20 --no-pager | grep -o 'token=[^ ]*'`.
- A throwaway headless-browser script (e.g. /tmp/screenshot_dsh_after.py)
  hits http://127.0.0.1:3080/?token=<token> at fixed viewport widths; swap
  the token with `sed -i 's/TOKEN = ".*"/TOKEN = "<new>"/' <script>`. Never
  hardcode the token.
- Shoot 390px (common), 320px (worst case), and 1280px as a desktop
  regression guard when a change could leak upward; read each with
  vision_analyze asking targeted questions (is X fully visible / clipped /
  wrapping) rather than eyeballing.

## Changes applied this pass
- apps/web/index.html: viewport meta gains `viewport-fit=cover`.
- ui-conversation .../InputBar.module.css: composer toolbar splits to two
  rows below 480px; `pointer: coarse` hit-area growth; 16px font on the
  small selects (kills iOS zoom); `env(safe-area-inset-bottom)` on the
  composer's bottom edge.
- .../ModelSelect.module.css: drop the 45cqw trigger width cap below 480px
  (model name now reads "DeepSeek-V4-Pro Max", was "De…"); coarse 44px +
  16px.
- .../ConversationRoot.module.css: hero top-anchored below 480px;
  `.heroWorkspaceRow` gets `flex-wrap` so the "Standard mode" preset seat
  wraps to its own line instead of clipping at 320px.
- .../SidebarRoot.module.css: sidebar rail icon hit areas to ~44px on coarse
  pointer.

## Kimi K3 consult notes
- Sent a focused brief (key layout CSS + current-state mobile notes +
  component map), not the whole repo — per kimi-k3-openrouter keep content
  small and structural for design passes.
- Triaged every finding against code (mandatory). K3's headline "solver
  clamp bug" at 320px was a FALSE POSITIVE: `computeColumns(320, 0, 0)`
  returns `{56, 264, 0}` correctly; the real clip was composer-toolbar
  overflow, fixed by the two-row wrap. Layout-math claims need tracing with
  the reported inputs before believing them.
- Deferred as accepted risk: replacing the 56px sidebar rail with a
  hamburger drawer at ≤480px — architectural (column-solver bypass, drawer
  state + focus trap, header hamburger) with high regression risk in this
  strict client stack. Keep the rail unless that becomes an explicit task.
