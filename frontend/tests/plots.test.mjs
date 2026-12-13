import assert from 'node:assert/strict'
import { test } from 'node:test'

import { countPlot, loadPlots, plotKey } from '../static/js/plots.js'

const memoryStorage = () => {
  const items = {}
  return { getItem: (k) => items[k] ?? null, setItem: (k, v) => { items[k] = String(v) } }
}

const steps = [['Br2', '', 'Br', 'Br'], ['Br', 'H2', 'HBr', 'H']]
const run1 = { temperature: 600, conditions: [{ name: 'Br2', amount: 1 }, { name: 'H2', amount: 1 }] }
const run2 = { temperature: 600, conditions: [{ name: 'Br2', amount: 1 }, { name: 'HBr', amount: 2 }] }

test('the same steps against the same runs are the same plot, in any order', () => {
  const reordered = [['HBr', 'H', 'Br', 'H2'], ['Br', 'Br', 'Br2', '']]
  assert.equal(plotKey(steps, [run1, run2]), plotKey(reordered, [run2, run1]))
})

test('another step or another run makes a new plot', () => {
  const key = plotKey(steps, [run1])
  assert.notEqual(plotKey([...steps, ['H', 'Br2', 'HBr', 'Br']], [run1]), key)
  assert.notEqual(plotKey(steps.slice(1), [run1]), key)
  assert.notEqual(plotKey(steps, [run1, run2]), key)
})

test('a plot counts once per puzzle, and the count survives a reload', () => {
  const storage = memoryStorage()
  const a = plotKey(steps, [run1])
  const b = plotKey(steps, [run1, run2])
  assert.deepEqual(countPlot(storage, 'Bromine', a), { plots: 1, counted: true })
  assert.deepEqual(countPlot(storage, 'Bromine', a), { plots: 1, counted: false })
  assert.deepEqual(countPlot(storage, 'Bromine', b), { plots: 2, counted: true })
  assert.deepEqual(countPlot(storage, 'Ethane', a), { plots: 1, counted: true })
  assert.deepEqual(loadPlots(storage, 'Bromine'), [a, b])
})

test('storage trouble does not break counting', () => {
  const broken = { getItem: () => '{not json', setItem: () => { throw new Error('full') } }
  assert.deepEqual(loadPlots(broken, 'Bromine'), [])
  assert.deepEqual(countPlot(broken, 'Bromine', 'x'), { plots: 1, counted: true })
})
