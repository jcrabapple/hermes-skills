---
name: discord-not-responding
description: Diagnose Hermes Agent Discord gateway not responding to messages
---

# Discord Not Responding Diagnosis

When the agent isn't responding in Discord, check these in order:

## 1. Is the gateway running and connected?

```bash
ps aux | grep hermes | grep -v grep
tail -50 ~/.hermes/logs/agent.log | grep -i discord
```

Look for: `✓ discord connected` and `Connected as Hermes Agent#xxxx`

## 2. Are inbound Discord messages appearing in logs?

```bash
grep "inbound message.*discord" ~/.hermes/logs/agent.log | tail -20
```

No recent inbound = gateway not receiving. Messages arriving but no response = agent loop issue.

## 3. Check require_mention config (most common cause)

Check the Hermes config file's `discord:` section for `require_mention` setting.
Also check the environment file for `DISCORD_REQUIRE_MENTION`.

**Config file overrides env vars.** If `require_mention: true`, bot only responds when @mentioned.

Fix: set `require_mention: false` in the discord section, or add channel IDs to `free_response_channels`.

## 4. Slash command sync failures

```bash
grep -i "CommandSyncFailure\|50035" ~/.hermes/logs/errors.log | tail -10
```

Error 50035 = too many subcommands. Non-fatal, doesn't block responses.

## 5. Discord API errors (503)

```bash
grep -i "503\|DiscordServerError\|Failed to edit" ~/.hermes/logs/errors.log | tail -10
```

Transient Discord-side issues. Self-resolving.

## 6. Memory provider health

```bash
grep -i "Connection refused" ~/.hermes/logs/errors.log | tail -10
```

External memory provider down = non-fatal but causes errors every turn. Can slow/block responses if agent loop times out.

## Quick Fixes

| Problem | Fix |
|---------|-----|
| Gateway not running | `systemctl --user restart hermes-gateway` |
| require_mention blocking | Set `discord.require_mention: false`, restart gateway |
| Slash command sync fail | Non-fatal, ignore |
| 503 Discord errors | Transient, self-resolves |
| Memory provider down | Restart provider containers or switch provider |

## Discord Voice Message Detection Fix

### Problem
Discord voice messages arrive as attachments with `MessageType.AUDIO`, not `MessageType.VOICE`. The auto-TTS pipeline only triggers on `MessageType.VOICE`, so voice messages were getting text replies instead of voice.

### Root Cause
`discord_voice_adapter.py` classified incoming messages by MIME type after the enum check. Discord voice messages have an `is_voice_message` flag on the attachment object but weren't being checked for it.

### Fix
In `discord_voice_adapter.py`, check `attachment.is_voice_message` **before** generic content-type classification:

```python
for a in msg.attachments:
    # Check Discord's voice message flag first
    if getattr(a, 'is_voice_message', False):
        return MessageType.VOICE
    # Then fall through to content-type checks
    if a.content_type and a.content_type.startswith('audio/'):
        return MessageType.AUDIO
```

### Verification
After fixing, send a Discord voice message → should get a voice (TTS) reply back, not text.

### Related Config
- `tts.provider: mistral` (Voxtral)
- Auto-TTS must be enabled: `/voice on` or `auto_tts: true` in config

## Key Log Locations

- Agent log: `~/.hermes/logs/agent.log` — connection + inbound message logs
- Error log: `~/.hermes/logs/errors.log` — error details
- Config: `discord:` section in Hermes config, plus `DISCORD_*` env vars
