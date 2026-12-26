import { contour, finish } from '../ink-wash/fusion.mjs'
export { contour }
// Fixed, deterministic plates in layer-local coordinates. Not the approved photograph/plate files.
export function proceduralPlates(w,h,seed=91321) {
  const wash=new Uint8ClampedArray(w*h*4), ink=new Uint8ClampedArray(wash.length), skin=new Uint8ClampedArray(wash.length)
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0
    const i=4*(y*w+x),n=seed/4294967296
    const cloud=12*Math.sin(x*.021+y*.032)+8*Math.sin(x*.052-y*.036)+9*Math.sin(y*.015)
    const v=Math.max(0,Math.min(255,233+cloud-19*n))
    wash[i]=v+3;wash[i+1]=v;wash[i+2]=v-4;wash[i+3]=255
    const dry=228+14*Math.sin((x+y*.13)*.54)-25*n
    ink[i]=ink[i+1]=ink[i+2]=dry;ink[i+3]=255
  }
  return {wash,ink,skin}
}
export function paintLayer(ctx, plates) {
  const {width:w,height:h}=ctx.canvas
  const img=ctx.getImageData(0,0,w,h)
  finish(img.data,plates.skin,plates.wash,plates.ink)
  ctx.putImageData(img,0,0)
}
// Material lives in the garment's own coordinate system: it follows cloth transforms.
// Keep opacity modest so the large value shapes and costume colors remain legible.
export function fabric(ctx,path,style,seed=317) {
  const profiles={cloak:[3,.075,1.1,8],silk:[6,.065,.45,32],jacket:[2.8,.075,.7,6],velvet:[3,.10,1.3,10],uniform:[3,.065,.65,9]}
  const [spacing,alpha,width,length]=profiles[style]??profiles.cloak
  const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  ctx.save();ctx.clip(path);ctx.globalAlpha*=alpha
  // Fragmented, irregular local brush marks: avoid uniform horizontal fabric stripes.
  for(let y=-35;y<380;y+=spacing) for(let x=-105;x<105;x+=length+3) {
    const xx=x+rand()*length, yy=y+rand()*spacing, len=length*(.35+rand()*.65)
    ctx.beginPath();ctx.moveTo(xx,yy)
    if(style==='silk'||style==='velvet')ctx.quadraticCurveTo(xx+1,yy+len*.45,xx+2,yy+len*.7)
    else ctx.lineTo(xx+len,yy+len*.09)
    ctx.strokeStyle=rand()<.55?'#211a23':'#f7e2b5';ctx.lineWidth=width*(.5+rand()*.5);ctx.stroke()
  }
  ctx.restore()
}
