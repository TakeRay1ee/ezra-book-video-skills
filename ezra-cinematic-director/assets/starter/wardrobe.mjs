import { fabric, contour } from './painterly.mjs'
import { tools, tint } from './materials.mjs'
export function outfit(c, w, breathe) {
  const { path, linear, oval, line } = tools(c),
    col = w.main,
    trim = w.accent,
    dark = tint(col, -42)
  const satin = w.style === 'silk',
    cape = w.style === 'cloak',
    lapel = w.style === 'jacket',
    gala = w.style === 'velvet'
  const wool = linear(-44, 64, 44, 56, dark, col, tint(col, satin ? 51 : 25), col, dark)
  const cloth=(d,fill)=>{path(d,fill);const shape=new Path2D(d);fabric(c,shape,w.style);contour(c,shape,.58)}
  // Skirt panels open out from the waist. The folds return to different seam points.
  cloth(
    'M-30 152 Q-47 174 -51 212 Q-61 269 -96 349 Q-55 374 63 353 Q45 296 35 208 Q35 174 21 155Z',
    linear(-72, 0, 45, 0, dark, col, dark, col, tint(col, 26), col, dark),
  )
  for (let j = -2; j <= 2; j++) {
    const x = j * 11,
      dx = j * 29 + breathe * 2
    path(
      'M' +
        x +
        ' 169 Q' +
        (x - 23) +
        ' 221 ' +
        dx +
        ' 355 q7 3 12 0 Q' +
        (x - 15) +
        ' 224 ' +
        x +
        ' 169',
      j % 2 ? '#160f212c' : '#ffedd019',
    )
  }
  cloth(
    'M-19 55 Q-50 65 -39 98 L-26 149 Q-34 157 -34 167 Q-4 176 26 159 Q20 148 24 134 C26 120 45 104 36 91 L20 62Z',
    wool,
  )
  if (gala) {
    path(
      'M-43 73 Q-35 56 -20 52 L13 57 Q26 65 32 74 Q16 95 0 86 Q-20 75 -43 73',
      linear(-38, 0, 30, 0, '#a56457', '#f3bf97'),
    )
    path('M-42 72 Q-14 72 7 87 Q20 90 32 74', null, trim, 3)
    for (let i = 0; i < 13; i++) oval(-13 + i * 2.8, 64 + Math.sin(i * 0.21) * 13, 1.9, 2.1, '#f8d597')
  } else if (lapel) {
    path('M-19 55 L16 57 28 87 14 134 -25 60Z', trim)
    path('M-29 57 L-16 46 Q-9 70 16 127 L-27 83 -17 76 -34 72Z', tint(col, 36))
    path('M13 49 L31 68 26 72 37 81 14 131 22 80Z', tint(col, -22))
  } else if (satin) {
    path('M-18 44 Q-8 51 14 47 L18 62 Q14 72 -22 60Z', trim)
    for (let j = 0; j < 6; j++)
      path(
        'M' + (-22 + j * 7) + ' 64 Q' + (5 + j * 6) + ' 99 ' + j * 3 + ' 145',
        null,
        '#f5e1cc63',
        1.25,
      )
  } else {
    path('M-47 63 Q-39 40 -14 43 L17 54 Q39 64 37 89 L21 81 Q-1 65 -47 63', dark)
  }
  if (!gala) for (let i = 0; i < 4; i++) oval(17 - i * 0.7, 93 + 14 * i, 2.4, 2.5, trim, 0, '#431f2855')
  path('M-30 148 Q-5 154 22 143 L22 153 Q-12 164 -32 157Z', dark)
  path('M-30 149 Q-5 155 22 144', null, trim, 1.3)
  if (cape) {
    cloth(
      'M-2 58 Q-42 38 -54 75 C-69 128 -66 194 -97 235 Q-73 251 -36 244 Q-12 117 2 81 L28 78Z',
      linear(-85, 120, -21, 133, dark, col, tint(col, 22), dark, col),
    )
    path('M-93 234 Q-74 242 -38 238 Q-15 102 3 73', null, trim, 2)
    path('M-50 63 Q-35 32 -18 42 L22 63 24 78 Q-12 49 -50 78Z', tint(col, 18))
    oval(16, 70, 6, 7, trim)
    oval(15, 69, 3, 4, '#714238')
  }
}
export function sleeve(c, w, angle) {
  const { path, oval, linear, line } = tools(c),
    col = w.main,
    trim = w.accent
  c.save()
  c.translate(-24, 81)
  c.rotate(angle * 0.18)
  const puff = ['velvet', 'silk'].includes(w.style)
  path(
    'M-12 0 Q-6 -25 10 -10 C19 4 13 27 22 60 Q25 79 7 81 C-10 78 -14 25 -12 0',
    linear(-16, 0, 19, 0, tint(col, -32), tint(col, 28), col, tint(col, -28)),
  )
  if (puff) {
    path(
      'M-13 47 Q-27 19 -19 -2 Q-13 -23 9 -16 Q28 -8 21 23 L15 44 Q4 49 -13 47Z',
      linear(-21, 6, 21, -6, tint(col, -35), col, tint(col, 42), col),
    )
    path('M-12 45 Q-5 48 17 43', null, trim, 2)
    for (let j = 0; j < 3; j++) path('M' + (-8 + j * 7) + ' -13 q-10 20 -1 51', null, '#fff3d244', 1.4)
  }
  c.translate(10, 69)
  c.rotate(angle)
  path(
    'M-6 -12 Q5 -16 29 -10 L69 -8 70 7 Q31 8 3 12 Q-13 14 -11 1Z',
    linear(0, -13, 0, 12, tint(col, 25), col, tint(col, -36)),
  )
  path('M54 -10 Q62 -1 56 10 L71 9 Q77 0 69 -10Z', trim)
  for (let i = 0; i < 3; i++) line(56 + i * 4, -8, 59 + i * 4, 8, '#33191d65', 0.7)
  c.translate(70, 0)
  // Palm under paper, thumb in front, with the same local grip throughout.
  path('M0 -6 Q12 -12 23 -7 L43 -2 Q47 2 42 4 L14 7 0 5Z', '#cc8a6b')
  c.rotate(-angle - 0.17)
  path('M13 -29 L69 -32 71 3 15 6Z', linear(16, -28, 42, 6, '#f6e9c2', '#cda97c'), '#a57350', 0.8)
  path('M13 -29 L41 -7 69 -32', null, '#986740', 1)
  oval(42, -9, 5, 4, '#ae4936')
  path('M5 0 Q12 -10 25 -12 Q32 -11 26 -7 L18 -2 Q15 6 4 4Z', '#efb689')
  c.restore()
}
