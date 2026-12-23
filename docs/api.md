# API Reference

The Python package (`newsbank-tdm`) and the R package (`newsbanktdm`) expose the same three
functions with the same behavior. **This page is the single specification for both.** If you
change one language, change the other and update this page in the same commit.

| Function | Purpose |
|----------|---------|
| `connect()` | Authenticate, read the file manifest and create the SQL tables `tdm_data` (articles) and `tdm_locations` (publication locations). |
| `scope(start, end)` | Limit `tdm_data` to a date window. |
| `q(sql, label)` | Run SQL against `tdm_data` and `tdm_locations` and return a table. |

## Install

Python:

```bash
pip install "newsbank-tdm @ git+https://github.com/newsbankinc/text-and-data-mining-service@v0.2.0#subdirectory=src/python"
```

R:

```r
remotes::install_github("newsbankinc/text-and-data-mining-service", subdir = "src/r", ref = "v0.2.0")
```

Pin a release tag (`v0.2.0`) so a later change cannot silently alter a saved notebook.

## `connect`

| | Python | R |
|---|--------|---|
| Signature | `connect(token=None, table_url=TABLE_URL, threads=None, memory_limit=None, locations_url=LOCATIONS_URL)` | `connect(token = Sys.getenv("TDM_TOKEN"), table_url = TABLE_URL, threads = NULL, memory_limit = NULL, locations_url = LOCATIONS_URL)` |
| Returns | `TdmSession` (or `None` while waiting for the token box) | `TdmSession`, invisibly |
| Token source | `token` argument, then the `TDM_TOKEN` environment variable, then a **token box** shown in the notebook | `token` argument, then the `TDM_TOKEN` environment variable. Errors if neither is set |

Behavior common to both:

- Prints the Terms of Use notice before connecting. Connecting means you accept the
  [Terms of Use](https://www.newsbank.com/terms-use-electronic-products).
- Sends `Authorization: Bearer <token>` to the TDM service host only.
- Requests the manifest (`?manifest=1`), then creates the view `tdm_data` over every file.
- Loads the publication locations table into the session as `tdm_locations`. This needs a token
  that covers both tables. If the token does not cover it, or it cannot be loaded, `connect()`
  prints `tdm_locations not available` with the reason and continues with articles only. The
  session's `has_locations` field says which happened.
- Pass `locations_url=None` (R: `locations_url = NULL`) to skip the locations table.
- Replaces any previous session. The newest `connect()` is the "current" session that
  `scope()` and `q()` act on.
- Prints `Connected.` on success. A bad or expired token raises an error that includes the HTTP
  status (for example `HTTP 403`).

The token is never stored in a notebook file. Do not paste it into code cells.

## `scope(start, end)`

Limits `tdm_data` to articles whose `article_date` is between `start` and `end`, **inclusive**.

- `start` and `end` are `"YYYY-MM-DD"` strings. Anything else is an error, as is `start > end`.
- Works from the partition folder in each file path, so it does not read any data. It is
  instant and makes later queries much faster.
- Errors if no files fall in the window (some days are empty; the corpus runs from 1959-05-01
  to 2026-12-31).
- Applies to `tdm_data` only. `tdm_locations` has no dates.
- Each call starts again from the full file list, so you can call it repeatedly to change the
  window.
- Python also exposes `select_files(files, start, end)` and R `select_files(files, start, end)`,
  the pure function behind it.

**Call `scope()` before heavy queries.** Filtering only with `WHERE article_date ...` on the full
view can take many minutes because every file is considered.

## `q(sql, label)`

Runs a SQL statement on the current session.

| | Python | R |
|---|--------|---|
| Returns | `pandas.DataFrame` | `data.frame` |
| Array columns (`tokenized`, `entities`) | array-valued `object` columns | list columns |

- `label` (default `"query"`) is only used for the timing line printed after the query, for
  example `[query] 1.4s`.
- Queries use [DuckDB SQL](https://duckdb.org/docs/sql/introduction). See the
  [dataset reference](dataset.md) for columns and example queries.
- In R, attaching the package masks `base::q()` (quit R). Use `base::q()` to quit.

## Also exported

| Name | Python | R |
|------|--------|---|
| `TdmSession` | class with methods `scope`, `q`, `close` | R6 class with the same methods |
| `current_session()` | returns the session set by `connect()`, or raises if none | same |
| `TABLE_URL` | `https://tdm.newsbank.io/gold/tdm_gold_external/` | same |
| `LOCATIONS_URL` | `https://tdm.newsbank.io/gold2/tdm_gold_publication_locations/` | same |
| `TERMS_URL` | the Terms of Use URL | same |

## Keeping the two packages in sync

When changing behavior:

1. Update this page first.
2. Make the same change in `src/python/newsbank_tdm/session.py` and `src/r/R/session.R`.
3. Add or update the matching test in `src/python/tests/` and run `pytest`.
4. Bump the version in both `src/python/pyproject.toml` and `src/r/DESCRIPTION`, and tag the
   release `vX.Y.Z`. The notebooks pin that tag.

Known, intentional difference: Python can show a token box in a notebook; R cannot (no portable
widget), so R users set `TDM_TOKEN` or pass `token`.
