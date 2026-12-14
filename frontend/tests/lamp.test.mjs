import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

import { halfTime, storedLamp, storeLamp, tooDim } from '../static/js/lamp.js'

const bromine = JSON.parse(readFileSync(new URL('../../puzzles/Bromine.json', import.meta.url)))
const tutorial = JSON.parse(readFileSync(new URL('../../puzzles/NO2 to N2O4.json', import.meta.url)))

const memoryStorage = () => {
  const items = {}
  return { getItem: (k) => items[k] ?? null, setItem: (k, v) => { items[k] = String(v) } }
}

test('the lamp follows the system until it is switched, then stays as set', () => {
  const storage = memoryStorage()
  assert.equal(storedLamp(storage, false), true)
  assert.equal(storedLamp(storage, true), false)
  storeLamp(storage, true)
  assert.equal(storedLamp(storage, true), true)
  const blocked = { getItem: () => { throw new Error('SecurityError') }, setItem: () => { throw new Error('SecurityError') } }
  assert.equal(storedLamp(blocked, true), false)
  storeLamp(blocked, false)
})

const run = (seconds) => ({
  time_unit: 's',
  time: [0, seconds / 2, seconds, 2 * seconds],
  true: [[1, 0.9, 0.5, 0.2], [0, 0.1, 0.5, 0.8]]
})

test('half time is when half of the total change is done', () => {
  assert.equal(halfTime(run(100)), 100)
})

test('The game mentions the lamp only for a slow run in the dark of a light-driven puzzle', () => {
  const twoDays = 2 * 24 * 3600
  assert.equal(tooDim(bromine, false, run(twoDays)), true)
  assert.equal(tooDim(bromine, true, run(twoDays)), false)
  assert.equal(tooDim(bromine, false, run(60)), false)
  assert.equal(tooDim(tutorial, false, run(twoDays)), false)
})
