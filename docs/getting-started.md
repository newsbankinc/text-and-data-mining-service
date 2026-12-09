# Getting Started

This guide takes you from nothing to your first query against the NewsBank TDM corpus.

## What you need

1. **An access token** issued by NewsBank. Tokens are time-limited; when one expires, request a
   new one. Treat your token like a password: don't commit it, paste it into a shared notebook,
   or post it in an issue.
2. **A notebook environment:** [Google Colab](https://colab.research.google.com/) (no install) or
   a local Jupyter setup.
3. **Acceptance of the NewsBank [Terms of Use](https://www.newsbank.com/terms-use-electronic-products).** Connecting from a notebook counts as accepting them.

## Choose a starter notebook

| Notebook | Language | Notes |
|----------|----------|-------|
| [TDM_py_Starter.ipynb](../notebooks/TDM_py_Starter.ipynb) | Python 3 | Token entry widget, pandas output |
| [TDM_R_Starter.ipynb](../notebooks/TDM_R_Starter.ipynb) | R | Set the token as an environment variable or paste it into the connect cell |

Both use the NewsBank client package for their language (installed in the first cell) and connect to the same table with [DuckDB](https://duckdb.org/), which reads the Parquet files
over HTTPS and only downloads the columns and files your query needs.

### In Google Colab

1. Upload the notebook (File → Upload notebook), or open it from GitHub once the repo is public.
2. For the R notebook, switch the runtime first: Runtime → Change runtime type → **R**.
3. Run the first cell. In Python, paste your token into the widget and click **Connect**. In R,
   set `TDM_TOKEN` before running (Colab → Secrets, or `Sys.setenv(TDM_TOKEN = "...")`).
   Never save a notebook with your token typed into it.

### Locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install "newsbank-tdm @ git+https://github.com/newsbankinc/text-and-data-mining-service@v0.1.1#subdirectory=src/python" jupyterlab
export TDM_TOKEN="<your token>"
jupyter lab notebooks/TDM_py_Starter.ipynb
```

For R:

```r
remotes::install_github("newsbankinc/text-and-data-mining-service", subdir = "src/r", ref = "v0.1.1")
Sys.setenv(TDM_TOKEN = "<your token>")   # or set it in your shell
library(newsbanktdm)
connect()
```

The first cell of the R notebook uses `apt-get` and is for Colab only; skip it locally.

The notebooks and packages share one API: `connect()`, `scope(start, end)` and `q(sql)`. See the
[API reference](api.md).

## How the connection works

- **Endpoint:** `https://tdm.newsbank.io/gold/tdm_gold_external/`
- **Authentication:** every request carries `Authorization: Bearer <token>`. The notebooks set
  this for you.
- **Manifest:** `GET <endpoint>?manifest=1` returns JSON with a `files` list of all Parquet file
  URLs (about 19,700) plus the table version. The notebooks read it once and expose the files as
  a SQL view named `tdm_data`.

You can check your token without a notebook:

```bash
curl -s -o /dev/null -w "%{http_code}\n" \
  -H "Authorization: Bearer $TDM_TOKEN" \
  "https://tdm.newsbank.io/gold/tdm_gold_external/?manifest=1"
```

`200` means the token works. Anything else means it is expired, mistyped or not authorized.

## Working efficiently

The corpus is large. A few habits keep queries fast and your notebook from running out of memory.

1. **Scope to a date window first.** Call `scope(start, end)`
   before querying. It limits `tdm_data` to the files for those days. Filtering only with a SQL
   `WHERE article_date ...` on the full view can take many minutes, because every file is
   considered. As a guide, counting one week takes about a second; entity or token aggregations
   over a week of data take one to two minutes.
2. **Select only the columns you need.** `snippet`, `tokenized` and `entities` are the heavy ones.
3. **Download once, analyze locally.** The notebooks save a working extract to a local Parquet
   file so later steps don't re-query the remote source. Start with a small window.
4. **De-duplicate** when you need one row per article. See
   [Updates and duplicates](dataset.md#updates-and-duplicates).

## Next steps

- Read the [API reference](api.md) and the [dataset reference](dataset.md) for the columns, tokenization and stopwords, and
  entity labels.
- Run the example queries in the dataset reference against a one-day window.

## Troubleshooting

| Symptom | Likely cause |
|---------|--------------|
| `HTTP 403` from the manifest (`malformed token`, `missing token`, or an expiry message) | Token missing, incomplete (copy the whole string), expired or not valid for this table. |
| `Enter a token above ... first.` | The token box is empty and `TDM_TOKEN` isn't set. |
| Query runs for minutes | Date window too wide, or `scope()` not called. Narrow the window. |
| Out of memory | Select fewer columns, narrow the window, or use a larger runtime. |
| `No files between ...` | The window has no data; the corpus runs 1959-05-01 to 2026-12-31 and some days are empty. |
