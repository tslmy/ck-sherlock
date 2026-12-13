/* global driver */
// A guided first run with driver.js (https://driverjs.com/). On the tutorial
// puzzle the player builds the answer step by step; elsewhere it is a short tour.

const SEEN_KEY = 'ck-sherlock-tour-seen'

const overview = {
  element: '#overall',
  popover: { title: 'The reaction to explain', description: 'This is what happens overall. Your job is to find the elementary steps that make it happen.' }
}
const species = {
  element: '#speciesRow',
  popover: { title: 'The species', description: 'Species marked <b>start</b> go into the mix: you can change how much and how hot. You can also add some of any other species at the start.' }
}
const results = {
  element: '#results',
  popover: { title: 'Compare the curves', description: 'Each try gets a tab with its score. Solid curves are the true mechanism and dashed ones are yours, worst match first. 95% or more solves the puzzle.' }
}

/** The steps of the tour: hands-on for the tutorial puzzle, a quick look otherwise. */
export function tourSteps (tutorial) {
  if (!tutorial) {
    return [
      overview,
      species,
      {
        element: '#experimentControls',
        popover: { title: 'Experiment first', description: 'Run experiment runs only the true mechanism with the mix you set, and it is free. Change the amounts, the temperature or the lamp and run again: every run joins the same charts, so you can see what each change does. Linear, Log and Folded change how the charts show time.' }
      },
      {
        element: '#elementaryReactions',
        popover: { title: 'Your mechanism', description: 'Each row is one elementary step: up to two species react to give up to two species. A row turns green when it is balanced. Add a row for each step you suspect.' }
      },
      {
        element: '#plotButton',
        popover: { title: 'Test your steps', description: 'Plot fits your steps to every experiment you ran and scores how closely they follow the true curves in each. One set of rate constants has to explain every run at a temperature. Each new plot counts toward par, so experiment until you are sure.' }
      },
      results
    ]
  }
  return [
    { ...overview, popover: { ...overview.popover, description: 'Two NO2 molecules end up as one N2O4. Find the elementary step that does it.' } },
    species,
    {
      element: '#runExperimentButton',
      advanceOn: 'click',
      popover: { title: 'Run an experiment', description: 'Run experiment shows the true curves for the mix you set. It is free, and the first run downloads Python, so give it a moment.', instruction: 'Press Run experiment.', showButtons: ['close'] }
    },
    {
      element: '#elementaryReactionsTbody tr:first-child',
      advanceOn: { event: 'change', when: (row) => row.classList.contains('bg-success-subtle') },
      popover: {
        title: 'Write a step',
        description: 'Each row is one elementary step. It turns green when it is balanced.',
        instruction: 'Make this row read NO2 + NO2 = N2O4.',
        showButtons: ['close']
      }
    },
    {
      element: '#plotButton',
      advanceOn: 'click',
      popover: { title: 'Test your step', description: 'Plot fits your step to your experiment and draws its curves beside the true ones. Each new plot counts toward par.', instruction: 'Press Plot.', showButtons: ['close'] }
    },
    {
      // The banner that says whether the try solved the puzzle.
      element: '#result_panels .tab-pane.active .alert',
      waitForElement: 120000,
      popover: { title: 'Your result', description: 'The banner says whether you solved it: 95% or more does. Solid curves are the true mechanism and dashed ones are yours. Real puzzles take several steps: add a row for each one you suspect, then plot again.' }
    }
  ]
}

/** Run the tour now. */
export function startTour (tutorial) {
  driver.js.driver({ showProgress: true, steps: tourSteps(tutorial) }).drive()
}

/** Run the tour once per browser, on the first puzzle a player opens. */
export function startTourOnFirstVisit (storage, tutorial) {
  try {
    if (storage.getItem(SEEN_KEY)) return
    storage.setItem(SEEN_KEY, '1')
  } catch {
    return
  }
  startTour(tutorial)
}
