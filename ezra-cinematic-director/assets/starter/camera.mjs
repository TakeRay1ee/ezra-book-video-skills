export function camera(c, layer, progress) {
  const d = { far: 2, mid: 8, people: 8, near: 23 }[layer]
  c.translate((progress - 0.5) * d, 0)
}
export function protect([x, y, k], progress) {
  const dx = x + (progress - 0.5) * 8
  const box = (l, t, r, b) =>
    [dx + k * l, y + k * t, dx + k * r, y + k * b].map((n) => Math.round(n * 2))
  return { face: box(-49, -53, 39, 47), hands: box(24, 78, 106, 166), letter: box(53, 45, 138, 159) }
}
