// Keeps the bench runs of each puzzle in localStorage, so they survive a reload.
// Without a DOM, so it can be tested in Node.

/** Where a puzzle's runs are kept. */
export const benchKey = (puzzle) => `kinetective-bench:${puzzle}`

/** What is kept of a run: its number, whether it is shown, its mix and result. */
const stored = ({ number, shown, mix, result }, withResult) =>
  ({ number, shown, mix, result: withResult ? result : null })

/**
 * Save a puzzle's runs. If the curves do not fit in storage, only the mixes are
 * kept, and the runs are run again on the next visit. Returns what was kept:
 * 'all', 'mixes' or 'nothing'.
 */
export function saveRuns (storage, puzzle, runs) {
  if (!runs.length) {
    storage.removeItem(benchKey(puzzle))
    return 'all'
  }
  for (const [withResult, kept] of [[true, 'all'], [false, 'mixes']]) {
    try {
      storage.setItem(benchKey(puzzle), JSON.stringify(runs.map((run) => stored(run, withResult))))
      return kept
    } catch (error) {
      // Over the quota: try again without the curves.
    }
  }
  return 'nothing'
}

/**
 * A puzzle's saved runs, oldest first, as {number, shown, mix, result}; result is
 * null for a run whose curves were not kept. Anything unreadable counts as none.
 */
export function loadRuns (storage, puzzle) {
  let runs
  try {
    runs = JSON.parse(storage.getItem(benchKey(puzzle)) ?? '[]')
  } catch (error) {
    return []
  }
  if (!Array.isArray(runs)) return []
  return runs.filter((run) => run && Number.isInteger(run.number) && run.mix &&
    Array.isArray(run.mix.conditions) && typeof run.mix.temperature === 'number')
    .map(({ number, shown, mix, result }) => ({ number, shown: shown !== false, mix, result: result ?? null }))
}
