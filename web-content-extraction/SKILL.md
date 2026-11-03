---
name: web-content-extraction
description: Optimize web content retrieval by choosing the right tool - web_extract for small pages, browser tools for large pages
---

# Web Content Extraction

Optimize web content retrieval by choosing the right tool for the task.

## Tool Comparison

| Tool | Best For | Speed | Output |
|------|----------|-------|--------|
| `web_extract` | Small/simple pages, batch URLs | 0.5s per small page | Markdown or LLM summary |
| `browser_navigate` + `browser_snapshot` | Large pages, JS-heavy sites | ~5s total | Accessibility tree (structured) |
| `web_search` | Quick lookups, finding sources | <1s | Title + description snippets |
| `kagi_search` | High-quality search with region/time/lens filters | ~1s | JSON with titles, URLs, snippets |
| `kagi_ask_page` | Ask questions about a specific URL | ~3-5s | AI answer with page citations |
| `kagi_summarize` | Summarize any URL or text | ~5-15s | Summary, keypoints, or ELI5 |

## Performance Characteristics

### `web_extract`
- Fast for pages under ~5K chars (~0.5s)
- Pages 5K-2M chars are LLM-summarized (adds 30-60+ seconds)
- Accepts up to 5 URLs per call (parallel fetch)
- Returns markdown or summarized text

### Browser tools
- `browser_navigate`: loads page (~2-3s)
- `browser_snapshot`: gets accessibility tree (~1s)
- Total: ~5s for any page size
- Bypasses LLM summarization entirely
- Returns structured accessibility tree with interactive element refs

## Decision Tree

1. **Just need to know if a page exists or quick context?** → Use `web_search` snippets or `kagi_search` for higher-quality results
2. **Need to understand what a page actually says?** → Use `kagi_ask_page` (AI answer with citations from the page)
3. **Need a summary of page content?** → Use `kagi_summarize` (subscriber mode, free)
4. **`web_search` fails (billing, timeout, etc.)?** → Fall back to `kagi_search` or browser tools
5. **Extracting small/simple pages (<5K chars)?** → Use `web_extract`
6. **Batch extracting multiple small URLs?** → Use `web_extract(urls=[...])` with up to 5 URLs
7. **Large page (Wikipedia, articles, docs)?** → Try `web_extract` first; if truncated, use browser tools for structure, or Python requests for raw text
8. **JS-heavy or dynamic content?** → Use browser tools

## Example: Large Page Extraction

```python
# SLOW: web_extract on Wikipedia (60+ seconds)
# web_extract(urls=["https://en.wikipedia.org/wiki/Computer"])  # ❌

# FAST: Browser tools (~5 seconds)
browser_navigate(url="https://en.wikipedia.org/wiki/Computer")
browser_snapshot()  # Returns structured accessibility tree
```

## Fallback: Full Text When Tools Truncate

When `web_extract` returns a truncated summary and `browser_snapshot` also truncates (common on content-rich pages), use Python requests + regex as a fast, dependency-free fallback:

```python
import requests, re
url = "https://example.com/schedule"
html = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}).text
text = re.sub(r'<[^>]+>', '\n', html)
text = re.sub(r'\n{3,}', '\n\n', text)
# Now search/slice the full raw text
idx = text.find("Schedule")
print(text[idx:idx+8000])
```

This avoids both LLM summarization truncation and browser snapshot limits.

## Example: Batch Small Pages

```python
# Good: Batch up to 5 URLs in one call
web_extract(urls=[
    "https://example.com",
    "https://httpbin.org/html",
    "https://www.iana.org/domains/reserved"
])
```

## Pitfalls

- **Don't** assume `browser_snapshot` will return full page text — it truncates heavily (~8000 chars) or LLM-summarizes on large pages
- **Don't** rely on `browser_console` with `expression` for text extraction — it can fail with 500 errors
- **Don't** use `web_extract` on Wikipedia, documentation sites, or articles without checking page size
- **Don't** rely on `web_extract` for pages with collapsible/expandable sections — the collapsed content is invisible to static extraction. Use `browser_click` to expand sections, then `browser_snapshot` to capture the full content (confirmed on OpenRouter provider pages)
- **Do** use `web_search` first to check if snippets provide enough info
- **Do** fall back to `requests + regex` via `execute_code` when both `web_extract` and browser tools truncate
- **Do** use `browser_vision` when you need a visual confirmation of page layout (e.g., to identify expand/collapse buttons that aren't obvious in the accessibility tree)
- **Government sites with bot detection**: State and federal government websites (e.g., Virginia SCC's Clerk's Information System at cis.scc.virginia.gov) commonly deploy bot detection that blocks non-human interactions. The search may appear to work, then throw a CAPTCHA or "You may be a bot" error after form submission. When this happens, do NOT retry the same forms via browser automation — it will keep failing. Instead:
  1. Use `web_search` with `site:opengovus.com` or `site:opencorpdata.com` to find third-party mirrors of government business entity data
  2. Some government sites offer separate "no login required" services (like business entity search) that may work without authentication when the main CIS portal doesn't
  3. For name availability checks that require an account, instruct the user to create a free account and check manually — this cannot be automated through the bot-detection layer