// The gas lamp over the bench is the page's light and dark theme (Bootstrap's
// colour modes). In most puzzles it only changes the look. A puzzle whose
// kinetics list light-driven steps runs them only while the lamp is lit; the
// lamp is read when a run starts.

const KEY = 'kinetective-lamp'
const DAY = 24 * 60 * 60

/** The game's free hint when a run in the dark goes nowhere. */
export const DIM_HINT = '“Rather dim in here.” (Free: it is about the lamp, not the chemistry.)'

/** Whether the lamp is lit: as last set in this browser, else lit unless the system prefers dark. */
export function storedLamp (storage, prefersDark) {
  let stored = null
  try {
    stored = storage.getItem(KEY)
  } catch {
    // Storage blocked: fall back to the system setting.
  }
  return stored ? stored === 'lit' : !prefersDark
}

/** Remember the lamp for the next page. */
export function storeLamp (storage, lit) {
  try {
    storage.setItem(KEY, lit ? 'lit' : 'out')
  } catch {
    // The lamp just isn't remembered.
  }
}

/** Seconds until a run has made half of its total change, summed over species. */
export function halfTime ({ time, true: rows }) {
  const change = time.map((_, i) => rows.reduce((sum, row) => sum + Math.abs(row[i] - row[0]), 0))
  const half = change[change.length - 1] / 2
  return time[change.findIndex((c) => c >= half)]
}

/**
 * Whether the game should mention the lamp: it was out, the puzzle has steps that
 * light drives, and half of the run took over a day.
 */
export function tooDim (puzzle, lit, result) {
  const light = puzzle.kinetics?.light ?? []
  return !lit && light.length > 0 && result.time_unit === 's' && halfTime(result) > DAY
}

/** The lamp as the page shows it now. */
export const lampIsLit = () => document.documentElement.getAttribute('data-bs-theme') !== 'dark'

/** The lamp's switches: the one in the navigation bar, and the lamp's own on the play page's bench. */
export const LAMP_SWITCHES = '#lampSwitch, [data-lamp-switch]'

/** Light or put out the lamp: set the theme, the switches and their labels, and remember it. */
export function setLamp (lit) {
  document.documentElement.setAttribute('data-bs-theme', lit ? 'light' : 'dark')
  for (const button of document.querySelectorAll(LAMP_SWITCHES)) {
    button.setAttribute('aria-pressed', String(lit))
  }
  for (const state of document.querySelectorAll('.lamp-state')) {
    state.textContent = lit ? 'lit' : 'out'
  }
  storeLamp(window.localStorage, lit)
}

// In a browser, wire up the switches, including ones a page adds later (the
// play page draws its lamp once the puzzle has loaded). base.html already set
// the theme before the page was drawn, so there is no flash.
if (typeof document !== 'undefined') {
  document.addEventListener('click', (event) => {
    if (event.target.closest(LAMP_SWITCHES)) setLamp(!lampIsLit())
  })
  if (document.querySelector(LAMP_SWITCHES)) setLamp(lampIsLit())
}
