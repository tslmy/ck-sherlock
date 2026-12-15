/* global ResizeObserver */
// Paper on the desk: the notebook's pages and the review report are drawn from
// three slices of a rendered sheet (art/render_all.py): the top, a 1 cm band of
// the middle that repeats, and the bottom. The page grows with what is written
// on it; this rounds its height up to whole bands, so the grid lines run on
// into the bottom slice without a jump.
import { ART } from './lab-art.js'

const IMG = 'static/img/lab/'
// A url() in a custom property resolves against the stylesheet that uses it,
// so pictures named in CSS variables get the page's full address.
const IMG_URL = typeof document === 'undefined' ? IMG : new URL(IMG, document.baseURI).href

/** The paper's slices for a `data-paper` name ("notebookL", "notebookR" or "report"). */
export function paperParts (name) {
  const [set, part] = name === 'report' ? ['report', 'page'] : ['notebook', name.slice(-1)]
  const info = ART[set].parts[part]
  const file = name === 'report' ? 'report' : name
  return { ...info, file }
}

/** The height that `natural` px of writing takes on paper whose band is `band` px tall: whole bands. */
export const roundToBands = (natural, band) => (band > 0 ? Math.ceil(natural / band - 0.01) * band : natural)

/** Dress every [data-paper] element and keep its height in whole bands as it grows. */
export function fitPapers (root = document) {
  const sheets = [...root.querySelectorAll('[data-paper]')]
  const observer = new ResizeObserver((entries) => {
    for (const { target } of entries) {
      const sheet = target.closest('[data-paper]')
      const { w, mid } = paperParts(sheet.dataset.paper)
      const band = sheet.clientWidth * mid / w
      const inner = sheet.querySelector('.paper-in')
      inner.style.minHeight = `${roundToBands(target.offsetHeight, band)}px`
    }
  })
  for (const sheet of sheets) {
    const { w, top, bot, paper, file } = paperParts(sheet.dataset.paper)
    const style = sheet.style
    style.setProperty('--paper-top', `url(${IMG_URL}${file}-top.webp)`)
    style.setProperty('--paper-mid', `url(${IMG_URL}${file}-mid.webp)`)
    style.setProperty('--paper-bot', `url(${IMG_URL}${file}-bot.webp)`)
    style.setProperty('--paper-w', w)
    style.setProperty('--paper-top-h', top)
    style.setProperty('--paper-bot-h', bot)
    style.setProperty('--paper-left', paper[0])
    style.setProperty('--paper-right', w - paper[1])
    observer.observe(sheet.querySelector('.paper-content'))
  }
}
