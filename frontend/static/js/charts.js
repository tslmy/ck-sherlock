/* global uPlot */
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
const HEIGHT = 260

const fmt = (value) => (value == null ? '–' : Number(value).toPrecision(4))

function baseOptions (title, width, height, timeUnit) {
  return {
    title,
    width,
    height,
    scales: { x: { time: false } },
    axes: [
      { label: timeUnit ? `time (${timeUnit})` : 'time', stroke: '#6c757d', grid: { stroke: '#eceff1', width: 1 } },
      { label: 'concentration', stroke: '#6c757d', grid: { stroke: '#eceff1', width: 1 } }
    ],
    cursor: { drag: { x: true, y: false } },
    legend: { live: true }
  }
}

function line (label, color, dashed) {
  return { label, stroke: color, width: 2, dash: dashed ? [6, 4] : undefined, value: (u, v) => fmt(v) }
}

/** One small chart per species: true (solid) against the player's (dashed). */
export function drawIndividual (container, result) {
  const grid = document.createElement('div')
  grid.className = 'chart-grid'
  container.appendChild(grid)
  result.species.forEach((name, i) => {
    const cell = document.createElement('div')
    grid.appendChild(cell)
    const options = baseOptions(name, cell.clientWidth, HEIGHT, result.time_unit)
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
