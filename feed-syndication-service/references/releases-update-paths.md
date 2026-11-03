# FeedEcho Releases & Update Paths

## Distribution & CI

- GHCR image: `ghcr.io/jcrabapple/feedecho` (multi-arch amd64/arm64), published by
  `.github/workflows/docker.yml` on `v*` tag push. Tags produced: `latest`,
  `{{major}}.{{minor}}`, `{{version}}`.
- `docker-compose.yml` defaults to `build: .` (local build); the prebuilt image is a
  commented-out alternative with `pull_policy: always`.

## Update instructions to give users

Verify against the repo before quoting (check docker-compose.yml, README install
section, CI workflow — don't invent commands):

- Docker (prebuilt image): `docker compose pull && docker compose up -d`
- From source: `git pull`, then restart the service. Re-run the dependency install
  line only if `pyproject.toml` deps changed.
- NixOS: update the flake input and rebuild.

## Release flow (after tests green and feature committed)

1. Tag + push: `git tag vX.Y.Z -m "..."` then push the tag using a token-embedded
   remote URL (`https://<user>:<token>@github.com/jcrabapple/feedecho.git`) — plain
   HTTPS pushes hang. Restore the clean remote URL after the push.
2. Create release: `gh release create vX.Y.Z --title "..." --notes-file <file>`.
   Write release notes to a file first; don't inline a heredoc (gateway scanner /
   quoting hazards).
3. Verify: `gh release view vX.Y.Z --json tagName,name,publishedAt,url -q '...'` —
   confirm the release page exists before telling the user it's live.
