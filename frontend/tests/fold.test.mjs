import assert from 'node:assert/strict'
import { test } from 'node:test'

import { describeFolds, foldAxis, foldedTicks, niceTicks, quietStretches } from '../static/js/fold.js'

// Time 0..100: the curve falls until 10, sits still until 90, then rises.
const time = Array.from({ length: 101 }, (_, i) => i)
const curve = time.map((t) => (t < 10 ? 10 - t : t < 90 ? 0 : t - 90))

test('a long flat stretch is quiet, the moving ends are not', () => {
  assert.deepEqual(quietStretches([time, curve]), [[10, 90]])
})

test('a stretch is only quiet if every series is still', () => {
  const other = time.map((t) => (t < 50 ? t : 50))
  assert.deepEqual(quietStretches([time, curve, other]), [[50, 90]])
})

test('short pauses are left alone', () => {
  const steps = time.map((t) => Math.floor(t / 5))
  assert.deepEqual(quietStretches([time, steps]), [])
})

test('missing points and flat series do not count', () => {
  const gappy = curve.map((v, i) => (i % 3 ? v : null))
  const flat = time.map(() => 1)
  // Time 9 has no point, so the stretch reaches back to it.
  assert.deepEqual(quietStretches([time, gappy, flat]), [[9, 90]])
})

test('a run that settles early leaves a quiet tail', () => {
  const settles = time.map((t) => Math.exp(-t / 3))
  const [[start, end]] = quietStretches([time, settles])
  assert.ok(start < 25)
  assert.equal(end, 100)
})

test('the folded axis squeezes a stretch to a thin band and maps back', () => {
  const axis = foldAxis([[10, 90]], 100, { width: 0.05 })
  assert.equal(axis.toFolded(5), 5)
  assert.equal(axis.toFolded(10), 10)
  assert.equal(axis.toFolded(50), 12.5)
  assert.equal(axis.toFolded(90), 15)
  assert.equal(axis.toFolded(100), 25)
  for (const t of [0, 7, 10, 33, 90, 95, 100]) {
    assert.ok(Math.abs(axis.fromFolded(axis.toFolded(t)) - t) < 1e-9)
  }
  assert.deepEqual(axis.folds, [{ start: 10, end: 90, at: 10 }])
})

test('ticks are round and stay out of the folds', () => {
  assert.deepEqual(niceTicks(0, 10, 5), [0, 2, 4, 6, 8, 10])
  assert.deepEqual(niceTicks(0.1, 0.35, 3), [0.1, 0.2, 0.3])
  const axis = foldAxis([[10, 90]], 100, { width: 0.05 })
  const ticks = foldedTicks(axis, 0, 100, 10)
  assert.ok(ticks.length >= 4)
  assert.ok(ticks.every((t) => t <= 10 || t >= 90))
})

test('the folds are listed in words', () => {
  assert.equal(describeFolds([], 's'), '')
  assert.equal(describeFolds([[12.345, 3400]], 's'), 'Each grey band is a quiet stretch where no curve moves, folded away: 12.3–3,400 s.')
  assert.equal(describeFolds([[1, 2], [3, 4], [5, 6]], null), 'Each grey band is a quiet stretch where no curve moves, folded away: 1–2, 3–4 and 5–6.')
})

test('stretches that meet fold as one', () => {
  // A slow, steady drift: each half is quiet, the whole is not.
  const drift = time.map((t) => (t < 10 ? 100 - 10 * t : (100 - t) * 0.01))
  assert.deepEqual(quietStretches([time, drift]), [[10, 100]])
})
