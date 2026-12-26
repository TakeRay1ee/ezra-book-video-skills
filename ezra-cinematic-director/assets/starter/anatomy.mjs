// Adult identity uses anatomical landmarks, not a universal head-size correction.
export const adult = Object.freeze({
  headTop: [0,-50], chin: [0,28], neckRoot: [-6,42],
  shoulders: [[-45,70],[40,70]], hips: [[-29,158],[23,158]],
  heels: [[-25,361],[35,361]], headScale: .73
})
export function atHead(ctx, draw, profile=adult) {
  const [x,y]=profile.neckRoot
  ctx.save();ctx.translate(x,y);ctx.scale(profile.headScale,profile.headScale);ctx.translate(-x,-y)
  try { draw() } finally {ctx.restore()}
}
export function headBodyRatio(p=adult) {
  return (Math.max(...p.heels.map(x=>x[1]))-p.headTop[1]*p.headScale-p.neckRoot[1]*(1-p.headScale)) /
    ((p.chin[1]-p.headTop[1])*p.headScale)
}
