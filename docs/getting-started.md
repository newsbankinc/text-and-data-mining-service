# Getting Started

This guide takes you from nothing to your first query against the NewsBank TDM corpus. To look around
first without a token, try the [demo](../demo/README.md).

## What you need

1. **An access token** issued by NewsBank. Tokens last one hour at most; when one
   expires, request a new one and run `connect()` again. The token covers both the articles and
   the publication locations tables. Treat it like a password: don't commit it, paste it into a
   shared notebook, or post it in an issue.
2. **A notebook environment:** [Google Colab](https://colab.research.google.com/) (no install) or
   a local Jupyter setup.
3. **Acceptance of the NewsBank [Terms of Use](https://www.newsbank.com/terms-use-electronic-products).** Connecting from a notebook counts as accepting them.

## Choose a notebook

| Notebook | Language | Notes |
|----------|----------|-------|
| [TDM_py_Demo.ipynb](../demo/TDM_py_Demo.ipynb) | Python 3 | **No token needed.** Follows a news story on invented data; one setting switches it to the real corpus |
| [TDM_py_Starter.ipynb](../notebooks/TDM_py_Starter.ipynb) | Python 3 | Token entry widget, pandas output |
| [TDM_R_Starter.ipynb](../notebooks/TDM_R_Starter.ipynb) | R | Reads the token from the `TDM_TOKEN` environment variable |

All of them use the NewsBank client package for their language, installed in the first cell. On the
real corpus, the package uses [DuckDB](https://duckdb.org/) to read the Parquet files over HTTPS and
downloads only the columns and files your query needs.

### In Google Colab

1. Open the notebook from GitHub: File → Open notebook → GitHub, then enter
   `newsbankinc/text-and-data-mining-service`. You can also upload a copy.
2. For the R notebook, switch the runtime first: Runtime → Change runtime type → **R**.
3. Run the first cell. In Python, paste your token into the widget and click **Connect**. In R,
   set `TDM_TOKEN` before running (Colab → Secrets, or `Sys.setenv(TDM_TOKEN = "...")`).
   Never save a notebook with your token typed into it.

### Locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install "newsbank-tdm @ git+https://github.com/newsbankinc/text-and-data-mining-service@v0.3.0#subdirectory=src/python" jupyterlab
export TDM_TOKEN="<your token>"
jupyter lab notebooks/TDM_py_Starter.ipynb
```

In VS Code, if `TDM_TOKEN` isn't set, `connect()` asks for the token in a box at the top of the window.

For R:

```r
remotes::install_github("newsbankinc/text-and-data-mining-service", subdir = "src/r", ref = "v0.3.0")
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
  URLs plus the table version. The notebooks read it once and expose the files as
  a SQL view named `tdm_data`.
- **Publication locations:** a second, small table at
  `https://tdm.newsbank.io/gold2/tdm_gold_publication_locations/` works the same way and is loaded as
  `tdm_locations`. See [Publication locations](dataset.md#publication-locations).

### How big is the data?

These figures help you size a date window before you pull it. They were measured from the Parquet
metadata of every file in the manifest (table version 337, December 2026). They grow as new
content is added, so treat them as a guide.

| | Average | Median | Largest |
|---|---|---|---|
| Articles (rows) per Parquet file | about 50,000 | about 22,700 | about 737,000 |
| Size per Parquet file (compressed) | about 108 MB | about 56 MB | about 945 MB |
| Articles per day | about 62,500 | about 36,600 | |
| Size per day (compressed) | about 135 MB | | about 946 MB |

- **Whole corpus:** over 1 billion rows spanning more than 17,000 days, over 2 TB compressed,
  and updated daily.
- **Per article:** about 2.2 KB compressed with all columns.
- **Recent years are much larger.** Days since 2010 average 120,000 to 150,000 articles and
  250 to 300 MB. Days before 1980 hold only a handful. A busy recent day, such as the default
  `2020-03-11`, has about 203,000 rows and about 415 MB.
- **Most of the size is three columns.** `tokenized` is about 65% of the bytes, `entities` about
  17% and `snippet` about 16%. The other nine columns together are under 2%. A query that selects
  only metadata columns (`paper_name`, `article_date`, IDs) reads a small fraction of each file.
- **Memory is larger than file size.** Parquet is compressed: decoded data is roughly 1.8 times
  larger, and a pandas or R data frame larger still, especially with the list columns. For
  example, the 415 MB of `2020-03-11` decodes to about 750 MB before any data-frame overhead. Start
  with `LIMIT`, fewer columns or aggregation in SQL, and pull full rows only when you need them.

Rough sizing for a recent date window with all columns:

| Window | Articles | Compressed size to read |
|---|---|---|
| 1 day | about 150,000 | about 300 MB |
| 1 week | about 1 million | about 2 GB |
| 1 month | about 4.5 million | about 9 GB |
| 1 year | about 55 million | about 110 GB |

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
2. **Narrow by publication.** Use `tdm_locations` to pick publications by city, state, country or
   region, then filter `tdm_data` on that list of `publisher_id` values rather than joining the
   two tables. Do this together with `scope()`, not
   instead of it: only the date window reduces the number of files read.
3. **Select only the columns you need.** `snippet`, `tokenized` and `entities` are the heavy ones.
4. **Download once, analyze locally.** The Python starter notebook saves a working extract to a local Parquet
   file so later steps don't re-query the remote source. Start with a small window.
5. **De-duplicate** when you need one row per article. See
   [Updates and duplicates](dataset.md#updates-and-duplicates).

## Next steps

- Read the [API reference](api.md) and the [dataset reference](dataset.md) for the columns, tokenization and stopwords, and
  entity labels.
- Run the example queries in the dataset reference against a one-day window.

## Troubleshooting

| Symptom | Likely cause |
|---------|--------------|
| `HTTP 403` from the manifest (`malformed token`, `missing token`, or an expiry message) | Token missing, incomplete (copy the whole string), expired or not valid for this table. |
| `Enter a token above ... first.` or `No token entered` | The token box is empty and `TDM_TOKEN` isn't set. |
| Query runs for minutes | Date window too wide, or `scope()` not called. Narrow the window. |
| Out of memory | Select fewer columns, narrow the window, or use a larger runtime. |
| `No files between ...` | The window has no data. The corpus starts on 1959-05-01, and some days are empty. In demo mode, the message says which dates are covered. |
