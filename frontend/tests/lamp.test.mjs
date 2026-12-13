import assert from 'node:assert/strict'
import { test } from 'node:test'

import { storedLamp, storeLamp } from '../static/js/lamp.js'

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
