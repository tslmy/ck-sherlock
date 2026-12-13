# Build the static site into _site/.
build:
    uv run python frontend/build.py

# Build, then serve the site at http://localhost:8000/.
serve: build
    uv run python -m http.server 8000 --directory _site

test:
    uv run pytest --cov=game/ --cov=kernel/engine/
    uv run coverage-badge -f -o coverage.svg
    node --test frontend/tests/*.mjs
