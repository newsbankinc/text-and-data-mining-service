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
