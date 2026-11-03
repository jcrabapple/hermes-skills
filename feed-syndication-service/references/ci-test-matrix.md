# Dual-Mode CI Matrix + Postgres Dialect Testing

Working recipe from the FeedEcho multi-tenant port (Tasks 11-12). Validated:
411 tests green locally, 8/8 PG dialect tests pass against real
postgres:17-alpine.

## pytest markers (pyproject.toml)

```toml
[tool.pytest.ini_options]
markers = [
    "multi: tests exercising multi-tenant mode (FEEDCHO_MODE=multi)",
    "pg: tests requiring a live Postgres (FEEDCHO_TEST_PG_URL); skipped otherwise",
]
```

Marker placement:
- Fully-multi files: module-level `pytestmark = pytest.mark.multi` after
  `import pytest`.
- Mixed files: `@pytest.mark.multi` decorator on each multi class ONLY
  (e.g. `test_auth_multi.py` marks 6 multi classes, leaves
  `TestSingleModeUnaffected` bare; `test_ui_multi.py` marks only
  `TestMultiChrome`).

Why the multi job runs `pytest -m multi` and NOT the full suite under
`FEEDCHO_MODE=multi`: multi tests self-set `MULTI=True` via monkeypatch, so
they also pass in the single-mode run. But single-mode tests do NOT force
`MULTI=False` — under `FEEDCHO_MODE=multi` the middleware flips to the
multi branch and 401s/redirects them all. Disjoint jobs only.

## PG dialect test gating (tests/test_pg_dialect.py)

```python
TEST_PG_URL = os.environ.get("FEEDCHO_TEST_PG_URL", "")
pytestmark = pytest.mark.pg
requires_pg = pytest.mark.skipif(
    not TEST_PG_URL, reason="FEEDCHO_TEST_PG_URL not set; PG tests are CI-gated"
)

@pytest.fixture
def pg_env(monkeypatch):
    monkeypatch.setattr(settings, "MULTI", True)
    monkeypatch.setattr(settings, "DATABASE_URL", TEST_PG_URL)
    monkeypatch.setattr(settings, "ALLOW_SQLITE_FALLBACK", False)
    return settings
```

Tests that earned their keep (all 8 passed first try against real PG):
- `init_db()` creates all expected tables (query
  `information_schema.tables`)
- `init_db()` is idempotent (call twice, no raise)
- composite `(user_id, key)` settings PK: two tenants, same key, distinct
  values survive
- `?` qmark placeholder translation roundtrip
- `ON CONFLICT(user_id, key) DO UPDATE` upsert (insert same key twice,
  second value wins)
- soft-delete with `CURRENT_TIMESTAMP` lands a non-NULL deleted_at
- `_add_column_if_missing` twice on the same column (idempotent)
- `oauth_states` has the `user_id` migration column

## CI workflow (.github/workflows/tests.yml)

```yaml
name: Tests
on:
  push:
  pull_request:

jobs:
  single:
    name: Single mode (sqlite)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -e ".[dev]"
      - run: pytest -m "not pg"
        env: { FEEDCHO_MODE: "" }

  multi:
    name: Multi mode (sqlite)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -e ".[dev]"
      - run: pytest -m multi
        env:
          FEEDCHO_MODE: multi
          FEEDCHO_SESSION_SECRET: ci-session-secret-<random>

  postgres:
    name: Postgres dialect
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:17-alpine
        env:
          POSTGRES_USER: feedecho
          POSTGRES_PASSWORD: feedecho
          POSTGRES_DB: feedecho
        ports: [ "5432:5432" ]
        options: >-
          --health-cmd "pg_isready -U feedecho"
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -e ".[dev,postgres]"
      - run: pytest -m pg
        env:
          FEEDCHO_TEST_PG_URL: postgresql://feedecho:feedecho@localhost:5432/feedecho
```

## Local verification with a throwaway container (before commit)

```bash
podman run -d --rm --name feedecho-pg-test \
  -e POSTGRES_USER=feedecho -e POSTGRES_PASSWORD=feedecho -e POSTGRES_DB=feedecho \
  -p 55432:5432 docker.io/library/postgres:17-alpine
# first pg_isready may fail (container still booting) — sleep ~5-10s and retry
podman exec feedecho-pg-test pg_isready -U feedecho
FEEDCHO_TEST_PG_URL=postgresql://feedecho:feedecho@localhost:55432/feedecho \
  .venv/bin/python -m pytest -m pg -q
podman rm -f feedecho-pg-test   # --rm makes this a no-op cleanup anyway
```

Use a non-default host port (55432) so a local PG install never collides.

## Dialect portability cheat sheet

| SQLite-only | PostgreSQL equivalent / fix |
|---|---|
| `datetime('now')` | `CURRENT_TIMESTAMP` (in SQL) |
| `datetime('now', '-60 minutes')` | compute in Python, pass as param |
| `INSERT OR IGNORE` / `INSERT OR REPLACE` | `ON CONFLICT (cols...) DO NOTHING / DO UPDATE SET ... = excluded....` |
| `?` qmark placeholders | `%s` paramstyle (translate in dialect layer) |
| `PRAGMA table_info(x)` | `SELECT column_name FROM information_schema.columns WHERE table_name = 'x'` |
| `datetime('now')`-based soft-delete defaults | `CURRENT_TIMESTAMP` |

Valid on BOTH dialects (prefer when applicable): `||` concatenation,
`REPLACE()`, composite primary keys `(user_id, key)`.
