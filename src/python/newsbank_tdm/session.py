"""Connection and query helpers for the NewsBank TDM service.

Public API (kept identical to the R package; see docs/api.md):

    connect(token=None, table_url=TABLE_URL, demo=False, locations_url=LOCATIONS_URL, ...) -> TdmSession
    scope(start, end)                              -> None
    q(sql, label="query")                          -> pandas.DataFrame
"""
from __future__ import annotations

import contextlib
import os
import re
import time
from pathlib import Path

import duckdb
import requests

TABLE_URL = "https://tdm.newsbank.io/gold/tdm_gold_external/"
LOCATIONS_URL = "https://tdm.newsbank.io/gold2/tdm_gold_publication_locations/"
TERMS_URL = "https://www.newsbank.com/terms-use-electronic-products"
TERMS_NOTICE = f"By connecting you accept and acknowledge the NewsBank Terms of Use: {TERMS_URL}"

DEMO_DIR = Path(__file__).resolve().parent / "demo_data"
DEMO_NOTICE = "DEMO MODE: every article and publication here is invented. No token needed."

_DATE_IN_PATH = re.compile(r"article_date=(\d{4}-\d{2}-\d{2})")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@contextlib.contextmanager
def timed(label):
    t = time.perf_counter()
    try:
        yield
    finally:
        print(f"  [{label}] {time.perf_counter() - t:.1f}s")


def select_files(files, start, end):
    """Return the files whose ``article_date=YYYY-MM-DD`` partition is within [start, end]."""
    for name, value in (("start", start), ("end", end)):
        if not _DATE.match(str(value)):
            raise ValueError(f"{name} must be a 'YYYY-MM-DD' date string, got {value!r}")
    if start > end:
        raise ValueError(f"start ({start}) is after end ({end})")
    picked = []
    for f in files:
        m = _DATE_IN_PATH.search(f)
        if m and start <= m.group(1) <= end:
            picked.append(f)
    return picked


class ManifestError(RuntimeError):
    """A table's manifest request was refused. ``status`` is the HTTP status code."""

    def __init__(self, status, text):
        super().__init__(f"Manifest request failed: HTTP {status} - {text[:300]}")
        self.status = status


def demo_files():
    """Return ``(article files, location files)`` for the invented data shipped in this package."""
    articles = sorted(p.as_posix() for p in (DEMO_DIR / "articles").glob("article_date=*/*.parquet"))
    if not articles:
        raise RuntimeError(f"Demo data not found in {DEMO_DIR}. Reinstall newsbank-tdm.")
    return articles, [(DEMO_DIR / "locations.parquet").as_posix()]


class TdmSession:
    """One authenticated DuckDB connection.

    Articles are the view ``tdm_data``. If the token also covers the publication locations
    table, it is loaded as the local table ``tdm_locations`` and ``has_locations`` is True.

    With ``demo=True`` both come from invented data shipped in the package: no token, no network.
    """

    def __init__(
        self,
        token=None,
        table_url=TABLE_URL,
        threads=None,
        memory_limit=None,
        locations_url=LOCATIONS_URL,
        demo=False,
    ):
        if not token and not demo:
            raise ValueError("A token is required.")
        self.token, self.table_url, self.locations_url = token, table_url, locations_url
        self.demo = bool(demo)
        self.has_locations = False
        self.con = duckdb.connect()
        self._configure(threads, memory_limit)
        self.files = demo_files()[0] if self.demo else self._manifest(self.table_url)
        print(f"  {len(self.files):,} parquet files in the table")
        self._create_view(self.files)
        if locations_url:
            self._load_locations()

    # -- setup ---------------------------------------------------------------------------
    def _configure(self, threads, memory_limit):
        c = self.con
        if not self.demo:
            c.execute("INSTALL httpfs")
            c.execute("LOAD httpfs")
        tmp = "/content/duckdb_tmp" if os.path.isdir("/content") else "./duckdb_tmp"
        os.makedirs(tmp, exist_ok=True)
        c.execute(f"SET temp_directory='{tmp}'")
        # Tuning options; skipped quietly if this DuckDB version doesn't know one.
        for stmt in (
            "SET enable_http_metadata_cache=true",
            "SET enable_object_cache=true",
            "SET enable_progress_bar=true",
            "SET http_retries=3",
            "SET http_keep_alive=true",
            "SET preserve_insertion_order=false",
        ):
            if self.demo and "http" in stmt:
                continue  # setting these makes DuckDB download httpfs, which demo mode doesn't need
            try:
                c.execute(stmt)
            except duckdb.Error:
                print(f"  skipped: {stmt}")
        if threads:
            c.execute(f"SET threads TO {int(threads)}")
        if memory_limit:
            c.execute("SET memory_limit=?", [str(memory_limit)])
        if not self.demo:
            c.execute(
                "CREATE OR REPLACE SECRET tdm_http (TYPE HTTP, EXTRA_HTTP_HEADERS MAP {'Authorization': $auth})",
                {"auth": f"Bearer {self.token}"},
            )

    def _manifest(self, url, label="manifest"):
        sep = "&" if "?" in url else "?"
        with timed(label):
            r = requests.get(
                f"{url}{sep}manifest=1",
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=60,
            )
            if not r.ok:
                raise ManifestError(r.status_code, r.text)
            files = r.json()["files"]
        if not files:
            raise RuntimeError("Manifest returned no files")
        return files

    def _load_locations(self):
        """Copy the (small) publication locations table into this session as ``tdm_locations``.

        Articles stay usable if this fails, so problems are reported rather than raised.
        """
        try:
            files = demo_files()[1] if self.demo else self._manifest(self.locations_url, "locations manifest")
            self.con.execute(
                f"CREATE OR REPLACE TABLE tdm_locations AS SELECT * FROM read_parquet({list(files)!r})"
            )
            n = self.con.execute("SELECT count(*) FROM tdm_locations").fetchone()[0]
        except ManifestError as e:
            if e.status in (401, 403):
                print("  tdm_locations not available: this token does not cover the publication locations table")
            else:
                print(f"  tdm_locations not available: {e}")
        except (RuntimeError, requests.RequestException, duckdb.Error) as e:
            print(f"  tdm_locations not available: {e}")
        else:
            self.has_locations = True
            print(f"  {n:,} publication locations in tdm_locations")

    def _create_view(self, files):
        self.con.execute(f"CREATE OR REPLACE VIEW tdm_data AS SELECT * FROM read_parquet({list(files)!r})")

    # -- public API ----------------------------------------------------------------------
    def scope(self, start, end):
        """Limit ``tdm_data`` to articles with ``article_date`` between start and end (inclusive).

        Do this before heavy queries: the full table is very large.
        """
        picked = select_files(self.files, start, end)
        if not picked:
            hint = ""
            if self.demo:
                days = sorted(_DATE_IN_PATH.search(f).group(1) for f in self.files)
                hint = f". The demo data covers {days[0]} to {days[-1]}"
            raise ValueError(f"No files between {start} and {end}{hint}")
        self._create_view(picked)
        print(f"  tdm_data now covers {start} to {end} ({len(picked):,} files)")

    def q(self, sql, label="query"):
        """Run SQL and return a pandas DataFrame."""
        with timed(label):
            return self.con.execute(sql).df()

    def close(self):
        self.con.close()


# -- module-level convenience API (mirrors the R package) -------------------------------
_CURRENT = None


def connect(token=None, table_url=TABLE_URL, demo=False, **kwargs):
    """Connect to the corpus and make the session current for :func:`scope` and :func:`q`.

    Creates ``tdm_data`` (articles) and, if the token covers it, ``tdm_locations`` (where each
    publication is based). Pass ``locations_url=None`` to skip the locations table.

    ``demo=True`` connects to a small set of invented data shipped with the package instead of the
    service. The tables and columns are the same, so the same queries run on both. Any token is
    ignored. The default is ``demo=False``, the real corpus.

    Token lookup order: the ``token`` argument, then the ``TDM_TOKEN`` environment variable.
    If neither is set and you are in a notebook, a password box and Connect button are shown
    instead; VS Code asks in its own input box. The token is never stored in the notebook file.
    """
    global _CURRENT
    token = None if demo else token or os.environ.get("TDM_TOKEN")
    print(DEMO_NOTICE if demo else TERMS_NOTICE)
    if not token and not demo:
        if _CURRENT is not None and _CURRENT.demo:
            # Leaving demo mode: until a token is entered, queries must fail rather than quietly
            # return invented data.
            _CURRENT.close()
            _CURRENT = None
        from . import widgets

        if not widgets.in_vscode():
            widgets.show_connect_widget(lambda tok: connect(tok, table_url, **kwargs))
            return None
        token = widgets.prompt_for_token()
        if not token:
            print("No token entered. Run this cell again to connect.")
            return None
    if _CURRENT is not None:
        try:
            _CURRENT.close()
        except Exception:
            pass
    if demo:
        kwargs["demo"] = True
    _CURRENT = TdmSession(token, table_url, **kwargs)
    print("Connected.")
    return _CURRENT


def current_session():
    """Return the current session, or raise if :func:`connect` hasn't succeeded yet."""
    if _CURRENT is None:
        raise RuntimeError("Not connected. Call connect() first and enter your token.")
    return _CURRENT


def scope(start, end):
    """Module-level wrapper for :meth:`TdmSession.scope` on the current session."""
    return current_session().scope(start, end)


def q(sql, label="query"):
    """Module-level wrapper for :meth:`TdmSession.q` on the current session."""
    return current_session().q(sql, label)
