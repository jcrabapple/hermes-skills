# Profile fields limit change

Class-level notes for changing the local profile-field count limit (currently 4 → 10) on the your-instance.example image. Full plan: `~/dmv-community/docs/plans/2026-10-30-profile-fields-10.md`.

## What the limit touches

- The limit lives ONLY in `Account::DEFAULT_FIELDS_SIZE` (v4.7.4). It drives three things: the local-account validation (`validates :fields, length: { maximum: ... }`), `Account#build_fields` (blank edit rows), and `REST::InstanceSerializer`'s `configuration.accounts.max_profile_fields`. Patch the constant and the API + web UI follow; do NOT patch frontend source or rebuild Vite for this.
- The frontend reads `configuration.accounts.max_profile_fields` from the instance API, but its fallback default is hard-coded 4. If the API is unreachable the editor may still cap at 4 — acceptable, but don't be surprised by it.
- Federated hard limit is 50 PropertyValue attachments (see FEDERATION.md); 255-char local name/value limits are separate and unchanged. Fields live in the existing `accounts.fields` JSONB column — no migration needed.

## Implementation rules

- One-line unified diff (`patches/profile-fields/<tag>.patch`) against the pristine upstream `account.rb`, applied in a disposable build stage with `git apply --check` gated before `git apply`; git purged in the same layer. Record tag + pristine-file SHA-256 + patch SHA-256 in `patches/profile-fields/README.md`. Never store a whole replacement `account.rb`.
- Build a separately tagged RC image (e.g. `vX.Y.Z-profile-fields-10-rc1`); leave the live tag, units, and running containers untouched during implementation. Deployment (backup → tag flip in web + all five Sidekiq units → restart → verify `max_profile_fields=10` in local+public `/api/v2/instance`) is a separate gated phase.
- Validate in a throwaway container with `bin/rails runner` assertions only, never mutating: constant == new value; an unsaved local account with N populated fields has no field-count error; N+1 fields errors; `build_fields` fills to N. Also assert `StatusLengthValidator::MAX_CHARS == 1989` and `Chewy::IndexExtensions` loads to prove existing customizations survived. Never call save/update in the probe.
- `Account#fields` returns `Account::Field` structs, not hashes — read members via accessors (`respond_to?(:name)`) when asserting on `build_fields` output.
- Red-check the validation: run the same script against the STOCK image and require it to FAIL on exactly the changed assertions. A suite that passes on both images proves nothing; the mismatching failure proves the probes are sensitive to the patch.
- Prove production non-mutation with `podman inspect dmv-web --format '{{.ImageName}}'` plus `cmp` of every live vs repo `dmv-*.service` unit pair — file equality is stronger evidence than a modified-time glance.

## Rollback caveat

- Before anyone saves >4 fields: image rollback alone is safe. After users save 5-10 fields, rolling back to stock 4-field code makes subsequent profile edits fail validation — keep the patched image or deliberately trim affected profiles first. Never claim post-adoption rollback is consequence-free.
