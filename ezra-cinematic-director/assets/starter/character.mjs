import { tools } from './materials.mjs'
import { atHead } from './anatomy.mjs'
import { contour } from './painterly.mjs'
import { outfit, sleeve } from './wardrobe.mjs'
function portrait(c, tilt) {
  const { path, oval, linear } = tools(c)
  // Head rotates about the base of the skull. Neck extends under collar and hair.
  path(
    'M-23 17 C-17 42 -15 48 -28 58 Q-5 70 18 63 C6 49 7 41 13 29Z',
    linear(-16, 54, 15, 31, '#bd7861', '#ecb48c', '#995248', '#7c443d'),
  )
  atHead(c, () => {
  c.save()
  c.translate(-6, 27)
  c.rotate(tilt)
  c.translate(6, -27)
  path(
    'M-30 14 Q-40 -33 -8 -38 C9 -43 27 -33 27 -12 C28 5 25 21 20 28 C16 34 0 27 -12 19 L-24 15Z',
    linear(-23, 16, 29, -8, '#874539', '#d5846a', '#f8c59c', '#ffe0b0'),
  )
  path(
    'M-25 24 Q-41 16 -43 -5 C-53 -39 -24 -57 4 -49 Q26 -45 29 -23 Q24 -15 12 -22 C1 -1 -20 -2 -14 19 L-11 28Z',
    linear(-35, 29, -4, -46, '#201621', '#462830', '#231929', '#624033'),
  )
  path('M-35 -30 Q-10 -63 18 -36 Q-8 -50 -35 -25M-41 -14 Q-5 -16 12 -35 Q-8 -9 -41 -9', '#ad725d66')
  oval(-42, 7, 18, 20, linear(-61, 13, -33, -7, '#1f1620', '#482837', '#261c26'), 0.2)
  for (let i = 0; i < 4; i++) path('M-50 ' + (i * 5 - 7) + ' q-13 10 10 18', null, '#a3715866', 1.4)
  path('M-32 -10 Q-45 7 -31 23 M-34 -12 Q-40 3 -27 18', null, '#bf955a', 1.5)
  contour(c, new Path2D('M-30 14 Q-40 -33 -8 -38 C9 -43 27 -33 27 -12 C28 5 25 21 20 28'), .72)
  c.restore()
  })
}
export function actor(c, w, t, pose, progress) {
  const { path, oval } = tools(c),
    breath = Math.sin(t * 2.1),
    u = 0.5 - 0.5 * Math.cos(progress * Math.PI)
  const reach =
    { rain: u, room: 1 - u, bay: 0.38 + 0.27 * Math.cos(progress * Math.PI * 2), salon: 0.1 + 0.88 * u }[
      pose
    ] ?? u
  oval(-12, 361, 110, 7, '#21141f60')
  path('M-45 345 l0 16 41 0 q0 -8 -17 -9 l-2 -11 M15 341 l2 19 42 0 q0 -8 -16 -9 l-4 -15', '#241e29')
  c.save()
  c.translate(0, breath * 1.1)
  portrait(c, 0.025 + reach * 0.16 + (pose === 'bay' ? -0.19 : 0))
  outfit(c, w, breath)
  sleeve(c, w, -0.17 - reach * 0.59)
  c.restore()
}

export function dealer(c, t, w) {
  const { path, oval, linear } = tools(c)
  c.save()
  c.translate(0, Math.sin(t * 1.5) * 1.5)
  path(
    'M-59 116 L-50 49 Q-45 36 -13 29 L12 27 Q50 36 55 44 L65 115Z',
    linear(-50, 0, 60, 0, '#1b2331', '#444657', w.main),
  )
  path('M-22 34 L-10 87 16 34Z', w.accent)
  path('M-25 37 L-21 48 -9 43 1 48 6 36 -11 40Z', '#892c36')
  path(
    'M-24 -6 Q-19 -26 -2 -25 Q25 -25 19 2 L15 31 Q0 43 -11 31 C-22 29 -28 15 -24 -6Z',
    linear(-23, 0, 17, 19, '#e6af80', '#b47459', '#714037'),
  )
  path('M-29 -7 Q-27 -36 6 -29 Q31 -22 19 9 L15 18 8 16 4 -5 -13 -9Z', '#251e28')
  for (let i = 0; i < 3; i++) oval(-7, 91 + i * 10, 1.8, 2, '#b59a76')
  c.restore()
}
