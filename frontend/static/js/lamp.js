// The gas lamp over the bench is the page's light and dark theme (Bootstrap's
// colour modes). In most puzzles it only changes the look. A puzzle whose
// kinetics list light-driven steps runs them only while the lamp is lit; the
// lamp is read when a run starts.

const KEY = 'ck-sherlock-lamp'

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

/** The lamp as the page shows it now. */
export const lampIsLit = () => document.documentElement.getAttribute('data-bs-theme') !== 'dark'

/** Light or put out the lamp: set the theme, the switch's label, and remember it. */
export function setLamp (lit) {
  document.documentElement.setAttribute('data-bs-theme', lit ? 'light' : 'dark')
  const button = document.getElementById('lampSwitch')
  if (button) {
    button.setAttribute('aria-pressed', String(lit))
    button.querySelector('.lamp-state').textContent = lit ? 'lit' : 'out'
  }
  storeLamp(window.localStorage, lit)
}

// In a browser, wire up the switch in the navigation bar. base.html already set
// the theme before the page was drawn, so there is no flash.
if (typeof document !== 'undefined') {
  const button = document.getElementById('lampSwitch')
  if (button) {
    setLamp(lampIsLit())
    button.addEventListener('click', () => setLamp(!lampIsLit()))
  }
}
