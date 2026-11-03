---
name: kde-krunner-plugin
description: Create KDE Plasma Krunner plugins (Plasma 6) that integrate custom commands/services via DBus
tags: [kde, plasma, krunner, dbus, plugin, linux, desktop]
---

# KDE Krunner Plugin Creation

Guide for creating KDE Plasma Krunner plugins (Plasma 6) that integrate custom commands or services.

## Architecture Overview

Krunner plugins use **DBus** for communication. The architecture consists of:

1. **DBus Service** - Python script implementing `org.kde.KRunner` interface
2. **DBus Service File** - Registers the service with DBus session bus
3. **Krunner Plugin File** - Tells Krunner about your runner via `.desktop` file
4. **Autostart** - Ensures DBus service runs on login

## Key Directories

| Purpose | Location |
|---------|----------|
| DBus service files | `~/.local/share/dbus-1/services/` |
| Krunner plugin descriptors | `~/.local/share/kservices5/` |
| Autostart entries | `~/.config/autostart/` |
| ~NOT~ for .desktop files | `~/.local/share/krunner/dbusplugins/` (compiled plugins only!) |

## Implementation Steps

### 1. Create DBus Service Script

Location: `~/.local/bin/<name>-runner-service`

```python
#!/usr/bin/env python3
import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
import subprocess

class MyRunner(dbus.service.Object):
    def __init__(self):
        DBusGMainLoop(set_as_default=True)
        bus_name = dbus.service.BusName('org.kde.myrunner', dbus.SessionBus())
        dbus.service.Object.__init__(self, bus_name, '/runner')

    @dbus.service.method('org.kde.KRunner', in_signature='s', out_signature='a(sss)')
    def Match(self, query):
        """Return matches for queries. Signature: array of (id, text, icon)."""
        matches = []
        query_lower = query.lower().strip()
        
        if query_lower.startswith('mykeyword'):
            matches.append((
                f"mykeyword: {query[9:].strip()}",
                f"Description: {query}",
                "my-icon"
            ))
        return matches

    @dbus.service.method('org.kde.KRunner', in_signature='ss', out_signature='')
    def Run(self, data, action_id):
        """Execute when user selects a match."""
        # Parse data and execute your command
        subprocess.Popen(['mycommand', data], 
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        start_new_session=True)

if __name__ == '__main__':
    runner = MyRunner()
    GLib.MainLoop().run()
```

Make executable: `chmod +x ~/.local/bin/<name>-runner-service`

### 2. Create DBus Service File

Location: `~/.local/share/dbus-1/services/org.kde.myrunner.service`

```
[D-BUS Service]
Name=org.kde.myrunner
Exec=/home/<user>/.local/bin/<name>-runner-service
```

### 3. Create Krunner Plugin Descriptor

Location: `~/.local/share/kservices5/plasma-runner-<name>.desktop`

```ini
[Desktop Entry]
Type=Service
X-KDE-ServiceTypes=Plasma/Runner
X-KDE-PluginInfo-Author=YourName
X-KDE-PluginInfo-Email=your@email.com
X-KDE-PluginInfo-Name=My Runner
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=GPL
X-KDE-PluginInfo-EnabledByDefault=true

Name=My Runner Name
Comment=Description of what your runner does
Icon=applications-utilities-terminal

X-Plasma-API=DBus
X-Plasma-DBusRunner-Service=org.kde.myrunner
X-Plasma-DBusRunner-Path=/runner

X-Plasma-Runner-Syntaxes=mykeyword <query>
X-Plasma-Runner-Syntax-Descriptions=Description of syntax
```

### 4. Create Autostart Entry

Location: `~/.config/autostart/<name>-runner-service.desktop`

```ini
[Desktop Entry]
Type=Application
Name=My Krunner Service
Comment=DBus service for My Runner
Exec=/home/<user>/.local/bin/<name>-runner-service
Icon=applications-utilities-terminal
Terminal=false
Type=Application
Categories=Utility;
X-KDE-autostart-phase=2
X-KDE-StartupNotify=false
```

### 5. Activate the Plugin

```bash
# Rebuild KDE service cache
kbuildsycoca6 --noincremental

# Restart krunner
kquitapp6 krunner 2>/dev/null; krunner &

# Or log out and back in
```

## Testing

```bash
# Test DBus service directly
dbus-send --session --dest=org.kde.myrunner --print-reply /runner org.kde.KRunner.Match string:"mykeyword test"

# Start service manually
~/.local/bin/<name>-runner-service &

# Verify service is running
pgrep -f <name>-runner-service
```

## DBus Method Signatures

| Method | In | Out | Purpose |
|--------|-----|-----|---------|
| `Match` | `s` (query string) | `a(sss)` (array of id, text, icon) | Return matching results |
| `Run` | `ss` (data, action_id) | void | Execute selected match |

## Common Pitfalls

1. **Wrong directory for .desktop files** - `dbusplugins` is for compiled C++ plugins only, use `kservices5` for DBus runners

2. **DBus signature mismatch** - Match must return `a(sss)` (array of 3-string structs), not `a(ss)` or other variants

3. **Service not started** - The Python DBus service must be running; use autostart to ensure it starts on login

4. **Changes not taking effect** - Run `kbuildsycoca6 --noincremental` after modifying .desktop files

## Dependencies

```bash
# Fedora/RHEL
sudo dnf install python3-dbus python3-gobject-base

# Debian/Ubuntu
sudo apt install python3-dbus python3-gi
```

## Debugging

```bash
# Check if DBus service is registered
qdbus-qt6 org.kde.myrunner

# View service methods
qdbus-qt6 org.kde.myrunner /runner

# Test match manually
dbus-send --session --dest=org.kde.myrunner --print-reply /runner org.kde.KRunner.Match string:"test"

# Check krunner logs
journalctl --user -f | grep -i krunner
```