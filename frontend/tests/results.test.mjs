import assert from 'node:assert/strict'
import { test } from 'node:test'

import { speciesByMatch, summarizeMatches } from '../static/js/results.js'

const result = {
  species: ['NO', 'N2O2', 'Br2', 'NOBr'],
  user: [[], [], [], []],
  species_scores: [62.1, 40.5, 92.0, 0]
}

test('species are listed worst match first', () => {
  assert.deepEqual(speciesByMatch(result).map((s) => s.name), ['NOBr', 'N2O2', 'NO', 'Br2'])
})

test('species without a match go last', () => {
  const r = { ...result, species_scores: [null, 50, 10, null] }
  assert.deepEqual(speciesByMatch(r).map((s) => s.name), ['Br2', 'N2O2', 'NO', 'NOBr'])
})

test('the summary names the worst species and a missing one', () => {
  assert.equal(
    summarizeMatches(result),
    "Furthest off: NOBr (0% match), N2O2 (41% match), NO (62% match). Your NOBr curve doesn't follow the true one at all: look for a missing or wrong step that makes or uses it."
  )
})

test('a close answer gets a short line, and a failed one none', () => {
  assert.equal(summarizeMatches({ ...result, species_scores: [99, 98, 100, null] }), 'Every species follows the true curve closely.')
  assert.equal(summarizeMatches({ ...result, user: null }), null)
})
