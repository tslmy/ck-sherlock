# CKWatson puzzles

Each `*.json` file is one puzzle, and its file name is the puzzle's name. The fields:

- `coefficient_dict`: each species and its column in `coefficient_array`.
- `coefficient_array`: one row per elementary reaction; reactants count +1 and products −1 (2 for a species that appears twice).
- `energy_dict`: each species' energy (see below).
- `reagents` and `reagentPERs`: the species a player can start with, and for each, which reactions run while it sits on its own (pre-equilibration), one boolean per reaction.
- `transition_state_energies` (optional): `"low"`, `"medium"` or `"high"` per reaction.
- `temperature` (optional): the reaction temperature, in kelvin, that the play page starts at.

The site's create page builds this file and checks it; add the file here in a pull request to publish it.

## Energies

`energy_dict` holds each species' **standard Gibbs energy of formation, gas phase, at 298.15 K, in J/mol**. Elements in their reference state (H2, O2, Cl2; Br2 is the exception, see below) are 0.

The engine rescales these energies per puzzle so that the largest energy change of any reaction is 1000·R. Only the differences between species matter, so a wrong value on one species can still distort every reaction in that puzzle.

Sources, in order of preference:

1. [NIST-JANAF Thermochemical Tables](https://janaf.nist.gov/), the ΔfG° column at 298.15 K.
2. For species JANAF does not list, the thermo libraries in [RMG-database](https://github.com/ReactionMechanismGenerator/RMG-database) (GRI-Mech 3.0, or the Chlorination library's CBS-QB3 values). Convert ΔfH° and S° at 298.15 K to ΔfG° with JANAF's element entropies: C(graphite) 5.740, H2 130.680, O2 205.152, Cl2 223.079 J/(K·mol).

Br2 is stored as the gas (3.1 kJ/mol), not the liquid reference state, because every puzzle is a gas-phase reaction.

The commit that last changed each value names its source table.
