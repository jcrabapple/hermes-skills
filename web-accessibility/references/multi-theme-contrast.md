# Multi-theme colour contrast (theme packs: Catppuccin, Tokyo Night, Nord, Rosé Pine, ...)

Proven on Phosphor BBS (17 themes, 2026-10-11).

## Rules

- **Make themes data, not CSS.** One typed registry (`id, family, scheme, tokens`) generates the CSS;
  a unit test asserts the committed CSS equals the generator output, so nobody hand-edits it.
- **Contract-test every token role on every surface it sits on.** Text tokens (fg, muted, accent,
  link, danger) need 4.5:1 and state colours/control borders need 3:1, against `bg`, `bgRaised` AND
  `bgSunken`. Leaving out the sunken surface missed failures on title bars, badges, mention chips
  and the status line in every light theme, including one that had been live since launch.
  Also check button text (`bg` on `accent`).
- **Official palettes fail AA, mostly the light ones** (Catppuccin Latte, Tokyo Night Day, Rosé Pine
  Dawn, Gruvbox Light) and the `comment`-grey borders of the dark ones. Fix by stepping HSL lightness
  in 0.5% increments (lighter on dark themes, darker on light themes) until it passes every
  surface. Hue and saturation stay put, so the theme still reads as itself. Keep the official value
  in a comment.
- **Judgment overrides the auto-nudge:** Nord's red only passes by going washed-out pink, so raise
  saturation too. Also watch for role collisions: Rosé Pine Dawn's accent equalled its danger colour.
- **Then audit computed colours in a real browser**, since a token test can't see where a
  component puts text: for each visible text element, get its computed colour and composite
  background (alpha-blend ancestors), then compare with 4.5 (or 3 for large text). Run it over
  pages x themes by setting `<html data-theme>` in place, which avoids reloads. A vision model's
  "this looks dim" called a 4.5+ element low-contrast; the computed audit settles it.
- **Theme-specific effects belong in tokens** (`--scanline-opacity: 0` on light themes), not in
  `[data-theme='x']` selectors that every new theme would have to remember.
- **Bugs that ride along with a theme pack:** form parsing that caps the id length (`str(form,
  'theme', 10)` silently rejected `tokyo-night-storm`); `<html data-theme>` stamped only at SSR, so
  saving via an enhanced form doesn't apply until reload (sync it from layout data in an effect).
  Live preview in the picker needs a restore-on-unmount, or an unsaved preview sticks.
