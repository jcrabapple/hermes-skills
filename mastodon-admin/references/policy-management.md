# DMV.Community policy management

Use this procedure for the public About, Privacy Policy, and Terms of Service pages.

## Storage and routes

- About extended description: `Setting.site_extended_description`, rendered at `/about`.
- Privacy Policy: `Setting.site_terms`, rendered at `/privacy-policy`. The setting name is historical; it is not the Terms of Service.
- Terms of Service: `TermsOfService` records, rendered at `/terms-of-service`. A published record needs `text`, `changelog`, `effective_date`, and `published_at`.
- Instance status link: `Setting.status_page_url`; clear it when the status hostname is retired.

Canonical edited copies live in `~dmv-community/policies/`. Save pre-change settings under `policies/backups/<date>/` before replacement.

## Export current text

```bash
podman exec dmv-web bin/rails runner 'print Setting.site_extended_description.to_s' > about.md
podman exec dmv-web bin/rails runner 'print Setting.site_terms.to_s' > privacy-policy.md
```

## Publish

Pass Markdown to the web container and use `bin/rails runner`. Set the two settings directly. For Terms, use `TermsOfService.find_or_initialize_by(effective_date: Time.zone.today)`, assign the required fields, and save. Use an idempotent update script rather than creating duplicate records on retries.

`TermsOfService.current` should return the new record. The public API must expose `configuration.urls.terms_of_service`.

## Verification

- Verify each public route with fresh content: `/about`, `/privacy-policy`, and `/terms-of-service`.
- Check `/api/v2/instance` for the Terms URL and retired status URL.
- Verify setting lengths and the Terms record in a fresh Rails runner process. `Setting` cache callbacks run after commit, so reads inside the same transaction can return the previous cached value.
- Check every outbound link before publishing. If a status hostname no longer resolves, remove its About link and clear `status_page_url` in the same update.
