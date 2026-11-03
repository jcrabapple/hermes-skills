# BIOS flash procedure (vendor BIOS, Instant Flash pattern)

Generalizes to ASRock/AM4-style boards; verify each platform-specific fact against the vendor's own pages before acting.

## 1. Pick the target version

- Pull the full version list (date, changelog, published SHA256, download URL) from the vendor's BIOS page for the exact board. Changelog entries sometimes carry CPU-family gates — e.g. "flashing requires a Matisse/Renoir/Vermeer CPU installed". Check the installed CPU satisfies the gate (read `/sys/devices/virtual/dmi/id/bios_version`, confirm CPU family from `lscpu`).
- Check for a published bridge-BIOS requirement ("update to X first"). If none is published, a direct jump to latest is fine; the flasher itself only lists ROMs valid for the board and refuses otherwise.

## 2. Download and verify BEFORE the machine is touched

- Download the zip to scratch, `sha256sum` it against the vendor's published hash, and only then unzip. Mismatch = re-download, never flash unverified.
- Confirm the extracted ROM size equals the board's BIOS chip size (256 Mbit = 33,554,432 bytes) — a size match is a cheap sanity check.

## 3. Make the USB stick

- Any stick, FAT32, ROM in the **root** (not inside a subfolder).
- `lsblk` FIRST and confirm which sdX is the stick — plugging an external data drive mid-task makes a wrong-device `mkfs` catastrophic.

```sh
sudo mkfs.vfat -F32 -n BIOS /dev/sdX1
sudo mount /dev/sdX1 /mnt/bios && sudo cp <ROM> /mnt/bios/ && sync && sudo umount /mnt/bios
```

## 4. Sequence on a machine running production services

- Snapshot container/service state first: `podman ps --format '{{.Names}}' | sort > ~/containers-before.txt` (or the systemd-unit equivalent).
- **Reboot once normally and verify everything comes back BEFORE flashing.** Decouples the two failure modes: if the stack is down after the flash, an unverified reboot leaves it unknown whether the BIOS or the services broke.
- Check restart policies / systemd enablement so you know what needs manual `systemctl --user start` after any reboot. Podman-level `RestartPolicy=no` does NOT mean the container won't come back — check the systemd unit that owns it (quadlet `container-*.service` or a named unit) before concluding anything needs manual start.
- Note encryption/TPM exposure: disks with no LUKS → a fTPM default change is harmless; BitLocker/TPM-bound setups need key backup first (vendor changelogs warn about fTPM updates).

## 5. Flash (UEFI Instant Flash)

1. F2/Del at POST → **Tool** → **Instant Flash**.
2. Select the ROM → Yes. **Touch nothing** until `Programming success, Press Enter to reboot`.
3. Enter → reboots → F2 again → **Exit** → **Load Default Settings** → Enter → **Exit Saving Changes**. Loading defaults immediately is the vendor's own instruction; stale pre-flash settings on a new AGESA cause weird behavior.

## 6. Re-enter after loading defaults

XMP/DOCP profile, boot order, fan curves (defaults are usually fine), and any custom voltages. Verify the existing RAM still trains at its rated speed BEFORE adding new modules — one variable at a time; if the flash dropped the training speed you want to know while the old kit is alone.

## Recovery reality

- Check for BIOS Flashback / dual-BIOS on the spec page. A Clear CMOS button is NOT recovery — it clears settings only. Without Flashback, an interrupted flash means RMA or an SPI programmer on the chip.
- Check for a UPS (`upower -e`, NUT/apcupsd units). No UPS → the ~1-minute programming window is the only unrecoverable exposure: don't flash in a storm or on a loaded/circuit-shared power feed.
