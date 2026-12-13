/* global uPlot, getComputedStyle */
import { speciesByMatch } from './results.js'
import { runTables } from './bench.js'
// Draws simulation results with uPlot. The true mechanism is a solid line and the
// player's is a dashed line in the same colour.

// Categorical palette, in fixed order (validated for colour-blind separation).
const PALETTE = [
  '#257de0', '#f47230', '#00b894', '#f2a600',
  '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'
]
// Past eight species there is no ninth distinguishable hue: those share grey
// and are told apart by the legend.
const OVERFLOW = '#8a8a8a'
const TRUE_COLOR = PALETTE[0]
const USER_COLOR = PALETTE[1]
/** The colour of the nth bench run, counted from 0. */
export const runColor = (n) => PALETTE[n % PALETTE.length]
const HEIGHT = 260

/** A tick label with three significant figures, so 2e-10 does not read as 0. */
const tick = (value) => {
  if (value == null) return ''
  const rounded = Number(value.toPrecision(3))
  const tiny = rounded !== 0 && Math.abs(rounded) < 1e-3
  return tiny ? rounded.toExponential() : String(rounded)
}
const fmt = (value) => (value == null ? '–' : Number(value).toPrecision(4))

/** Axis and grid colours from the page's theme, so charts suit the lamp lit or out. */
const themeColor = (name, fallback) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback

function baseOptions (title, width, height, timeUnit) {
  const axis = themeColor('--bs-secondary-color', '#6c757d')
  const grid = { stroke: themeColor('--bs-border-color-translucent', '#eceff1'), width: 1 }
  return {
    title,
    width,
    height,
    scales: { x: { time: false } },
    axes: [
      { label: timeUnit ? `time (${timeUnit})` : 'time', stroke: axis, grid },
      // Radicals sit at 1e-9 or less, which uPlot's own tick labels round to 0.
      { label: 'concentration', stroke: axis, grid, size: 60, values: (u, splits) => splits.map(tick) }
    ],
    cursor: { drag: { x: true, y: false } },
    legend: { live: true }
  }
}

function line (label, color, dashed) {
  return { label, stroke: color, width: 2, dash: dashed ? [6, 4] : undefined, value: (u, v) => fmt(v) }
}

/**
 * One small chart per species: true (solid) against the player's (dashed),
 * worst match first, with each species' match in its title.
 */
export function drawIndividual (container, result) {
  const grid = document.createElement('div')
  grid.className = 'chart-grid'
  container.appendChild(grid)
  const ordered = result.user ? speciesByMatch(result) : result.species.map((name, index) => ({ name, index, match: null }))
  ordered.forEach(({ name, index: i, match }) => {
    const cell = document.createElement('div')
    grid.appendChild(cell)
    const title = match === null ? name : `${name}: ${Math.round(match)}% match`
    const options = baseOptions(title, cell.clientWidth, HEIGHT, result.time_unit)
    options.series = [{ label: 'time', value: (u, v) => fmt(v) }, line('true', TRUE_COLOR, false)]
    const data = [result.time, result.true[i]]
    if (result.user) {
      options.series.push(line('yours', USER_COLOR, true))
      data.push(result.user[i])
    }
    // eslint-disable-next-line new-cap, no-new
    new uPlot(options, data, cell)
  })
}

/** All species on one chart, one colour per species. */
export function drawCombined (container, result) {
  const options = baseOptions('All species', container.clientWidth, HEIGHT * 2, result.time_unit)
  options.series = [{ label: 'time', value: (u, v) => fmt(v) }]
  const data = [result.time]
  result.species.forEach((name, i) => {
    const color = PALETTE[i] || OVERFLOW
    options.series.push(line(`${name} (true)`, color, false))
    data.push(result.true[i])
    if (result.user) {
      options.series.push(line(`${name} (yours)`, color, true))
      data.push(result.user[i])
    }
  })
  // eslint-disable-next-line new-cap, no-new
  new uPlot(options, data, container)
}

/**
 * Bench runs: one chart per species, one solid line per run, all on one time
 * axis. `runs` is a list of {label, color, result}; with `logTime` the time axis
 * is logarithmic.
 */
export function drawRuns (container, runs, { logTime = false } = {}) {
  container.replaceChildren()
  if (!runs.length) return
  const { species, time_unit: timeUnit } = runs[0].result
  // One table per run on a shared time axis, then merged by time with uPlot.join:
  // run r's species s ends up at index 1 + r * species.length + s.
  const joined = uPlot.join(runTables(runs.map(({ result }) => result), { logTime }))
  const grid = document.createElement('div')
  grid.className = 'chart-grid'
  container.appendChild(grid)
  species.forEach((name, s) => {
    const cell = document.createElement('div')
    grid.appendChild(cell)
    const options = baseOptions(name, cell.clientWidth, HEIGHT, timeUnit)
    if (logTime) options.scales.x.distr = 3
    options.series = [{ label: 'time', value: (u, v) => fmt(v) }]
      .concat(runs.map(({ label, color }) => ({ ...line(label, color, false), spanGaps: true })))
    const data = [joined[0]].concat(runs.map((run, r) => joined[1 + r * species.length + s]))
    // eslint-disable-next-line new-cap, no-new
    new uPlot(options, data, cell)
  })
}
