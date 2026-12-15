/* global $, bootstrap */
// hints.js: a ladder of hints for the play page, built from the puzzle file
// that is already loaded, so nothing is fetched and no answer is hidden away
// from the page. Each hint says a little more than the one before.

/** The true steps as {reactants, products} lists of species names. */
export function stepsOf (puzzle) {
  const nameOf = Object.fromEntries(Object.entries(puzzle.coefficient_dict).map(([name, index]) => [index, name]))
  return puzzle.coefficient_array.map((row) => {
    const step = { reactants: [], products: [] }
    for (const [index, coefficient] of Object.entries(row)) {
      const side = coefficient > 0 ? step.reactants : step.products
      for (let i = 0; i < Math.abs(coefficient); i++) side.push(nameOf[index])
    }
    return step
  })
}

const sideKey = (species) => species.filter(Boolean).sort().join('+')

/** Same for a step and its reverse, and for any order of the species. */
export function stepKey ({ reactants, products }) {
  return [sideKey(reactants), sideKey(products)].sort().join('=')
}

export const showStep = ({ reactants, products }) => `${reactants.join(' + ')} = ${products.join(' + ')}`

/** Species the true mechanism uses that none of the player's steps mention. */
export function untouchedSpecies (steps, playerSteps) {
  const touched = new Set(playerSteps.flatMap((s) => [...s.reactants, ...s.products]))
  const used = [...new Set(steps.flatMap((s) => [...s.reactants, ...s.products]))]
  return used.filter((name) => !touched.has(name))
}

/** The first true step that the player has not written down yet, if any. */
export function missingStep (steps, playerSteps) {
  const have = new Set(playerSteps.map(stepKey))
  return steps.find((s) => !have.has(stepKey(s)))
}

/** What the player has written so far: one {reactants, products} per table row. */
const readPlayerSteps = () =>
  $('#elementaryReactionsTbody > tr').toArray().map((row) => {
    const [a, b, c, d] = $(row).find('td > select').toArray().map((select) => select.value)
    return { reactants: [a, b].filter(Boolean), products: [c, d].filter(Boolean) }
  })

const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`

/** The text of each rung, worked out when it is asked for. */
export function hintTexts (steps, playerSteps) {
  const untouched = untouchedSpecies(steps, playerSteps)
  const missing = missingStep(steps, playerSteps)
  return [
    untouched.length
      ? `Your steps never use ${untouched[0]}, but the true mechanism does.`
      : 'Your steps already use every species the true mechanism uses.',
    `The true mechanism has ${plural(steps.length, 'step')}. Reversible steps count once.`,
    missing
      ? `One of the steps is ${showStep(missing)}.`
      : 'You have already written down every true step.'
  ]
}

/**
 * Wire up the hint box on the play page.
 * @param {Object} puzzle the loaded puzzle file
 * @param {Function} showAnswer fills the table with the true mechanism
 * @returns {Function} how many hints were taken; showing the answer counts as all three
 */
export function initHints (puzzle, showAnswer) {
  const steps = stepsOf(puzzle)
  let shown = 0
  let answerShown = false
  const $hintButton = $('#hintButton')
  // The sticky note's own words, keeping its small print.
  const $label = $hintButton.find('.sticky-label').length ? $hintButton.find('.sticky-label') : $hintButton
  $hintButton.on('click', () => {
    const text = hintTexts(steps, readPlayerSteps())[shown]
    $('#hintList').append($('<li></li>').text(text))
    shown++
    if (shown === 3) $hintButton.prop('disabled', true)
    $label.text(shown === 3 ? 'No more hints' : `Hint ${shown + 1}`)
  })
  const modal = new bootstrap.Modal('#answerModal')
  $('#showAnswerButton').on('click', () => modal.show())
  $('#confirmAnswerButton').on('click', () => {
    modal.hide()
    answerShown = true
    showAnswer()
  })
  return () => (answerShown ? 3 : shown)
}
