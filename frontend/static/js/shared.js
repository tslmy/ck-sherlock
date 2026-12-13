/* global $ */
// shared.js: Utility functions and helpers for play.js

/**
 * Reverse dictionary mapping {key: value} -> {value: key}
 * @param {Object} obj
 * @returns {Object}
 */
export function reverseDict (obj) {
  const reversed = {}
  for (const key in obj) {
    if (Object.hasOwn(obj, key)) {
      reversed[obj[key]] = key
    }
  }
  return reversed
}

/**
 * Parse a chemical formula into atom counts.
 * @param {string} species
 * @param {Object} atomsArray
 * @param {boolean} ifReactant
 * @returns {Object}
 */
function moleculeToAtoms (species, atomsArray, ifReactant) {
  const atoms = species.match(/([A-Z][a-z]?)(\d*)/g) || []
  for (const atom of atoms) {
    const number = parseInt(atom.replace(/[^\d]/g, ''), 10) || 1
    const element = atom.replace(/\d*/g, '')
    if (ifReactant) {
      atomsArray[element] = (atomsArray[element] || 0) + number
    } else {
      atomsArray[element] = (atomsArray[element] || 0) - number
    }
  }
  return atomsArray
}

/**
 * Explain which atoms are unbalanced, e.g. "Left has 1 more Br; right has 2 more H".
 * @param {Object} atomsArray element -> (left count - right count)
 * @returns {string} empty when balanced
 */
export function describeImbalance (atomsArray) {
  const parts = []
  for (const element of Object.keys(atomsArray).sort()) {
    const diff = atomsArray[element]
    if (diff !== 0) {
      parts.push(`${diff > 0 ? 'Left' : 'Right'} has ${Math.abs(diff)} more ${element}`)
    }
  }
  return parts.join('; ')
}

/**
 * Show or clear the explanation under a row's controls.
 * @param {jQuery} row
 * @param {string} message
 */
function showImbalance (row, message) {
  const cell = row.children('td').last()
  let note = cell.children('.invalid-feedback')
  if (!message) {
    note.remove()
    return
  }
  if (note.length === 0) {
    note = $('<div class="invalid-feedback d-block" role="alert"></div>').appendTo(cell)
  }
  note.text(message)
}

/**
 * Check if a reaction row is balanced and update its style.
 * @param {jQuery} row
 * @returns {boolean}
 */
export function checkBalance (row) {
  const cells = $('td>select', row).toArray()
  let atomsArray = {}
  for (let i = 0; i < cells.length; i++) {
    const species = cells[i].value
    if (species === '') continue
    atomsArray = moleculeToAtoms(species, atomsArray, i < 2)
  }
  if (
    Object.keys(atomsArray).length === 0 ||
    (cells[0].value === cells[2].value && cells[1].value === cells[3].value) ||
    (cells[0].value === cells[3].value && cells[1].value === cells[2].value)
  ) {
    row.removeClass('bg-danger-subtle bg-success-subtle')
    showImbalance(row, '')
    return false
  } else {
    let ifBalanced = true
    for (const i in atomsArray) {
      if (atomsArray[i] !== 0) {
        ifBalanced = false
        break
      }
    }
    if (ifBalanced) {
      row.removeClass('bg-danger-subtle').addClass('bg-success-subtle')
    } else {
      row.addClass('bg-danger-subtle').removeClass('bg-success-subtle')
    }
    showImbalance(row, describeImbalance(atomsArray))
    return ifBalanced
  }
}

/**
 * Check if all reactions are valid and enable/disable the proceed/plot button.
 * @param {string} buttonSelector
 */
export function checkOverallBalance (buttonSelector) {
  if (
    $('#elementaryReactionsTbody>tr.bg-danger-subtle').length === 0 &&
    $('#elementaryReactionsTbody>tr.bg-success-subtle').length > 0
  ) {
    $(buttonSelector).removeClass('disabled').prop('disabled', false)
  } else {
    $(buttonSelector).addClass('disabled').prop('disabled', true)
  }
}
