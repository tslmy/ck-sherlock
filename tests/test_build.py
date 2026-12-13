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
