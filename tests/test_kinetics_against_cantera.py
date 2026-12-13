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
from kernel.data.kinetics import Kinetics, make_rate_function, reference_concentration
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


def cantera_thermo(entry: dict) -> dict:
    """A species' thermo in Cantera's form: NASA7 as given, else constant cp."""
    if entry.get("model") == "NASA7":
        return {**entry, "reference-pressure": 1.0e5}
    return {
        "model": "constant-cp",
        "T0": 298.15,
        "h0": entry["h0"],
        "s0": entry["s0"],
        "cp0": 0.0,
        "reference-pressure": 1.0e5,
    }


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
            third_body = {"three-body": " + M", "falloff": " (+M)"}.get(
                channel.get("type"), ""
            )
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
                "thermo": cantera_thermo(kinetics["thermo"][name]),
            }
            for name in species
        ],
        "reactions": reactions,
    }
    return ct.Solution(yaml=json.dumps(phase)), species


def puzzle_temperature(puzzle: dict, factor: float) -> float:
    """A temperature near the one the puzzle starts at."""
    return factor * puzzle.get("temperature", 600.0)


@pytest.mark.parametrize("puzzle_name", KINETIC_PUZZLES)
@pytest.mark.parametrize("factor", [0.85, 1.0, 1.3])
def test_equilibrium_constants_match_cantera(puzzle_name, factor):
    puzzle = json.loads((PUZZLES_DIR / f"{puzzle_name}.json").read_text())
    temperature = puzzle_temperature(puzzle, factor)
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
@pytest.mark.parametrize("factor", [0.9, 1.0, 1.15])
def test_true_curves_match_cantera(puzzle_name, factor):
    logging.disable(logging.CRITICAL)
    puzzle = json.loads((PUZZLES_DIR / f"{puzzle_name}.json").read_text())
    temperature = puzzle_temperature(puzzle, factor)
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


def test_falloff_and_nasa7_match_cantera():
    """Troe falloff rates and NASA7 thermo, on GRI-Mech 3.0's 2 CH3 (+M) <=> C2H6."""
    gri = ct.Solution("gri30.yaml")
    reaction = next(
        r for r in gri.reactions() if r.equation == "2 CH3 (+M) <=> C2H6 (+M)"
    )
    data = reaction.input_data
    # Cantera reports SI units; the puzzle format uses cm, mol and J/mol.
    to_cm = {"high-P-rate-constant": 1.0e3, "low-P-rate-constant": 1.0e6}
    species = ["CH3", "C2H6", "CH4", "H2"]
    channel = {
        "type": "falloff",
        **{
            key: {
                "A": data[key]["A"] * factor,
                "b": data[key]["b"],
                "Ea": data[key]["Ea"] / 1.0e3,
            }
            for key, factor in to_cm.items()
        },
        "Troe": data["Troe"],
        "efficiencies": {
            name: value
            for name, value in data["efficiencies"].items()
            if name in species
        },
    }
    thermo = {name: gri.species(name).input_data["thermo"] for name in species}
    puzzle = {
        "coefficient_dict": {name: i for i, name in enumerate(species)},
        "coefficient_array": [[-2.0, 1.0, 0.0, 0.0]],
        "kinetics": {"thermo": thermo, "reactions": [[channel]]},
    }
    gas, _ = cantera_solution(puzzle)
    kinetics = Kinetics.from_dict(puzzle["kinetics"], species)
    coefficients = np.array(puzzle["coefficient_array"])
    reactants = np.maximum(-coefficients, 0.0)
    products = np.maximum(coefficients, 0.0)
    for temperature in [600.0, 900.0, 1200.0]:
        for mixture in [[0.0, 0.0, 1.0, 0.0], [0.01, 0.1, 0.0, 0.01], [0, 0, 0, 30.0]]:
            gas.TPX = temperature, sum(mixture) * 1.0e5, dict(zip(species, mixture))
            channels = kinetics.channels(reactants, temperature, 1.0)
            keq = kinetics.equilibrium_constants(coefficients, temperature)
            rate = make_rate_function(coefficients, reactants, products, channels, keq)(
                np.array(mixture, dtype=float)
            )
            # Cantera's net rate in kmol/m³/s; ours in bar/s.
            c0 = reference_concentration(temperature) * 1.0e3
            np.testing.assert_allclose(rate, gas.net_rates_of_progress / c0, rtol=1e-6)
