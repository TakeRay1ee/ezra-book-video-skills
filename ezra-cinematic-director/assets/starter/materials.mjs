export function seed(n = 31) {
  return () => (n = (Math.imul(n, 1664525) + 1013904223) >>> 0) / 4294967296
}
export function tools(c) {
  const grad = (g, cols) => {
    cols.forEach((x, i) => g.addColorStop(i / (cols.length - 1), x))
    return g
  }
  function draw(p, fill, stroke, w) {
    if (fill) {
      c.fillStyle = fill
      c.fill(p)
    }
    if (stroke) {
      c.strokeStyle = stroke
      c.lineWidth = w
      c.stroke(p)
    }
  }
  return {
    path: (s, ...args) => draw(new Path2D(s), ...args),
    rect: (x, y, w, h, col) => {
      c.fillStyle = col
      c.fillRect(x, y, w, h)
    },
    oval: (x, y, a, b, col, r = 0, stroke, w = 1) => {
      const p = new Path2D()
      p.ellipse(x, y, a, b, r, 0, Math.PI * 2)
      draw(p, col, stroke, w)
    },
    line: (x, y, u, v, col, w = 1) => {
      c.beginPath()
      c.moveTo(x, y)
      c.lineTo(u, v)
      c.strokeStyle = col
      c.lineWidth = w
      c.stroke()
    },
    linear: (x, y, a, b, ...colors) => grad(c.createLinearGradient(x, y, a, b), colors),
    halo: (x, y, r, col) => {
      const g = grad(c.createRadialGradient(x, y, 0, x, y, r), [col, col.slice(0, 7) + '00'])
      c.fillStyle = g
      c.fillRect(x - r, y - r, 2 * r, 2 * r)
    },
    place: (x, y, k, fn, r = 0) => {
      c.save()
      c.translate(x, y)
      c.scale(k, k)
      c.rotate(r)
      fn()
      c.restore()
    },
  }
}
export function tint(col, delta) {
  return (
    '#' +
    [1, 3, 5]
      .map((i) =>
        Math.max(0, Math.min(255, parseInt(col.slice(i, i + 2), 16) + delta))
          .toString(16)
          .padStart(2, '0'),
      )
      .join('')
  )
}
