import assert from 'node:assert/strict'
import { test } from 'node:test'

import { buildPuzzle, reactionsToCoefficients } from '../static/js/puzzle.js'

const draft = () => ({
  name: 'NO and Br2',
  reactions: [
    ['NO', 'NO', 'N2O2', ''],
    ['N2O2', 'Br2', 'NOBr', 'NOBr']
  ],
  speciesNames: ['NO', 'N2O2', 'Br2', 'NOBr'],
  speciesEnergies: [86600, 100000, 3100, 82400],
  reagentPERs: { NO: [true, false], Br2: [false, false] }
})

test('reactants count +1 and products -1, like the shipped puzzles', () => {
  const index = { A: 0, B: 1, C: 2 }
  assert.deepEqual(reactionsToCoefficients([['A', 'A', 'B', '']], index), [[2, -1, 0]])
  assert.deepEqual(reactionsToCoefficients([['C', '', 'A', 'B']], index), [[-1, -1, 1]])
  assert.deepEqual(reactionsToCoefficients([['A', 'B', 'A', 'B']], index), [[0, 0, 0]])
})

test('a valid draft becomes a puzzle file', () => {
  const { errors, puzzle } = buildPuzzle(draft())
  assert.deepEqual(errors, [])
  assert.deepEqual(puzzle.coefficient_dict, { NO: 0, N2O2: 1, Br2: 2, NOBr: 3 })
  assert.deepEqual(puzzle.coefficient_array, [[2, -1, 0, 0], [0, 1, 1, -2]])
  assert.equal(puzzle.energy_dict.NOBr, 82400)
  assert.deepEqual(puzzle.reagents, ['NO', 'Br2'])
  assert.deepEqual(puzzle.reagentPERs, { NO: [true, false], Br2: [false, false] })
})

const errorsFor = (change) => {
  const d = draft()
  change(d)
  return buildPuzzle(d).errors
}

test('bad drafts are refused with a reason', () => {
  assert.match(errorsFor((d) => { d.name = '../evil' }).join(), /puzzle name/)
  assert.match(errorsFor((d) => { d.speciesNames[1] = 'NO' }).join(), /unique/)
  assert.match(errorsFor((d) => { d.speciesEnergies[0] = NaN }).join(), /energy of NO/)
  assert.match(errorsFor((d) => { d.reactions[0][2] = 'XY' }).join(), /unknown species/)
  assert.match(errorsFor((d) => { d.reactions[0] = ['NO', '', '', ''] }).join(), /reactant and one product/)
  assert.match(errorsFor((d) => { d.reagentPERs = {} }).join(), /at least one species as a reagent/)
  assert.match(errorsFor((d) => { d.reagentPERs.NO = [true] }).join(), /one pre-equilibration choice per reaction/)
  assert.match(errorsFor((d) => { d.speciesNames.push(...Array.from({ length: 50 }, (_, i) => `S${i}`)) }).join(), /at most 50 species/)
})

test('no puzzle comes back when there are errors', () => {
  const d = draft()
  d.name = ''
  assert.equal(buildPuzzle(d).puzzle, null)
})
