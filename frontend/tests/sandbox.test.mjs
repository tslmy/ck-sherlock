import assert from 'node:assert/strict'
import { test } from 'node:test'

import { isSandbox, playHref, tryLabel } from '../static/js/sandbox.js'

test('the sandbox is asked for in the query string', () => {
  assert.equal(isSandbox('?puzzle=Bromine'), false)
  assert.equal(isSandbox('?puzzle=Bromine&sandbox'), true)
  assert.equal(isSandbox('?sandbox=1&puzzle=Bromine'), true)
  assert.equal(isSandbox('?puzzle=Bromine&sandbox=0'), false)
  assert.equal(isSandbox('?puzzle=Bromine&sandbox=false'), false)
})

test('a play link names the puzzle and, if asked, the sandbox', () => {
  assert.equal(playHref('NO and Br2 to NOBr'), 'play.html?puzzle=NO%20and%20Br2%20to%20NOBr')
  assert.equal(playHref('Bromine', true), 'play.html?puzzle=Bromine&sandbox')
  assert.equal(isSandbox(playHref('Bromine', true).split('?')[1]), true)
})

test('a sandbox try is numbered, not scored', () => {
  const result = { score: 63.25 }
  assert.equal(tryLabel(result, 2, false), 'Score: 63.3%')
  assert.equal(tryLabel(result, 2, true), 'Try 2')
})
