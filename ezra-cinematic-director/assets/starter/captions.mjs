// Design coordinates 1920 × 1080. All reported rectangles use measured ink bounds.
export const curve = (x) => 0.5 - 0.5 * Math.cos(Math.PI * Math.max(0, Math.min(1, x)))
const lerp = (a, b, u) => a + (b - a) * u
const mix = (hex, u) =>
  '#' +
  [1, 3, 5]
    .map((i) =>
      Math.round(lerp(255, parseInt(hex.slice(i, i + 2), 16), u))
        .toString(16)
        .padStart(2, '0'),
    )
    .join('')
export const font = (size, theme = 'serif') =>
  theme === 'sans'
    ? '600 ' + size + 'px "PingFang SC",sans-serif'
    : '900 ' + size + 'px "Songti SC","Source Han Serif SC","Noto Serif CJK SC",serif'
export function phase(local, delay = 0.68, color = '#FFDB9F') {
  const u = curve((local - Math.max(0.4, delay)) / 0.46)
  return { u, color: mix(color, u), scale: 1 }
}
function style(c, size, space, theme) {
  c.font = font(size, theme)
  c.letterSpacing = space + 'px'
  c.textAlign = 'left'
  c.textBaseline = 'middle'
  c.shadowColor = '#051018cc'
  c.shadowBlur = 9
  c.shadowOffsetY = 2
}
export function caption(
  c,
  text,
  time,
  mark = {},
  y = 950,
  opacity = 1,
  size = 68,
  opt = {},
  boxes = [],
  id = 'body',
) {
  if (time < 0 || opacity <= 0) return
  const {
    theme = 'serif',
    spacing = 2,
    align = 'center',
    x = 960,
    safe = [48, 24, 1872, 1056],
    layer = 'body',
  } = opt
  size = opt.size ?? { label: 52, display: 96 }[layer] ?? size
  y = opt.y ?? y
  c.save()
  style(c, size, spacing, theme)
  c.globalAlpha = opacity
  const runs = []
  let offset = 0
  for (const m of Array.isArray(mark) ? mark : mark?.word ? [mark] : []) {
    const pos = text.indexOf(m.word, offset)
    if (pos < 0 || !m.word) throw Error('重点词或顺序有误')
    if (pos > offset) runs.push([text.slice(offset, pos), null])
    runs.push([m.word, m])
    offset = pos + m.word.length
  }
  if (offset < text.length) runs.push([text.slice(offset), null])
  const width = runs.reduce((w, [s]) => w + c.measureText(s).width, 0)
  let left = x - width * { left: 0, center: 0.5, right: 1 }[align],
    box = [Infinity, Infinity, -Infinity, -Infinity]
  for (const [s, m] of runs) {
    const q = c.measureText(s),
      w = q.width
    const { u, color } = m ? phase(time, m.delay, m.color) : { u: 0, color: '#FFFFFF' }
    c.fillStyle = color
    c.fillText(s, left, y)
    const underline = m?.line && u > 0
    if (underline) {
      c.fillStyle = m.color || '#FFDB9F'
      c.fillRect(left, y + size * 0.59, w * u, 3)
    }
    box = [
      Math.min(box[0], left - q.actualBoundingBoxLeft),
      Math.min(box[1], y - q.actualBoundingBoxAscent),
      Math.max(box[2], left + q.actualBoundingBoxRight),
      Math.max(box[3], y + q.actualBoundingBoxDescent, underline ? y + size * 0.59 + 3 : 0),
    ]
    left += w
  }
  boxes.push({ id, layer, text, box: box.map((v, i) => (i < 2 ? Math.floor(v) : Math.ceil(v))), safe })
  c.restore()
}
export function opening(c, o, t, boxes = []) {
  if (t < 5 || !o) return
  const center = o.center ?? 960,
    right = o.badge !== 'left',
    u = curve((t - 7.9) / 1.6),
    lift = curve((t - 6) / 1.2)
  const width = (s, z, k) => {
    c.save()
    style(c, z, k)
    const w = c.measureText(s).width
    c.restore()
    return w
  }
  const avail = 2 * Math.min(center - 90, 1830 - center)
  const title = Math.min(208, (171 * avail) / width(o.title, 208, 12))
  const badge = Math.min(50, (48 * 820) / width(o.title, 50, 3))
  const author = Math.min(56, (54 * avail) / width(o.author, 56, 4)),
    small = Math.min(42, (40 * 820) / width(o.author, 42, 3))
  const focus = Math.min(76, (74 * avail) / width(o.focus, 76, 2))
  if (Math.min(badge, small, focus, author) < 36 || title < 68) throw Error('标题区太窄，请重新排版')
  caption(
    c,
    o.focus,
    t - 5,
    o.mark,
    418 - 234 * lift,
    curve((t - 5) / 0.46) * (1 - curve((t - 7.3) / 0.6)),
    focus,
    { x: center },
    boxes,
    'focus',
  )
  // Keep two distinct lanes from the reading hold to the two-line corner credit.
  function credit(s, id, z, endSize, space, fromY, toY, start, duration) {
    const size = lerp(z, endSize, u),
      spacing = lerp(space, 3, u),
      w = width(s, size, spacing)
    const x = lerp(center, right ? 1824 - w / 2 : 96 + w / 2, u)
    caption(
      c,
      s,
      t - start,
      null,
      lerp(fromY, toY, u),
      curve((t - start) / duration),
      size,
      { x, spacing },
      boxes,
      id,
    )
  }
  credit(o.author, 'author', author, small, 4, 550 - 220 * lift, 69, 5.5, 0.5)
  credit(o.title, 'title', title, badge, 12, 592, 135, 6.8, 0.5)
}
export function typeset(c, plan, f) {
  const boxes = [],
    t = f / plan.fps
  opening(c, plan.opening, t, boxes)
  for (const line of plan.lines) {
    const [a, b, d, e] = line.frames
    if (f < a || f >= e) continue
    const y = line.layout?.y ?? line.y ?? (line.second ? 858 : 950)
    const show = (r, start, full, Y, layout, id) =>
      caption(
        c,
        r.text,
        (f - start) / plan.fps,
        r.mark,
        Y,
        curve((f - start) / (full - start)) * curve((e - f) / (e - d)),
        68,
        layout,
        boxes,
        id,
      )
    show(line, a, b, y, line.layout, line.id)
    if (line.second)
      show(
        line.second,
        line.second.start,
        line.second.full,
        y + 92,
        { ...line.layout, y: y + 92, ...line.second.layout },
        line.id + '.2',
      )
  }
  return boxes
}
