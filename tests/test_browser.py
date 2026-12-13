import json
import logging
from pathlib import Path

import pytest

from game.browser import run
from tests.test_puzzles_end_to_end import reactions_from_coefficients


def make_request(puzzle: dict, job_id: str) -> dict:
    return {
        "jobID": job_id,
        "reactions": reactions_from_coefficients(puzzle),
        "temperature": puzzle.get("temperature", 298.15),
        "conditions": [
            {"name": reagent, "amount": 1.0, "temperature": 298.15}
            for reagent in puzzle["reagentPERs"]
        ],
    }


def test_run_returns_json_and_streams_the_log():
    puzzle_json = Path("puzzles/Bromine.json").read_text()
    request = make_request(json.loads(puzzle_json), "test-browser-run")
    lines: list[str] = []
    result = json.loads(run(json.dumps(request), puzzle_json, lines.append))
    assert result["score"] > 99.0
    assert any("Simulating" in line for line in lines)
    assert all(line.endswith("\n") for line in lines)
    # The handler is gone afterwards, so a later job does not reuse it.
    assert not logging.getLogger("test-browser-run").handlers


def test_run_logs_the_traceback_and_raises():
    puzzle = json.loads(Path("puzzles/Bromine.json").read_text())
    request = make_request(puzzle, "test-browser-error")
    del puzzle["energy_dict"]
    lines: list[str] = []
    with pytest.raises(KeyError):
        run(json.dumps(request), json.dumps(puzzle), lines.append)
    assert "Traceback" in lines[-1]


@pytest.mark.parametrize("field", ["amount", "temperature"])
@pytest.mark.parametrize("bad", [None, "1e", "", -1.0])
def test_run_refuses_an_unreadable_reagent_number(field, bad):
    # The page sent null for "1e" typed on an iPad, which used to fail in odeint
    # with "Cannot cast array data from dtype('O') to dtype('float64')".
    puzzle_json = Path("puzzles/Bromine.json").read_text()
    request = make_request(json.loads(puzzle_json), "test-browser-bad-number")
    request["conditions"][0][field] = bad
    name = request["conditions"][0]["name"]
    with pytest.raises(ValueError, match=f"of {name} must be a number"):
        run(json.dumps(request), puzzle_json, lambda _: None)


def test_run_refuses_an_unreadable_reaction_temperature():
    puzzle_json = Path("puzzles/Bromine.json").read_text()
    request = make_request(json.loads(puzzle_json), "test-browser-bad-temperature")
    request["temperature"] = None
    with pytest.raises(ValueError, match="reaction temperature must be a number"):
        run(json.dumps(request), puzzle_json, lambda _: None)
