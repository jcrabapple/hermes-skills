# Debloating a Google TV / Chromecast via ADB

Reversible package disabling (`pm disable-user --user 0`) rather than uninstall. Clone the cleanyourtv-style tooling into scratch: it needs `tools/disable.sh <list>` (disables + records a recovery JSON), `tools/restore.sh <same list>`, `tools/check.py <list> <keep-packages>` (drift check), and `tools/tv.py` (shell exec, screencap, reboot wrapper). Read the repo's per-device example lists first and match on the device's codename (`getprop ro.product.device`, e.g. `sabrina` = 4K, `boreal` = HD) and build fingerprint — an HD list applied to a 4K unit can disable the wrong set.

## Order of operations

1. **Plan the enable step before connecting.** Enabling Wireless debugging from the TV takes Jason's hands; the pairing screen stays open briefly. Ask for the pairing code and start working immediately.
2. **Snapshot before state:** `pm list packages -d` (already-disabled) and the current HOME activity, saved to a backup dir.
3. **Choose the list variant deliberately.** 'Keep-cast' variants preserve casting, the stock launcher, setupwraith, and the ambient screensaver. Default to that for family TVs; do not silently take the max-debloat list.
4. **Disable in batches of 3-6 packages.** After each batch, `pm list packages -d` to confirm, and take a screencap of the HOME screen and vision-analyze it — catch a broken launcher after the batch that broke it, not after all batches.
5. **Verify nothing critical drifted:** run the tooling's check script against the list plus keep-packages (launcher, `com.google.android.apps.mediashell`, setupwraith, Play Store, assistant).
6. **Reboot and re-verify.** Rebooting turns Wireless debugging OFF on these devices. Warn Jason before rebooting that he must re-enable it for post-reboot verification, run the drift check again after reconnecting, then close wireless debugging on the TV as the last step.

## Pitfalls

- The recovery JSON written to `~/.cleanyourtv/recovery-<ip>-<hash>.json` is the ONLY record of how to undo a batch. Copy each one into the session backup dir and keep the per-batch package lists with it.
- Batching all disables into one shot makes a boot-loop or launcher crash hard to bisect; small batches plus a screencap between each isolate the culprit in one step.
- `pm list packages -d` output includes packages disabled before this session — snapshot the before-state so the after-state diff shows only what you touched.
- Screenshot the launcher between batches rather than trusting `pm` exit codes: a successfully disabled package can still break a launcher dependency (e.g. recommendations services feeding the home feed) without any error at disable time.
