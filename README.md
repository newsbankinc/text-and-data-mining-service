<p align="center">
  <img src="docs/images/newsbank-logo.png" alt="NewsBank, inc." width="480">
</p>

<h1 align="center">Text and Data Mining Service</h1>

<p align="center">
  Notebooks and tooling for text and data mining (TDM) of NewsBank content.
</p>

<p align="center">
  <img alt="Visibility: private" src="https://img.shields.io/badge/visibility-private-lightgrey">
  <img alt="Status: in development" src="https://img.shields.io/badge/status-in%20development-0060AA">
  <img alt="Internal use" src="https://img.shields.io/badge/NewsBank-internal-000000">
</p>

---

> **Terms of Use.** Use of the TDM service is subject to the NewsBank [Terms of Use](https://www.newsbank.com/terms-use-electronic-products).

> **Internal repository.** Contents are proprietary to NewsBank, inc. and are not for external distribution.

## Overview

The NewsBank Text and Data Mining (TDM) service gives researchers read-only, programmatic access to a large corpus of news articles, with tokenized text and named entities already extracted. This repository holds the starter notebooks and documentation for working with it.

Start with **[Getting started](docs/getting-started.md)**, then read the **[dataset reference](docs/dataset.md)**.

## Repository layout

```
.
├── docs/             Documentation and images
│   ├── getting-started.md   Access, setup and efficient querying
│   ├── dataset.md           Columns, tokenization, stopwords, entities
│   ├── stopwords.txt        The stopword list applied to `tokenized`
│   └── images/              Branding and diagram assets
├── notebooks/        Starter notebooks
│   ├── TDM_py_Starter.ipynb
│   └── TDM_R_Starter.ipynb
├── src/              Reusable library code used by the notebooks
└── README.md
```

## Getting started

1. Get an access token from NewsBank.
2. Open [`notebooks/TDM_py_Starter.ipynb`](notebooks/TDM_py_Starter.ipynb) (Python) or [`notebooks/TDM_R_Starter.ipynb`](notebooks/TDM_R_Starter.ipynb) (R) in Google Colab or Jupyter.
3. Run the first cell, enter your token, and query. By connecting you accept the [Terms of Use](https://www.newsbank.com/terms-use-electronic-products). Full steps are in [docs/getting-started.md](docs/getting-started.md).

Data endpoint: `https://tdm.newsbank.io/gold/tdm_gold_external/`

## Documentation

- [Terms of Use](https://www.newsbank.com/terms-use-electronic-products)
- [Getting started](docs/getting-started.md): access, setup, working efficiently, troubleshooting
- [Dataset reference](docs/dataset.md): columns, tokenization and stopwords, entities, duplicates, example queries

## Contributing

1. Create a branch from `main`.
2. Keep notebook outputs cleared and never commit a token (notebooks read it at runtime).
3. Open a pull request for review.

## Contact

<!-- TODO: owning team / support contact. -->

---

<p align="center">
  <sub>&copy; NewsBank, inc. All rights reserved.</sub>
</p>
