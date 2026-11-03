---
name: fastmail-caldav
description: Use when adding or updating events on a Fastmail calendar.
tags: [fastmail, calendar, caldav, icalendar]
---

# Fastmail Calendar via CalDAV

Fastmail calendars are CalDAV collections; work them with plain-stdlib urllib and the app-password env vars. No caldav/icalendar packages needed.

## Credentials

`FASTMAIL_EMAIL` and `FASTMAIL_APP_PASSWORD` are already in the Hermes environment. Basic auth over HTTPS; never echo the password.

## Workflow

1. **Find the calendar.** PROPFIND `https://caldav.fastmail.com/dav/calendars/user/<FASTMAIL_EMAIL>/` with `Depth: 1` and parse `<d:displayname>` per response to get the collection path matching the calendar's human name. Match the exact name the user gave.
2. **List existing events before writing.** `REPORT` with `calendar-query` on the collection, `VEVENT` comp-filter plus a `time-range` covering the target window. Skip creating anything whose date already has an event; unrelated prior events on the calendar are normal — do not touch them.
3. **Create events.** One `PUT` per event to `<calendar-url>/<uid>.ics` with a full `VCALENDAR` body and header `If-None-Match: *`. 200/201/204 = success; anything else is a failure — count it.
4. **Verify by reading back** the same calendar-query and reconciling counts before reporting success.

## ICS details

- Deterministic UIDs from (start, end, summary) — sha1 hash + a personal suffix. With `If-None-Match: *`, a rerun can never duplicate events.
- `DTEND` is exclusive: all-day one-day event = DTSTART day, DTEND day+1; a 'Mar 1–5' range = DTEND Mar 6.
- All-day events use `;VALUE=DATE:` with no time; timed events use UTC `Z` form. Convert local EDT times by adding 4h (EDT = UTC-4); check the season's offset, not a global rule.
- Escape `SUMMARY`/`DESCRIPTION`: backslash, comma, semicolon get backslashes.
- Source entries often give a start time but no end time (graduations); set end = start + 1 hour and SAY so in the reply.
- Transcribe every listed date the user asked for, including closures and admin-only days — do not silently filter. Enter contradictions as printed, then flag the suspicious one in the reply (e.g. a Friday 'observed' row next to the Monday holiday). Vision OCR of an embedded image counts as the source; re-query the image for any date that looks inconsistent with known weekdays before writing it.

## Pitfalls

- Skip the `/.well-known/caldav` discovery URL — it returns a bare nginx 301 urllib won't follow. Go straight to `/dav/principals/` (PROPFIND `current-user-principal` + `calendar-home-set`), then the calendar home path; it is always `/dav/calendars/user/<email>/` on Fastmail but confirm it anyway.
- `displayname` values are wrapped in `CDATA`; strip it before comparing names.
- PUT without `If-None-Match: *` silently overwrites an existing event with the same UID.

`scripts/fm-caldav.py` is a ready-made list/create CLI (`calendars` / `events <cal> [start] [end]` / `create <cal> events.json`).
