/* global $, Sortable, cheet, bootstrap */
// The create page: compose reactions, describe the species, then download the
// puzzle file or try it in this browser. Nothing is sent anywhere.

import { moleculeToAtoms, checkBalance, checkOverallBalance } from './shared.js'
import { buildPuzzle } from './puzzle.js'
import { LOCAL_PUZZLE_KEY } from './constants.js'

const emptyElementaryReaction = $(
  `<tr class="elementaryReaction">
      <td class="bg-transparent"><input class="form-control" aria-label="Reactant 1"></td>
      <td class="bg-transparent">+</td>
      <td class="bg-transparent"><input class="form-control" aria-label="Reactant 2"></td>
      <td class="bg-transparent">=</td>
      <td class="bg-transparent"><input class="form-control" aria-label="Product 1"></td>
      <td class="bg-transparent">+</td>
      <td class="bg-transparent"><input class="form-control" aria-label="Product 2"></td>
      <td class="bg-transparent text-nowrap">
        <button type="button" class="btn btn-danger btn-sm removeReaction">Remove</button>
        <button type="button" class="btn btn-success btn-sm balanceReaction">Balance</button>
      </td>
  </tr>`
)

const escapeHtml = (text) => $('<div>').text(text).html()
const updateProceedButton = () => checkOverallBalance('#proceedButton')

const addElementaryReaction = () => {
  const row = emptyElementaryReaction.clone()
  $('#elementaryReactionsTbody').append(row)
  row.find('button.removeReaction').on('click', removeElementaryReaction)
  row.find('button.balanceReaction').on('click', balanceElementaryReaction)
  row.find('input').on('change', onInputChange)
  updateProceedButton()
}

const removeElementaryReaction = function () {
  $(this).closest('tr').remove()
  updateProceedButton()
}

/** Fill the second product with whatever atoms are left over. */
const balanceElementaryReaction = function () {
  const row = $(this).closest('tr')
  const species = $('input', row).map((i, obj) => $(obj).val())
  let atoms = {}
  for (let i = 0; i < 3; i++) {
    if (species[i] !== '') atoms = moleculeToAtoms(species[i], atoms, i < 2)
  }
  let guess = ''
  for (const element in atoms) {
    if (atoms[element] > 0) guess += element + (atoms[element] > 1 ? atoms[element] : '')
  }
  $('td:nth-child(7) > input', row).val(guess)
  checkBalance(row, 'input')
  updateProceedButton()
}

const onInputChange = function () {
  checkBalance($(this).closest('tr'), 'input')
  updateProceedButton()
}

/** Type "cheat" to fill in an example. */
const cheat = () => {
  const examples = [
    ['NO', 'NO', 'N2O2', ''],
    ['N2O2', 'Br2', 'NOBr', 'NOBr']
  ]
  for (const reaction of examples) {
    addElementaryReaction()
    const row = $('#elementaryReactionsTbody > tr').last()
    $('td > input', row).each((i, input) => $(input).val(reaction[i]))
    checkBalance(row, 'input')
  }
  updateProceedButton()
}

let reactions = []

const addSpeciesRow = (species) => {
  const name = escapeHtml(species)
  const row = $(
    `<tr>
      <td class="speciesName">${name}</td>
      <td><input class="energy form-control form-control-sm" type="number" value="0" aria-label="Free energy of ${name} in J/mol"></td>
      <td>
        <div class="input-group input-group-sm flex-nowrap">
          <span class="input-group-text"><input class="ifReactant form-check-input mt-0" type="checkbox" checked aria-label="${name} is a reagent"></span>
          <button type="button" class="btn btn-outline-secondary editPERsButton dropdown-toggle" data-bs-toggle="dropdown" data-bs-auto-close="outside" aria-expanded="false">Pre-equilibration</button>
          <ul class="PERs dropdown-menu p-2" style="min-width: 340px;">
            <li class="dropdown-header fw-bold text-primary pb-2">While ${name} sits on its own, these reactions run:</li>
          </ul>
        </div>
      </td>
    </tr>`
  )
  reactions.forEach((reaction, i) => {
    const text = escapeHtml(`${reaction[0]} + ${reaction[1]} → ${reaction[2]} + ${reaction[3]}`)
    const involved = reaction.includes(species)
    row.find('.PERs').append(
      `<li class="dropdown-item px-2 py-1 d-flex align-items-center">
        <input type="checkbox" class="form-check-input me-2 mt-0" id="per-${name}-${i}" ${involved ? 'checked' : 'disabled'}>
        <label class="${involved ? '' : 'text-muted'}" for="per-${name}-${i}">${text}</label>
      </li>`
    )
  })
  row.find('.ifReactant').on('change', function () {
    row.find('.editPERsButton').toggleClass('disabled', !this.checked)
  })
  $('#speciesTbody').append(row)
}

/** Collect the balanced reactions and list their species in the dialog. */
const proceed = () => {
  reactions = Array.from($('#elementaryReactionsTbody>tr.bg-success-subtle')).map((row) =>
    Array.from($('td>input', row)).map((input) => input.value.trim())
  )
  const species = [...new Set(reactions.flat().filter(Boolean))]
  $('#speciesTbody').empty()
  species.forEach(addSpeciesRow)
  $('#puzzleErrors').addClass('d-none').empty()
  if ($('#puzzleName').val() === 'Untitled Puzzle') $('#puzzleName').val(species.join(' '))
}

/** Build the puzzle from the dialog, or show what is wrong with it. */
const currentPuzzle = () => {
  const speciesNames = []
  const speciesEnergies = []
  const reagentPERs = {}
  $('#speciesTbody > tr').each(function () {
    const name = $('.speciesName', this).text().trim()
    speciesNames.push(name)
    speciesEnergies.push(parseFloat($('input.energy', this).val()))
    if ($('.ifReactant', this).is(':checked')) {
      reagentPERs[name] = $('.PERs input', this).map((i, input) => input.checked).get()
    }
  })
  const name = $('#puzzleName').val().trim()
  const { errors, puzzle } = buildPuzzle({ name, reactions, speciesNames, speciesEnergies, reagentPERs })
  const $errors = $('#puzzleErrors')
  if (errors.length) {
    $errors.html(`<ul class="mb-0">${errors.map((e) => `<li>${escapeHtml(e)}</li>`).join('')}</ul>`).removeClass('d-none')
    return null
  }
  $errors.addClass('d-none').empty()
  return { name, puzzle }
}

const download = () => {
  const built = currentPuzzle()
  if (!built) return
  const blob = new Blob([JSON.stringify(built.puzzle, null, 4) + '\n'], { type: 'application/json' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `${built.name}.json`
  link.click()
  URL.revokeObjectURL(link.href)
}

const playNow = () => {
  const built = currentPuzzle()
  if (!built) return
  window.localStorage.setItem(LOCAL_PUZZLE_KEY, JSON.stringify(built))
  window.location.href = 'play.html?local=1'
}

$(() => {
  $('#addElementaryReaction').on('click', addElementaryReaction)
  $('#proceedButton').on('click', () => {
    proceed()
    bootstrap.Modal.getOrCreateInstance('#speciesModal').show()
  })
  $('#downloadButton').on('click', download)
  $('#playButton').on('click', playNow)
  Sortable.create(document.getElementById('elementaryReactionsTbody'), {
    ghostClass: 'bg-info',
    chosenClass: 'bg-primary',
    animation: 150
  })
  cheet('c h e a t', cheat)
  addElementaryReaction()
})
