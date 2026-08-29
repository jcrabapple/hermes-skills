---
name: service-stale-code-after-upgrade
description: Use when service crashes with TypeError after code upgrades.
version: 1.0.0
author: Hermes Agent
tags: [devops, systemd, python, troubleshooting, process-management]
---

# Diagnosing and Fixing Stale In-Memory Code After Upgrades

When an application or library package (e.g. `hermes-agent`) is updated on disk (via git pull, version bump, or pip upgrade), existing background processes and systemd user services continue executing with the old Python module definitions held in memory.

## Error Symptoms
When new client/caller code passes newly added configuration options, parameters, or methods to an existing service process, Python raises runtime errors such as:
- `TypeError: ContextCompressor.__init__() got an unexpected keyword argument 'model_thresholds'`
- `AttributeError: 'X' object has no attribute 'Y'`

These errors occur even when inspection of the source code on disk confirms that the class definition or method actually exists and matches the new arguments.

## Diagnostic Steps

1. **Identify the running process PID and start time:**
   ```bash
   ps -ef | grep <process_name_or_script>
   ps -p <PID> -o pid,lstart,cmd
   ```
   Or for systemd services:
   ```bash
   systemctl --user status <service_name>.service
   ```

2. **Check modification time of the affected module/file on disk:**
   ```bash
   stat -c '%y' /path/to/updated/module.py
   ```

3. **Compare start time vs. modification time:**
   If the Python module or package was modified *after* the process/service started, the running process is executing stale in-memory code.

## Remediation

Restart the affected background process or systemd user service:

```bash
# For systemd user services
systemctl --user restart <service_name>.service

# Verify status and logs
systemctl --user status <service_name>.service --no-pager
```

For unmanaged background processes, send `SIGTERM` and restart:
```bash
kill <PID>
```
