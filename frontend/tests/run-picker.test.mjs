import assert from 'node:assert/strict'
import { test } from 'node:test'

// The tests have no browser, so this stands in for the little of jQuery that the
// run picker and a result pane use: elements with a tag, classes, text and
// children; find() by "tag.class" selectors, comma-separated.
class Node {
  constructor (tag, classes = []) {
    Object.assign(this, { tag, classes: new Set(classes), children: [], parent: null, text: '', attrs: {}, data: {}, handlers: {} })
  }

  matches (selector) {
    const [tag, ...classes] = selector.trim().split('.')
    return (!tag || tag === this.tag) && classes.every((c) => this.classes.has(c))
  }

  descendants () {
    return this.children.flatMap((child) => [child, ...child.descendants()])
  }
}

class Set$ {
  constructor (nodes) { this.nodes = nodes }
  get length () { return this.nodes.length }
  each (f) { this.nodes.forEach(f); return this }
  find (selector) {
    const parts = selector.split(',')
    return new Set$(this.nodes.flatMap((n) => n.descendants()).filter((n) => parts.some((p) => n.matches(p))))
  }

  eq (i) { return new Set$(this.nodes.slice(i, i + 1)) }
  addClass (c) { return this.each((n) => n.classes.add(c)) }
  removeClass (c) { return this.each((n) => n.classes.delete(c)) }
  hasClass (c) { return this.nodes.some((n) => n.classes.has(c)) }
  attr (name, value) { return this.each((n) => { n.attrs[name] = value }) }
  removeData (key) { return this.each((n) => { delete n.data[key] }) }
  text (value) {
    if (value === undefined) return this.nodes.map((n) => n.text).join('')
    return this.each((n) => { n.text = String(value) })
  }

  on (event, handler) { return this.each((n) => { n.handlers[event] = handler }) }
  click () { return this.each((n) => n.handlers.click()) }
  empty () { return this.each((n) => { n.children.forEach((c) => { c.parent = null }); n.children = [] }) }
  append (...items) {
    const [target] = this.nodes
    for (const item of items) {
      for (const child of item.nodes) {
        child.parent = target
        target.children.push(child)
      }
    }
    return this
  }

  appendTo (other) { other.append(this); return this }
  after (other) {
    const [node] = this.nodes
    const siblings = node.parent.children
    for (const [i, child] of other.nodes.entries()) {
      child.parent = node.parent
      siblings.splice(siblings.indexOf(node) + 1 + i, 0, child)
    }
    return this
  }
}

const element = (tag, classes) => new Set$([new Node(tag, classes)])
globalThis.$ = (html) => {
  const [, tag, classes = ''] = html.match(/^<(\w+)(?:[^>]*class="([^"]*)")?/)
  return element(tag, classes.split(/\s+/).filter(Boolean))
}

const { chartBox, clearCharts, runPicker } = await import('../static/js/run-picker.js')

const run = (label, score) => ({ label, score, time: [0], true: [[1]], user: [[1]], species_scores: [100] })
const result = { score: 95, species: ['A'], runs: [run('Run 1', 100), run('Run 2', 90)] }

/** A result pane laid out as the play page lays it out, with the picker in place. */
const pane = (onPick) => {
  const $pane = element('div', ['tab-pane'])
  $pane.append(
    element('p', ['runs-summary', 'view_individual', 'view_combined']),
    element('div', ['charts', 'view_individual']),
    element('div', ['charts', 'view_combined'])
  )
  $pane.find('.runs-summary').after(runPicker($pane, result, onPick))
  return $pane
}

test('the charts are drawn into their own box, not the run picker', () => {
  const $pane = pane(() => {})
  for (const view of ['individual', 'combined']) {
    const $box = chartBox($pane, view)
    assert.equal($box.length, 1)
    assert.ok($box.hasClass('charts'))
  }
})

test('picking a run keeps the run buttons and clears only the charts', () => {
  const picked = []
  const $pane = pane((shown) => {
    picked.push(shown.time)
    clearCharts($pane)
  })
  // Something drawn in each chart box.
  for (const view of ['individual', 'combined']) chartBox($pane, view).append(element('canvas'))

  const buttons = () => $pane.find('button')
  assert.equal(buttons().length, 2)
  // Starts on the worst run, Run 2.
  assert.ok(buttons().eq(1).hasClass('active'))

  buttons().eq(0).click()
  assert.equal(buttons().length, 2)
  assert.ok(buttons().eq(0).hasClass('active'))
  assert.ok(!buttons().eq(1).hasClass('active'))
  assert.equal($pane.find('canvas').length, 0)
  assert.match($pane.find('.runs-summary').text(), /The charts show Run 1/)

  buttons().eq(1).click()
  assert.equal(buttons().length, 2)
  assert.ok(buttons().eq(1).hasClass('active'))
  assert.equal(picked.length, 2)
})
