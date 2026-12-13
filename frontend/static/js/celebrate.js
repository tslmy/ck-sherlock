/* global confetti */
// Confetti when a puzzle is solved (https://github.com/catdad/canvas-confetti),
// and a bigger burst for three stars. canvas-confetti draws nothing for readers
// who prefer reduced motion.

/** Brass, bottle green, ink red and parchment, to suit the bench. */
const COLORS = ['#d9a940', '#1f5c4f', '#9b2c2c', '#f7f1e3', '#7a4f10']

/**
 * The bursts for a solve: one from the middle, or with three stars, one from
 * each side and a big one from the middle. Each is a canvas-confetti option set.
 */
export function bursts (stars) {
  const common = { colors: COLORS, disableForReducedMotion: true }
  if (stars !== 3) return [{ ...common, particleCount: 90, spread: 70, origin: { x: 0.5, y: 0.7 } }]
  return [
    { ...common, particleCount: 120, angle: 60, spread: 60, origin: { x: 0, y: 0.8 } },
    { ...common, particleCount: 120, angle: 120, spread: 60, origin: { x: 1, y: 0.8 } },
    { ...common, particleCount: 200, spread: 110, startVelocity: 50, origin: { x: 0.5, y: 0.6 } }
  ]
}

/** Throw the confetti for a solve with `stars` (or none yet known). Nothing if the library didn't load. */
export function celebrate (stars) {
  if (typeof confetti !== 'function') return
  bursts(stars).forEach((burst) => confetti(burst))
}
