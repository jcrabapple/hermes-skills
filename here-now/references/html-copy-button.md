# Adding a Copy Button to Code Blocks in HTML (here.now)

When publishing static HTML pages containing code blocks to here.now, you can enhance user experience by adding a "Copy" button that appears on hover and copies the code to the clipboard.

## Problem

Static HTML content often includes code snippets that are tedious for users to manually select and copy.

## Solution

Implement CSS for button styling and JavaScript for copy-to-clipboard functionality, then inject them into your HTML.

## Steps

1.  **Modify your HTML file** (`index.html` or similar).

2.  **Add CSS** to the `<style>` section of your HTML, or link an external stylesheet. This CSS styles the button and makes it appear on hover over the `<pre>` tag.

    ```css
    pre {
      position: relative; /* Essential for positioning the button */
    }
    .copy-btn {
      position: absolute;
      top: 0.5rem;
      right: 0.5rem;
      background: var(--card); /* Adjust to your theme */
      border: 1px solid var(--border); /* Adjust to your theme */
      color: var(--muted); /* Adjust to your theme */
      padding: 0.35rem 0.6rem;
      border-radius: 5px;
      cursor: pointer;
      font-size: 0.75rem;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
      opacity: 0;
      transition: opacity 0.15s, color 0.15s;
    }
    pre:hover .copy-btn { opacity: 1; }
    .copy-btn:hover { color: var(--text); border-color: var(--accent); } /* Adjust to your theme */
    .copy-btn.copied { color: var(--green); border-color: var(--green); } /* Adjust to your theme */
    ```

3.  **Add JavaScript** before the closing `</body>` tag of your HTML. This script finds all `<pre>` elements, creates a copy button for each, and handles the clipboard logic.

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

4.  **Republish your HTML file or directory** using the `here.now` skill. Ensure you use the `--slug` flag if updating an existing site to avoid creating a new one.

    ```bash
    bash ~/.hermes/skills/here-now/scripts/publish.sh /path/to/your/html/directory --slug your-site-slug
    ```

This will deploy your updated page with interactive copy buttons for all code blocks within `<pre>` tags.
