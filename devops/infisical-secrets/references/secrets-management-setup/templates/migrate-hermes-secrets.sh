#!/usr/bin/env bash
# migrate-hermes-secrets.sh
# Push every file in ~/.hermes/secrets/ into Infisical as a single secret per file.
#
# Usage:
#   PROJECT_ID=xxx ENV_SLUG=dev ./migrate-hermes-secrets.sh [--dry-run]
#
# What it does:
#   1. Lists every regular file in the secrets dir
#   2. For each file, infisical secrets set FILE_BASENAME=<contents>
#   3. Skips .bak, .old, .swp files by default (review those manually)
#   4. Prints a summary table at the end
#
# Pre-flight:
#   - Run `infisical login` first
#   - Run `infisical projects create --name hermes-personal` if needed
#   - Set PROJECT_ID below or pass via env

set -euo pipefail

SECRETS_DIR="${SECRETS_DIR:-$HOME/.hermes/secrets}"
PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID to your Infisical project ID}"
ENV_SLUG="${ENV_SLUG:-dev}"
DRY_RUN="false"

if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN="true"
fi

if [[ ! -d "$SECRETS_DIR" ]]; then
    echo "ERROR: $SECRETS_DIR does not exist"
    exit 1
fi

echo "Source: $SECRETS_DIR"
echo "Target: project $PROJECT_ID, env $ENV_SLUG"
echo "Dry run: $DRY_RUN"
echo

success=()
skipped=()
failed=()

for filepath in "$SECRETS_DIR"/*; do
    [[ -f "$filepath" ]] || continue
    filename=$(basename "$filepath")

    # Skip hidden, backup, swap files
    case "$filename" in
        .*|*.bak|*.old|*.swp|*~)
            skipped+=("$filename (excluded by pattern)")
            continue
            ;;
    esac

    # Skip non-secret JSON files (they're usually config, not raw credentials)
    case "$filename" in
        *.json)
            skipped+=("$filename (JSON config — review manually)")
            continue
            ;;
    esac

    # Skip if file is empty
    if [[ ! -s "$filepath" ]]; then
        skipped+=("$filename (empty)")
        continue
    fi

    # Convert filename to uppercase secret key with underscores
    # agentmail_api_key -> AGENTMAIL_API_KEY (already correct)
    # mastodon-token    -> MASTODON_TOKEN
    secret_key=$(echo "$filename" | tr '[:lower:]-' '[:upper:]_')

    value=$(cat "$filepath")

    if [[ "$DRY_RUN" == "true" ]]; then
        echo "DRY: would set $secret_key (length ${#value})"
        success+=("$secret_key")
        continue
    fi

    if infisical secrets set "${secret_key}=${value}" \
        --projectId "$PROJECT_ID" --envSlug "$ENV_SLUG" \
        >/dev/null 2>&1; then
        success+=("$secret_key")
        echo "  + $secret_key (${#value} chars)"
    else
        failed+=("$secret_key")
        echo "  ! FAILED: $secret_key"
    fi
done

echo
echo "=== Summary ==="
echo "Migrated: ${#success[@]}"
echo "Skipped:  ${#skipped[@]}"
echo "Failed:   ${#failed[@]}"

if (( ${#skipped[@]} > 0 )); then
    echo
    echo "Skipped (review manually):"
    printf '  - %s\n' "${skipped[@]}"
fi

if (( ${#failed[@]} > 0 )); then
    echo
    echo "FAILED (investigate):"
    printf '  - %s\n' "${failed[@]}"
    exit 1
fi

echo
echo "Next steps:"
echo "  1. Verify: infisical secrets list --projectId $PROJECT_ID --envSlug $ENV_SLUG"
echo "  2. Test:   infisical run --projectId $PROJECT_ID --envSlug $ENV_SLUG -- env | grep -E '^[A-Z_]+='"
echo "  3. Archive (don't delete) originals to: $SECRETS_DIR/.archive/"