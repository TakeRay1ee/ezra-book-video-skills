import { tools } from './materials.mjs'
export function orbit(c, t, layer) {
  const { rect, line, oval, linear } = tools(c)
  if (layer === 'far') {
    rect(-50, 0, 1060, 550, linear(0, 0, 940, 540, '#203e4a', '#0f192a'))
    for (let i = 0; i < 48; i++) line(i * 24, 0, i * 24, 540, '#accfce13')
  } else if (layer === 'mid') {
    for (let i = 0; i < 9; i++) oval(497, 249, 116 + i * 27, 101 + i * 7, null, -0.55, '#75b4be70', 1.4)
    for (let j = 0; j < 3; j++) {
      const a = t * 0.85 + j * 2.08
      oval(
        497 + 196 * Math.cos(a) + 66 * Math.sin(a),
        249 - 120 * Math.cos(a) + 105 * Math.sin(a),
        13,
        13,
        ['#ffd389', '#cfefe9', '#cb796b'][j],
      )
    }
  } else oval(497, 249, 42, 42, '#daa96e', 0, '#ffe6b2', 2)
}
