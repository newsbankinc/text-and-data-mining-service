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

> **Internal repository.** Contents are proprietary to NewsBank, inc. and are not for external distribution.

## Overview

<!-- TODO: 2-3 sentences on what the service does and who it is for. -->

This repository holds the Text and Data Mining Service: notebooks, supporting code and documentation that let researchers analyze NewsBank content at scale.

## Repository layout

```
.
├── docs/             Documentation and images
│   └── images/       Branding and diagram assets
├── notebooks/        Jupyter notebooks (examples and walkthroughs)
├── src/              Reusable library code used by the notebooks
└── README.md
```

<!-- TODO: adjust once the structure is settled. -->

## Getting started

```bash
git clone https://github.com/newsbankinc/text-and-data-mining-service.git
cd text-and-data-mining-service
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # TODO: add requirements.txt
jupyter lab
```

## Documentation

<!-- TODO: link to API docs, data dictionaries, access requests, etc. -->

## Contributing

1. Create a branch from `main`.
2. Keep notebook outputs cleared before committing.
3. Open a pull request for review.

## Contact

<!-- TODO: owning team / support contact. -->

---

<p align="center">
  <sub>&copy; NewsBank, inc. All rights reserved.</sub>
</p>
