// Chemical formulas with their subscripts, without a DOM, so it can be tested in Node.

/**
 * Split text such as "2 NO2 → N2O4" into pieces, marking the digits that are
 * subscripts: those right after a letter or a closing bracket. A leading count
 * such as the 2 in "2 NO2" stays as it is. Returns [{text, sub}].
 */
export function formulaParts (text) {
  const parts = []
  let at = 0
  for (const piece of text.split(/(\d+)/)) {
    const sub = /^\d+$/.test(piece) && /[A-Za-z)\]]/.test(text[at - 1] ?? '')
    if (piece) parts.push({ text: piece, sub })
    at += piece.length
  }
  return parts
}

/** Fill `element` with `text`, digits in formulas as <sub>. */
export function showFormula (element, text) {
  element.replaceChildren(...formulaParts(text).map(({ text: piece, sub }) => {
    if (!sub) return document.createTextNode(piece)
    const node = document.createElement('sub')
    node.textContent = piece
    return node
  }))
}
