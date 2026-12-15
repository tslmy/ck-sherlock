// Marker shapes on the curves, so runs and species can be told apart without
// colour. The geometry is here, without uPlot or a DOM, so it can be tested in Node.

/** The shapes in the order runs and species get them. Hollow shapes alternate with solid ones. */
export const MARKERS = ['circle', 'square', 'triangle', 'diamond']

/** The marker of the nth run or species, counted from 0. */
export const markerFor = (n) => MARKERS[n % MARKERS.length]

/** Whether a shape is drawn hollow (outlined on the chart's background) or solid. */
export const hollow = (shape) => shape === 'circle' || shape === 'diamond'

/**
 * Indices of the points to mark: for each target time, the nearest point at or
 * after it (or else before it) that has a value. Each index once, in order.
 * `xs` must be ascending; `ys` may hold nulls where a series has no value.
 */
export function markerIndices (xs, ys, targets) {
  const picked = new Set()
  for (const target of targets) {
    let lo = 0
    let hi = xs.length
    while (lo < hi) {
      const mid = (lo + hi) >> 1
      if (xs[mid] < target) lo = mid + 1
      else hi = mid
    }
    let found = -1
    for (let i = lo; i < xs.length; i++) {
      if (ys[i] != null) { found = i; break }
    }
    if (found < 0) {
      for (let i = Math.min(lo, xs.length) - 1; i >= 0; i--) {
        if (ys[i] != null) { found = i; break }
      }
    }
    if (found >= 0) picked.add(found)
  }
  return [...picked].sort((a, b) => a - b)
}

/** Add a shape centred on (x, y) with radius r to a canvas path. */
export function tracePath (path, shape, x, y, r) {
  if (shape === 'square') {
    path.rect(x - r * 0.9, y - r * 0.9, r * 1.8, r * 1.8)
  } else if (shape === 'triangle') {
    path.moveTo(x, y - r * 1.2)
    path.lineTo(x + r * 1.1, y + r * 0.8)
    path.lineTo(x - r * 1.1, y + r * 0.8)
    path.closePath()
  } else if (shape === 'diamond') {
    path.moveTo(x, y - r * 1.25)
    path.lineTo(x + r * 1.1, y)
    path.lineTo(x, y + r * 1.25)
    path.lineTo(x - r * 1.1, y)
    path.closePath()
  } else {
    path.moveTo(x + r, y)
    path.arc(x, y, r, 0, Math.PI * 2)
  }
}

/** A small SVG sample of a line with its marker, for a legend or the runs list. */
export function markerSvg (shape, color, { dashed = false, width = 34, height = 14 } = {}) {
  const r = 4.2
  const x = width / 2
  const y = height / 2
  const fill = hollow(shape) ? '#fff' : color
  const stroke = `stroke="${color}" stroke-width="2"`
  const mark = {
    circle: `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${stroke}/>`,
    square: `<rect x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}" fill="${fill}" ${stroke}/>`,
    triangle: `<path d="M${x},${y - r * 1.2}L${x + r * 1.1},${y + r * 0.8}L${x - r * 1.1},${y + r * 0.8}Z" fill="${fill}" ${stroke}/>`,
    diamond: `<path d="M${x},${y - r * 1.25}L${x + r * 1.1},${y}L${x},${y + r * 1.25}L${x - r * 1.1},${y}Z" fill="${fill}" ${stroke}/>`
  }[shape]
  const dash = dashed ? ' stroke-dasharray="6 4"' : ''
  return `<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" aria-hidden="true" focusable="false"><line x1="1" x2="${width - 1}" y1="${y}" y2="${y}" stroke="${color}" stroke-width="2.2"${dash}/>${dashed ? '' : mark}</svg>`
}
