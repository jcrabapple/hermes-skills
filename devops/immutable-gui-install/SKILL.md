---
title: Install GUI Apps on Immutable Fedora (Aurora)
name: immutable-gui-install
description: Install non-Flatpak GUI applications on Fedora Silverblue/Kinoite/Aurora when the official installer fails or dependencies are missing. Uses standard system package managers (dnf/rpm-ostree) for legitimate software installation only.
triggers:
  - install gui app aurora
  - install rpm on immutable fedora
  - toolbx install application
  - rpm-ostree alternative toolbx
  - gui app missing dependencies
---

# Install GUI Apps on Immutable Fedora

Use this when installing GUI applications on Fedora Silverblue/Kinoite/Aurora that don't have Flatpak builds and the official installer fails due to missing dependencies.

## Environment Detection

First, identify whether you're in a Toolbx container or on the host:

```bash
cat /etc/os-release | grep -E "(NAME|VARIANT)"
which rpm-ostree 2>/dev/null && echo "rpm-ostree available" || echo "no rpm-ostree"
```

**If VARIANT contains "Toolbx":**
→ You're in a container. Use `dnf` (Method A below).

**If rpm-ostree IS available:**
→ You're on the host. Use `rpm-ostree install` (Method B below).

## Method A: Toolbx Container (dnf)

When the official install script fails with "Failed dependencies":

1. **Install standard GUI dependencies:**
   ```bash
   # These are standard Fedora GUI packages
   sudo dnf install -y libnotify nss at-spi2-core gtk3 xdg-utils
   ```

2. **Download and install the application's RPM:**
   ```bash
   # Download from official source
   curl -fLO "https://example.com/app-x.y.z.x86_64.rpm"
   # Install the downloaded RPM
   sudo rpm -i "app-x.y.z.x86_64.rpm"
   # Clean up
   rm -f "app-x.y.z.x86_64.rpm"
   ```

3. **Verify the installation:**
   ```bash
   which appname
   ls -la /usr/share/applications/ | grep appname
   ```

## Method B: Host System (rpm-ostree)

If directly on the Aurora host with rpm-ostree:

```bash
# Install dependencies using rpm-ostree (requires reboot)
sudo rpm-ostree install libnotify nss at-spi2-core gtk3 xdg-utils
# Then proceed with manual RPM install or run the original installer
```

## Common GUI Dependencies

Most GUI applications on Fedora need:
- `libnotify` - desktop notifications
- `nss` - Network Security Services  
- `at-spi2-core` - accessibility support
- `gtk3` - GTK graphical toolkit
- `xdg-utils` - XDG desktop integration utilities

## Pitfalls

- **Don't use rpm-ostree inside Toolbx** - it won't work; use dnf instead
- **GUI apps can't display from container directly** - they need the host display; the .desktop file on host handles this
- **Fork errors when testing** - Normal in SSH/container; the app needs an actual desktop session

## Method C: User-Local Extraction (No Root Required)

When you want to install without system changes or the app is distributed as an Electron/binary bundle:

1. **Extract RPM contents to ~/.local/:**
   ```bash
   cd /tmp
   curl -fLO "https://example.com/app-x.y.z.x86_64.rpm"
   rpm2cpio app-x.y.z.x86_64.rpm | cpio -idmv
   
   # Copy to local directories
   mkdir -p ~/.local/bin ~/.local/lib ~/.local/share/applications ~/.local/share/pixmaps
   cp -r usr/lib/appname ~/.local/lib/
   cp usr/bin/appname ~/.local/bin/
   cp usr/share/applications/appname.desktop ~/.local/share/applications/
   cp usr/share/pixmaps/appname.png ~/.local/share/pixmaps/ 2>/dev/null || true
   ```

2. **Patch wrapper scripts if needed:**
   Many Electron apps have wrapper scripts that assume `/usr/lib/appname`. Update paths to use `$HOME/.local/lib/appname`:
   ```bash
   # Edit ~/.local/bin/appname
   # Change: SCRIPT_DIR="$(dirname "$0")"
   # To: YAW_LIB_DIR="$HOME/.local/lib/appname"
   ```

3. **Update desktop database:**
   ```bash
   update-desktop-database ~/.local/share/applications/
   ```

4. **Verify:**
   ```bash
   which appname
   appname --version
   ```

**Advantages:** No root, no reboot, survives OS updates, portable between systems.
**Disadvantages:** Must manually update, no automatic dependency resolution.

## Method D: Portable Binary (Pre-built ELF bundle)

Some apps (Telegram Desktop, Blender, etc.) ship as a folder of pre-built ELF executables, not an RPM. Install them user-locally without extraction:

1. **Place the binary bundle in a permanent location:**
   ```bash
   mkdir -p ~/Applications
   cp -a /path/to/downloaded/AppName ~/Applications/AppName
   chmod +x ~/Applications/AppName/AppName
   ```

2. **Obtain the icon:**
   If replacing a flatpak, extract the icon from the flatpak's install dir before uninstalling:
   ```bash
   # Find the flatpak's icon (pick the largest size)
   find /var/lib/flatpak/app/org.app.name -name "*.png" | grep "256x256"
   mkdir -p ~/.local/share/icons/hicolor/256x256/apps
   cp /var/lib/flatpak/app/org.app.name/.../256x256/apps/org.app.name.png \
      ~/.local/share/icons/hicolor/256x256/apps/appname.png
   ```
   Copy smaller sizes (128x128, 48x48, 32x32, 16x16) for completeness.

3. **Create a .desktop entry:**
   ```
   [Desktop Entry]
   Name=App Name
   Exec=~/Applications/AppName/AppName -- %u
   Icon=appname
   Terminal=false
   Type=Application
   Categories=...;
   MimeType=x-scheme-handler/appscheme;
   StartupWMClass=AppWindowClass
   ```
   Place in `~/.local/share/applications/appname.desktop`.

4. **Update desktop database:**
   ```bash
   update-desktop-database ~/.local/share/applications/
   ```

5. **Uninstall the flatpak:**
   ```bash
   flatpak uninstall -y org.app.name
   ```

**Bundled updaters:** Some portable apps (e.g. Telegram) ship an `Updater` binary alongside the main executable. Keep it in the same directory; the app uses it for auto-updates, avoiding manual re-downloads.

**Icon source alternatives when no flatpak exists:** Download from the project's official assets/artwork repo, or extract from an RPM with `rpm2cpio | cpio -idmv` and copy `usr/share/icons/...`.

## Verification Steps

After installation, confirm:
1. Binary exists: `ls -la /usr/bin/appname` (or `~/.local/bin/appname` for Method C)
2. Desktop entry exists: `ls /usr/share/applications/ | grep appname`
3. App appears in KDE/GNOME application menu