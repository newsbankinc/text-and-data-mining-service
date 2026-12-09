<p align="center">
  <img src="docs/images/newsbank-logo.png" alt="NewsBank, inc." width="480">
</p>

<h1 align="center">Text and Data Mining Service</h1>

<p align="center">
  Notebooks and tooling for text and data mining (TDM) of NewsBank content.
</p>

<p align="center">
  <a href="https://www.newsbank.com/terms-use-electronic-products"><img alt="Terms of Use" src="https://img.shields.io/badge/Terms%20of%20Use-NewsBank-0060AA"></a>
  <img alt="Access: token required" src="https://img.shields.io/badge/access-token%20required-lightgrey">
  <img alt="Notebooks: Python and R" src="https://img.shields.io/badge/notebooks-Python%20%7C%20R-000000">
</p>

---

> **Terms of Use.** Use of the TDM service is subject to the NewsBank [Terms of Use](https://www.newsbank.com/terms-use-electronic-products).

> **Read-only reference.** This repository is published for reading and cloning. It does not accept pull requests or issues. Accessing the data requires an access token issued by NewsBank.

## Overview

The NewsBank Text and Data Mining (TDM) service gives researchers read-only, programmatic access to a large corpus of news articles, with tokenized text and named entities already extracted. This repository holds the starter notebooks and documentation for working with it.

Start with **[Getting started](docs/getting-started.md)**, then read the **[dataset reference](docs/dataset.md)**.

## Repository layout

```
.
├── docs/             Documentation and images
│   ├── getting-started.md   Access, setup and efficient querying
│   ├── api.md               connect / scope / q, shared by Python and R
│   ├── dataset.md           Columns, tokenization, stopwords, entities
│   ├── stopwords.txt        The stopword list applied to `tokenized`
│   └── images/              Branding and diagram assets
├── notebooks/        Starter notebooks
│   ├── TDM_py_Starter.ipynb
│   └── TDM_R_Starter.ipynb
├── src/              Client packages used by the notebooks
│   ├── python/              `newsbank-tdm` (pip-installable)
│   └── r/                   `newsbanktdm` (installable with remotes)
└── README.md
```

## Getting started

1. Get an access token from NewsBank.
2. Open [`notebooks/TDM_py_Starter.ipynb`](notebooks/TDM_py_Starter.ipynb) (Python) or [`notebooks/TDM_R_Starter.ipynb`](notebooks/TDM_R_Starter.ipynb) (R) in Google Colab or Jupyter.
3. Run the first cell, enter your token, and query. By connecting you accept the [Terms of Use](https://www.newsbank.com/terms-use-electronic-products). Full steps are in [docs/getting-started.md](docs/getting-started.md).

Data endpoint: `https://tdm.newsbank.io/gold/tdm_gold_external/`

## Documentation

- [Terms of Use](https://www.newsbank.com/terms-use-electronic-products)
- [License](LICENSE): terms for the code and notebooks in this repository
- [Getting started](docs/getting-started.md): access, setup, working efficiently, troubleshooting
- [API reference](docs/api.md): `connect`, `scope` and `q` in Python and R
- [Dataset reference](docs/dataset.md): columns, tokenization and stopwords, entities, duplicates, example queries

## Contact

For customer service and technical support, visit [NewsBank Customer Service & Technical Support](https://www.newsbank.com/customer-service-technical-support).

---

<p align="center">
  <sub>&copy; NewsBank, inc. All rights reserved. See <a href="LICENSE">LICENSE</a>.</sub>
</p>
