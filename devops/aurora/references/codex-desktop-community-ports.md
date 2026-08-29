# Codex Desktop — Community Linux Ports

[Codex Desktop](https://openai.com/codex/) is OpenAI's desktop UI for Codex CLI. **Officially macOS-only**, but two community projects port it to Linux.

## Community Ports

### 1. codex-app-linux (recommended for Aurora/Fedora)

Repo: https://github.com/better-slop/codex-app-linux

Install via npm global (no build step):

```bash
npm i -g codex-app-linux@latest
codex-app-linux
```

Requirements:
- `codex` CLI on PATH (`npm i -g @openai/codex`)
- Linux x64
- GitHub access not required for normal launch

Also available as AUR package (`codex-app-unofficial`) for Arch users.

Browser mode: `npx codex-app-linux web --open`

### 2. codex-desktop-linux (more involved build)

Repo: https://github.com/ilysenko/codex-desktop-linux

Converts the upstream macOS Codex.dmg into a native `.deb` / `.rpm` / `.pkg.tar.zst`. Ships an auto-updater.

```bash
git clone https://github.com/ilysenko/codex-desktop-linux.git
cd codex-desktop-linux
bash scripts/install-deps.sh
make build-app
make package
make install
```

Also has a Nix flake: `nix run github:ilysenko/codex-desktop-linux`

## Codex Pets

Codex Desktop has a pet/widget system — animated sprite companions that float over windows.

### Petdex Gallery

The public gallery at https://petdex.crafter.run hosts 646+ open-source Codex pets.

### Install a Pet

```bash
npx petdex install <slug>
```

Pets go into `~/.codex/pets/<slug>/`. Requires Node 18+.

Each pet is a folder with:
- `pet.json` — manifest
- `spritesheet.webp` (or .png) — 1536×1872 sprite atlas (8 cols × 9 rows, 192×208 per cell)

### Activate in Codex Desktop

1. Settings → Appearance → Pets
2. Find pet under "Custom pets" → Select
3. Use `/pet` inside Codex to toggle visibility

### Linux-Specific Notes

- `npx petdex install` works on Linux fine — it just drops files into `~/.codex/pets/`
- The pet only renders inside Codex Desktop — there is no standalone Linux desktop pet viewer
- No flatpak package exists for Codex Desktop on Linux (use npm or AUR)

### Building Your Own

See https://petdex.crafter.run/create. Install the "Hatch Pet" skill inside Codex → run `/pet` → generates spritesheet + pet.json → `npx petdex submit ~/.codex/pets/<slug>`
