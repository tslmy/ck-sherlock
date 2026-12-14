import { reverseDict, checkBalance, checkOverallBalance } from './shared.js'
import { drawIndividual, drawCombined, drawRuns, runColor } from './charts.js'
import { describeRun, matchingRun, scoringRuns } from './bench.js'
import { loadRuns, saveRuns } from './bench-store.js'
import { celebrate } from './celebrate.js'
import { axisOptions, holdHeight } from './chart-view.js'
import { describeFolds } from './fold.js'
import { showFormula } from './formula.js'
import { DIM_HINT, LAMP_SWITCHES, lampIsLit, tooDim } from './lamp.js'
import { readNumber } from './numbers.js'
import { initHints, stepsOf } from './hints.js'
import { countPlot, loadPlots, plotKey } from './plots.js'
import { nextPuzzle, PASS_MARK, recordScore } from './progress.js'
import { showRun, summarizeMatches, worstRun } from './results.js'
import { chartBox, clearCharts, runPicker } from './run-picker.js'
import { forgetPuzzle } from './saved-data.js'
import { extraSteps, loadStars, recordStars, showsInCurves, starCard, starText, toStep } from './stars.js'
import { startTour, startTourOnFirstVisit } from './tour.js'
/* global $, Sortable, bootstrap, cheet, Worker */

let puzzleData = null
let puzzleName = null
let currentViewType = 'individual'
let chartView = 'linear' // the time axis of every chart: 'linear', 'log' or 'folded'
const results = {} // jobID -> simulation result
const pending = {} // jobID -> button to re-enable
const benchRuns = [] // bench experiments, in the order they were run
let runCount = 0
const requests = {} // jobID -> the steps and runs it plotted, and the plot count, for the star card
let plotCount = 0 // plots counted toward par (see plots.js)
const checks = {} // id -> resolves with the score of a quiet re-run, or null
let hintsTaken = () => 0
const SPINNER = '<span class="spinner-border spinner-border-sm me-1" aria-hidden="true"></span>'

const emptyElementaryReaction = $(`
  <tr class="elementaryReaction">
    <td class="bg-transparent"><input type="checkbox" class="form-check-input" checked aria-label="Use this reaction"></td>
    <td class="bg-transparent"><select class="form-select"><option value=""></option></select></td>
    <td class="bg-transparent">+</td>
    <td class="bg-transparent"><select class="form-select"><option value=""></option></select></td>
    <td class="bg-transparent">=</td>
    <td class="bg-transparent"><select class="form-select"><option value=""></option></select></td>
    <td class="bg-transparent">+</td>
    <td class="bg-transparent"><select class="form-select"><option value=""></option></select></td>
    <td class="bg-transparent"><button type="button" class="btn btn-danger btn-sm removeReaction">Remove</button></td>
  </tr>
`)

const onSelectChange = function () {
  checkBalance($(this).closest('tr'))
  updatePlotButton()
}

const removeElementaryReaction = function () {
  $(this).closest('tr').remove()
  updatePlotButton()
}

const addElementaryReaction = () => {
  const newRow = emptyElementaryReaction.clone()
  $('#elementaryReactionsTbody').append(newRow)
  newRow.find('button.removeReaction').on('click', removeElementaryReaction)
  newRow.find('select').on('change', onSelectChange)
  newRow.find('td>select').on('dragover', (e) => e.originalEvent.preventDefault())
  newRow.find('td>select').on('drop', function (e) {
    const species = e.originalEvent.dataTransfer.getData('species')
    if (species) $(this).val(species).trigger('change')
    e.originalEvent.preventDefault()
  })
}

// The simulator lives in a worker, which starts loading Python straight away.
const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' })
worker.onmessage = (event) => {
  const { type, id, text, result, message } = event.data
  if (type === 'status') {
    // A spinner while Python loads, so the first slow start doesn't look stuck.
    const loading = text.startsWith('Loading')
    $('#engineStatus').text(text).prepend(loading ? SPINNER : '')
  } else if (type === 'log') {
    const panel = $(`#${id} .view_info`)
    panel.text(panel.text() + text)
    panel.scrollTop(panel.prop('scrollHeight'))
  } else if (checks[id]) {
    const done = type === 'result' ? JSON.parse(result) : null
    checks[id](done?.user ? done.score : null)
    delete checks[id]
  } else if (type === 'result') {
    const run = benchRuns.find((r) => r.id === id)
    if (run) finishRun(run, JSON.parse(result))
    else finishJob(id, JSON.parse(result))
  } else if (type === 'error') {
    const run = benchRuns.find((r) => r.id === id)
    if (run) failRun(run, message)
    else failJob(id, message)
  }
}

const finishJob = (jobID, full) => {
  // The charts show one run at a time; the worst first.
  const result = full.runs ? showRun(full, worstRun(full)) : full
  results[jobID] = result
  const pane = $(`#${jobID}`)
  const $picker = runPicker(pane, full, (shown) => {
    results[jobID] = shown
    pane.find('.match-summary').text(summarizeMatches(shown) ?? '')
    redrawResults()
  })
  if ($picker) pane.find('.runs-summary').after($picker)
  pane.find('.card-footer').text(`Completed at ${new Date().toLocaleString()}`)
  if (!result.user) {
    pane.prepend('<div class="alert alert-warning">Your mechanism could not be simulated. Only the true curves are shown; see Messages for details.</div>')
  }
  if (result.user) {
    const $verdict = verdict(result.score)
    pane.prepend($verdict)
    if (result.score >= PASS_MARK) {
      celebrate()
      showStars($verdict, jobID, result.score)
    }
  }
  // The verdict above already gives the score.
  pane.find('.match-summary').text(summarizeMatches(result) ?? '')
  $(`#${jobID}_nav`).text(`Score: ${result.score.toFixed(1)}%`)
  pending[jobID].text('Plot')
  delete pending[jobID]
  updatePlotButton()
  if (currentViewType === 'info') setView('individual')
  else updateAllTabViews()
  document.getElementById('results').scrollIntoView({ behavior: 'smooth' })
}

/** A solved banner with a link to the next puzzle, or the best score so far and the pass mark. */
const verdict = (score) => {
  const { best, solved } = recordScore(window.localStorage, puzzleName, score)
  const $alert = $('<div class="alert" role="status"></div>')
  if (!solved) {
    return $alert.addClass('alert-info').text(`${score.toFixed(1)}%. ${PASS_MARK}% or more solves the puzzle; your best so far is ${best.toFixed(1)}%.`)
  }
  const next = nextPuzzle(JSON.parse($('#catalog').text()), puzzleName)
  $alert.addClass('alert-success').append($('<b></b>').text(`Solved! ${score.toFixed(1)}% match. `))
  if (next) {
    $alert.append('Next: ', $('<a class="alert-link"></a>').attr('href', `play.html?puzzle=${encodeURIComponent(next.name)}`).text(`${next.title} (${next.difficulty})`))
  } else {
    $alert.append('That was the last puzzle. ', $('<a class="alert-link" href="./">Back to the list</a>'))
  }
  return $alert
}

/** Score some steps against the true mechanism without showing a tab; null if they fail. */
const scoreOf = (reactions, runs) => new Promise((resolve) => {
  const id = `check-${crypto.randomUUID()}`
  checks[id] = resolve
  worker.postMessage({ type: 'run', id, request: plotRequest(id, reactions, runs), puzzle: JSON.stringify(puzzleData) })
})

/**
 * The star card under a solved verdict. Clean needs one re-run per extra step,
 * without that step, to see whether the curves show it.
 */
const showStars = ($verdict, jobID, score) => {
  const { reactions, runs, plots } = requests[jobID]
  const counts = { plots, par: puzzleData.par, hints: hintsTaken() }
  const $body = $('<div class="card-body"><p class="text-secondary mb-0">Checking your steps for extras…</p></div>')
  $verdict.after($('<div class="card star-card mb-3"></div>').append($body))
  const extras = extraSteps(stepsOf(puzzleData), reactions.map(toStep))
  Promise.all(extras.map((i) => scoreOf(reactions.filter((_, j) => j !== i), runs))).then((scores) => {
    const card = starCard({ ...counts, clean: scores.every((without) => !showsInCurves(score, without)) })
    recordStars(window.localStorage, puzzleName, card.total)
    showBestStars()
    if (card.total === 3) celebrate(3)
    $body.empty().append(
      $('<p class="star-total mb-2"></p>').text(starText(card.total)).attr('aria-label', `${card.total} of 3 stars`),
      card.stars.map((star) => $('<p class="mb-1"></p>').toggleClass('text-secondary', !star.earned)
        .append($('<b></b>').text(`${star.earned ? '★' : '☆'} ${star.name}: `), document.createTextNode(star.text)))
    )
    if (counts.hints) {
      const cost = counts.hints === 3 ? 'You saw the answer, which costs all three stars.' : `${counts.hints} ${counts.hints === 1 ? 'hint' : 'hints'} taken, a star each.`
      $body.append($('<p class="small text-secondary mb-0 mt-2"></p>').text(cost))
    }
  })
}

/** How many plots so far, against the puzzle's par. Experiments are free. */
const showPlotCount = () => {
  $('#runCount').text(`Plots so far: ${plotCount}, par ${puzzleData.par}`)
    .toggleClass('text-danger', plotCount > puzzleData.par)
}

/** The most stars this puzzle has earned in this browser, if it was ever solved. */
const showBestStars = () => {
  const best = loadStars(window.localStorage)[puzzleName]
  $('#bestStars').text(best === undefined ? '' : `Best: ${starText(best)}`)
    .attr('aria-label', best === undefined ? null : `Best: ${best} of 3 stars`)
}

/**
 * Plot needs balanced steps, at least one finished run to score them against,
 * and no plot already under way.
 */
const updatePlotButton = () => {
  checkOverallBalance('#plotButton')
  if (!scoringRuns(benchRuns).length || Object.keys(pending).length) {
    $('#plotButton').addClass('disabled').prop('disabled', true)
  }
}

const failJob = (jobID, message) => {
  const pane = $(`#${jobID}`)
  pane.prepend($('<div class="alert alert-danger"></div>').text(`The simulation failed: ${message}`))
  $(`#${jobID}_nav`).text('Failed')
  pending[jobID].text('Plot')
  delete pending[jobID]
  updatePlotButton()
  setView('info')
}

/**
 * Read the mix: the temperature, whether the gas lamp is lit, and how much of
 * each species goes in (and how hot each starting species was). Every number field is read first, so a blank
 * or half-typed one ("1e") is pointed out here instead of failing deep inside the
 * simulator. Returns null after showing the errors.
 */
const readMix = ({ quiet = false } = {}) => {
  const errors = []
  const read = (input, label) => {
    const { value, error } = readNumber(input, label)
    if (!quiet) $(input).toggleClass('is-invalid', Boolean(error))
    if (error) errors.push(error)
    return value
  }
  const temperature = read($('#reactionTemperature')[0], 'The reaction temperature')
  const conditions = $.makeArray(
    $('#speciesRow > .species-chip').map(function () {
      const name = $(this).attr('data-species')
      const condition = { name, amount: read($('input.amount', this)[0], `The amount of ${name}`) }
      const fridge = $('input.temperature', this)[0]
      if (fridge) condition.temperature = read(fridge, `The temperature of ${name}`)
      return condition
    })
  )
  if (!quiet) $('#inputErrors').text(errors.join(' ')).toggleClass('d-none', errors.length === 0)
  return errors.length ? null : { temperature, conditions, lamp: lampIsLit() }
}

/**
 * The run experiment button stays off while the mix is one already on the bench:
 * the same mix gives the same curves, whatever steps are proposed.
 */
const updateRunButton = () => {
  const mix = readMix({ quiet: true })
  const same = mix && matchingRun(benchRuns, mix)
  $('#runExperimentButton').prop('disabled', Boolean(same))
    .text(same ? `Same as ${same.label}` : 'Run experiment')
    .attr('title', same ? `This mix is already on the bench as ${same.label}; its curves are in Experiments.` : null)
}

/** Run the true mechanism alone with this mix, and add it to the experiments. */
const runExperiment = () => {
  const mix = readMix()
  if (!mix || matchingRun(benchRuns, mix)) return
  const run = addRun({ number: runCount + 1, shown: true, mix, result: null })
  saveBench()
  document.getElementById('bench').scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  startRun(run)
}

/** Send a run to the simulator. */
const startRun = (run) => {
  worker.postMessage({
    type: 'experiment',
    id: run.id,
    request: JSON.stringify({ jobID: run.id, ...run.mix }),
    puzzle: JSON.stringify(puzzleData)
  })
}

/**
 * Add a run to the experiments table: a new one, or one saved on an earlier
 * visit ({number, shown, mix, result}). A run without a result shows as running.
 */
const addRun = ({ number, shown, mix, result }) => {
  runCount = Math.max(runCount, number)
  const run = {
    id: `run-${crypto.randomUUID()}`,
    number,
    label: `Run ${number}`,
    color: runColor(number - 1),
    shown,
    lamp: mix.lamp,
    mix,
    result
  }
  benchRuns.push(run)
  const $row = $(`<tr id="${run.id}">
      <td><input type="checkbox" class="form-check-input" aria-label="Show ${run.label}"></td>
      <td class="text-nowrap"><span class="run-swatch" style="border-color: ${run.color}"></span>${run.label}</td>
      <td class="run-mix"></td>
      <td><button type="button" class="btn-close" aria-label="Remove ${run.label}"></button></td>
    </tr>`)
  $row.find('.run-mix').text(describeRun(mix.conditions, mix.temperature, mix.lamp))
  if (!result) $row.find('.run-mix').append(`<span class="run-status text-secondary ms-2">${SPINNER}running…</span>`)
  $row.find('input').prop('checked', shown).on('change', function () {
    run.shown = this.checked
    saveBench()
    drawBench()
  })
  $row.find('.btn-close').on('click', () => {
    benchRuns.splice(benchRuns.indexOf(run), 1)
    $row.remove()
    saveBench()
    drawBench()
    updateRunButton()
  })
  $('#runTbody').append($row)
  $('#bench').removeClass('d-none')
  updateRunButton()
  return run
}

/** Keep the runs for the next visit to this puzzle. */
const saveBench = () => {
  if (puzzleName) saveRuns(window.localStorage, puzzleName, benchRuns)
}

/** Bring back the runs of an earlier visit, running again any whose curves were not kept. */
const restoreBench = () => {
  const runs = loadRuns(window.localStorage, puzzleName).map(addRun)
  runs.filter((run) => !run.result).forEach(startRun)
  if (runs.length) drawBench()
}

/** Remove every run, here and in storage. */
const clearBench = () => {
  benchRuns.splice(0)
  $('#runTbody').empty()
  saveBench()
  drawBench()
  updateRunButton()
}

const finishRun = (run, result) => {
  run.result = result
  saveBench()
  $(`#${run.id} .run-status`).remove()
  drawBench(run)
  // Once, a free nudge when a run in the dark went nowhere for want of light.
  if (tooDim(puzzleData, run.lamp, result) && !$('#dimHint').length) {
    $('#hintList').append($('<li class="list-group-item" id="dimHint"></li>').text(DIM_HINT))
  }
}

const failRun = (run, message) => {
  $(`#${run.id} .run-status`).removeClass('text-secondary').addClass('text-danger').text(`failed: ${message}`)
}

/** Redraw the experiments' charts with the runs that are finished and shown. */
const drawBench = (finished) => {
  const runs = benchRuns.filter((run) => run.shown && run.result)
  $('#bench').toggleClass('d-none', benchRuns.length === 0)
  const scored = scoringRuns(benchRuns).length
  $('#plotScope').text(scored
    ? `Plot will fit your steps to all ${scored} finished run${scored > 1 ? 's' : ''} and score each.`
    : 'Run an experiment first: Plot scores your steps against your runs.')
  updatePlotButton()
  // A run that has just finished draws itself in, unless Skip is pressed.
  const $skip = $('#skipReplay').addClass('d-none').off('click')
  const container = document.getElementById('runCharts')
  const folds = holdHeight(container, () => drawRuns(container, runs, {
    ...axisOptions(chartView),
    replay: Boolean(finished) && runs[runs.length - 1] === finished,
    onReplay: (skip) => $skip.removeClass('d-none').on('click', skip),
    onReplayDone: () => $skip.addClass('d-none')
  }))
  $('#bench .fold-note').text(runs.length ? describeFolds(folds, runs[0].result.time_unit) : '')
  if (!runs.length && benchRuns.some((run) => run.result)) {
    $('#runCharts').append('<p class="text-secondary">Tick a run to see its curves.</p>')
  }
}

/** A plot request: score `reactions` against the bench `runs`, which are its only mixes. */
const plotRequest = (jobID, reactions, runs) => JSON.stringify({
  jobID,
  reactions,
  temperature: runs[0].temperature,
  conditions: runs[0].conditions,
  lamp: runs[0].lamp,
  runs
})

const plot = function () {
  // Only checked reactions that are balanced.
  const reactions = Array.from($('#elementaryReactionsTbody>tr.bg-success-subtle'))
    .filter((row) => $(row).find('input[type="checkbox"]').prop('checked'))
    .map((row) => Array.from($(row).find('td > select')).map((select) => select.value))
  const runs = scoringRuns(benchRuns)
  if (!runs.length) return
  // A plot that would show something new counts toward par; the same steps
  // against the same runs again doesn't.
  const { plots, counted } = countPlot(window.localStorage, puzzleName, plotKey(reactions, runs))
  plotCount = plots
  showPlotCount()

  // Element ids must not start with a digit.
  const jobID = `job-${crypto.randomUUID()}`

  const $btn = $(this)
  $btn.prop('disabled', true).html(`${SPINNER}Simulating…`)
  pending[jobID] = $btn
  requests[jobID] = { reactions, runs, plots }
  if (!counted) $('#plotScope').text('Same steps and runs as an earlier plot, so this one doesn\'t count toward par.')

  $('#resultsPlaceholder').addClass('d-none')
  $('#result_panels').append(`
    <div class="tab-pane" id="${jobID}" role="tabpanel">
      <p class="runs-summary view_individual view_combined mb-2"></p>
      <p class="match-summary view_individual view_combined"></p>
      <p class="chart-key view_individual view_combined"><span class="swatch"></span>true mechanism <span class="swatch dashed ms-3"></span>yours</p>
      <p class="fold-note small text-secondary view_individual view_combined"></p>
      <div class="charts view_individual"></div>
      <div class="charts view_combined"></div>
      <pre class="view_info job-log"></pre>
      <div class="card-footer small text-secondary"></div>
    </div>
  `)
  $('#result_nav').append(`
    <li class="nav-item" role="presentation">
      <button class="nav-link" id="${jobID}_nav" data-bs-toggle="tab" data-bs-target="#${jobID}" type="button" role="tab">Plotting…</button>
    </li>
  `)
  $(`#${jobID}_nav`).on('shown.bs.tab', updateAllTabViews).tab('show')
  setView('info')

  worker.postMessage({
    type: 'run',
    id: jobID,
    request: plotRequest(jobID, reactions, runs),
    puzzle: JSON.stringify(puzzleData)
  })
}

/** Type "cheat" to fill in the true mechanism. */
const cheat = () => {
  const reversedDict = reverseDict(puzzleData.coefficient_dict)
  for (const rxn of puzzleData.coefficient_array) {
    const slots = ['', '', '', '']
    let error = false
    for (const [key, coef] of Object.entries(rxn)) {
      const species = reversedDict[key]
      if (!species) continue
      if (coef === 1 || coef === 2) {
        if (slots[0] === '') {
          slots[0] = species
          if (coef === 2) slots[1] = species
        } else if (slots[1] === '') {
          slots[1] = species
        } else {
          error = true
          break
        }
      } else if (coef === -1 || coef === -2) {
        if (slots[2] === '') {
          slots[2] = species
          if (coef === -2) slots[3] = species
        } else if (slots[3] === '') {
          slots[3] = species
        } else {
          error = true
          break
        }
      }
    }
    if (!error) {
      addElementaryReaction()
      const row = $('#elementaryReactionsTbody > tr').last()
      const selects = $('td > select', row)
      for (let i = 0; i < 4; i++) $(selects[i]).val(slots[i])
      checkBalance(row)
    }
  }
  updatePlotButton()
}

const escapeHtml = (text) => $('<div>').text(text).html()

const initializePuzzle = (data) => {
  // A puzzle with real kinetics suggests a temperature at which something happens.
  if (data.temperature) $('#reactionTemperature').val(data.temperature)
  for (const key of Object.keys(data.coefficient_dict)) {
    emptyElementaryReaction.find('select').append(`<option value="${escapeHtml(key)}">${escapeHtml(key)}</option>`)
  }
  addElementaryReaction()
  if (data.overall) showFormula(document.getElementById('overall'), data.overall)
  $('#difficulty').text(data.difficulty ?? '')
  // With published kinetics an amount of 1 is a partial pressure of 1 bar.
  const unit = data.kinetics ? ' (bar)' : ''
  // Starting species first, so players see what goes into the mix.
  const species = Object.keys(data.coefficient_dict)
  const ordered = species.filter((key) => data.reagents.includes(key))
    .concat(species.filter((key) => !data.reagents.includes(key)))
  for (const key of ordered) {
    const name = escapeHtml(key)
    const isReagent = data.reagents.includes(key)
    const badge = isReagent ? ' <span class="badge text-bg-primary fw-normal">start</span>' : ''
    // Any species can go in; only starting species sit in a canister of their own
    // first, so only they have a temperature.
    const fridge = isReagent
      ? `<label class="species-field">At (K) <input class="temperature form-control form-control-sm" type="number" value="273.15" min="0" aria-label="Temperature of ${name}"></label>`
      : ''
    $('#speciesRow').append(`
      <div class="species-chip ${isReagent ? 'reactant' : 'nonReactant'}" data-species="${name}">
        <div class="species-name" draggable="true" title="Drag onto a step to use ${name} there">${name}${badge}</div>
        <label class="species-field">Amount${unit} <input class="amount form-control form-control-sm" type="number" value="${isReagent ? 1 : 0}" min="0" aria-label="Amount of ${name}"></label>
        ${fridge}
      </div>`)
  }
  $('#speciesRow .species-name').on('dragstart', function (evt) {
    evt.originalEvent.dataTransfer.setData('species', $(this).closest('.species-chip').attr('data-species'))
  })
}

/** Show one view in every result tab, drawing charts the first time they are visible. */
const updateAllTabViews = () => {
  $('#result_panels .tab-pane').each(function () {
    const $pane = $(this)
    $pane.find('.view_individual, .view_combined, .view_info').hide()
    $pane.find(`.view_${currentViewType}`).show()
    const $view = chartBox($pane, currentViewType)
    const result = results[this.id]
    // uPlot needs a visible container to measure, so draw into the active tab only.
    if (result && currentViewType !== 'info' && $pane.hasClass('active') && !$view.data('drawn')) {
      $view.data('drawn', true)
      const draw = currentViewType === 'individual' ? drawIndividual : drawCombined
      const folds = draw($view.get(0), result, axisOptions(chartView))
      $pane.find('.fold-note').text(describeFolds(folds, result.time_unit))
    }
  })
}

/** Draw every result tab's charts again, keeping the page's height while they redraw. */
const redrawResults = () => holdHeight(document.getElementById('result_panels'), () => {
  $('#result_panels .tab-pane').each(function () { clearCharts($(this)) })
  updateAllTabViews()
})

/**
 * Show every chart, experiments and results alike, with one time axis view.
 * Every view switch on the page shows the same choice.
 */
const setChartView = (view) => {
  chartView = view
  $('[data-chart-view]').each(function () {
    const on = this.dataset.chartView === view
    $(this).toggleClass('active', on).attr('aria-pressed', String(on))
  })
  drawBench()
  redrawResults()
}

/** Forget this puzzle's runs, plots, score and stars, then load it afresh. */
const startOver = () => {
  forgetPuzzle(window.localStorage, puzzleName)
  window.location.reload()
}

const setView = (viewType) => {
  currentViewType = viewType
  $(`#button_to_view_${viewType}`).prop('checked', true)
  updateAllTabViews()
}

const loadPuzzle = async () => {
  const name = new URLSearchParams(window.location.search).get('puzzle')
  if (!name) throw new Error('No puzzle was chosen.')
  const response = await fetch(`puzzles/${encodeURIComponent(name)}.json`)
  if (!response.ok) throw new Error(`There is no puzzle called "${name}".`)
  return { name, puzzle: await response.json() }
}

const sortableParams = { ghostClass: 'bg-info', chosenClass: 'bg-primary', animation: 150 }

$(async () => {
  let loaded
  try {
    loaded = await loadPuzzle()
  } catch (error) {
    $('#loadError').text(`${error.message} Pick one from the list of puzzles.`).removeClass('d-none')
    return
  }
  puzzleData = loaded.puzzle
  puzzleName = loaded.name
  const title = puzzleData.title || loaded.name
  $('#puzzleTitle').text(title)
  document.title = `${title} | Kinetective`
  $('input[name="viewType"]').on('change', function () {
    setView($(this).val())
  })
  initializePuzzle(puzzleData)
  $('#addElementaryReaction').on('click', addElementaryReaction)
  $('#plotButton').on('click', plot)
  $('#runExperimentButton').on('click', runExperiment)
  $(document).on('input', '#speciesRow input, #reactionTemperature', updateRunButton)
  $(document).on('click', LAMP_SWITCHES, updateRunButton)
  $('[data-chart-view]').on('click', function () { setChartView(this.dataset.chartView) })
  $('#clearRunsButton').on('click', clearBench)
  const startOverModal = new bootstrap.Modal('#startOverModal')
  $('#startOverButton').on('click', () => startOverModal.show())
  $('#confirmStartOverButton').on('click', startOver)
  restoreBench()
  Sortable.create(document.getElementById('elementaryReactionsTbody'), sortableParams)
  Sortable.create(document.getElementById('result_nav'), sortableParams)
  cheet('c h e a t', cheat)
  const tutorial = puzzleData.difficulty === 'Tutorial'
  $('#tourButton').on('click', () => startTour(tutorial))
  startTourOnFirstVisit(window.localStorage, tutorial)
  hintsTaken = initHints(puzzleData, cheat)
  plotCount = loadPlots(window.localStorage, puzzleName).length
  showPlotCount()
  showBestStars()
})
