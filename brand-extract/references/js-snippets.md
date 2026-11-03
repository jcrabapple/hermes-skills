# JavaScript Snippets for Brand Extraction

These snippets are designed to be run in `browser_console` to extract various brand elements from a live website.

---

## `color-palette.js` - Extracting Color Palette

```javascript
(function() {
  const colors = [];
  const all = document.querySelectorAll(\'*\');
  all.forEach(el => {
    const s = getComputedStyle(el);
    [\'color\',\'backgroundColor\',\'borderColor\',\'borderTopColor\',
     \'borderRightColor\',\'borderBottomColor\',\'borderLeftColor\',
     \'outlineColor\',\'textDecorationColor\'].forEach(prop => {
      const v = s[prop];
      if (v && v !== \'rgba(0, 0, 0, 0)\' && v !== \'transparent\') colors.push(v);
    });
  });
  const freq = {};
  colors.forEach(c => { freq[c] = (freq[c]||0)+1; });
  return Object.entries(freq).sort((a,b) => b[1]-a[1]).slice(0,25)
    .map(([color, count]) => ({color, count}));
})()
```

---

## `css-variables.js` - Extracting CSS Custom Properties (Variables)

```javascript
Array.from(document.styleSheets).flatMap(s => {
  try { return Array.from(s.cssRules); } catch(e) { return []; }
}).filter(r => r.selectorText === \':root\' || r.selectorText === \'html\')
  .flatMap(r => Array.from(r.style))
  .filter(p => p.startsWith(\'--\') && /color|accent|brand|primary|surface/i.test(p))
  .map(p => `${p}: ${getComputedStyle(document.documentElement).getPropertyValue(p)}`);
```

---

## `font-families.js` - Extracting Font Families

```javascript
(function() {
  const fonts = new Set();
  document.querySelectorAll(\'*\').forEach(el => {
    fonts.add(getComputedStyle(el).fontFamily);
  });
  return Array.from(fonts).slice(0, 30);
})()
```

---

## `font-face-declarations.js` - Extracting @font-face Declarations

```javascript
Array.from(document.styleSheets).flatMap(s => {
  try { return Array.from(s.cssRules); } catch(e) { return []; }
}).filter(r => r.constructor.name === \'CSSFontFaceRule\')
  .map(r => r.style.fontFamily.replace(/[\"\']/g, \'\'));
```

---

## `google-fonts-links.js` - Extracting Google Fonts Links

```javascript
Array.from(document.querySelectorAll(\'link[rel=\"stylesheet\']\'))
  .map(l => l.href).filter(h => /fonts\.googleapis|typekit|fonts\.net/i.test(h));
```

---

<h2>`logo-candidates.js` - Extracting Logo Candidates</h2>

```javascript
(function() {
  const logos = [];
  document.querySelectorAll(\'header svg, nav svg, header img, nav img, [class*=\"logo\"] img, [class*=\"logo\"] svg, a[href=\"/\"] img, a[href=\"/\"] svg\').forEach(el => {
    if (el.tagName === \'SVG\') {
      logos.push({type: \'svg\', markup: el.outerHTML.substring(0, 800)});
    } else {
      logos.push({type: \'img\', src: el.src || el.getAttribute(\'data-src\'), alt: el.alt});
    }
  });
  const ogImage = document.querySelector(\'meta[property=\"og:image\']\');
  if (ogImage) logos.push({type: \'og:image\', src: ogImage.content});
  const twitterImage = document.querySelector(\'meta[name=\"twitter:image\']\');
  if (twImg) logos.push({type: \'twitter:image\', src: twImg.content});
  document.querySelectorAll(\'link[rel=\"apple-touch-icon\'], link[rel=\"icon\']\').forEach(l => {
    logos.push({type: l.rel, src: l.href});
  });
  return logos;
})()
```

---

<h2>`large-images.js` - Extracting Large Images</h2>

```javascript
(function() {
  const images = [];
  document.querySelectorAll(\'img, [style*=\"background-image\"], picture source\').forEach(el => {
    const rect = el.getBoundingClientRect();
    if (rect.width >= 320 || rect.height >= 320) {
      if (el.tagName === \'IMG\') {
        const srcset = el.getAttribute(\'srcset\');
        const best = srcset ? srcset.split(\',\').pop().trim().split(\' \')[0] : el.src;
        images.push({src: best || el.src, w: Math.round(rect.width), h: Math.round(rect.height), alt: el.alt});
      }
    }
  });
  const ogImg = document.querySelector(\'meta[property=\"og:image\']\');
  if (ogImg) images.unshift({src: ogImg.content, kind: \'social-card\'});
  const twImg = document.querySelector(\'meta[name=\"twitter:image\']\');
  if (twImg) images.unshift({src: twImg.content, kind: \'social-card\'});
  return images.slice(0, 30);
})()
```
