import assert from 'node:assert/strict'
import { test } from 'node:test'

import { describeImbalance } from '../static/js/shared.js'

test('a balanced reaction has no explanation', () => {
  assert.equal(describeImbalance({ H: 0, Br: 0 }), '')
})

test('says which side has extra atoms', () => {
  assert.equal(describeImbalance({ H: -2, Br: 1 }), 'Left has 1 more Br; Right has 2 more H')
})
