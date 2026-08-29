# Software Release Announcements (Mastodon)

Pattern for announcing a versioned release of the user's projects (FeedEcho, rfeed,
pixelmark, etc.) on Mastodon. Worked example: FeedEcho v1.9.1 Bluesky release,
465/1989 chars, posted 2026-08-20.

## Structure

1. Emoji hook + project name + version: `🦋 FeedEcho v1.9.1 is out with Bluesky support.`
2. What's new: 1-2 sentences, top features only, concrete ("Connect your Bluesky
   account with an App Password and echoes can post there alongside Mastodon and
   email."). Skip generic filler.
3. Release link on its own line: `Release: https://github.com/<owner>/<repo>/releases/tag/vX.Y.Z`
4. Update instructions, one line per distribution method:
   - Docker: `docker compose pull && docker compose up -d`
   - Source: `git pull`, then restart the service
   - NixOS: update the flake input and rebuild
5. 2-3 hashtags on the final line (`#selfhosting #rss #bluesky`).

## Verification steps (before posting)

- Pull the update commands from the repo, don't invent them: check
  docker-compose.yml (image vs local build), the README install section, and the
  CI workflow (does a tag push publish the image?).
- Confirm the release page actually exists (`gh release view vX.Y.Z --json
  tagName,name,publishedAt,url -q '...'`) before linking it.
- Dry-run with the mastodon helper script first
  (`python3 scripts/mastodon_post.py --status-file /tmp/post.txt --dry-run`),
  confirm the char count, then post.

## Pitfalls / notes

- The "blog post = 1-2 sentence headline + link only" rule does NOT apply when the
  user explicitly asks for update instructions in the announcement. Include them.
- Write the post to a file and use `--status-file` — the update commands contain
  `&&`, `$`, and backticks-adjacent shell syntax that breaks inline quoting.
- All Mastodon hard rules apply: no emdashes, no markdown, sentence caps, URL
  counts as 23 chars.
