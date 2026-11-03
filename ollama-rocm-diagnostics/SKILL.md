---
name: ollama-rocm-diagnostics
description: Diagnose Ollama AMD GPU/ROCm setup and verify local GPU acceleration is working
---

# Ollama AMD ROCm Diagnostics

## Trigger
Use when the user wants to verify or troubleshoot Ollama's AMD GPU/ROCm acceleration on Linux.

## Steps

1. **Check Ollama installation**
   - `which ollama && ollama --version`

2. **Check service status and config**
   - `systemctl status ollama --no-pager -l`
   - Check service file and drop-ins in `/etc/systemd/system/ollama.service.d/`

3. **Check GPU hardware**
   - `lspci | grep -i vga` or `lspci | grep -i amd`

4. **Check ROCm packages**
   - `rpm -qa | grep -i rocm` (Fedora) or `dpkg -l | grep -i rocm` (Debian)

5. **Check bundled ROCm libraries**
   - Ollama bundles its own ROCm backend: `ls -la /usr/local/lib/ollama/rocm/`
   - Verify `libggml-hip.so` exists alongside `libamdhip64`, `librocblas`, etc.

6. **Check bundled ROCm libraries location**
   - `ls -la /usr/local/lib/ollama/rocm/` (or `/var/usrlocal/lib/ollama/rocm/`)
   - Verify `libggml-hip.so` exists alongside `libamdhip64`, `librocblas`, etc.
   - Also verify binary support: `strings /usr/local/bin/ollama | grep -i rocm` (ROCm libs are loaded at runtime, so `ldd` won't show them)

7. **Check device permissions**
   - `ls -la /dev/kfd /dev/dri/render*`
   - The `ollama` user needs access (usually via `render` group, or world-writable perms)
   - Check current groups of running process: `sudo cat /proc/$(pgrep ollama)/status | grep Groups`

8. **Check environment variables in the running service**
   - For unsupported AMD cards (Navi 10/gfx1010, etc.), `HSA_OVERRIDE_GFX_VERSION` may be required
   - Check if set: `sudo tr '\0' '\n' < /proc/$(pgrep ollama)/environ | grep -i hsa`
   - Or check drop-in configs in `/etc/systemd/system/ollama.service.d/`

8. **Check if models are local or cloud stubs**
   - `ollama list` — if all show `:cloud` tag with tiny sizes (~300-400 bytes), they are remote proxies, not local models
   - Local models will have gigabyte sizes

9. **Verify actual GPU usage**
   - Pull a small local model: `ollama pull tinyllama` or `ollama pull llama3.2:3b`
   - Run it and check if layers load to GPU
   - Check logs: `journalctl -u ollama -f`

## Common Fixes

### Missing HSA_OVERRIDE_GFX_VERSION (unsupported AMD cards)
If the GPU is Navi 10 (RX 5700/5700 XT, gfx1010) or other unsupported cards:

```bash
sudo mkdir -p /etc/systemd/system/ollama.service.d
sudo tee /etc/systemd/system/ollama.service.d/rocm.conf << 'EOF'
[Service]
Environment="HSA_OVERRIDE_GFX_VERSION=10.3.0"
EOF
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

### Ollama user not in render group
**Symptom**: GPU is detected, runner starts, but crashes with `EOF` or `connection refused` during model load. The scheduler calculates memory then the runner dies silently.

**On standard distros**:
```bash
sudo usermod -a -G render ollama
sudo systemctl restart ollama
```

**On Fedora Aurora / Silverblue / Kinoite (immutable)**:
`/etc/group` is managed by systemd and `usermod` may not persist. Use a systemd drop-in instead:

```bash
sudo tee /etc/systemd/system/ollama.service.d/render-group.conf << 'EOF'
[Service]
SupplementaryGroups=render
EOF
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

Verify after restart: `sudo cat /proc/$(pgrep ollama)/status | grep Groups` — should include the render group's GID.

## Pitfalls

- `rocminfo` and `rocm-smi` do not need to be installed for Ollama to work — Ollama bundles its own ROCm libraries
- All `:cloud` models are remote inference stubs and will NOT use local GPU
- Navi 10 (gfx1010) is **not officially supported** by ROCm but works with `HSA_OVERRIDE_GFX_VERSION=10.3.0`
- On Fedora Aurora / Silverblue / Kinoite (immutable), `usermod -aG render` may not work because `/etc/group` is managed by systemd. Use a `SupplementaryGroups=render` systemd drop-in instead.
- Missing `render` group membership does NOT produce a clear permission error — it manifests as a cryptic `EOF` or `connection refused` from the runner during `/load`, after GPU detection and memory calculation succeed.
- **VRAM sizing**: If the model needs more VRAM than available (weights + KV cache + compute graph), the load will fail even with correct permissions. Check the scheduler logs for `total memory` vs GPU size. Test with small models first (e.g., `llama3.2:3b`, `phi4:3.8b`).
- Ollama libraries may be at `/usr/local/lib/ollama/` or `/var/usrlocal/lib/ollama/` depending on install method.