import assert from 'node:assert/strict'
import { test } from 'node:test'

import { axisOptions, CHART_VIEWS, holdHeight, resultCurves } from '../static/js/chart-view.js'

test('each view sets at most one of the log axis and folding', () => {
  assert.deepEqual(CHART_VIEWS, ['linear', 'log', 'folded'])
  assert.deepEqual(axisOptions('linear'), { logTime: false, fold: false })
  assert.deepEqual(axisOptions('log'), { logTime: true, fold: false })
  assert.deepEqual(axisOptions('folded'), { logTime: false, fold: true })
  assert.deepEqual(axisOptions('anything else'), { logTime: false, fold: false })
})

const result = { time: [0, 1, 2], true: [[1, 0.5, 0.2], [0, 0.5, 0.8]], user: [[1, 0.6, 0.3], [0, 0.4, 0.7]] }

test('a log axis drops time 0 from the true and the player\'s curves', () => {
  assert.deepEqual(resultCurves(result), { time: [0, 1, 2], true: result.true, user: result.user })
  assert.deepEqual(resultCurves(result, { logTime: true }), {
    time: [1, 2],
    true: [[0.5, 0.2], [0.5, 0.8]],
    user: [[0.6, 0.3], [0.4, 0.7]]
  })
  assert.equal(resultCurves({ ...result, user: null }, { logTime: true }).user, null)
})

// A stand-in for a chart container: its height is what its children add up to.
const box = (height) => ({ style: { minHeight: '' }, children: height, get offsetHeight () { return Math.max(this.children, parseFloat(this.style.minHeight) || 0) } })

test('the container keeps its height while it is emptied and drawn again', () => {
  const container = box(800)
  const releases = []
  const seen = []
  const drawn = holdHeight(container, () => {
    container.children = 0 // emptied: without the hold the page would shrink here
    seen.push(container.offsetHeight)
    container.children = 790
    return 'stretches'
  }, (release) => releases.push(release))
  assert.equal(drawn, 'stretches')
  assert.deepEqual(seen, [800])
  // Held until the new charts have their size, then let go.
  assert.equal(container.style.minHeight, '800px')
  releases.forEach((release) => release())
  assert.equal(container.style.minHeight, '')
  assert.equal(container.offsetHeight, 790)
})

test('the hold is let go even when drawing fails', () => {
  const container = box(300)
  const releases = []
  assert.throws(() => holdHeight(container, () => { throw new Error('uPlot failed') }, (release) => releases.push(release)))
  releases.forEach((release) => release())
  assert.equal(container.style.minHeight, '')
})
