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

Units: `A` in cm, mol and s; `Ea` in J/mol. A species' thermo is either `h0`
(ΔfH°, J/mol) and `s0` (S°, J/(mol·K)) at 298.15 K and 1 bar, taken as constant
(Cantera's "constant-cp" model with cp0 = 0, so ΔG°(T) = ΔH° − TΔS°), or a
Cantera "NASA7" entry copied from a mechanism's thermo data, which follows the
heat capacity and gives the mechanism's own equilibrium constants.

`reactions` has one entry per row of `coefficient_array`, in the row's forward
direction (species with negative coefficients react). Each entry is a list of
Cantera reactions whose rates add up, which is how a mechanism writes one
reaction twice with different third bodies. A "three-body" reaction is
multiplied by [M], the sum of all concentrations weighted by `efficiencies`
(`default-efficiency`, normally 1, for a species not listed). A "falloff"
reaction has a `low-P-rate-constant` and a `high-P-rate-constant`, and
optionally Cantera's `Troe` parameters; its rate depends on [M] as in Cantera.

In the game, an amount of 1 means a partial pressure of 1 bar at the reaction
temperature. With that unit the concentration equilibrium constant is simply Kp.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
from scipy.constants import R
from scipy.integrate import solve_ivp

STANDARD_PRESSURE = 1.0e5  # Pa
CM3_PER_M3 = 1.0e6


def reference_concentration(temperature: float) -> float:
    """Concentration in mol/cm³ of an ideal gas at 1 bar: one game unit."""
    return STANDARD_PRESSURE / (R * temperature) / CM3_PER_M3


def arrhenius(rate: dict, temperature: float) -> float:
    """A modified Arrhenius rate constant, k = A T^b exp(−Ea / RT)."""
    return (
        float(rate["A"])
        * temperature ** float(rate["b"])
        * np.exp(-float(rate["Ea"]) / (R * temperature))
    )


def gibbs_energy(thermo: dict, temperature: float) -> float:
    """G°(T) of one species, J/mol, from a constant-cp or a NASA7 entry."""
    if thermo.get("model") != "NASA7":
        return float(thermo["h0"]) - temperature * float(thermo["s0"])
    bounds = thermo["temperature-ranges"]
    data = thermo["data"]
    # As in Cantera: the low range up to the middle bound, else the high range.
    a = data[0] if len(data) == 1 or temperature <= bounds[1] else data[1]
    t = temperature
    h_over_rt = (
        a[0] + a[1] * t / 2 + a[2] * t**2 / 3 + a[3] * t**3 / 4 + a[4] * t**4 / 5
    ) + a[5] / t
    s_over_r = (
        a[0] * np.log(t)
        + a[1] * t
        + a[2] * t**2 / 2
        + a[3] * t**3 / 3
        + a[4] * t**4 / 4
        + a[6]
    )
    return R * t * (h_over_rt - s_over_r)


def log10_troe_center(troe: dict, temperature: float) -> float:
    """log10 of Troe's Fcent, as Cantera computes it."""
    a, t3, t1 = float(troe["A"]), float(troe["T3"]), float(troe["T1"])
    center = (1.0 - a) * np.exp(-temperature / t3) + a * np.exp(-temperature / t1)
    if "T2" in troe:
        center += np.exp(-float(troe["T2"]) / temperature)
    return float(np.log10(max(center, 1.0e-300)))


class Channels(NamedTuple):
    """The rate channels of a mechanism at one temperature, in game units."""

    owners: np.ndarray  # the reaction each channel belongs to
    constants: np.ndarray  # k, or k∞ for a falloff channel
    needs_m: np.ndarray  # three-body: the rate is multiplied by [M]
    efficiencies: np.ndarray  # third-body efficiency of each species
    falloff: np.ndarray  # falloff: k depends on [M] between k0 and k∞
    low: np.ndarray  # k0 of a falloff channel, else 0
    log10_center: np.ndarray  # log10 Fcent of a Troe channel, else 0 (Lindemann)


@dataclass
class Kinetics:
    species: list[str]
    thermo: dict[str, dict]
    reactions: list[list[dict]]
    source: str = ""

    @classmethod
    def from_dict(cls, block: dict, species: list[str]) -> "Kinetics":
        thermo = {name: dict(block["thermo"][name]) for name in species}
        for name, entry in thermo.items():
            needed = (
                {"temperature-ranges", "data"}
                if entry.get("model") == "NASA7"
                else {"h0", "s0"}
            )
            if needed - entry.keys():
                raise ValueError(f"The thermo of {name} lacks {sorted(needed)}.")
        reactions = [list(channels) for channels in block["reactions"]]
        for channels in reactions:
            if not channels:
                raise ValueError("Every reaction needs at least one rate.")
            for channel in channels:
                keys = (
                    ["low-P-rate-constant", "high-P-rate-constant"]
                    if channel.get("type") == "falloff"
                    else ["rate-constant"]
                )
                for key in keys:
                    missing = {"A", "b", "Ea"} - channel.get(key, {}).keys()
                    if missing:
                        raise ValueError(f"A {key} lacks {sorted(missing)}.")
        return cls(list(species), thermo, reactions, block.get("source", ""))

    def subset(self, rows: list[int], species: list[str]) -> "Kinetics":
        """The kinetics of some of the reactions, over some of the species."""
        return Kinetics(
            list(species),
            {name: self.thermo[name] for name in species},
            [self.reactions[i] for i in rows],
            self.source,
        )

    def gibbs_energies(self, temperature: float) -> np.ndarray:
        """G°(T) of each species, J/mol (on the ΔfH° scale of the thermo data)."""
        return np.array(
            [gibbs_energy(self.thermo[name], temperature) for name in self.species]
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
    ) -> Channels:
        """
        Flatten the channels for the rate function.

        Rate constants come out in game units: amounts of 1 bar, time in units of
        `time_unit` seconds.
        """
        c0 = reference_concentration(temperature)

        def game_units(k: float, total_order: float) -> float:
            return time_unit * k * c0 ** (total_order - 1.0)

        rows = []
        for row, channels in enumerate(self.reactions):
            order = float(reactant_coefficient_array[row].sum())
            for channel in channels:
                kind = channel.get("type")
                if kind == "falloff":
                    k = game_units(
                        arrhenius(channel["high-P-rate-constant"], temperature), order
                    )
                    low = game_units(
                        arrhenius(channel["low-P-rate-constant"], temperature),
                        order + 1.0,
                    )
                    troe = channel.get("Troe")
                    center = log10_troe_center(troe, temperature) if troe else 0.0
                else:
                    third_body = kind == "three-body"
                    k = game_units(
                        arrhenius(channel["rate-constant"], temperature),
                        order + (1.0 if third_body else 0.0),
                    )
                    low, center = 0.0, 0.0
                given = channel.get("efficiencies") or {}
                default = float(channel.get("default-efficiency", 1.0))
                rows.append(
                    (
                        row,
                        k,
                        kind == "three-body",
                        [float(given.get(name, default)) for name in self.species],
                        kind == "falloff",
                        low,
                        center,
                    )
                )
        owners, constants, needs_m, efficiencies, falloff, low, center = zip(*rows)
        return Channels(
            np.array(owners, dtype=int),
            np.array(constants, dtype=float),
            np.array(needs_m, dtype=bool),
            np.array(efficiencies, dtype=float).reshape(len(rows), -1),
            np.array(falloff, dtype=bool),
            np.array(low, dtype=float),
            np.array(center, dtype=float),
        )


def falloff_factor(
    reduced_pressure: np.ndarray, log10_center: np.ndarray
) -> np.ndarray:
    """Pr / (1 + Pr) · F, with Troe's broadening F as in Cantera (F = 1 for Lindemann)."""
    log_pr = np.log10(np.maximum(reduced_pressure, 1.0e-300))
    c = -0.4 - 0.67 * log10_center
    n = 0.75 - 1.27 * log10_center
    f1 = (log_pr + c) / (n - 0.14 * (log_pr + c))
    log_f = log10_center / (1.0 + f1 * f1)
    return reduced_pressure / (1.0 + reduced_pressure) * 10.0**log_f


def make_rate_function(
    coefficient_array: np.ndarray,
    reactant_coefficient_array: np.ndarray,
    product_coefficient_array: np.ndarray,
    channels: Channels,
    equilibrium_constants: np.ndarray,
):
    """The net rate of each reaction as a function of the concentrations."""
    number_of_reactions = coefficient_array.shape[0]
    falloff = np.flatnonzero(channels.falloff)
    low_over_high = channels.low[falloff] / channels.constants[falloff]
    log10_center = channels.log10_center[falloff]

    def reaction_rate(conc):
        conc = np.maximum(conc, 0.0)
        m = channels.efficiencies @ conc
        factor = np.where(channels.needs_m, m, 1.0)
        if falloff.size:
            factor[falloff] = falloff_factor(low_over_high * m[falloff], log10_center)
        forward = np.bincount(
            channels.owners,
            weights=channels.constants * factor,
            minlength=number_of_reactions,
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
) -> float:
    """
    Seconds until the mixture has made half of its total change.

    `rate_function` must use one-second time units. The run stops at `longest`
    seconds (about four months): if half the change takes longer, that is returned,
    since nothing more would show on the chart anyway.
    """

    def rhs(_t, conc):
        return rate_function(conc) @ coefficient_array

    times = np.concatenate([[0.0], np.logspace(-9, np.log10(longest), 400)])
    # LSODA is quick but gives up on explosive chains such as H2 + O2; BDF
    # copes with those, though it crawls near equilibrium.
    for method in ("LSODA", "BDF"):
        solution = solve_ivp(
            rhs,
            (0.0, longest),
            np.asarray(initial, dtype=float),
            method=method,
            t_eval=times,
            rtol=1.0e-6,
            atol=1.0e-30,
        )
        if solution.success:
            break
    profile = solution.y.T
    change = np.abs(profile - profile[0]).sum(axis=1)
    if not solution.success or change[-1] <= 0.0:
        return longest
    reached = np.flatnonzero(change >= 0.5 * change[-1])
    return float(solution.t[reached[0]]) if reached.size else longest
