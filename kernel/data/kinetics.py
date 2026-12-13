#
# kinetics.py
#
"""
Published rate constants for a puzzle's true mechanism.

A puzzle may carry a `kinetics` block. Then the true model no longer derives its
rate constants from rescaled species energies: each reaction gets modified
Arrhenius parameters from the literature, and the reverse rate follows from real
thermochemistry, so every equilibrium constant is the real one.

The block borrows Cantera's YAML field names, so a mechanism can be copied from
a Cantera or CHEMKIN file and checked against Cantera (see
tests/test_kinetics_against_cantera.py). Cantera itself does not run in Pyodide,
which is why this module evaluates the rates.

    "kinetics": {
        "source": "...",
        "thermo": {"H": {"h0": 217999, "s0": 114.716}, ...},
        "reactions": [
            [{"type": "three-body", "rate-constant": {"A": 1.5e14, "b": 0, "Ea": -7118},
              "efficiencies": {"Br2": 0}}],
            ...
        ]
    }

Units: `A` in cm, mol and s; `Ea` in J/mol; `h0` (ΔfH°) in J/mol and `s0` (S°)
in J/(mol·K), both at 298.15 K and 1 bar. Heat capacities are taken as zero
change per reaction (Cantera's "constant-cp" model with cp0 = 0), so
ΔG°(T) = ΔH° − TΔS°.

`reactions` has one entry per row of `coefficient_array`, in the row's forward
direction (species with negative coefficients react). Each entry is a list of
Cantera reactions whose rates add up, which is how a mechanism writes one
reaction twice with different third bodies. A "three-body" reaction is
multiplied by [M], the sum of all concentrations weighted by `efficiencies`
(`default-efficiency`, normally 1, for a species not listed).

In the game, an amount of 1 means a partial pressure of 1 bar at the reaction
temperature. With that unit the concentration equilibrium constant is simply Kp.

A block may also list steps that light drives, which Cantera has no format for:

        "light": [{"splits": "Br2", "into": ["Br", "Br"], "rate": 0.01}]

While the bench's gas lamp is lit, each such step splits its species at `rate`
per second, in that direction only: light pushes a mixture away from thermal
equilibrium rather than towards it. The rate is the lamp's brightness, ours to
choose, not a published number. The step's reverse still runs thermally through
the reaction rows above.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.constants import R
from scipy.integrate import solve_ivp

STANDARD_PRESSURE = 1.0e5  # Pa
CM3_PER_M3 = 1.0e6


def reference_concentration(temperature: float) -> float:
    """Concentration in mol/cm³ of an ideal gas at 1 bar: one game unit."""
    return STANDARD_PRESSURE / (R * temperature) / CM3_PER_M3


@dataclass
class Light:
    """
    Steps driven by the gas lamp: each splits one species at a fixed rate.

    `split` holds the index of the species each step splits, `change` how one such
    step changes every species (one row per step), and `rates` the rates per second.
    """

    split: np.ndarray
    change: np.ndarray
    rates: np.ndarray

    @classmethod
    def from_list(cls, entries: list[dict], species: list[str]) -> "Light":
        change = np.zeros((len(entries), len(species)))
        for row, entry in enumerate(entries):
            for name in [entry["splits"], *entry["into"]]:
                if name not in species:
                    raise ValueError(f"A light-driven step names {name!r}, which is not a species.")
            change[row, species.index(entry["splits"])] -= 1.0
            for name in entry["into"]:
                change[row, species.index(name)] += 1.0
            if not float(entry["rate"]) > 0:
                raise ValueError("A light-driven step needs a rate above 0.")
        return cls(
            np.array([species.index(e["splits"]) for e in entries], dtype=int),
            change,
            np.array([float(e["rate"]) for e in entries]),
        )

    def matching(self, coefficient_array: np.ndarray) -> "Light | None":
        """
        The light-driven steps that appear among these rows, written either way
        round: a player's step is lit only if they named it. None if there are none.
        """
        rows = np.asarray(coefficient_array, dtype=float)
        keep = [
            i
            for i, change in enumerate(self.change)
            if any(np.array_equal(change, r) or np.array_equal(change, -r) for r in rows)
        ]
        if not keep:
            return None
        return Light(self.split[keep], self.change[keep], self.rates[keep])

    def events(self, conc: np.ndarray, time_unit: float = 1.0) -> np.ndarray:
        """How often each light-driven step happens, per `time_unit` seconds."""
        return time_unit * self.rates * np.maximum(np.asarray(conc)[..., self.split], 0.0)

    def rate_of_change(self, conc: np.ndarray, time_unit: float = 1.0) -> np.ndarray:
        """d[species]/dt from light alone, per `time_unit` seconds."""
        return self.events(conc, time_unit) @ self.change

    def flow(self, conc: np.ndarray, time_unit: float = 1.0) -> np.ndarray:
        """How much light moves through each species, whichever way."""
        return self.events(conc, time_unit) @ np.abs(self.change)


@dataclass
class Kinetics:
    species: list[str]
    thermo: dict[str, tuple[float, float]]
    reactions: list[list[dict]]
    source: str = ""
    # The light-driven steps, if the lamp is lit and the block has any.
    light: Light | None = None

    @classmethod
    def from_dict(
        cls, block: dict, species: list[str], lamp_lit: bool = False
    ) -> "Kinetics":
        thermo = {
            name: (float(block["thermo"][name]["h0"]), float(block["thermo"][name]["s0"]))
            for name in species
        }
        reactions = [list(channels) for channels in block["reactions"]]
        for channels in reactions:
            if not channels:
                raise ValueError("Every reaction needs at least one rate.")
            for channel in channels:
                missing = {"A", "b", "Ea"} - channel.get("rate-constant", {}).keys()
                if missing:
                    raise ValueError(f"A rate-constant lacks {sorted(missing)}.")
        light = (
            Light.from_list(block["light"], list(species))
            if lamp_lit and block.get("light")
            else None
        )
        return cls(list(species), thermo, reactions, block.get("source", ""), light)

    def subset(self, rows: list[int], species: list[str]) -> "Kinetics":
        """
        The kinetics of some of the reactions, over some of the species, in the
        dark: a reagent waits in its canister away from the lamp.
        """
        return Kinetics(
            list(species),
            {name: self.thermo[name] for name in species},
            [self.reactions[i] for i in rows],
            self.source,
        )

    def gibbs_energies(self, temperature: float) -> np.ndarray:
        """ΔfG°(T) of each species, J/mol, assuming constant ΔfH° and S°."""
        return np.array(
            [
                self.thermo[name][0] - temperature * self.thermo[name][1]
                for name in self.species
            ]
        )

    def equilibrium_constants(
        self, coefficient_array: np.ndarray, temperature: float
    ) -> np.ndarray:
        """Kp of each reaction, in bar units, which is also K in game units."""
        delta_g = coefficient_array @ self.gibbs_energies(temperature)
        # Keep K inside the range of a float: e^±700 is far past any effect.
        return np.exp(np.clip(-delta_g / (R * temperature), -700.0, 700.0))

    def channels(
        self,
        reactant_coefficient_array: np.ndarray,
        temperature: float,
        time_unit: float,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Flatten the channels for the rate function.

        Returns, per channel: the reaction it belongs to, its forward rate constant
        in game units (amounts of 1 bar, time in units of `time_unit` seconds),
        whether it needs [M], and its row of third-body efficiencies.
        """
        c0 = reference_concentration(temperature)
        owners, constants, needs_m, efficiencies = [], [], [], []
        for row, channels in enumerate(self.reactions):
            order = float(reactant_coefficient_array[row].sum())
            for channel in channels:
                third_body = channel.get("type") == "three-body"
                rate = channel["rate-constant"]
                k = (
                    float(rate["A"])
                    * temperature ** float(rate["b"])
                    * np.exp(-float(rate["Ea"]) / (R * temperature))
                )
                total_order = order + (1.0 if third_body else 0.0)
                owners.append(row)
                constants.append(time_unit * k * c0 ** (total_order - 1.0))
                needs_m.append(third_body)
                given = channel.get("efficiencies") or {}
                default = float(channel.get("default-efficiency", 1.0))
                efficiencies.append(
                    [float(given.get(name, default)) for name in self.species]
                )
        return (
            np.array(owners, dtype=int),
            np.array(constants, dtype=float),
            np.array(needs_m, dtype=bool),
            np.array(efficiencies, dtype=float).reshape(len(owners), -1),
        )


def third_body_factors(
    kinetics: Kinetics,
    puzzle_coefficient_array: np.ndarray,
    coefficient_array: np.ndarray,
    temperature: float,
):
    """
    How [M] scales each of a player's steps, as a function of the concentrations.

    A player names steps without third bodies, but which molecules help as third
    bodies is published, like the thermochemistry. So a player's step that is a
    true step (either way round) takes on that step's [M]: each channel's [M],
    weighted by that channel's share of the rate when every [M] is 1. The fit then
    finds one number per step, as before. Returns None if no step needs it.
    """
    true_rows = np.asarray(puzzle_coefficient_array, dtype=float)
    owners, constants, needs_m, efficiencies = kinetics.channels(
        np.where(true_rows < 0, -true_rows, 0.0), temperature, 1.0
    )
    rows = []
    for row in np.asarray(coefficient_array, dtype=float):
        match = [
            j
            for j, true_row in enumerate(true_rows)
            if np.array_equal(row, true_row) or np.array_equal(row, -true_row)
        ]
        mine = owners == match[0] if match else np.zeros_like(owners, dtype=bool)
        rows.append(mine if needs_m[mine].any() else None)
    if all(row is None for row in rows):
        return None
    # Per player step: each channel's share of the rate when every species counts once.
    shares = np.zeros((len(rows), len(owners)))
    for i, mine in enumerate(rows):
        if mine is not None:
            shares[i, mine] = constants[mine] / constants[mine].sum()
    plain = np.array([row is None for row in rows])

    def factors(conc: np.ndarray) -> np.ndarray:
        conc = np.maximum(np.asarray(conc), 0.0)
        per_channel = np.where(needs_m, conc @ efficiencies.T, 1.0)
        return np.where(plain, 1.0, per_channel @ shares.T)

    return factors


def make_rate_function(
    coefficient_array: np.ndarray,
    reactant_coefficient_array: np.ndarray,
    product_coefficient_array: np.ndarray,
    channels: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray],
    equilibrium_constants: np.ndarray,
):
    """The net rate of each reaction as a function of the concentrations."""
    owners, constants, needs_m, efficiencies = channels
    number_of_reactions = coefficient_array.shape[0]

    def reaction_rate(conc):
        conc = np.maximum(conc, 0.0)
        third_body = np.where(needs_m, efficiencies @ conc, 1.0)
        forward = np.bincount(
            owners, weights=constants * third_body, minlength=number_of_reactions
        )
        reactants = np.prod(conc**reactant_coefficient_array, axis=1)
        products = np.prod(conc**product_coefficient_array, axis=1)
        return forward * (reactants - products / equilibrium_constants)

    return reaction_rate


def half_reaction_time(
    rate_function,
    coefficient_array: np.ndarray,
    initial: np.ndarray,
    longest: float = 1.0e7,
    light: Light | None = None,
) -> float:
    """
    Seconds until the mixture has made half of its total change.

    `rate_function` must use one-second time units. The run stops at `longest`
    seconds (about four months): if half the change takes longer, that is returned,
    since nothing more would show on the chart anyway.
    """

    def rhs(_t, conc):
        change = rate_function(conc) @ coefficient_array
        return change if light is None else change + light.rate_of_change(conc)

    times = np.concatenate([[0.0], np.logspace(-9, np.log10(longest), 400)])
    solution = solve_ivp(
        rhs,
        (0.0, longest),
        np.asarray(initial, dtype=float),
        method="LSODA",
        t_eval=times,
        rtol=1.0e-6,
        atol=1.0e-30,
    )
    profile = solution.y.T
    change = np.abs(profile - profile[0]).sum(axis=1)
    if not solution.success or change[-1] <= 0.0:
        return longest
    reached = np.flatnonzero(change >= 0.5 * change[-1])
    return float(solution.t[reached[0]]) if reached.size else longest
