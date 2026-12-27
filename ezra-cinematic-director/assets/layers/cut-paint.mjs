// Canvas 2D. Work in output pixels. Draw an isolated object into paint() or a cut
// sheet into sheet(). Both receive a local seeded random generator.
export function seed(n) {
  let a=n>>>0
  return ()=>((a=(Math.imul(1664525,a)+1013904223)>>>0)/4294967296)
}
function surface(w,h) {
  const c=document.createElement('canvas')
  c.width=w; c.height=h
  return c.getContext('2d',{willReadFrequently:true})
}
// A silhouette projected onto a receiving plane. Pass an optional clip on the
// destination before calling to constrain the cast shadow.
export function sheet(dst,draw,{id=1,dx=0,dy=8,blur=12,shade='#09081c9c',
    rim='#ffd9a377',edge=1,fibre=3}={}) {
  const {width:w,height:h}=dst.canvas, x=surface(w,h)
  draw(x,seed(id))
  if(fibre){
    const im=x.getImageData(0,0,w,h), d=im.data,r=seed(id+701)
    for(let i=0;i<d.length;i+=4)if(d[i+3]){
      const f=(r()+r()-1)*fibre
      for(let j=0;j<3;j++)d[i+j]+=f
    }
    x.putImageData(im,0,0)
  }
  dst.save()
  dst.shadowBlur=blur;dst.shadowColor=shade
  dst.shadowOffsetX=dx;dst.shadowOffsetY=dy
  if(edge){
    const k=surface(w,h)
    k.drawImage(x.canvas,0,0);k.globalCompositeOperation='source-in'
    k.fillStyle=rim;k.fillRect(0,0,w,h)
    dst.drawImage(k.canvas,0,-edge)
    dst.shadowColor='transparent'
  }
  dst.drawImage(x.canvas,0,0)
  dst.restore()
}
// Stroke colour is sampled only from the object's own underpainting.
// A local relief map carries paint ridges, independent of the subject outline.
export function paint(dst,[X,Y,w,h],draw,{id=7,radius=6,angle=()=>0,strength=.7,
    light=[-.52,-.85],density=1.75,variation=11}={}){
  if(![X,Y,w,h].every(Number.isInteger)||w<=0||h<=0||!Number.isFinite(radius)||radius<1||!Number.isFinite(density)||density<0)
    throw new RangeError('paint expects an integer region, radius >= 1 and finite density')
  const r=seed(id),x=surface(w,h)
  x.save();x.translate(-X,-Y);draw(x,r);x.restore()
  const im=x.getImageData(0,0,w,h),d=im.data,src=d.slice(),z=new Float32Array(w*h)
  for(const scale of [1.6,1,.48]){
    const R=radius*scale
    for(let j=0;j<density*w*h/(R*R*3);j++){
      const a=r()*w|0,b=r()*h|0,i=(b*w+a)*4
      if(!src[i+3]) continue
      const th=angle(X+a,Y+b)+(r()-.5)*.38, u=Math.cos(th),v=Math.sin(th)
      const len=R*(.85+r()*1.2),wid=R*(.25+r()*.45), skew=r()*.65-.325
      const tint=(r()-.5)*variation, hue=(r()-.5)*variation*.8, amp=R*(.45+r()*.5)
      const left=Math.max(0,Math.floor(a-len-wid)), right=Math.min(w,Math.ceil(a+len+wid))
      for(let y=Math.max(0,Math.floor(b-len-wid));y<Math.min(h,b+len+wid);y++)
        for(let xx=left;xx<right;xx++){
          const s=xx-a,t=y-b,m=(t*u-s*v)/wid
          if(Math.abs(m)>1)continue
          const l=(s*u+t*v)/len+skew*m
          if(Math.abs(l)>.99-.15*m*m||Math.abs(m)>.9-.13*l)continue
          const k=y*w+xx,p=k*4
          if(!src[p+3])continue
          const ratio=Math.min(1,(1-Math.abs(m))*4,(1-Math.abs(l))*7)
          const k2=ratio*(.28+.5*scale/1.6)
          const lip=Math.exp(-Math.pow((m+.63)*5,2))+.45*Math.exp(-Math.pow((l-.78)*9,2))
          z[k]=z[k]*(1-k2)+amp*k2*(.22+.35*lip+.04*Math.sin(m*30+2*l))
          const amount=k2*strength
          for(let c=0;c<3;c++){
            const toward=src[i+c]+tint+(1-c)*hue*m
            d[p+c]+=(toward-d[p+c])*amount
          }
        }
    }
  }
  for(let k=w+1;k<w*h-w-1;k++){
    if(!d[k*4+3])continue
    const a=z[k-1]-z[k+1],b=z[k-w]-z[k+w]
    const relief=32*strength*(a*light[0]+b*light[1])/Math.sqrt(1+a*a+b*b)
    for(let c=0;c<3;c++)d[k*4+c]+=relief
  }
  x.putImageData(im,0,0);dst.drawImage(x.canvas,X,Y)
}
