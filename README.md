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

> **Terms of Use.** Access to and use of the TDM Service are subject to NewsBank's TDM Researcher Terms and Conditions and [Terms of Use for Electronic Products](https://www.newsbank.com/terms-use-electronic-products). Researchers must affirmatively accept both sets of terms before obtaining an access token.

> **Read-only reference.** This repository is published for reading and cloning. It does not accept pull requests or issues. Use, modification and redistribution of the repository materials are subject to the [Repository License](LICENSE). Accessing the data requires an access token issued by NewsBank.

## Overview

The NewsBank Text and Data Mining (TDM) service gives researchers read-only, programmatic access to a large corpus of news articles, with tokenized text and named entities already extracted. This repository holds the starter notebooks, a demo, the Python and R client packages, and documentation for working with it.

No token yet? Try the **[demo](demo/README.md)**, which runs on invented data. Otherwise, start with **[Getting started](docs/getting-started.md)**, then read the **[dataset reference](docs/dataset.md)**.

## Repository layout
```
.
├── demo/             Demo notebook on invented data, no token needed
│   ├── README.md            How to run it, and where the demo data is
│   └── TDM_py_Demo.ipynb
├── docs/             Documentation and images
│   ├── getting-started.md   Access, setup and efficient querying
│   ├── api.md               connect / scope / q, shared by Python and R
│   ├── dataset.md           Columns, tokenization, stopwords, entities
│   ├── stopwords.txt        The stopword list applied to `tokenized`
│   └── images/              NewsBank logo
├── notebooks/        Starter notebooks
│   ├── TDM_py_Starter.ipynb
│   └── TDM_R_Starter.ipynb
├── src/              Client packages used by the notebooks
│   ├── python/              `newsbank-tdm` (pip-installable)
│   └── r/                   `newsbanktdm` (installable with remotes)
├── tools/            Script that generates the demo data
├── LICENSE
└── README.md
```

## Getting started

1. Accept NewsBank's TDM Researcher Terms and Conditions and [Terms of Use for Electronic Products](https://www.newsbank.com/terms-use-electronic-products) through the TDM Service and obtain an access token from NewsBank.
2. Open [`notebooks/TDM_py_Starter.ipynb`](notebooks/TDM_py_Starter.ipynb) (Python) or [`notebooks/TDM_R_Starter.ipynb`](notebooks/TDM_R_Starter.ipynb) (R) in Google Colab or Jupyter.
3. Run the first cell, enter your token, and query in accordance with the terms you accepted. Full steps are in [docs/getting-started.md](docs/getting-started.md).

Data endpoint: `https://tdm.newsbank.io/gold/tdm_gold_external/`

## Documentation

- TDM Researcher Terms and Conditions
- [Terms of Use for Electronic Products](https://www.newsbank.com/terms-use-electronic-products)
- [Repository License](LICENSE): terms for the code, notebooks, documentation and other NewsBank materials in this repository
- [Demo](demo/README.md): try the service on invented data, without a token
- [Getting started](docs/getting-started.md): access, setup, working efficiently, troubleshooting
- [API reference](docs/api.md): `connect`, `scope` and `q` in Python and R
- [Dataset reference](docs/dataset.md): columns, tokenization and stopwords, entities, duplicates, example queries

## License

The source code, sample notebooks, documentation and other NewsBank materials in this repository are provided under the accompanying [NewsBank Research: Text and Data Mining Service Repository License](LICENSE). These materials are intended to facilitate evaluation and authorized use of the NewsBank Research: Text and Data Mining Service.

Please review the [LICENSE](LICENSE) file for permitted uses, redistribution requirements, attribution requirements and applicable restrictions.

The Repository License does not grant access to or rights in NewsBank Content, TDM Datasets or the TDM Service. Access to and use of the TDM Service require separate authorization and acceptance of the applicable TDM Researcher Terms and Conditions and NewsBank's [Terms of Use for Electronic Products](https://www.newsbank.com/terms-use-electronic-products).

Third-party software and libraries remain subject to their respective license terms.

## Contact

For customer service and technical support, visit [NewsBank Customer Service & Technical Support](https://www.newsbank.com/customer-service-technical-support).

---

<p align="center">
  <sub>&copy; NewsBank, inc. All rights reserved. See <a href="LICENSE">LICENSE</a>.</sub>
</p>
