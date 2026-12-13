# Development instructions

## Pre-commit hooks

This repository uses [pre-commit hooks](https://pre-commit.com/). Run `pre-commit install` before you make your first commit locally.

## Testing

This project uses [`pytest`][pt] for the Python code and Node's built-in test runner for the front end. Run `just test` to run both and update the coverage badge image.

To try the site, run `just serve`. The first Plot downloads Pyodide, NumPy and SciPy (about 30 MB) from jsDelivr; the browser caches them after that.

## Upgrading Pyodide

The Pyodide version is `PYODIDE_VERSION` in `frontend/static/js/worker.js`. Pyodide's NumPy and SciPy versions are whatever that release ships, so after an upgrade, run a few puzzles in the browser and compare the scores with `uv run pytest`. Pyodide only runs in module workers, which is why the play page starts the worker with `{ type: 'module' }`.

## Puzzle creation

The create page builds the puzzle file in the browser and nothing is saved on a server. `frontend/static/js/puzzle.js` holds the checks, with tests in `frontend/tests/`:

1. The puzzle name must match `^[\w\- ]{1,80}$`, since it becomes the file name.
2. At most 50 species and 50 reactions.
3. Species names are unique and match `^\w+$`; energies are finite numbers.
4. Each reaction has four slots (two reactants, two products; blanks allowed), at least one reactant and one product, and only known species.
5. At least one reagent, and each reagent has one pre-equilibration choice per reaction.

[pt]: https://docs.pytest.org/en/stable/
