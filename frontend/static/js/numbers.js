// Reading number fields without a DOM, so it can be tested in Node.

/**
 * Read an <input type="number"> (or anything with `value` and `validity`) as a
 * number of 0 or more. A field the browser could not parse, such as "1e" typed on
 * an iPad, has an empty value and `validity.badInput` set; parseFloat would turn
 * it into NaN, which JSON sends as null.
 *
 * Returns { value } or { error } naming `label`.
 */
export function readNumber (input, label) {
  const text = String(input.value ?? '').trim()
  const value = Number(text)
  if (input.validity?.badInput || text === '' || !Number.isFinite(value) || value < 0) {
    return { error: `${label} must be a number of 0 or more.` }
  }
  return { value }
}
