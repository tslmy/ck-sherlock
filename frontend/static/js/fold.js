// Folding the quiet stretches of a time axis, without a DOM, so it can be tested
// in Node. A stretch where no curve moves is squeezed to a thin band, so a run
// that settles early does not leave most of the chart flat.

/**
 * The quiet stretches of joined data ([time, ...series], as uPlot.join makes it,
 * with null where a series has no point): the time spans, as [start, end], over
 * which no series moves by more than `tolerance` of its own range, and that last
 * at least `minFraction` of the whole time span. They do not overlap and come in
 * order. Stretches that meet are joined, so a very slow drift can fold as one.
 */
export function quietStretches (data, { tolerance = 0.005, minFraction = 0.1 } = {}) {
  const [time, ...series] = data
  const n = time.length
  if (n < 3) return []
  const span = time[n - 1] - time[0]
  if (!(span > 0)) return []
  const limits = series.map((values) => {
    const present = values.filter((v) => v != null)
    if (!present.length) return null
    const range = Math.max(...present) - Math.min(...present)
    return range > 0 ? range * tolerance : null
  })
  const live = series.map((values, s) => ({ values, limit: limits[s] })).filter(({ limit }) => limit !== null)
  const stretches = []
  // A window [start, j] is quiet while every series stays within its limit.
  // Monotonic queues keep each series' running minimum and maximum.
  let start = 0
  const queues = live.map(() => ({ low: [], high: [] }))
  const push = (j) => live.forEach(({ values }, s) => {
    const v = values[j]
    if (v == null) return
    const { low, high } = queues[s]
    while (low.length && values[low[low.length - 1]] >= v) low.pop()
    low.push(j)
    while (high.length && values[high[high.length - 1]] <= v) high.pop()
    high.push(j)
  })
  const quiet = () => live.every(({ values, limit }, s) => {
    const { low, high } = queues[s]
    return !low.length || values[high[0]] - values[low[0]] <= limit
  })
  const dropBefore = (i) => queues.forEach(({ low, high }) => {
    while (low.length && low[0] < i) low.shift()
    while (high.length && high[0] < i) high.shift()
  })
  const keep = (end) => {
    if (time[end] - time[start] >= minFraction * span) {
      const last = stretches[stretches.length - 1]
      // A stretch that picks up where the last one stopped (a slow drift) is
      // folded together with it, so the axis has one break, not two.
      if (last && last[1] === time[start]) last[1] = time[end]
      else stretches.push([time[start], time[end]])
      return true
    }
    return false
  }
  for (let j = 0; j < n; j++) {
    push(j)
    if (quiet()) continue
    if (j - 1 > start && keep(j - 1)) {
      // Start afresh at the stretch's last point.
      start = j - 1
      queues.forEach((q) => { q.low.length = 0; q.high.length = 0 })
      push(j - 1)
      push(j)
    }
    while (!quiet()) {
      start += 1
      dropBefore(start)
    }
  }
  keep(n - 1)
  return stretches
}

/**
 * A folded time axis: each quiet stretch is squeezed to `width` (a fraction of
 * the whole time span). Returns {toFolded, fromFolded} to map times both ways,
 * and the stretches with their folded positions as [{start, end, at}].
 */
export function foldAxis (stretches, timeSpan, { width = 0.03 } = {}) {
  const band = width * timeSpan
  const folds = []
  let removed = 0
  for (const [start, end] of stretches) {
    const at = start - removed
    folds.push({ start, end, at })
    removed += (end - start) - band
  }
  const toFolded = (t) => {
    let shift = 0
    for (const { start, end } of folds) {
      if (t <= start) break
      if (t < end) return start - shift + ((t - start) / (end - start)) * band
      shift += (end - start) - band
    }
    return t - shift
  }
  const fromFolded = (x) => {
    let shift = 0
    for (const { start, end, at } of folds) {
      if (x <= at) break
      if (x < at + band) return start + ((x - at) / band) * (end - start)
      shift += (end - start) - band
    }
    return x + shift
  }
  return { toFolded, fromFolded, folds, band }
}

/** Round tick positions between `low` and `high`, about `count` of them. */
export function niceTicks (low, high, count) {
  if (!(high > low) || count < 1) return []
  const raw = (high - low) / count
  const power = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw)
  const ticks = []
  for (let t = Math.ceil(low / step) * step; t <= high + step * 1e-9; t += step) {
    ticks.push(Number(t.toPrecision(12)))
  }
  return ticks
}

/**
 * Ticks for a folded axis, in real time: round numbers within each unfolded
 * piece, as many as its share of `count`, and none inside a fold.
 */
export function foldedTicks (axis, low, high, count) {
  const pieces = []
  let from = low
  for (const { start, end } of axis.folds) {
    if (end <= low || start >= high) continue
    if (start > from) pieces.push([from, start])
    from = Math.max(from, end)
  }
  if (high > from) pieces.push([from, high])
  const total = axis.toFolded(high) - axis.toFolded(low)
  return pieces.flatMap(([a, b]) => {
    const share = (axis.toFolded(b) - axis.toFolded(a)) / total
    return share * count >= 1 ? niceTicks(a, b, Math.round(share * count)) : []
  })
}

/** One line on what the grey bands hide, or '' when nothing is folded. */
export function describeFolds (stretches, timeUnit) {
  if (!stretches.length) return ''
  const number = (t) => Number(t.toPrecision(3)).toLocaleString('en-US')
  const unit = timeUnit ? ` ${timeUnit}` : ''
  const spans = stretches.map(([start, end]) => `${number(start)}–${number(end)}${unit}`)
  const list = spans.length > 1 ? `${spans.slice(0, -1).join(', ')} and ${spans[spans.length - 1]}` : spans[0]
  return `Each grey band is a quiet stretch where no curve moves, folded away: ${list}.`
}
