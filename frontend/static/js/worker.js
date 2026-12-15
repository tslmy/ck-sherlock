/* global self */
// Runs the Kinetective kernel in Pyodide, off the page's main thread. This is a
// module worker: Pyodide no longer supports classic workers.
//
// Messages in:  {type: 'run', id, request, puzzle}  (request and puzzle are JSON text)
//               {type: 'experiment', id, request, puzzle}  (the true mechanism only)
// Messages out: {type: 'status', text}
//               {type: 'log', id, text}
//               {type: 'result', id, result}  (result is JSON text)
//               {type: 'error', id, message}

const PYODIDE_VERSION = '314.0.8'
const PYODIDE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`
// The kernel, game/ and tabulate, zipped by the build. The worker's own ?v= covers
// the zip too, so a fresh worker never runs old code.
const CODE_URL = new URL('../../py/ckwatson.zip' + self.location.search, self.location.href).href

const status = (text) => self.postMessage({ type: 'status', text })

async function start () {
  status('Loading Python…')
  const { loadPyodide } = await import(PYODIDE_URL + 'pyodide.mjs')
  const pyodide = await loadPyodide({ indexURL: PYODIDE_URL })
  status('Loading NumPy and SciPy…')
  const [, code] = await Promise.all([
    pyodide.loadPackage(['numpy', 'scipy']),
    fetch(CODE_URL).then((response) => {
      if (!response.ok) throw new Error(`Could not load ${CODE_URL}: ${response.status}`)
      return response.arrayBuffer()
    })
  ])
  pyodide.unpackArchive(code, 'zip', { extractDir: '/home/pyodide/ckwatson' })
  pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide/ckwatson')")
  const browser = pyodide.pyimport('game.browser')
  status('Ready.')
  return browser
}

const ready = start()
ready.catch((error) => status(`Could not start the simulator: ${error.message}`))

self.onmessage = async (event) => {
  const { type, id, request, puzzle } = event.data
  if (type !== 'run' && type !== 'experiment') return
  try {
    const browser = await ready
    const job = type === 'run' ? browser.run : browser.run_experiment
    const result = job(request, puzzle, (text) =>
      self.postMessage({ type: 'log', id, text })
    )
    self.postMessage({ type: 'result', id, result })
  } catch (error) {
    // A Python error's message is its whole traceback, which the log already
    // shows; the alert only needs the last line, such as "ValueError: ...".
    const lines = String(error.message).trim().split('\n')
    self.postMessage({ type: 'error', id, message: lines[lines.length - 1] })
  }
}
