// Sandbox mode for a puzzle, without a DOM, so it can be tested in Node.
//
// A sandbox is a puzzle played for its own sake: the same species, the same
// bench and the same Plot, but nothing is scored and nothing is saved, so the
// player can try mixes and steps freely. It is a link, play.html?puzzle=…&sandbox,
// so it can be bookmarked and shared.

/** Whether a page's query string (such as window.location.search) asks for the sandbox. */
export function isSandbox (search) {
  const value = new URLSearchParams(search).get('sandbox')
  return value !== null && value !== '0' && value !== 'false'
}

/** The play page for puzzle `name`, in the sandbox or not. */
export function playHref (name, sandbox = false) {
  return `play.html?puzzle=${encodeURIComponent(name)}${sandbox ? '&sandbox' : ''}`
}

/** The label of a Plot tab: its score, or in the sandbox just which try it was. */
export function tryLabel (result, tryNumber, sandbox) {
  return sandbox ? `Try ${tryNumber}` : `Score: ${result.score.toFixed(1)}%`
}
