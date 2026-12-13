"""The experiment bench: runs of the true mechanism with any species."""

import json
from pathlib import Path

import pytest

from game.simulate import prepare_experiment


def bromine() -> dict:
    return json.loads(Path("puzzles/Bromine.json").read_text())


def request(conditions: list[dict], temperature: float = 600.0) -> dict:
    return {"jobID": "test-bench", "temperature": temperature, "conditions": conditions}


def reagents(amount: float = 1.0) -> list[dict]:
    return [
        {"name": "Br2", "amount": amount, "temperature": 298.15},
        {"name": "H2", "amount": amount, "temperature": 298.15},
    ]


def test_a_species_that_is_not_a_reagent_is_added_to_the_mix():
    conditions = reagents() + [{"name": "HBr", "amount": 0.5}]
    _, condition, _ = prepare_experiment(request(conditions), bromine(), 600.0)
    assert condition.reagent_concentrations == {"Br2": 1.0, "H2": 1.0}
    assert condition.added_concentrations == {"HBr": 0.5}


def test_a_reagent_left_out_goes_in_at_zero():
    conditions = [{"name": "Br2", "amount": 1.0, "temperature": 298.15}]
    _, condition, _ = prepare_experiment(request(conditions), bromine(), 600.0)
    assert condition.reagent_concentrations == {"Br2": 1.0, "H2": 0.0}
    assert condition.added_concentrations == {}


def test_an_unknown_species_is_refused():
    with pytest.raises(ValueError, match="no species called Cl2"):
        prepare_experiment(
            request(reagents() + [{"name": "Cl2", "amount": 1.0}]), bromine(), 600.0
        )
