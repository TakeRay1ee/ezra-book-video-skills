// Coordinates are in the caller's design space. Keep lights specific to each shot.
export function contour(ctx,path,scale=1){
 ctx.save()
 ctx.strokeStyle='#321c26c2'
 ctx.lineWidth=1.15*scale
 ctx.stroke(path)
 ctx.translate(1.35*scale,-1.34*scale)
 ctx.globalAlpha*=.34
 ctx.lineWidth=.58*scale
 ctx.stroke(path)
 ctx.restore()
}
// Each argument is RGBA, equally sized. skin uses red=255 for protected skin.
// Supply a fresh frame. The two paper plates stay fixed across frames.
export function finish(frame,skin,wash,ink,seed=98345){
 const size=frame.length
 if(!size||size%4||[skin,wash,ink].some(p=>p.length!==size))throw Error('RGBA 尺寸不一致')
 for(let i=0;i<size;i+=4){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0
  const grain=(seed/4294967296-.5)
  const y=frame[i]*.28+frame[i+1]*.57+frame[i+2]*.15
  const light=Math.max(0,Math.min(1,(y-48)/174))
  const pigment=1-skin[i]/255
  const pool=(255-wash[i+1])*.26+(255-ink[i+1])*.073
  for(let k=0;k<3;k++){
   const p=frame[i+k]
   const rim=k===0?16*light-7:k===1?1:21-36*light
   const value=(p-126)*1.09+122+rim+(p-y)*.055
   const wet=(wash[i+k]-wash[i+1])*.18
   const texture=(wet+8-pool)*(.42+.58*light)+grain*14
   frame[i+k]=Math.max(0,Math.min(255,Math.round(value+grain*7+pigment*texture)))
  }
 }
 return frame
}
