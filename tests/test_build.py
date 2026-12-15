import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load_build():
    spec = importlib.util.spec_from_file_location(
        "build", ROOT / "frontend" / "build.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_puzzle_has_a_title_for_players():
    catalog = load_build().puzzle_catalog()
    assert catalog
    for puzzle in catalog:
        assert puzzle["title"].strip()
        assert puzzle["title"] != puzzle["name"]
    titles = [puzzle["title"] for puzzle in catalog]
    assert len(set(titles)) == len(titles)


def test_a_puzzle_without_a_title_is_refused(tmp_path, monkeypatch):
    build = load_build()
    puzzle = json.loads((ROOT / "puzzles" / "Bromine.json").read_text())
    del puzzle["title"]
    (tmp_path / "puzzles").mkdir()
    (tmp_path / "puzzles" / "Bromine.json").write_text(json.dumps(puzzle))
    monkeypatch.setattr(build, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="title"):
        build.puzzle_catalog()


def test_scripts_and_stylesheets_load_by_their_contents(tmp_path):
    build = load_build()
    build.build(tmp_path / "site")
    play = (tmp_path / "site" / "play.html").read_text()
    imports = json.loads(
        play.split('<script type="importmap">')[1].split("</script>")[0]
    )["imports"]
    # Every module, the worker included, is in the import map with a version.
    modules = sorted((tmp_path / "site" / "static" / "js").glob("*.js"))
    for module in modules:
        key = f"./static/js/{module.name}"
        assert imports[key].startswith(f"{key}?v=")
    assert f'src="{imports["./static/js/play.js"][2:]}"' in play
    assert 'href="static/css/lab.css?v=' in play


def test_a_version_changes_only_with_the_contents(tmp_path):
    build = load_build()
    build.build(tmp_path / "a")
    build.build(tmp_path / "b")
    a, b = build.asset_urls(tmp_path / "a"), build.asset_urls(tmp_path / "b")
    # The zipped code is the same from build to build, so the worker's is too.
    assert a == b
    (tmp_path / "b" / "static" / "js" / "lamp.js").write_text("// changed\n")
    changed = build.asset_urls(tmp_path / "b")
    assert changed["static/js/lamp.js"] != a["static/js/lamp.js"]
    assert changed["static/js/play.js"] == a["static/js/play.js"]
