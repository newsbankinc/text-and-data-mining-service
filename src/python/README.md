# newsbank-tdm (Python)

Client helpers for the NewsBank Text and Data Mining (TDM) service.

```python
from newsbank_tdm import connect, scope, q

connect()                          # token box, or reads the TDM_TOKEN environment variable
scope("2020-03-11", "2020-03-11")  # limit to a date window before heavy queries
q("SELECT count(*) FROM tdm_data")
q("SELECT * FROM tdm_locations LIMIT 5")  # where each publication is based
```

No token yet? `connect(demo=True)` loads a small set of invented articles with the same tables and
columns.

See [docs/api.md](../../docs/api.md) for the full API, shared with the R package, and
[docs/getting-started.md](../../docs/getting-started.md) for setup.

Use of the service is subject to the NewsBank
[Terms of Use](https://www.newsbank.com/terms-use-electronic-products). See the repository
[LICENSE](../../LICENSE) for the terms covering this code.
