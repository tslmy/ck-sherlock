import assert from 'node:assert/strict'
import { test } from 'node:test'

import { describeRun, runTables, scoringRuns } from '../static/js/bench.js'

test('a run is described by what went in and how hot', () => {
  const conditions = [
    { name: 'Br2', amount: 1, temperature: 298.15 },
    { name: 'H2', amount: 0.25 },
    { name: 'HBr', amount: 0 }
  ]
  assert.equal(describeRun(conditions, 600), 'Br2 1, H2 0.25 at 600 K')
  assert.equal(describeRun([{ name: 'X', amount: 1 / 3 }], 273.15), 'X 0.333 at 273.15 K')
  assert.equal(describeRun([{ name: 'X', amount: 0 }], 300), 'Nothing at 300 K')
})

test('a run says whether the gas lamp was lit', () => {
  assert.equal(describeRun([{ name: 'Br2', amount: 1 }], 500, true), 'Br2 1 at 500 K, lamp lit')
  assert.equal(describeRun([{ name: 'Br2', amount: 1 }], 500, false), 'Br2 1 at 500 K, lamp out')
})

const fast = { time: [0, 1, 2], true: [[1, 0.5, 0.4], [0, 0.5, 0.6]] }
const slow = { time: [0, 5, 10], true: [[1, 0.8, 0.5], [0, 0.2, 0.5]] }

test('a run that settles early is held at its last value until the slowest ends', () => {
  const [a, b] = runTables([fast, slow])
  assert.deepEqual(a, [[0, 1, 2, 10], [1, 0.5, 0.4, 0.4], [0, 0.5, 0.6, 0.6]])
  assert.deepEqual(b, [[0, 5, 10], [1, 0.8, 0.5], [0, 0.2, 0.5]])
})

test('a log time axis drops time 0', () => {
  const [a] = runTables([fast, slow], { logTime: true })
  assert.deepEqual(a, [[1, 2, 10], [0.5, 0.4, 0.4], [0.5, 0.6, 0.6]])
})

test('a plot scores against the finished runs only', () => {
  const mix = { temperature: 600, conditions: [{ name: 'Br2', amount: 1 }], lamp: true }
  const runs = [
    { label: 'Run 1', mix, result: {} },
    { label: 'Run 2', mix, result: null },
    { label: 'Run 3', mix: { ...mix, temperature: 700, lamp: false }, result: {} }
  ]
  assert.deepEqual(scoringRuns(runs), [
    { label: 'Run 1', temperature: 600, conditions: mix.conditions, lamp: true },
    { label: 'Run 3', temperature: 700, conditions: mix.conditions, lamp: false }
  ])
  assert.deepEqual(scoringRuns([]), [])
})
