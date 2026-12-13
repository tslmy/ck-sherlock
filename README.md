# <img width="20" alt="logo" src="frontend/static/favicon/favicon-96x96.png" /> CKWatson
[![JavaScript Style Guide](https://img.shields.io/badge/code_style-standard-brightgreen.svg)](https://standardjs.com)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)](https://github.com/pre-commit/pre-commit)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
![Coverage Status](coverage.svg)
![License](https://img.shields.io/github/license/ckwatson/ckwatson)

CKWatson is an educational game about [chemical kinetics][ck]. The game is organized in "puzzles". Each puzzle starts off with a few reactants.
Within a given set of all substances possibly present, the player's goal is to figure out all [elementary reactions][er] involved with the chemical process when the reactants are mixed together.

> Elementary [reactions], my dear Watson!

<img width="1000" alt="image" src="https://github.com/user-attachments/assets/35aef8ab-2a1e-4661-8677-9112d2142b6f" />

[ck]: https://chem.libretexts.org/Bookshelves/General_Chemistry/Map%3A_Chemistry_-_The_Central_Science_(Brown_et_al.)/14%3A_Chemical_Kinetics
[er]: https://chem.libretexts.org/Bookshelves/Physical_and_Theoretical_Chemistry_Textbook_Maps/Supplemental_Modules_(Physical_and_Theoretical_Chemistry)/Kinetics/03%3A_Rate_Laws/3.02%3A_Reaction_Mechanisms/3.2.01%3A_Elementary_Reactions

([play it](https://tslmy.github.io/ckwatson/))

## Running it

CKWatson is a static site: the simulation runs in your browser, in [Pyodide](https://pyodide.org/) (Python compiled to WebAssembly), so there is no server to run.

You need [`uv`](https://docs.astral.sh/uv/), and [`just`](https://github.com/casey/just) for convenience (`brew install just uv` on macOS). Then:

```shell
git clone https://github.com/ckwatson/ckwatson.git
cd ckwatson
just serve
```

and open http://localhost:8000/. `just build` only writes the site to `_site/`, which any static host can serve from any path.

## Deployment

Every push to `main` deploys the site to GitHub Pages (`.github/workflows/pages.yml`). Turn it on once under Settings > Pages, with GitHub Actions as the source.

## Architecture

- `kernel/` does the chemistry: it integrates the rate equations with NumPy and SciPy.
- `game/` turns a player's answer into kernel objects, runs the true and the proposed mechanism, and scores the answer. `game/browser.py` is what the browser calls.
- `puzzles/` holds one JSON file per puzzle (see `puzzles/README.md`).
- `frontend/` is the site: Jinja templates, JavaScript and `build.py`, which renders the pages and zips `kernel/`, `game/` and `tabulate` for the browser.

When a player clicks Plot, the page hands the request to a Web Worker (`frontend/static/js/worker.js`). The worker loads Pyodide, NumPy and SciPy from jsDelivr the first time, runs `game.browser.run()`, and posts each log line to the Messages view as it goes. The result comes back as plain numbers, drawn with [uPlot](https://github.com/leeoniya/uPlot). The pages use [Bootstrap 5](https://getbootstrap.com/docs/5.3/getting-started/introduction/) and jQuery.

The create page checks a new puzzle in the browser and downloads it as JSON; publishing it is a pull request that adds the file to `puzzles/`.
