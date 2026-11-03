# Standing signing keys

Keystore locations for APK installs that must keep the same signature across updates. Cert SHA-256 fingerprints identify the key when debugging signature-mismatch installs.

| Project/package | Keystore (chmod 700 dir, password in `storepass` beside it) | Cert SHA-256 |
|---|---|---|
| Fedilab redesign — `fr.gouv.etalab.mastodon` (release fdroid/playstore) | `~/.config/fedilab-redesign-signing/release.jks`, alias `fedilab-redesign` | `<signing-key-fingerprint>` |

## Rules

- An app installed under a signing key must be updated with the SAME key. Losing a keystore means uninstall (loses app data). Add new keys here and in memory when created.
- Using a store's official package name (`fr.gouv.etalab.mastodon` = F-Droid upstream) with a personal key means the official store build can never be installed over it — install the official build instead only after uninstalling the personal one.
- Signing procedure (zipalign order, apksigner flags): SKILL.md "Signing an unsigned release APK".
