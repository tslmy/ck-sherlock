import { loadProgress, PASS_MARK } from './progress.js'

// Mark each puzzle card with the best score kept in this browser.
const progress = loadProgress(window.localStorage)
for (const card of document.querySelectorAll('.puzzle-card')) {
  const best = progress[card.dataset.puzzle]
  if (best === undefined) continue
  const badge = card.querySelector('.progress-badge')
  badge.textContent = best >= PASS_MARK ? `Solved, ${best.toFixed(0)}%` : `Best ${best.toFixed(0)}%`
  badge.classList.remove('d-none')
}
