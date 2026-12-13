// Buttons to pick which run of a multi-run plot the charts show.
import { describeRuns, showRun, worstRun } from './results.js'
/* global $ */

/**
 * A row of buttons, one per run with its score, for the result pane `$pane`.
 * `result` is the whole plot result; `onPick(shown)` gets the result with the
 * picked run's curves at the top level. Starts on the worst run. Returns null
 * for a result with one run.
 */
export function runPicker ($pane, result, onPick) {
  const runs = result.runs || []
  if (runs.length < 2) return null
  const $group = $('<div class="btn-group btn-group-sm flex-wrap" role="group" aria-label="Which run the charts show"></div>')
  const pick = (index) => {
    $group.find('button').removeClass('active').attr('aria-pressed', 'false')
    $group.find('button').eq(index).addClass('active').attr('aria-pressed', 'true')
    $pane.find('.runs-summary').text(describeRuns(result, index))
    onPick(showRun(result, index))
  }
  runs.forEach((run, index) => {
    $('<button type="button" class="btn btn-outline-secondary"></button>')
      .text(`${run.label}: ${run.score.toFixed(1)}%`)
      .on('click', () => pick(index))
      .appendTo($group)
  })
  const start = worstRun(result)
  $group.find('button').eq(start).addClass('active').attr('aria-pressed', 'true')
  $pane.find('.runs-summary').text(describeRuns(result, start))
  // A block of its own: an inline button group would squeeze the charts beside it.
  return $('<div class="mb-2 view_individual view_combined"></div>').append($group)
}
