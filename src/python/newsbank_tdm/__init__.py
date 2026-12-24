"""NewsBank Text and Data Mining (TDM) client helpers.

    from newsbank_tdm import connect, scope, q

    connect()                          # token box, or reads TDM_TOKEN
    connect(demo=True)                 # or: invented sample data, no token needed
    scope("2020-03-11", "2020-03-11")  # limit to a date window first
    df = q("SELECT * FROM tdm_data LIMIT 10")

Use of the service is subject to https://www.newsbank.com/terms-use-electronic-products
"""
from .session import (
    LOCATIONS_URL,
    TABLE_URL,
    TERMS_URL,
    TdmSession,
    connect,
    current_session,
    q,
    scope,
    select_files,
)

__version__ = "0.2.0"
__all__ = [
    "LOCATIONS_URL",
    "TABLE_URL",
    "TERMS_URL",
    "TdmSession",
    "connect",
    "current_session",
    "q",
    "scope",
    "select_files",
]
