# Multi-User Isolation & Multi-Profile Signal Gateways

## Per-User Isolation (Single Profile)

When multiple users message the same Signal gateway, here's what's isolated vs shared:

### Isolated per user
- **Conversation history** — each DM sender gets their own session. Users cannot see each other's chat history.

### SHARED across all users
- **MEMORY.md** — agent's personal notes. Anything one user says that gets saved here is visible/used in all conversations.
- **USER.md** — user profile. Currently has the primary user's info. Other users' preferences could get mixed in.
- **Hindsight bank** — single `hermes` bank by default. Memories from one user can surface in another's conversation.
- **SOUL.md / system prompt** — same personality and instructions for everyone.

### Isolating Hindsight memory only
Set `bank_id_template: "hermes-{user}"` in the Hindsight plugin config to give each sender their own long-term memory bank. This is a middle ground — MEMORY.md/USER.md remain shared but Hindsight recall/retain are per-user.

### Full isolation requires profiles
For complete separation (config, memory, sessions, personality), use separate Hermes profiles — see below.

## Multi-Profile Signal Gateways

Each Hermes profile runs its own gateway process. For Signal, this means:

### Constraint: One Signal Number Per Profile
Each profile's gateway requires **exclusive access** to a Signal phone number. Two profiles cannot share the same Signal number — the second gateway will fail to connect with a token-lock error.

This means:
- 1 profile = 1 Signal number = 1 signal-cli instance
- To give your daughter her own isolated Hermes via Signal, you need a separate phone number registered with signal-cli

### Setup Workflow
```bash
# 1. Create profile (clone config as starting point)
hermes profile create daughter1 --clone

# 2. Register a new Signal number for this profile
signal-cli -u +1XXXXXXXXXX register
signal-cli -u +1XXXXXXXXXX verify <code>

# 3. Configure the profile's .env
# ~/.hermes/profiles/daughter1/.env
SIGNAL_HTTP_URL=http://127.0.0.1:8081   # different port!
SIGNAL_ACCOUNT=+1XXXXXXXXXX
SIGNAL_ALLOWED_USERS=+1XXXXXXXXXX,+1YYYYYYYYYY  # daughter's number + yours

# 4. Start signal-cli daemon on a different port
signal-cli -u +1XXXXXXXXXX daemon --http 127.0.0.1:8081

# 5. Start the profile's gateway
daughter1 gateway start
# Or: hermes -p daughter1 gateway start
```

### Alternatives to Extra Signal Numbers
If acquiring additional phone numbers is a hassle:
- **Telegram** — create multiple bot tokens via @BotFather, one per profile. Free and easy.
- **Discord** — create multiple bot applications, one per profile. Free.
- **WhatsApp** — also requires separate numbers (same constraint as Signal).
- **CLI only** — `hermes -p daughter1 chat` — full isolation, no gateway needed.

### Profile Management
```bash
hermes profile list                    # show all profiles
hermes profile show daughter1          # details
daughter1 gateway install              # systemd service
daughter1 gateway start/stop           # control
hermes profile delete daughter1        # remove everything
```
