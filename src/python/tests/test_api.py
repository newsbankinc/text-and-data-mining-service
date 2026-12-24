import os

import pytest

import newsbank_tdm as tdm
from newsbank_tdm import session as s

BASE = "https://tdm.newsbank.io/gold/tdm_gold_external"
FILES = [
    f"{BASE}/article_date=1959-05-01/part-0.parquet",
    f"{BASE}/article_date=2020-03-10/part-0.parquet",
    f"{BASE}/article_date=2020-03-11/part-0.parquet",
    f"{BASE}/article_date=2020-03-11/part-1.parquet",
    f"{BASE}/article_date=2020-03-12/part-0.parquet",
    f"{BASE}/no-partition.parquet",
]


@pytest.fixture(autouse=True)
def not_in_vscode(monkeypatch):
    """Behave the same when the tests are started from VS Code."""
    monkeypatch.delenv("VSCODE_PID", raising=False)


def test_public_api_names():
    for name in ("connect", "scope", "q", "TdmSession"):
        assert hasattr(tdm, name)


def test_select_files_inclusive_window():
    got = s.select_files(FILES, "2020-03-11", "2020-03-12")
    assert [f.split("/")[-2:] for f in got] == [
        ["article_date=2020-03-11", "part-0.parquet"],
        ["article_date=2020-03-11", "part-1.parquet"],
        ["article_date=2020-03-12", "part-0.parquet"],
    ]


def test_select_files_single_day_and_empty():
    assert len(s.select_files(FILES, "2020-03-11", "2020-03-11")) == 2
    assert s.select_files(FILES, "2030-01-01", "2030-01-02") == []


@pytest.mark.parametrize("start,end", [("2020-3-1", "2020-03-02"), ("2020-03-02", "03/03/2020")])
def test_select_files_rejects_bad_dates(start, end):
    with pytest.raises(ValueError):
        s.select_files(FILES, start, end)


def test_select_files_rejects_reversed_window():
    with pytest.raises(ValueError):
        s.select_files(FILES, "2020-03-12", "2020-03-11")


def test_scope_and_q_require_connect(monkeypatch):
    monkeypatch.setattr(s, "_CURRENT", None)
    with pytest.raises(RuntimeError, match="connect"):
        tdm.scope("2020-03-11", "2020-03-11")
    with pytest.raises(RuntimeError, match="connect"):
        tdm.q("SELECT 1")


def test_connect_uses_token_and_prints_terms(monkeypatch, capsys):
    made = {}

    class Fake:
        def __init__(self, token, table_url, **kw):
            made["token"], made["url"] = token, table_url

        def close(self):
            pass

    monkeypatch.setattr(s, "TdmSession", Fake)
    monkeypatch.setattr(s, "_CURRENT", None)
    monkeypatch.delenv("TDM_TOKEN", raising=False)
    sess = tdm.connect(token="abc")
    out = capsys.readouterr().out
    assert made == {"token": "abc", "url": tdm.TABLE_URL}
    assert tdm.current_session() is sess
    assert "Terms of Use" in out and "newsbank.com/terms-use-electronic-products" in out


def test_connect_reads_env_token(monkeypatch):
    seen = {}

    class Fake:
        def __init__(self, token, table_url, **kw):
            seen["token"] = token

        def close(self):
            pass

    monkeypatch.setattr(s, "TdmSession", Fake)
    monkeypatch.setattr(s, "_CURRENT", None)
    monkeypatch.setenv("TDM_TOKEN", "from-env")
    tdm.connect()
    assert seen["token"] == "from-env"


def test_default_endpoint_is_production():
    assert tdm.TABLE_URL == "https://tdm.newsbank.io/gold/tdm_gold_external/"
    assert "workers.dev" not in tdm.TABLE_URL


@pytest.mark.skipif(not os.environ.get("TDM_TOKEN"), reason="needs a live TDM_TOKEN")
def test_live_smoke():
    tdm.connect()
    tdm.scope("2020-03-11", "2020-03-11")
    df = tdm.q("SELECT count(*) AS n FROM tdm_data")
    assert int(df["n"][0]) > 0
    cols = tdm.q("SELECT * FROM tdm_data LIMIT 1").columns.tolist()
    assert cols[:2] == ["nb_internal_id", "publisher_id"] and "tokenized" in cols


def test_declares_pyarrow_for_parquet_extracts():
    # The starter notebook saves a local extract with DataFrame.to_parquet, which needs pyarrow.
    import re
    from pathlib import Path

    pyproject = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text()
    assert re.search(r'"pyarrow[>=<~! ]', pyproject)


def test_dataframe_parquet_roundtrip(tmp_path):
    import pandas as pd

    path = tmp_path / "x.parquet"
    pd.DataFrame({"a": [1, 2]}).to_parquet(path)
    assert pd.read_parquet(path)["a"].tolist() == [1, 2]


# -- publication locations ---------------------------------------------------------------
@pytest.fixture
def fake_service(monkeypatch, tmp_path):
    """Serve both manifests from local Parquet files; set ``status`` to refuse locations."""
    import duckdb

    day = tmp_path / "article_date=2020-03-11"
    day.mkdir()
    art, loc = str(day / "part-0.parquet"), str(tmp_path / "loc.parquet")
    duckdb.sql(
        "SELECT * FROM (VALUES ('a1','p1'),('a2','p1'),('a3','p2')) t(nb_internal_id, publisher_id)"
    ).write_parquet(art)
    # p1 has two rows, as a few real publications do
    duckdb.sql(
        "SELECT * FROM (VALUES ('p1','Naples','FL'),('p1','Miami','FL'),('p2','Reno','NV'))"
        " t(publisher_id, city, state)"
    ).write_parquet(loc)
    state = {"status": 200, "urls": []}

    class Resp:
        def __init__(self, status, files):
            self.status_code, self.ok, self.text, self._files = status, status < 400, "refused", files

        def json(self):
            return {"files": self._files}

    def get(url, headers, timeout):
        state["urls"].append(url)
        assert headers == {"Authorization": "Bearer tok"}
        if url.startswith(tdm.LOCATIONS_URL):
            return Resp(state["status"], [loc])
        return Resp(200, [art])

    monkeypatch.setattr(s.requests, "get", get)
    monkeypatch.setattr(s.TdmSession, "_configure", lambda self, *a: None)  # no httpfs download
    monkeypatch.setattr(s, "_CURRENT", None)
    return state


def test_locations_narrow_articles(fake_service):
    sess = tdm.connect("tok")
    assert sess.has_locations
    assert fake_service["urls"] == [tdm.TABLE_URL + "?manifest=1", tdm.LOCATIONS_URL + "?manifest=1"]
    tdm.scope("2020-03-11", "2020-03-11")
    df = tdm.q(
        "SELECT nb_internal_id FROM tdm_data WHERE publisher_id IN "
        "(SELECT publisher_id FROM tdm_locations WHERE state = 'FL') ORDER BY 1"
    )
    assert df["nb_internal_id"].tolist() == ["a1", "a2"]  # not doubled by p1's two rows


@pytest.mark.parametrize("status,message", [(403, "does not cover"), (500, "HTTP 500")])
def test_articles_still_work_without_locations(fake_service, capsys, status, message):
    fake_service["status"] = status
    sess = tdm.connect("tok")
    assert not sess.has_locations
    out = capsys.readouterr().out
    assert "tdm_locations not available" in out and message in out and "Connected." in out
    assert int(tdm.q("SELECT count(*) AS n FROM tdm_data")["n"][0]) == 3


def test_locations_can_be_skipped(fake_service):
    assert not tdm.connect("tok", locations_url=None).has_locations
    assert len(fake_service["urls"]) == 1


@pytest.mark.skipif(not os.environ.get("TDM_TOKEN"), reason="needs a live TDM_TOKEN")
def test_live_locations():
    sess = tdm.connect()
    if not sess.has_locations:
        pytest.skip("this token does not cover the locations table")
    cols = tdm.q("SELECT * FROM tdm_locations LIMIT 1").columns.tolist()
    assert cols == [
        "publisher_id", "language", "paper_name", "city", "state", "country", "county", "Continent", "Region",
    ]
    tdm.scope("2020-03-11", "2020-03-11")
    df = tdm.q(
        "SELECT count(*) AS n FROM tdm_data WHERE publisher_id IN (SELECT publisher_id FROM tdm_locations)"
    )
    assert int(df["n"][0]) > 0


# -- demo mode -----------------------------------------------------------------------------
@pytest.fixture
def demo(monkeypatch, tmp_path):
    """Demo mode must work with no token and no network, and ignore a token that is set."""
    def no_network(*a, **k):
        raise AssertionError("demo mode must not use the network")

    monkeypatch.setattr(s.requests, "get", no_network)
    monkeypatch.setattr(s, "_CURRENT", None)
    monkeypatch.setenv("TDM_TOKEN", "should-be-ignored")
    monkeypatch.chdir(tmp_path)
    return tdm.connect(demo=True)


def test_demo_connects_offline(demo, capsys):
    assert demo.demo and demo.has_locations and demo.token is None
    assert not tdm.q("SELECT loaded FROM duckdb_extensions() WHERE extension_name = 'httpfs'")["loaded"].any()
    assert "skipped" not in capsys.readouterr().out
    tdm.scope("1992-08-25", "1992-08-26")
    days = tdm.q("SELECT DISTINCT article_date AS d FROM tdm_data ORDER BY 1")["d"].astype(str).tolist()
    assert days == ["1992-08-25", "1992-08-26"]


def test_demo_schema_matches_live_table(demo):
    got = tdm.q("DESCRIBE tdm_data").set_index("column_name")["column_type"].to_dict()
    text = dict.fromkeys(
        ("nb_internal_id", "publisher_id", "publisher_internal_id", "nb_internal_dataset", "paper_name",
         "snippet", "_change_type"), "VARCHAR")
    assert got == {
        **text, "tokenized": "VARCHAR[]", "entities": 'STRUCT("text" VARCHAR, "label" VARCHAR)[]',
        "__START_AT": "TIMESTAMP", "__END_AT": "TIMESTAMP", "article_date": "DATE",
    }
    assert tdm.q("DESCRIBE tdm_locations")["column_name"].tolist() == [
        "publisher_id", "language", "paper_name", "city", "state", "country", "county", "Continent", "Region"]


def test_demo_is_labeled_and_joins_up(demo):
    r = tdm.q("""SELECT count(*) FILTER (nb_internal_dataset <> 'DEMO' OR paper_name NOT LIKE '%Demo%'
                                         OR snippet NOT LIKE '[Demo article]%') AS unlabeled,
                        count(*) FILTER (publisher_id NOT IN (SELECT publisher_id FROM tdm_locations)) AS orphans
                 FROM tdm_data""")
    assert r.iloc[0].tolist() == [0, 0]


def test_demo_scope_outside_window_says_what_is_covered(demo):
    with pytest.raises(ValueError, match="1992-08-17 to 1992-09-06"):
        tdm.scope("2020-03-11", "2020-03-11")


def test_leaving_demo_without_a_token_ends_the_demo_session(demo, monkeypatch):
    import newsbank_tdm.widgets as w

    monkeypatch.delenv("TDM_TOKEN")
    monkeypatch.setattr(w, "show_connect_widget", lambda cb: None)
    tdm.connect()
    with pytest.raises(RuntimeError, match="Not connected"):
        tdm.q("SELECT 1")


def test_demo_is_off_by_default(fake_service):
    assert tdm.connect("tok").demo is False


def test_both_packages_ship_the_same_demo_data():
    r_dir = s.Path(__file__).resolve().parents[2] / "r/inst/demo_data"
    ours = {p.relative_to(s.DEMO_DIR): p.read_bytes() for p in s.DEMO_DIR.rglob("*.parquet")}
    assert len(ours) == 22
    assert ours == {p.relative_to(r_dir): p.read_bytes() for p in r_dir.rglob("*.parquet")}


@pytest.mark.parametrize("typed,connected", [(" tok ", True), ("", False)])
def test_vscode_asks_in_its_own_input_box(fake_service, monkeypatch, capsys, typed, connected):
    import newsbank_tdm.widgets as w

    monkeypatch.delenv("TDM_TOKEN", raising=False)
    monkeypatch.setenv("VSCODE_PID", "1")
    monkeypatch.setattr(w, "show_connect_widget", lambda cb: pytest.fail("widget used in VS Code"))
    monkeypatch.setattr(w.getpass, "getpass", lambda prompt: typed)
    assert (tdm.connect() is not None) == connected
    assert ("Connected." if connected else "No token entered") in capsys.readouterr().out
