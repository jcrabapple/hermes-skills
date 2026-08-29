---
name: waydroid-force-remove
description: Force removal of Waydroid Android container when it refuses to die cleanly (stuck mounts, running processes, loop devices)
---

# Waydroid Force Removal

Waydroid's LXC-based Android container often refuses to die cleanly. The container, its mount points, and loop devices form a lock chain that prevents simple deletion.

## When to Use

- Removing waydroid to free space (~4GB+), or the installation is corrupted
- systemctl stop waydroid-container doesn't actually stop the container
- rm -rf /var/lib/waydroid/ hangs or says "Device or resource busy"

## Steps

### 1. Kill all Android processes inside the container

The systemd service stop doesn't always work — the LXC init and child processes stay alive:

```bash
# Check for running processes
ps aux | grep 'waydroid\|lxc-start.*waydroid' | grep -v grep

# Kill child Android services first
sudo kill -9 $(ps aux | grep 'android\.hardware\|vendor\.waydroid\|lineageos\.waydroidupdater' | grep -v grep | awk '{print $2}')

# Now kill lxc-init
sudo kill -9 $(ps aux | grep 'lxc-start.*waydroid' | grep -v grep | awk '{print $2}')

# Finally the launcher
sudo kill -9 $(ps aux | grep 'waydroid app launch' | grep -v grep | awk '{print $2}')
```

**Important:** kill children BEFORE parent. Android HAL services hold file descriptors.

### 2. Stop systemd units holding references

```bash
sudo systemctl stop var-lib-waydroid-rootfs.mount 2>/dev/null || true
sudo systemctl mask var-lib-waydroid-rootfs.mount 2>/dev/null || true
```

### 3. Detach loop devices

```bash
for loop in $(losetup | grep waydroid | awk '{print $1}'); do
  sudo losetup -d "$loop"
done
```

### 4. Unmount remaining overlays

```bash
sudo umount -f /var/lib/waydroid/rootfs/vendor 2>/dev/null || true
sudo umount -f /var/lib/waydroid/rootfs 2>/dev/null || true
```

### 5. Delete the directory

```bash
sudo rm -rf /var/lib/waydroid/
```

**If rm -rf fails** with "Is a directory" or "Permission denied" despite everything being unmounted — **use find instead**:

```bash
sudo find /var/lib/waydroid -delete 2>&1
```

This bypasses btrfs + SELinux edge cases that block rm.

## Verification

```bash
ls /var/lib/waydroid/ 2>/dev/null && echo "still there" || echo "gone"
losetup | grep waydroid || echo "no loops"
findmnt | grep waydroid || echo "no mounts"
```

## Pitfalls

- Don't skip step order. Child processes holding FDs block parent kills. Kernel mounts persist until all references released.
- pkill -f waydroid may fail because LXC children are deeply nested — must kill individually by PID.
- Immutable flag on rootfs dir can cause rm -rf to return EACCES even after full unmount. Use find -delete as workaround.
- Systemd mount units auto-created by waydroid can persist references. Mask them if they keep coming back.
