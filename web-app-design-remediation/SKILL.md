---
name: web-app-design-remediation
description: Use when applying design review fixes to a web app.
---

# Web App Design Remediation & Audit Fixes

Systematic guide for addressing design reviews, accessibility audits, and UX/SEO feedback on static sites and single-page web applications.

## Check the Platform First

When a fix calls for JS-heavy workarounds (custom modals, scroll handling,
sticky header behavior, validation timing), check for a native platform
pattern before writing code: search the `modern-web-guidance` skill
(`DISABLE_TELEMETRY=1 npx -y modern-web-guidance@latest search "<pattern>"`)
and retrieve the guide for current CSS/JS + Baseline fallbacks. Examples:
`light-dismiss-a-dialog`, `state-aware-sticky-headers`,
`validate-input-after-interaction`, `animate-element-entry-exit`.

## Patching & Workflow Patterns

- **Context-Rich Patching**: When replacing HTML/CSS blocks across a single file, always supply 2–4 lines of surrounding context to prevent "Found N matches" errors.
- **Batch Modest Edits**: Group related changes logically (e.g. CSS rules, header/nav semantics, contact links, form logic) rather than doing 20 isolated `patch` calls or attempting a single giant file overwrite.
- **Verify File Content**: Always inspect lines via `read_file` or `search_files` to verify exact string matches before patching.

## Common Remediation Checklist

### 1. Mobile Accessibility & Navigation
- **CSS Specificity Traps on CTA Links**: General nav link rules like `.nav-links a` (specificity 0,1,1) will override component classes like `.nav-cta` (specificity 0,1,0) when `.nav-cta` is used on an `<a>` element. This causes CTA button text to inherit muted link colors instead of the intended dark/light button text colors. Fix by bumping selector specificity on the CTA button (e.g. `a.nav-cta` or `.nav-links .nav-cta`, specificity 0,1,1) so component text colors take precedence over element-level link rules. Apply this fix in both desktop styles and mobile `@media` queries where `.nav-links a` styles are redefined.
- **Overlay Hiding**: Use `visibility: hidden; pointer-events: none;` on hidden mobile drawers so screen readers and keyboard focus do not select hidden links.
- **Focus Indicators**: Add explicit `:focus-visible` styles across interactive elements:
  ```css
  a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {
    outline: 2px solid var(--spark);
    outline-offset: 2px;
  }
  ```
- **Keyboard Traps & Escape**: Add event listeners for the `Escape` key to close open navigation drawers and restore focus to the menu toggle.
- **Sticky Call Button**: On mobile screens (`@media (max-width: 768px)`), render a fixed bottom "Call Now" CTA (`<a href="tel:..." class="sticky-call">`), adding appropriate bottom padding to `body` to avoid overlapping footer content.

### 2. Contact Information & Semantics
- **Clickable Tel/Mailto/Maps**:
  - Phone numbers: `<a href="tel:+1-555-555-5555">(540) 295-0586</a>`
  - Emails: `<a href="mailto:info@example.com">info@example.com</a>`
  - Addresses: `<a href="https://www.google.com/maps/search/?api=1&query=517+Cattail+Rd+Winchester+VA+22603" target="_blank" rel="noopener">517 Cattail Rd, Winchester, VA</a>`

### 3. Forms & Interactivity
- **Real Backend Endpoints**: Connect forms to services like Formspree or Formsubmit rather than using `onsubmit="alert(...)"`.
- **Honeypot Protection**:
  ```html
  <div style="position:absolute;left:-9999px" aria-hidden="true">
    <input type="text" name="_gotcha" tabindex="-1" autocomplete="off">
  </div>
  ```
- **UX & Accessibility Attributes**: Provide explicit `autocomplete` (`name`, `organization`, `tel`, `email`) and `inputmode` (`tel`, `email`).
- **Asynchronous Feedback**: Toggling dedicated success/error message containers (`#form-success`, `#form-error`) via JavaScript `fetch()` handling.

### 4. SEO & Schema Markup
- **OpenGraph & Twitter**: Include `og:image`, `og:url`, `og:type`, `twitter:card=summary_large_image`, and `<link rel="canonical" href="...">`.
- **License / Credentials**: Structure business credentials with Schema.org:
  ```json
  "hasCredential": {
    "@type": "EducationalOccupationalCredential",
    "credentialCategory": "license",
    "recognizedBy": {
      "@type": "GovernmentOrganization",
      "name": "Virginia Department of Professional and Occupational Regulation"
    },
    "identifier": "VA-A-174717"
  }
  ```

### 5. Deployment & Verification
- Publish via `here-now` CLI script:
  ```bash
  /var~.hermes/skills/here-now/scripts/publish.sh . --slug <slug> --client hermes
  ```
- Verify HTTP response status post-publish using `curl -s -o /dev/null -w "%{http_code}" <published-url>`.
