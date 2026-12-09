"""Connection and query helpers for the NewsBank TDM service.

Public API (kept identical to the R package; see docs/api.md):

    connect(token=None, table_url=TABLE_URL, ...) -> TdmSession
    scope(start, end)                              -> None
    q(sql, label="query")                          -> pandas.DataFrame
"""
from __future__ import annotations

import contextlib
import os
import re
import time

import duckdb
import requests

TABLE_URL = "https://tdm.newsbank.io/gold/tdm_gold_external/"
TERMS_URL = "https://www.newsbank.com/terms-use-electronic-products"
TERMS_NOTICE = f"By connecting you accept and acknowledge the NewsBank Terms of Use: {TERMS_URL}"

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


class TdmSession:
    """One authenticated DuckDB connection exposing the corpus as the view ``tdm_data``."""

    def __init__(self, token, table_url=TABLE_URL, threads=None, memory_limit=None):
        if not token:
            raise ValueError("A token is required.")
        self.token, self.table_url = token, table_url
        self.con = duckdb.connect()
        self._configure(threads, memory_limit)
        self.files = self._manifest()
        self._create_view(self.files)

    # -- setup ---------------------------------------------------------------------------
    def _configure(self, threads, memory_limit):
        c = self.con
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
            try:
                c.execute(stmt)
            except duckdb.Error:
                print(f"  skipped: {stmt}")
        if threads:
            c.execute(f"SET threads TO {int(threads)}")
        if memory_limit:
            c.execute("SET memory_limit=?", [str(memory_limit)])
        c.execute(
            "CREATE OR REPLACE SECRET tdm_http (TYPE HTTP, EXTRA_HTTP_HEADERS MAP {'Authorization': $auth})",
            {"auth": f"Bearer {self.token}"},
        )

    def _manifest(self):
        sep = "&" if "?" in self.table_url else "?"
        with timed("manifest"):
            r = requests.get(
                f"{self.table_url}{sep}manifest=1",
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=60,
            )
            if not r.ok:
                raise RuntimeError(f"Manifest request failed: HTTP {r.status_code} - {r.text[:300]}")
            files = r.json()["files"]
        if not files:
            raise RuntimeError("Manifest returned no files")
        print(f"  {len(files):,} parquet files in the table")
        return files

    def _create_view(self, files):
        self.con.execute(f"CREATE OR REPLACE VIEW tdm_data AS SELECT * FROM read_parquet({list(files)!r})")

    # -- public API ----------------------------------------------------------------------
    def scope(self, start, end):
        """Limit ``tdm_data`` to articles with ``article_date`` between start and end (inclusive).

        Do this before heavy queries: the full table is roughly 20,000 files.
        """
        picked = select_files(self.files, start, end)
        if not picked:
            raise ValueError(f"No files between {start} and {end}")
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


def connect(token=None, table_url=TABLE_URL, **kwargs):
    """Connect to the corpus and make the session current for :func:`scope` and :func:`q`.

    Token lookup order: the ``token`` argument, then the ``TDM_TOKEN`` environment variable.
    If neither is set and you are in a notebook, a password box and Connect button are shown
    instead (the token is never stored in the notebook file).
    """
    global _CURRENT
    token = token or os.environ.get("TDM_TOKEN")
    print(TERMS_NOTICE)
    if token:
        if _CURRENT is not None:
            try:
                _CURRENT.close()
            except Exception:
                pass
        _CURRENT = TdmSession(token, table_url, **kwargs)
        print("Connected.")
        return _CURRENT
    from .widgets import show_connect_widget

    show_connect_widget(lambda tok: connect(tok, table_url, **kwargs))
    return None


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
