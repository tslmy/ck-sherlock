// Plots: what counts toward par. Without a DOM, so it can be tested in Node.
//
// Running an experiment is free; it is how the player gathers evidence. A plot
// is an accusation: it scores the player's steps against the runs on the bench,
// and each new one counts toward par. Plotting the same steps against the same
// runs again shows nothing new, so it doesn't count twice.

import { mixKey } from './bench.js'
import { stepKey } from './hints.js'
import { toStep } from './stars.js'

/** Where a puzzle's counted plots are kept. */
export const plotsKey = (puzzle) => `ck-sherlock-plots:${puzzle}`

/**
 * One string per plot that would show something new: the player's steps (in any
 * order, each either way round) and the mixes of the runs it is scored against
 * (in any order).
 */
export function plotKey (reactions, runs) {
  const steps = reactions.map((reaction) => stepKey(toStep(reaction))).sort()
  const mixes = runs.map(mixKey).sort()
  return JSON.stringify([steps, mixes])
}

/** The plots counted so far for `puzzle`, as plot keys. Anything unreadable counts as none. */
export function loadPlots (storage, puzzle) {
  try {
    const keys = JSON.parse(storage.getItem(plotsKey(puzzle)) ?? '[]')
    return Array.isArray(keys) ? keys.filter((key) => typeof key === 'string') : []
  } catch {
    return []
  }
}

/**
 * Count a plot for `puzzle` unless one with the same key was counted before.
 * Returns how many plots count now and whether this one was new.
 */
export function countPlot (storage, puzzle, key) {
  const keys = loadPlots(storage, puzzle)
  const counted = !keys.includes(key)
  if (counted) {
    keys.push(key)
    try {
      storage.setItem(plotsKey(puzzle), JSON.stringify(keys))
    } catch {
      // Private browsing or a full storage: the count lasts until a reload.
    }
  }
  return { plots: keys.length, counted }
}
