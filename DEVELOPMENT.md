# Development instructions

## Pre-commit hooks

This repository uses [pre-commit hooks](https://pre-commit.com/). Run `pre-commit install` before you make your first commit locally.

## Testing

This project uses [`pytest`][pt] for the Python code and Node's built-in test runner for the front end. Run `just test` to run both and update the coverage badge image.

To try the site, run `just serve`. The first Plot downloads Pyodide, NumPy and SciPy (about 30 MB) from jsDelivr; the browser caches them after that.

## Upgrading Pyodide

The Pyodide version is `PYODIDE_VERSION` in `frontend/static/js/worker.js`. Pyodide's NumPy and SciPy versions are whatever that release ships, so after an upgrade, run a few puzzles in the browser and compare the scores with `uv run pytest`. Pyodide only runs in module workers, which is why the play page starts the worker with `{ type: 'module' }`.

[pt]: https://docs.pytest.org/en/stable/
