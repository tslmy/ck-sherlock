"""Check the published-kinetics path of the engine against Cantera.

Cantera does not run in Pyodide, so the game evaluates the rates itself
(kernel/data/kinetics.py). This test builds the same mechanism in Cantera from
the puzzle file and checks the equilibrium constants and the true curves.
"""

import json
import logging
import re
from pathlib import Path

import numpy as np
import pytest

from game.simulate import simulate
from kernel.data.kinetics import Kinetics, reference_concentration
from tests.test_puzzles_end_to_end import reactions_from_coefficients

ct = pytest.importorskip("cantera")

PUZZLES_DIR = Path(__file__).resolve().parent.parent / "puzzles"
KINETIC_PUZZLES = sorted(
    p.stem
    for p in PUZZLES_DIR.glob("*.json")
    if "kinetics" in json.loads(p.read_text())
)


def formula(name: str) -> dict[str, int]:
    """Atoms in a species name such as "HBr" or "C2H6"."""
    atoms: dict[str, int] = {}
    for element, count in re.findall(r"([A-Z][a-z]?)(\d*)", name):
        atoms[element] = atoms.get(element, 0) + int(count or 1)
    return atoms


def cantera_solution(puzzle: dict):
    """The puzzle's mechanism as a Cantera Solution, at constant volume."""
    species = sorted(puzzle["coefficient_dict"], key=puzzle["coefficient_dict"].get)
    kinetics = puzzle["kinetics"]

    def side(names_and_counts):
        return " + ".join(
            f"{int(count)} {name}" if count != 1 else name
            for name, count in names_and_counts
        )

    reactions = []
    for row, channels in zip(puzzle["coefficient_array"], kinetics["reactions"]):
        reactants = [(n, -c) for n, c in zip(species, row) if c < 0]
        products = [(n, c) for n, c in zip(species, row) if c > 0]
        for channel in channels:
            third_body = " + M" if channel.get("type") == "three-body" else ""
            reactions.append(
                {
                    **channel,
                    "equation": f"{side(reactants)}{third_body} <=> "
                    f"{side(products)}{third_body}",
                    "duplicate": len(channels) > 1,
                }
            )
    compositions = {name: formula(name) for name in species}
    phase = {
        "units": {"length": "cm", "quantity": "mol", "activation-energy": "J/mol"},
        "phases": [
            {
                "name": "gas",
                "thermo": "ideal-gas",
                "elements": sorted({e for c in compositions.values() for e in c}),
                "species": species,
                "kinetics": "gas",
                "state": {"T": 300.0, "P": 1.0e5},
            }
        ],
        "species": [
            {
                "name": name,
                "composition": compositions[name],
                "thermo": {
                    "model": "constant-cp",
                    "T0": 298.15,
                    "h0": kinetics["thermo"][name]["h0"],
                    "s0": kinetics["thermo"][name]["s0"],
                    "cp0": 0.0,
                    "reference-pressure": 1.0e5,
                },
            }
            for name in species
        ],
        "reactions": reactions,
    }
    return ct.Solution(yaml=json.dumps(phase)), species


@pytest.mark.parametrize("puzzle_name", KINETIC_PUZZLES)
@pytest.mark.parametrize("temperature", [500.0, 600.0, 800.0])
def test_equilibrium_constants_match_cantera(puzzle_name, temperature):
    puzzle = json.loads((PUZZLES_DIR / f"{puzzle_name}.json").read_text())
    gas, species = cantera_solution(puzzle)
    gas.TP = temperature, 1.0e5
    coefficients = np.array(puzzle["coefficient_array"], dtype=float)
    ours = Kinetics.from_dict(puzzle["kinetics"], species).equilibrium_constants(
        coefficients, temperature
    )
    # Cantera's Kc is in kmol/m³ units; ours is in units of 1 bar.
    c0 = reference_concentration(temperature) * 1.0e3  # mol/cm³ -> kmol/m³
    owners = [
        row
        for row, channels in enumerate(puzzle["kinetics"]["reactions"])
        for _ in channels
    ]
    theirs = gas.equilibrium_constants / c0 ** coefficients.sum(axis=1)[owners]
    np.testing.assert_allclose(ours[owners], theirs, rtol=1e-6)


@pytest.mark.parametrize("puzzle_name", KINETIC_PUZZLES)
@pytest.mark.parametrize("temperature", [550.0, 600.0, 700.0])
def test_true_curves_match_cantera(puzzle_name, temperature):
    logging.disable(logging.CRITICAL)
    puzzle = json.loads((PUZZLES_DIR / f"{puzzle_name}.json").read_text())
    gas, species = cantera_solution(puzzle)
    data = {
        "jobID": "cantera",
        "reactions": reactions_from_coefficients(puzzle),
        "temperature": temperature,
        "conditions": [
            # Fridge at the reaction temperature, so pre-equilibration matches too.
            {"name": reagent, "amount": 1.0, "temperature": temperature}
            for reagent in puzzle["reagentPERs"]
        ],
    }
    result = simulate(data, puzzle)
    assert result["time_unit"] == "s"
    times = np.array(result["time"])
    ours = np.array(result["true"])

    # The same start (after pre-equilibration), in bar, at constant volume.
    start = ours[:, 0]
    gas.TPX = temperature, start.sum() * 1.0e5, dict(zip(species, start))
    reactor = ct.IdealGasReactor(gas, energy="off")
    network = ct.ReactorNet([reactor])
    network.rtol, network.atol = 1e-9, 1e-30
    theirs = []
    for t in times:
        network.advance(t)
        concentrations = reactor.phase.concentrations  # kmol/m³
        theirs.append(concentrations / (reference_concentration(temperature) * 1e3))
    theirs = np.array(theirs).T

    for i, name in enumerate(species):
        scale = max(np.abs(theirs[i]).max(), 1e-300)
        assert np.abs(ours[i] - theirs[i]).max() / scale < 1e-3, name
