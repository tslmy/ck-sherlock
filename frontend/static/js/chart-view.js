/* global requestAnimationFrame */
// How the charts show time, one setting for the experiment and result charts,
// and keeping the reader's place while charts redraw. Without uPlot, so it can
// be tested in Node.

/**
 * The time axis views, in the order of their buttons: plain, logarithmic (fast
 * and slow stretches together), or with quiet stretches folded away. A log axis
 * already squeezes the slow stretches, so the two never apply together.
 */
export const CHART_VIEWS = ['linear', 'log', 'folded']

/** The drawing options for a view: {logTime, fold}. An unknown view is linear. */
export const axisOptions = (view) => ({ logTime: view === 'log', fold: view === 'folded' })

/**
 * A result's curves as the charts draw them: {time, true, user}, with time 0
 * dropped for a log axis, which cannot show it. `user` stays null when the
 * player's steps could not be simulated.
 */
export function resultCurves (result, { logTime = false } = {}) {
  const keep = result.time.flatMap((t, i) => (!logTime || t > 0 ? [i] : []))
  const pick = (rows) => (rows ? rows.map((row) => keep.map((i) => row[i])) : null)
  return { time: keep.map((i) => result.time[i]), true: pick(result.true), user: pick(result.user) }
}

/**
 * Run `draw`, which empties `container` and draws into it again, while the
 * container keeps the height it had. Emptied, it would shrink the page for a
 * moment; the browser then pulls the scroll position up to fit the shorter page
 * and the reader loses their place. The height is let go once the new charts
 * have their size (on the next frame, by default). Returns what `draw` returns.
 */
export function holdHeight (container, draw, later = (release) => requestAnimationFrame(release)) {
  const before = container.style.minHeight
  container.style.minHeight = `${container.offsetHeight}px`
  try {
    return draw()
  } finally {
    later(() => { container.style.minHeight = before })
  }
}
