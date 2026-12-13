"""Scoring the player's mechanism against several runs at once."""

import json
from pathlib import Path

import numpy as np
import pytest

from game.simulate import prepare_experiment, simulate
from kernel.engine import experiment_class
from kernel.engine.driver import run_true_experiment
from tests.test_puzzles_end_to_end import reactions_from_coefficients


def load(name: str) -> dict:
    return json.loads(Path(f"puzzles/{name}.json").read_text())


def mix(puzzle: dict, amounts: dict[str, float]) -> list[dict]:
    """Conditions: each named species in at its amount, reagents from 298.15 K."""
    return [
        {"name": name, "amount": amount, "temperature": 298.15}
        if name in puzzle["reagentPERs"]
        else {"name": name, "amount": amount}
        for name, amount in amounts.items()
    ]


def request(puzzle: dict, reactions: list, runs: list[dict]) -> dict:
    return {
        "jobID": "test-score-runs",
        "reactions": reactions,
        "temperature": runs[0]["temperature"],
        "conditions": runs[0]["conditions"],
        "runs": runs,
    }


# Br2 + H2 = 2 HBr in one step: fits the plain mix fairly well, but not a mix
# that starts with HBr, whose inhibition the one-step reaction cannot show.
ONE_STEP = [["Br2", "H2", "HBr", "HBr"]]


def bromine_runs(puzzle: dict) -> list[dict]:
    return [
        {
            "label": "Run 1",
            "temperature": 600.0,
            "conditions": mix(puzzle, {"Br2": 1, "H2": 1}),
        },
        {
            "label": "Run 2",
            "temperature": 600.0,
            "conditions": mix(puzzle, {"Br2": 1, "H2": 1, "HBr": 2}),
        },
    ]


def test_the_true_mechanism_scores_well_on_every_run():
    puzzle = load("Bromine")
    runs = bromine_runs(puzzle)
    result = simulate(
        request(puzzle, reactions_from_coefficients(puzzle), runs), puzzle, 200
    )
    assert [run["label"] for run in result["runs"]] == ["Run 1", "Run 2"]
    assert all(run["score"] > 99.0 for run in result["runs"])
    assert result["score"] == pytest.approx(
        np.mean([r["score"] for r in result["runs"]])
    )
    json.dumps(result)


def test_the_overall_score_is_the_mean_and_the_top_level_shows_the_worst_run():
    puzzle = load("Bromine")
    result = simulate(request(puzzle, ONE_STEP, bromine_runs(puzzle)), puzzle, 200)
    scores = [run["score"] for run in result["runs"]]
    assert result["score"] == pytest.approx(np.mean(scores))
    worst = result["runs"][int(np.argmin(scores))]
    assert result["true"] == worst["true"] and result["user"] == worst["user"]


def test_a_second_mix_exposes_a_mechanism_that_fits_each_mix_alone():
    puzzle = load("Bromine")
    # Without H + Br2 = HBr + Br, other steps can stand in for it in either mix
    # alone (fairly well), but no one set of rate constants does it in both:
    # fitting both mixes at once costs each of them points.
    reactions = [
        reaction
        for reaction in reactions_from_coefficients(puzzle)
        if reaction != ["Br2", "H", "Br", "HBr"]
    ]
    runs = bromine_runs(puzzle)
    alone = [simulate(request(puzzle, reactions, [run]), puzzle, 200) for run in runs]
    together = simulate(request(puzzle, reactions, runs), puzzle, 200)
    assert all(result["score"] > 85 for result in alone)
    for alone_result, run in zip(alone, together["runs"]):
        assert run["score"] < alone_result["score"] - 1
    assert together["score"] < min(result["score"] for result in alone)


def test_without_runs_the_page_mix_is_the_one_run():
    puzzle = load("Bromine")
    runs = bromine_runs(puzzle)
    data = request(puzzle, ONE_STEP, runs)
    del data["runs"]
    result = simulate(data, puzzle, 200)
    assert len(result["runs"]) == 1
    assert result["runs"][0]["label"] is None
    assert result["score"] == result["runs"][0]["score"]


def true_model(puzzle: dict, amounts: dict, temperature: float, reactions: list):
    """The player's model of a run, before fitting, and the run's seconds per unit."""
    from game.simulate import make_solution

    data = {
        "jobID": "test-joint-fit",
        "reactions": reactions,
        "conditions": mix(puzzle, amounts),
    }
    this_puzzle, condition, _ = prepare_experiment(data, puzzle, temperature)
    report: dict = {}
    true_data = run_true_experiment(
        "test-joint-fit", this_puzzle, condition, report=report
    )
    model = experiment_class.Experiment(
        make_solution(data, puzzle),
        temperature,
        input_time=true_data[0],
        rxn_profile=true_data[1:].T,
        stiff=True,
    )
    return model, report["seconds_per_time_unit"]


def test_a_run_counted_twice_fits_the_same_as_once():
    puzzle = load("Chlorine")
    reactions = reactions_from_coefficients(puzzle)
    amounts = {"Cl2": 1, "CH4": 1}
    one, _ = true_model(puzzle, amounts, 400.0, reactions)
    single = experiment_class.fit_from_plateau_jointly([one])
    a, _ = true_model(puzzle, amounts, 400.0, reactions)
    b, _ = true_model(puzzle, amounts, 400.0, reactions)
    double = experiment_class.fit_from_plateau_jointly([a, b])
    np.testing.assert_allclose(double, single, rtol=1e-6)


def test_the_known_keq_fit_works_in_seconds_across_runs():
    puzzle = load("Bromine")
    reactions = reactions_from_coefficients(puzzle)
    first, first_unit = true_model(puzzle, {"Br2": 1, "H2": 1}, 600.0, reactions)
    second, second_unit = true_model(
        puzzle, {"Br2": 1, "H2": 1, "HBr": 2}, 600.0, reactions
    )
    assert first_unit != pytest.approx(second_unit)
    from kernel.data import kinetics

    species = sorted(puzzle["coefficient_dict"], key=puzzle["coefficient_dict"].get)
    keq = kinetics.Kinetics.from_dict(
        puzzle["kinetics"], species
    ).equilibrium_constants(first.coefficient_array, 600.0)
    per_second = experiment_class.fit_with_known_Keq_jointly(
        [first, second], keq, time_scales=[first_unit, second_unit]
    )[:, 0]
    # Each run gets the shared constants in its own time units.
    np.testing.assert_allclose(first.reactant_rate_constants, per_second * first_unit)
    np.testing.assert_allclose(second.reactant_rate_constants, per_second * second_unit)
    # Fitted alone, each run finds about the same constants per second.
    alone = experiment_class.fit_with_known_Keq_jointly([first], keq, [first_unit])[
        :, 0
    ]
    big = per_second > per_second.max() * 1e-3
    np.testing.assert_allclose(alone[big], per_second[big], rtol=0.05)
