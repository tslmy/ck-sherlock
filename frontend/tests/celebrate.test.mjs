import assert from 'node:assert/strict'
import { test } from 'node:test'

import { bursts, celebrate } from '../static/js/celebrate.js'

const particles = (list) => list.reduce((sum, burst) => sum + burst.particleCount, 0)

test('three stars throw more confetti than a plain solve', () => {
  assert.equal(bursts().length, 1)
  assert.equal(bursts(2).length, 1)
  assert.equal(bursts(3).length, 3)
  assert.ok(particles(bursts(3)) > 2 * particles(bursts()))
})

test('every burst stays still for readers who prefer reduced motion', () => {
  for (const burst of [...bursts(), ...bursts(3)]) assert.equal(burst.disableForReducedMotion, true)
})

test('nothing breaks when the confetti library did not load', () => {
  assert.doesNotThrow(() => celebrate(3))
})

test('each burst goes to the library', () => {
  const thrown = []
  globalThis.confetti = (options) => thrown.push(options)
  try {
    celebrate(3)
  } finally {
    delete globalThis.confetti
  }
  assert.deepEqual(thrown, bursts(3))
})
