"""Build the static site into _site/ (or the folder given as the first argument).

The site needs no server: pages are rendered here once, puzzles are copied as
JSON, and the simulation code is zipped for the Pyodide worker to run in the
browser. Every URL in the output is relative, so the site works from any
folder, such as https://<user>.github.io/kinetective/.
"""

import hashlib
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


def fingerprint(*paths: Path) -> str:
    """A short hash of the files' contents, for a ?v= that changes when they do."""
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()[:10]


def asset_urls(out: Path) -> dict[str, str]:
    """
    Each script and stylesheet the pages load, by its path in the site, with a
    ?v= of its contents. Browsers keep GitHub Pages' files for ten minutes, so
    without it a page fresh after a deploy can load scripts from before it, and
    a new play.js calling an old lamp.js breaks the page. The worker's version
    also covers the zipped simulation code it fetches.
    """
    urls = {}
    for path in sorted((out / "static").rglob("*")):
        if path.suffix in (".js", ".css"):
            name = path.relative_to(out).as_posix()
            urls[name] = f"{name}?v={fingerprint(path)}"
    worker = out / "static" / "js" / "worker.js"
    urls["static/js/worker.js"] = (
        f"static/js/worker.js?v={fingerprint(worker, out / 'py' / 'ckwatson.zip')}"
    )
    return urls


def import_map(urls: dict[str, str]) -> str:
    """
    An import map that sends every module, however it is imported, to its
    versioned URL. Keys and values are relative to the page, like every URL here.
    """
    imports = {
        f"./{name}": f"./{url}" for name, url in urls.items() if name.endswith(".js")
    }
    # "<\/" keeps a "</script>" in a path from ending the script element.
    return json.dumps({"imports": imports}, indent=2).replace("</", "<\\/")


def render_pages(out: Path) -> None:
    env = Environment(
        loader=FileSystemLoader(FRONTEND / "templates"),
        autoescape=select_autoescape(),
        keep_trailing_newline=True,
    )
    urls = asset_urls(out)
    for page in ("index", "play"):
        html = env.get_template(f"{page}.html").render(
            page=page,
            versions=VERSIONS,
            catalog=puzzle_catalog(),
            asset=lambda name: urls[name],
            import_map=import_map(urls),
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
            # A fixed date, so the zip, and its version, only change with the code.
            info = zipfile.ZipInfo(name.as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            z.writestr(info, path.read_bytes(), zipfile.ZIP_DEFLATED)


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(FRONTEND / "static", out / "static")
    copy_puzzles(out)
    zip_simulation_code(out)
    # Last, so the pages can name each script and stylesheet by its contents.
    render_pages(out)
    # GitHub Pages would otherwise run Jekyll, which skips some files.
    (out / ".nojekyll").touch()


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site")
