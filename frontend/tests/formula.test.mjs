import assert from 'node:assert/strict'
import { test } from 'node:test'

import { formulaParts } from '../static/js/formula.js'

/** The parts as text, with _ before each subscript. */
const marked = (text) => formulaParts(text).map(({ text, sub }) => (sub ? `_${text}` : text)).join('')

test('digits in a formula are subscripts, and counts in front of one are not', () => {
  assert.equal(marked('2 NO2 → N2O4'), '2 NO_2 → N_2O_4')
  assert.equal(marked('2 H2 + O2 → 2 H2O'), '2 H_2 + O_2 → 2 H_2O')
  assert.equal(marked('CH4 + Cl2 → ClCH3 + HCl, and on to Cl4C'), 'CH_4 + Cl_2 → ClCH_3 + HCl, and on to Cl_4C')
  assert.equal(marked('Ca(OH)2'), 'Ca(OH)_2')
})

test('the parts put back together are the text', () => {
  const text = 'C2H6 → C2H4 + H2, with some CH4'
  assert.equal(formulaParts(text).map((part) => part.text).join(''), text)
})
