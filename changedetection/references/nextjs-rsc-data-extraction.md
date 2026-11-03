# Extracting Data from Next.js / React Server Components (RSC) Pages

When ChangeDetection.io (or `curl`) fetches a Next.js page, the raw HTML contains the server-side rendered data embedded in RSC flight chunks — even though the page appears empty to a simple text search.

## How Next.js RSC Data Works

Next.js pages embed data in `<script>` tags as `self.__next_f.push([1,"..."])` calls. The string payload contains the React Server Component tree with all server-fetched data serialized as escaped JSON.

## Extraction Pattern

```python
import re

with open('/tmp/page.html') as f:
    html = f.read()

# Find all RSC push blocks
pushes = list(re.finditer(r'self\.__next_f\.push', html))

# Each push block may contain serialized data with escaped quotes
# Search across all chunks for the data you need
for i, m in enumerate(pushes):
    start = m.start()
    end = pushes[i+1].start() if i+1 < len(pushes) else len(html)
    chunk = html[start:end]
    
    # RSC data uses triple-escaped quotes: \\\"key\\\":\\\"value\\\"
    # Regex to match: \\\\\"key\\\\\":\\\\\"value\\\\\"
    values = re.findall(r'\\\\"provider_name\\\\":\\\\\\"([^"\\\\]+)', chunk)
    # or simpler pattern that works on the repr output:
    values = re.findall(r'provider_name....:....([\w]+)', chunk)
```

## Key Gotchas

- **Triple-escaped quotes**: RSC flight data inside `<script>` tags has JSON that's escaped for JS string context. The literal text in the HTML is `\\\"key\\\":\\\"value\\\"`. When parsing with Python, `repr()` of the chunk shows the actual escaping level.
- **All data on one line**: The entire HTML may be a single line — `grep -oP` with line-based patterns won't work. Use Python regex on the full string.
- **Chunk boundaries matter**: Provider/model data is typically in later chunks (index 25+). Earlier chunks contain React component imports and layout tree.
- **Not a replacement for browser rendering**: This only works when the data is server-side rendered into the RSC payload. If data is fetched client-side via XHR after page load, it won't appear in RSC chunks.

## When to Use This

Use this technique when:
- You need to scrape a Next.js page but can't use a browser (cron job, headless environment)
- `web_extract` returns empty/shell content
- ChangeDetection snapshots show only the page chrome, not the actual data

Don't use this when:
- You can use `browser_navigate` + `browser_console` instead (more reliable)
- The page uses client-side data fetching exclusively (data won't be in RSC)
- The page uses a different framework (Vue, Svelte, etc.)

## Example: OpenRouter Provider Listings

OpenRouter's `/providers` pages are Next.js with RSC. The provider list data appears in the RSC chunks as serialized JSON with fields like `provider_name`, `adapter_name`, `provider_info` (containing `name`, `displayName`, `slug`, `baseUrl`, `datacenters`).

```python
# From /tmp/or_providers.html (downloaded via curl)
# Provider data found in chunk 27:
# \\"provider_name\\":\\"Xiaomi\\"
# \\"provider_info\\":{\\"name\\":\\"Xiaomi\\",\\"displayName\\":\\"Xiaomi\\",\\"slug\\":\\"xiaomi\\",\\"baseUrl\\":\\"https://api.xiaomimimo.com/v1\\"...
```
