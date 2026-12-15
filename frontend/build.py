"""Build the static site into _site/ (or the folder given as the first argument).

The site needs no server: pages are rendered here once, puzzles are copied as
JSON, and the simulation code is zipped for the Pyodide worker to run in the
browser. Every URL in the output is relative, so the site works from any
folder, such as https://<user>.github.io/kinetective/.
"""

import json
import shutil
import sys
import zipfile
from pathlib import Path

import tabulate
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"

# Front-end libraries, loaded from jsDelivr. Pyodide's version is in worker.js.
VERSIONS = {
    "bootstrap": "5.3.9",
    "jquery": "3.8.0",
    "sortablejs": "1.15.7",
    "cheet": "0.3.3",
    "uplot": "1.6.32",
    "driverjs": "1.14.0",
    "caslon": "5.3.1",
    "confetti": "1.9.4",
    # Fonts of the lab on the play page, from Fontsource (all SIL Open Font License).
    "atkinson": "5.3.1",
    "jetbrains": "5.3.1",
    "caveat": "5.3.1",
    "courier": "5.3.1",
}


def puzzle_names() -> list[str]:
    return sorted(p.stem for p in (ROOT / "puzzles").glob("*.json"))


DIFFICULTIES = ("Tutorial", "Starter", "Medium", "Hard")


def puzzle_catalog() -> list[dict]:
    """Each puzzle's name, title, difficulty, overall reaction, size and par, easiest first."""
    catalog = []
    for name in puzzle_names():
        puzzle = json.loads((ROOT / "puzzles" / f"{name}.json").read_text())
        if puzzle.get("difficulty") not in DIFFICULTIES:
            raise ValueError(f"{name}: difficulty must be one of {DIFFICULTIES}")
        par = puzzle.get("par")
        if not isinstance(par, int) or isinstance(par, bool) or par < 1:
            raise ValueError(f"{name}: par must be a whole number of plots, 1 or more")
        title = puzzle.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(
                f"{name}: title must be the puzzle's name as players see it"
            )
        catalog.append(
            {
                "name": name,
                "title": title,
                "difficulty": puzzle["difficulty"],
                "overall": puzzle["overall"],
                "species": len(puzzle["coefficient_dict"]),
                "steps": len(puzzle["coefficient_array"]),
                "par": par,
            }
        )
    return sorted(
        catalog, key=lambda p: (DIFFICULTIES.index(p["difficulty"]), p["name"])
    )


def render_pages(out: Path) -> None:
    env = Environment(
        loader=FileSystemLoader(FRONTEND / "templates"),
        autoescape=select_autoescape(),
        keep_trailing_newline=True,
    )
    for page in ("index", "play"):
        html = env.get_template(f"{page}.html").render(
            page=page, versions=VERSIONS, catalog=puzzle_catalog()
        )
        (out / f"{page}.html").write_text(html)


def copy_puzzles(out: Path) -> None:
    (out / "puzzles").mkdir()
    for name in puzzle_names():
        puzzle = json.loads((ROOT / "puzzles" / f"{name}.json").read_text())
        (out / "puzzles" / f"{name}.json").write_text(json.dumps(puzzle))


def zip_simulation_code(out: Path) -> None:
    """Zip what the worker imports: kernel/ (without tests), game/ and tabulate."""
    (out / "py").mkdir()
    tabulate_dir = Path(tabulate.__file__).parent
    sources = [
        (path, path.relative_to(ROOT))
        for folder in ("kernel", "game")
        for path in (ROOT / folder).rglob("*.py")
        if "tests" not in path.relative_to(ROOT).parts
    ] + [
        (path, Path("tabulate") / path.relative_to(tabulate_dir))
        for path in tabulate_dir.rglob("*.py")
    ]
    with zipfile.ZipFile(out / "py" / "ckwatson.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for path, name in sorted(sources, key=lambda pair: str(pair[1])):
            z.write(path, name.as_posix())


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(FRONTEND / "static", out / "static")
    render_pages(out)
    copy_puzzles(out)
    zip_simulation_code(out)
    # GitHub Pages would otherwise run Jekyll, which skips some files.
    (out / ".nojekyll").touch()


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site")
