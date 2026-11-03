---
name: hybrid-mobile-app-development
description: Use when choosing or building WebView-based mobile apps.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [Mobile, Hybrid, WebView, Ionic, Accessibility]
---

# Hybrid Mobile App Development

This skill distills [Piccalilli's front-end guide](https://piccalil.li/blog/a-front-end-developers-guide-to-the-hybrid-mobile-app-development-landscape/) into architecture, UX, and accessibility decisions for hybrid apps. It does not cover native-only implementation or replace current framework documentation. It is a reference workflow with no runtime dependencies.

## When to Use

- "Should we use Capacitor, Cordova, Ionic, React Native, or Flutter?"
- "Package our React, Vue, or Angular web app for iOS and Android."
- "What is the difference between a hybrid app and a cross-platform app?"
- "How should a WebView app handle mobile UX or accessibility?"

## Prerequisites

No credentials, environment variables, or installs are needed for architecture decisions. For implementation, start with an HTML/CSS/JavaScript app or a mobile-first design and consult the current official documentation:

- Cordova: https://cordova.apache.org/docs/en/latest/guide/overview/index.html
- Capacitor: https://capacitorjs.com/docs
- Ionic: https://ionicframework.com/docs
- Ionic components: https://ionicframework.com/docs/components

## How to Run

Load the skill with `skill_view(name="hybrid-mobile-app-development")`, then follow the procedure below. Before running installation or build commands through the `terminal` tool, use `web_extract` on the official documentation to verify current APIs and support status.

## Quick Reference

- Native iOS/Android: platform-governed stacks render native `Views`.
- React Native: TypeScript/JavaScript and CSS-like styling produce native-like `Views`, not a WebView UI.
- .NET MAUI: C# and XAML produce native-like `Views`.
- Flutter: Dart `Widgets` render through Flutter's own graphics engine, bypassing native `Views`.
- Hybrid app: primarily HTML rendered in `WebViews`, combined with native content or functionality.
- Cordova: native runtime wrapper for web apps, not a UI framework; PhoneGap was discontinued in 2020.
- Capacitor: native runtime introduced in 2018 by the Ionic team as a modern Cordova alternative.
- Ionic: mobile UI toolkit for Angular, React, Vue, or plain JavaScript; works with Capacitor or Cordova.
- Accessibility: apply WCAG to WebView HTML and Apple/Google guidance to the overall mobile experience.

## Procedure

1. **Classify the rendering model.** Identify whether the proposal uses native `Views`, Flutter's graphics engine, or HTML in a `WebView`. Reserve "hybrid" for the WebView-plus-native model so framework comparisons stay precise.

2. **Choose the application architecture.** Use a hybrid architecture when preserving an existing web UI and adding native device functionality are primary goals. Evaluate React Native or .NET MAUI when native-like `Views` are required; evaluate Flutter when its Dart and custom-rendering model fits the team.

3. **Separate runtime from UI.** Choose Cordova or Capacitor to package and run web content. Choose Ionic independently when mobile-first, platform-adaptive components are useful. For new web-first projects, assess Capacitor first as the article's modern alternative, then verify current support in both projects' documentation.

4. **Restructure web content for mobile.** Replace a long, desktop-oriented scrolling page with smaller content chunks and a flow of multiple screens where that improves mobile navigation. Design for small viewports, slower connections, and on-the-go use from the start.

5. **Choose a platform design strategy.** Explicitly decide between separate iOS and Android experiences, one platform's conventions used on both, or a custom design. Prefer the conventions users encounter elsewhere on their device over enforcing brand sameness by default.

6. **Build with adaptive components when useful.** Ionic components match Apple's aesthetics on iOS and Material Design on Android. Use CSS custom properties and standard CSS to adjust or unify their appearance without losing the shared component model.

7. **Address accessibility in two layers.** Apply WCAG 2.2 directly to HTML inside the WebView, then use Apple's Human Interface Guidelines and Android's accessibility guidance for native and overall user experience. Include VoiceOver and TalkBack testing rather than treating automated compliance as sufficient.

8. **Verify before implementation.** Use `web_extract` to check current framework documentation, then run verified setup or build commands through the `terminal` tool. Do not reuse remembered commands when the documentation has changed.

## Pitfalls

- React Native, .NET MAUI, and Flutter are cross-platform frameworks, but they are not WebView hybrids under this skill's definition.
- Ionic is a UI toolkit; Capacitor and Cordova are native runtimes. Do not present Ionic as a rendering engine or require it for every Capacitor app.
- PhoneGap references are historical. The source describes Cordova as actively maintained at publication, but current project status must still be checked.
- Wrapping an existing web page unchanged can preserve code while producing poor mobile navigation and an experience that feels out of place.
- Users commonly expect platform-consistent behavior even when stakeholders prefer identical cross-platform branding.
- WCAG compliance does not guarantee a good mobile accessibility experience.
- Screen readers can expose a WebView differently from native content. The article notes that Android exposes one heading level rather than HTML's six, so do not assume semantics transfer unchanged.

## Verification

A completed recommendation passes this check: it names the rendering model, runtime, UI layer, mobile navigation approach, platform design strategy, and accessibility plan, with WCAG plus platform guidance and real screen-reader testing included.
