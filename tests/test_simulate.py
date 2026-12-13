import numpy as np

from game.simulate import make_reaction_mechanism_for_reagent


def test_make_reaction_mechanism_for_reagent_for_normal_case():
    # Setup minimal data and puzzle_definition to trigger a normal reaction_mechanism
    puzzle_definition = {
        "coefficient_array": [
            [1, -1, 0],  # A -> B
            [0, 1, -1],  # B -> C
        ],
        "energy_dict": {"A": 10.0, "B": 20.0, "C": 30.0},
        "coefficient_dict": {"A": 0, "B": 1, "C": 2},
        "reagentPERs": {"A": [True, False]},
    }
    reaction_mechanism = make_reaction_mechanism_for_reagent(
        [True, False],
        "job_id",
        puzzle_definition,
        "A",
        ["A", "B", "C"],
    )
    # Assert all fields using __dict__ and correct keys
    rm_dict = reaction_mechanism.__dict__
    # It will look like this:
    #   {'JSON_Encoder': <class 'kernel.data.molecular_species.mol_JSON_Encoder'>, 'number_of_reactions': 1,
    #   'number_of_species': 2, 'molecular_species_dict': {'A': {'name': 'A', 'energy': 10.0, 'atom_list': None},
    #   'B': {'name': 'B', 'energy': 20.0, 'atom_list': None}}, 'coefficient_dict': {'A': 0, 'B': 1},
    #   'coefficient_array': array([[ 1., -1.]]),
    #   'reactant_coefficient_array': array([[0., 1.]]),
    #   'product_coefficient_array': array([[1., 0.]])}
    assert rm_dict["number_of_reactions"] == 1
    assert rm_dict["number_of_species"] == 2  # A and B
    assert rm_dict["coefficient_dict"] == {"A": 0, "B": 1}
    assert list(rm_dict["molecular_species_dict"].keys()) == ["A", "B"]
    np.testing.assert_array_equal(rm_dict["coefficient_array"], np.array([[1, -1]]))
    # Check energies for each species
    assert rm_dict["molecular_species_dict"]["A"].energy == 10.0
    assert rm_dict["molecular_species_dict"]["B"].energy == 20.0


def test_simulate_returns_drawable_series():
    import json
    from pathlib import Path

    from game.simulate import simulate
    from tests.test_puzzles_end_to_end import reactions_from_coefficients

    puzzle = json.loads(Path("puzzles/Bromine.json").read_text())
    data = {
        "jobID": "test-simulate",
        "puzzle": "Bromine",
        "reactions": reactions_from_coefficients(puzzle),
        "temperature": puzzle.get("temperature", 298.15),
        "conditions": [
            {"name": reagent, "amount": 1.0, "temperature": 298.15}
            for reagent in puzzle["reagentPERs"]
        ],
    }
    result = simulate(data, puzzle, max_points=200)
    assert result["species"] == ["Br2", "Br", "HBr", "H2", "H"]
    n = len(result["time"])
    assert 100 <= n <= 400
    assert len(result["true"]) == len(result["user"]) == 5
    assert all(len(row) == n for row in result["true"] + result["user"])
    assert result["score"] > 99.0
    assert len(result["species_scores"]) == 5
    assert all(m > 99.0 for m in result["species_scores"] if m is not None)
    # Plain lists of floats, so the result can cross into JavaScript as JSON.
    json.dumps(result)


def test_read_number_accepts_numbers_and_numeric_strings():
    from game.simulate import read_number

    assert read_number(1, "x") == 1.0
    assert read_number("2.5e-3", "x") == 0.0025
    assert read_number(0, "x") == 0.0


def test_read_number_names_the_field_it_refuses():
    import pytest

    from game.simulate import read_number

    for bad in (None, "1e", "", float("nan"), float("inf"), -1, True, [1]):
        with pytest.raises(ValueError, match="The amount of A must be a number"):
            read_number(bad, "The amount of A")


def test_score_counts_a_trace_species_as_much_as_a_major_one():
    from game.simulate import score_user_answer

    time = [0.0, 1.0, 2.0]
    true = np.array([time, [1.0, 1.0, 1.0], [1e-9, 1e-9, 1e-9]])
    # The major species is exact; the trace species is entirely missing.
    user = np.array([time, [1.0, 1.0, 1.0], [0.0, 0.0, 0.0]])
    assert score_user_answer(true, user) == 50.0
    assert score_user_answer(true, true) == 100.0


def test_species_match_names_the_species_that_is_off():
    from game.simulate import species_match

    time = [0.0, 1.0, 2.0]
    true = np.array([time, [1.0, 1.0, 1.0], [0.5, 0.5, 0.5], [0.0, 0.0, 0.0]])
    user = np.array([time, [1.0, 1.0, 1.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    # Exact, entirely missing, and absent from the true run.
    assert species_match(true, user) == [100.0, 0.0, None]
