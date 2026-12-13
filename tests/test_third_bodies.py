"""A player's step takes on the published third bodies of the true step it names."""

import json
from pathlib import Path

import numpy as np
import pytest

from kernel.data.kinetics import Kinetics, third_body_factors

BROMINE = json.loads(Path("puzzles/Bromine.json").read_text())
SPECIES = sorted(BROMINE["coefficient_dict"], key=BROMINE["coefficient_dict"].get)


def test_a_true_step_takes_on_its_third_bodies():
    kinetics = Kinetics.from_dict(BROMINE["kinetics"], SPECIES)
    rows = np.array(BROMINE["coefficient_array"], dtype=float)
    # Br + Br (+ M) = Br2 and Br + H2 = HBr + H, written the other way round.
    factors = third_body_factors(kinetics, rows, -rows[[0, 1]], 600.0)
    only_br2 = np.eye(len(SPECIES))[SPECIES.index("Br2")]
    only_h2 = np.eye(len(SPECIES))[SPECIES.index("H2")]
    # Bromine's Br + Br + M has one channel for Br2 as M and one for the rest;
    # each channel's [M] is 1 here, so the shares add up to 1.
    assert factors(only_br2)[0] + factors(only_h2)[0] == pytest.approx(1.0)
    # Br + Br + M is far likelier with Br2 as M than with H2 as M.
    assert factors(only_br2)[0] > 2 * factors(only_h2)[0]
    # Br + H2 has no third body.
    assert factors(only_br2)[1] == 1.0


def test_steps_without_third_bodies_need_no_factors():
    kinetics = Kinetics.from_dict(BROMINE["kinetics"], SPECIES)
    rows = np.array(BROMINE["coefficient_array"], dtype=float)
    assert third_body_factors(kinetics, rows, rows[[1, 2]], 600.0) is None
