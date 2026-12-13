import assert from 'node:assert/strict'
import { test } from 'node:test'

import { readNumber } from '../static/js/numbers.js'

const field = (value, badInput = false) => ({ value, validity: { badInput } })

test('plain numbers and exponents are read', () => {
  assert.deepEqual(readNumber(field('1'), 'x'), { value: 1 })
  assert.deepEqual(readNumber(field(' 2.5e-3 '), 'x'), { value: 0.0025 })
  assert.deepEqual(readNumber(field('0'), 'x'), { value: 0 })
})

test('a field the browser could not parse is refused, not sent as null', () => {
  // Safari gives "" with badInput set for "1e".
  assert.match(readNumber(field('', true), 'Concentration of C2H6').error, /^Concentration of C2H6 must be a number/)
})

test('blank, partial, negative and non-finite values are refused', () => {
  for (const bad of ['', '1e', '-1', 'abc', 'Infinity']) {
    assert.ok(readNumber(field(bad), 'x').error, `accepted ${JSON.stringify(bad)}`)
  }
})
