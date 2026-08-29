# Instagram Stories — Authentication Wall

Instagram stories are fully gated behind login. No public API or third-party service can access them without authenticated cookies/session.

## Dead-Ends Tested (all require auth)

| Tool / Method | Error |
|---|---|
| `yt-dlp` with story URL | `You need to log in to access this content` |
| `gallery-dl` with story URL | `authenticated cookies needed` |
| `instaloader` (Python) | `403 Forbidden` on GraphQL queries |
| Instagram private API (`/api/v1/media/{id}/info/`) | `login_required` |
| Instagram reels_media endpoint | Returns empty `reels: {}` |
| NanoGPT `/api/v1/instagram/posts` | Rejects story URLs — only accepts post URLs and usernames |
| Third-party sites (StoryStalker, Snapgram, InstaIncognito) | All are JavaScript SPAs requiring browser rendering; no usable curl API |

## What Actually Works

1. **Screen-record** from the Instagram app (simplest, no tools needed)
2. **Export browser cookies** → use with `yt-dlp --cookies cookies.txt` or `gallery-dl --cookies cookies.txt`
3. **Instagram's built-in save** — if it's your own story, save from the story archive
4. **Story expires after 24 hours** — even with auth, expired content is unrecoverable

## URL Pattern

```
https://www.instagram.com/stories/{username}/{story_id}
```

The `story_id` is a numeric media ID. It is NOT the same as a post shortcode — the NanoGPT scraper and most tools don't recognize this format.
