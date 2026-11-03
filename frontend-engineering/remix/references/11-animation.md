# Animation

Source: `/animation`. Motion starts in CSS; the helpers in `@remix-run/ui/animation`
(separate, unstable package) take over when motion depends on what a component renders.

```bash
npm i remix @remix-run/ui
```

## Decision rule

| Situation | Tool |
|---|---|
| Browser owns the state (hover, focus, active, checked, open, selected, reduced motion) | `css(...)` transitions |
| Node enters or leaves the DOM | `animateEntrance(...)` / `animateExit(...)` |
| A keyed item moves because layout changed | `animateLayout(...)` |
| CSS timing curve needs spring physics | `spring()` stringified into a transition |
| A non-CSS value animates (canvas, counters) | `tween(...)` + `requestAnimationFrame` |
| Imperative/interruptible animation | keep `Animation` in setup scope, `cancel()` before restarting |

## CSS-first states

```tsx
const cardStyle = css({
  transition: "transform 160ms ease, box-shadow 160ms ease",
  "&:hover, &:focus-visible": { boxShadow: "0 12px 32px rgba(15,17,21,.14)", transform: "translateY(-2px)" },
  "&:active": { transform: "translateY(0)" },
  "@media (prefers-reduced-motion: reduce)": { transition: "none" },
});
```

No JS state is needed unless render output also depends on the state.

## Entrance and exit

These mixins attach to **host nodes** (`<p>`, `<li>`), not components.

```tsx
<p key="notice" mix={[
  noticeStyle,
  animateEntrance({ opacity: 0, transform: "translateY(8px)", ...spring("snappy") }),
  animateExit({ opacity: 0, transform: "translateY(-8px)", ...spring("snappy") }),
]}>Settings saved.</p>
```

- `animateEntrance` runs on insertion; `animateExit` keeps a removed node in the DOM
  until its exit finishes.
- Keep keys stable so Remix knows which node is entering, exiting, or being replaced.
- `true` = default opacity animation; `false` disables a mixin without rewriting the
  `mix` array; `animateEntrance({ initial: false })` skips the first insertion for a key.
- If the same key returns before its exit completes, Remix reclaims the node and
  animates back toward rendered styles rather than finishing the exit.

## Layout animation

```tsx
<li key={item} mix={[itemStyle, animateLayout({ ...spring("bouncy") })]}>{item}</li>
```

Measures the node before and after a render and animates the visual delta. Use for
sorted lists, expanding cards, anything that moves because layout changed. **`key` is
required** — without it the runtime cannot tell a move from a replacement. Size
projection (scaling for size change) is on by default; pass `size: false` when scaling
contents looks wrong.

## Springs, tweens, easing

`spring()` returns an iterator decorated for CSS transitions and WAAPI. Three uses:
stringify it in CSS, spread it into animation options, iterate it manually.

```ts
const thumbStyle = css({ transition: spring.transition("transform", "bouncy") });
// or inline
style={{ transition: `left ${spring(selectedPreset)}, top ${spring(selectedPreset)}` }}
// explicit config
spring({ duration: 600, bounce: 0.2 });
// presets: spring.presets / SpringPreset ("snappy", "bouncy", ...)
```

`velocity` continues gesture momentum. Progress runs 0→1, so velocity is progress per
second: divide the gesture's px/s toward the target by remaining px. Positive starts
faster and overshoots; negative starts slower (large negative moves away first).

```ts
tween({ from, to, duration: 300, curve: easings.easeOut }); // .next(timestamp) -> { value, done }
```

Use `tween` only for canvas, counters, or values that are not CSS properties.

## Interruption

Event handlers get an `AbortSignal` that aborts when the same event fires again or the
element is removed, and animation mixins cancel/replace in-flight work when the DOM
changes again. Rapid toggles reverse from the current visual state instead of completing
the previous animation.

```tsx
on("pointerdown", () => {
  currentAnimation?.cancel();
  currentAnimation = node.animate([{ transform: "scale(0.96)" }, { transform: "scale(1)" }], { ...spring("snappy") });
})
```

CSS transitions are interruptible for free: changing the target mid-transition animates
from the current visual state.

## Reduced motion

Respect `prefers-reduced-motion` at the CSS boundary first — it works before JS loads,
applies to server-rendered frames, and covers static transitions. For JS-driven motion
check `window.matchMedia("(prefers-reduced-motion: reduce)").matches`, or use
`prefersReducedMotion()` from `@remix-run/ui/animation` (returns `false` when
`matchMedia` is unavailable, so it is safe during server rendering).

Reduced motion does not mean no feedback: prefer shorter fades, instant layout changes,
and non-motion state changes.
