// Turns what the create page collects into a puzzle file, and checks it.
// Plain functions with no DOM, so Node can test them (see frontend/tests/).

export const MAX_SPECIES = 50
export const MAX_REACTIONS = 50
export const PUZZLE_NAME_PATTERN = /^[\w\- ]{1,80}$/
const SPECIES_NAME_PATTERN = /^\w+$/

/**
 * Coefficient matrix for reactions given as [R1, R2, P1, P2] slots ('' = empty).
 * Reactants count +1 and products -1, as the engine and the shipped puzzles do.
 */
export function reactionsToCoefficients (reactions, speciesIndex) {
  const size = Object.keys(speciesIndex).length
  return reactions.map((reaction) => {
    const row = new Array(size).fill(0)
    reaction.forEach((species, slot) => {
      if (species) row[speciesIndex[species]] += slot < 2 ? 1 : -1
    })
    return row
  })
}

/**
 * Check a draft and build the puzzle file from it.
 *
 * draft = {name, reactions, speciesNames, speciesEnergies, reagentPERs}, where
 * reagentPERs maps each reagent to one boolean per reaction: whether that
 * reaction runs while the reagent pre-equilibrates on its own.
 * Returns {errors, puzzle}; puzzle is null when there are errors.
 */
export function buildPuzzle (draft) {
  const { name, reactions, speciesNames, speciesEnergies, reagentPERs } = draft
  const errors = []
  if (!PUZZLE_NAME_PATTERN.test(name || '')) {
    errors.push('The puzzle name may use only letters, numbers, spaces, dashes and underscores (at most 80).')
  }
  if (!reactions.length) errors.push('Add at least one reaction.')
  if (reactions.length > MAX_REACTIONS) errors.push(`Use at most ${MAX_REACTIONS} reactions.`)
  if (speciesNames.length > MAX_SPECIES) errors.push(`Use at most ${MAX_SPECIES} species.`)
  if (new Set(speciesNames).size !== speciesNames.length) errors.push('Species names must be unique.')
  for (const species of speciesNames) {
    if (!SPECIES_NAME_PATTERN.test(species)) {
      errors.push(`"${species}" is not a valid species name: use letters, numbers and underscores.`)
    }
  }
  if (speciesEnergies.length !== speciesNames.length) {
    errors.push('Every species needs exactly one energy.')
  }
  speciesNames.forEach((species, i) => {
    if (!Number.isFinite(speciesEnergies[i])) errors.push(`The energy of ${species} must be a number.`)
  })
  const known = new Set(speciesNames)
  reactions.forEach((reaction, i) => {
    if (reaction.length !== 4) errors.push(`Reaction ${i + 1} must have four slots.`)
    for (const species of reaction) {
      if (species && !known.has(species)) errors.push(`Reaction ${i + 1} uses an unknown species, "${species}".`)
    }
    if (!reaction.some((species, slot) => species && slot < 2) || !reaction.some((species, slot) => species && slot >= 2)) {
      errors.push(`Reaction ${i + 1} needs at least one reactant and one product.`)
    }
  })
  const reagents = Object.keys(reagentPERs)
  if (!reagents.length) errors.push('Mark at least one species as a reagent.')
  for (const reagent of reagents) {
    if (!known.has(reagent)) errors.push(`The reagent "${reagent}" is not one of the species.`)
    if (reagentPERs[reagent].length !== reactions.length) {
      errors.push(`${reagent} needs one pre-equilibration choice per reaction.`)
    }
  }
  if (errors.length) return { errors, puzzle: null }

  const speciesIndex = Object.fromEntries(speciesNames.map((species, i) => [species, i]))
  const puzzle = {
    coefficient_dict: speciesIndex,
    energy_dict: Object.fromEntries(speciesNames.map((species, i) => [species, speciesEnergies[i]])),
    coefficient_array: reactionsToCoefficients(reactions, speciesIndex),
    reagents,
    reagentPERs
  }
  return { errors, puzzle }
}
