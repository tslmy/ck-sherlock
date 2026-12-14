import assert from 'node:assert/strict'
import { test } from 'node:test'

import { loadRuns, saveRuns } from '../static/js/bench-store.js'

/** A localStorage stand-in that refuses items longer than `limit` characters. */
const memoryStorage = (limit = Infinity) => {
  const items = new Map()
  return {
    getItem: (k) => (items.has(k) ? items.get(k) : null),
    setItem: (k, v) => {
      if (v.length > limit) throw new Error('QuotaExceededError')
      items.set(k, String(v))
    },
    removeItem: (k) => items.delete(k)
  }
}

const mix = { temperature: 600, conditions: [{ name: 'Br2', amount: 1, temperature: 298.15 }] }
const result = { species: ['Br2'], time: [0, 1], time_unit: 's', true: [[1, 0.5]] }
const run = (number, extra = {}) => ({ number, shown: true, mix, result, id: `run-${number}`, color: '#000', ...extra })

test('runs come back as they were saved, without page-only fields', () => {
  const storage = memoryStorage()
  assert.equal(saveRuns(storage, 'Bromine', [run(1), run(3, { shown: false })]), 'all')
  assert.deepEqual(loadRuns(storage, 'Bromine'), [
    { number: 1, shown: true, mix, result },
    { number: 3, shown: false, mix, result }
  ])
})

test('each puzzle keeps its own runs', () => {
  const storage = memoryStorage()
  saveRuns(storage, 'Bromine', [run(1)])
  assert.deepEqual(loadRuns(storage, 'Chlorine'), [])
})

test('when the curves do not fit, the mixes are kept to run again', () => {
  const storage = memoryStorage(150)
  assert.equal(saveRuns(storage, 'Bromine', [run(1)]), 'mixes')
  assert.deepEqual(loadRuns(storage, 'Bromine'), [{ number: 1, shown: true, mix, result: null }])
})

test('removing the last run forgets the puzzle', () => {
  const storage = memoryStorage()
  saveRuns(storage, 'Bromine', [run(1)])
  saveRuns(storage, 'Bromine', [])
  assert.equal(storage.getItem('kinetective-bench:Bromine'), null)
})

test('unreadable storage counts as no runs', () => {
  const storage = memoryStorage()
  storage.setItem('kinetective-bench:Bromine', '{not json')
  assert.deepEqual(loadRuns(storage, 'Bromine'), [])
  storage.setItem('kinetective-bench:Bromine', JSON.stringify([{ number: 'x' }, run(2)]))
  assert.equal(loadRuns(storage, 'Bromine').length, 1)
})
