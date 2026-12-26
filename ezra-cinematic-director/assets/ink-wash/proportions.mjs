// Relative to the uncorrected base drawing. Apply once in local coordinates.
export const standard = Object.freeze({
  head: Object.freeze({x: 1.09, y: 1.09, pivot: 53}),
  torso: Object.freeze({x: 0.86, y: 0.95, pivot: 100}),
})
export function beginPart(ctx, part, pivot = standard[part].pivot) {
  const {x,y}=standard[part]
  ctx.save()
  ctx.translate(0,pivot)
  ctx.scale(x,y)
  ctx.translate(0,-pivot)
}
