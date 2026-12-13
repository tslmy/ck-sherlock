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
        "temperature": 298.15,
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
