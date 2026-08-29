# Add Copy Button to Code Blocks on here.now Pages

To add a "Copy" button to code blocks (`<pre>`) on `here.now` published HTML pages, inject the following JavaScript and CSS. This makes it easy for users to copy code snippets from your guides or documentation.

## JavaScript

Place this `<script>` block at the end of your `<body>` tag, just before `</body>`.

```html
<script>
document.querySelectorAll('pre').forEach(pre => {
  const btn = document.createElement('button');
  btn.className = 'copy-btn';
  btn.textContent = 'Copy';
  btn.addEventListener('click', () => {
    const text = pre.textContent || pre.innerText;
    navigator.clipboard.writeText(text).then(() => {
      btn.textContent = 'Copied!';
      btn.classList.add('copied');
      setTimeout(() => {
        btn.textContent = 'Copy';
        btn.classList.remove('copied');
      }, 2000);
    });
  });
  pre.appendChild(btn);
});
</script>
```

## CSS

Add these styles to your `<head>` tag within a `<style>` block, or link to an external CSS file.

```css
<style>
.copy-btn {
  position: absolute;
  top: 0.5em;
  right: 0.5em;
  background-color: #333; /* Dark background */
  color: #fff; /* White text */
  border: none;
  padding: 0.3em 0.6em;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.8em;
  opacity: 0; /* Hidden by default */
  transition: opacity 0.2s ease-in-out;
}

pre:hover .copy-btn {
  opacity: 1; /* Show on hover */
}

.copy-btn.copied {
  background-color: #28a745; /* Green when copied */
}

/* Ensure position: relative on pre for absolute positioning of button */
pre {
  position: relative;
  padding-top: 2em; /* Adjust based on button size */
}
</style>
```

## Example `index.html` structure:

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Your Guide</title>
  <style>
    /* ... your CSS ... */
    .copy-btn { /* ... CSS for button ... */ }
    /* ... rest of necessary CSS ... */
  </style>
</head>
<body>
  <!-- ... your content ... -->
  <pre>
    Code block content
  </pre>
  <!-- ... more content ... -->

  <script>
    // ... JavaScript for copy button ...
  </script>
</body>
</html>
```
