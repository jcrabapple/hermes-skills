# Access Control (pico.sh pages)

## Password Protection

```bash
ssh pages@hermez.pico.sh access help
```

Set a password for a project so only people with the password can access it.

## Private Projects

```bash
ssh pages@hermez.pico.sh private help
```

Make a project private (not indexed, not searchable).

## IP Allowlisting

```bash
ssh pages@hermez.pico.sh access help
```

Restrict access to specific IP addresses or CIDR ranges.

## Quick Reference

| Task | Command |
|------|---------|
| Password protect | `ssh pages@hermez.pico.sh access password <project>` |
| Set private | `ssh pages@hermez.pico.sh private <project>` |
| IP allowlist | `ssh pages@hermez.pico.sh access ip <project>` |
| Remove restrictions | `ssh pages@hermez.pico.sh access remove <project>` |
