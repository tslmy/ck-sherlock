// Turning a simulation result into words, without a DOM, so it can be tested in Node.

/**
 * The species of a result, worst match first. Species without a match (their
 * true curve is zero) go last, in their original order.
 * Returns [{ name, index, match }] where match is a percentage or null.
 */
export function speciesByMatch (result) {
  const scores = result.species_scores || []
  return result.species
    .map((name, index) => ({ name, index, match: scores[index] ?? null }))
    .sort((a, b) => (a.match ?? Infinity) - (b.match ?? Infinity))
}

/** One line on where the player's curves differ most, or null if nothing to say. */
export function summarizeMatches (result) {
  if (!result.user || !result.species_scores) return null
  const off = speciesByMatch(result).filter((s) => s.match !== null && s.match < 95)
  if (off.length === 0) return 'Every species follows the true curve closely.'
  const named = off.slice(0, 3).map((s) => `${s.name} (${Math.round(s.match)}% match)`)
  const zero = off.filter((s) => s.match < 1).map((s) => s.name)
  let line = `Furthest off: ${named.join(', ')}.`
  if (zero.length) {
    const them = zero.length > 1 ? 'them' : 'it'
    line += ` Your ${zero.join(' and ')} ${zero.length > 1 ? "curves don't follow the true ones" : "curve doesn't follow the true one"} at all: look for a missing or wrong step that makes or uses ${them}.`
  }
  return line
}
