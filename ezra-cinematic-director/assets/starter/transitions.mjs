// Programmatic motifs adapted from the approved transition study; no external pictures.
import { seed, tools, tint } from './materials.mjs'
import { paintLayer, proceduralPlates } from './painterly.mjs'
export const types=['floral','watercolor','curtain']
const clamp=x=>Math.max(0,Math.min(1,x)), ease=x=>{x=clamp(x);return x*x*(3-2*x)}
export function transitionAt(rows, shots, frame) {
  const r=(rows??[]).find(r=>{const start=shots.find(s=>s.id===r.to)?.start;return frame>=start&&frame<start+r.frames})
  if(!r)return null
  const start=shots.find(s=>s.id===r.to).start
  return {...r,start,progress:(frame-start)/(r.frames-1)}
}
export function createTransitions(makeCanvas,w=1920,h=1080) {
  const A=makeCanvas(w,h),B=makeCanvas(w,h),mask=makeCanvas(w,h),tmp=makeCanvas(w,h)
  const mg=mask.getContext('2d'),tg=tmp.getContext('2d')
  const wash=makeCanvas(w,h),wg=wash.getContext('2d');let washKey=''
  const stamps=new Map()
  function stamp(colors){
    const key=colors.join('/');if(stamps.has(key))return stamps.get(key)
    const buf=makeCanvas(240,240),g=buf.getContext('2d'),{place,path,linear,oval}=tools(g),[leaf,flower,gold]=colors
    place(120,120,2.3,()=>{for(let n=0;n<3;n++)for(let i=0;i<9-n*2;i++){const ang=i/(9-n*2)*Math.PI*2+n*.5;place(0,0,1-n*.24,()=>{path('M0 3 Q-23 -9 -19 -25 Q0 -38 17 -27 Q26 -9 0 3',linear(0,-30,0,4,tint(flower,26),flower,tint(flower,-40)));path('M-15 -25 Q0 -35 15 -26',null,gold+'77',.9)},ang)}oval(0,0,4,3,gold)})
    paintLayer(g,proceduralPlates(240,240));if(stamps.size>=6)stamps.delete(stamps.keys().next().value);stamps.set(key,buf);return buf
  }
  const clear=(g)=>{g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';g.clearRect(0,0,w,h)}
  const layer=(g,src)=>{clear(tg);tg.drawImage(src,0,0);tg.globalCompositeOperation='destination-in';tg.drawImage(mask,0,0);tg.globalCompositeOperation='source-over';g.drawImage(tmp,0,0)}
  function edgeMask(p,kind) {
    clear(mg);mg.fillStyle='#fff'
    const x=w*1.31-(w*1.62)*ease(p)
    const edge=y=>x+w*(kind==='floral'?.055:.035)*Math.sin(y/h*Math.PI*1.3)+w*.021*Math.sin(y/h*Math.PI*3.6+.8)
    mg.beginPath();mg.moveTo(w+4,-4);mg.lineTo(edge(-4),-4)
    for(let y=-4;y<=h+10;y+=Math.max(2,h/95))mg.lineTo(edge(y),y)
    mg.lineTo(w+4,h+10);mg.closePath();mg.fill()
    return edge
  }
  function bloom(src,p,r,blur=0) {
    clear(mg);mg.fillStyle='#fff';const {origin=[.74,.28]}=r
    if(p<=0)return
    const x=origin[0]*w,y=origin[1]*h,rad=Math.max(w,h)*1.8*ease(p)
    if(p>=.99){mg.fillRect(0,0,w,h);return}
    mg.filter=blur?'blur('+blur+'px)':'none';mg.beginPath()
    for(let i=0;i<=96;i++){const a=i/96*Math.PI*2,q=rad*(1+.11*Math.sin(a*5+1.65)+.05*Math.sin(a*11-3.3));const xx=x+q*Math.cos(a),yy=y+q*.87*Math.sin(a);i?mg.lineTo(xx,yy):mg.moveTo(xx,yy)}
    mg.closePath();mg.fill();mg.filter='none'
  }
  function apply(g,r) {
    const p=clamp(r.progress), colors=r.palette
    clear(g);g.drawImage(A,0,0)
    if(p===0)return
    if(p===1){g.drawImage(B,0,0);return}
    if(r.kind==='watercolor') {
      if(washKey!==colors.join('/')) {
        clear(wg);const gr=wg.createLinearGradient(0,h,w,0);colors.forEach((co,i)=>gr.addColorStop(i/(colors.length-1),co));wg.fillStyle=gr;wg.fillRect(0,0,w,h);paintLayer(wg,proceduralPlates(w,h));washKey=colors.join('/')
      }
      bloom(B,clamp(p*1.29),r,h*.018);layer(g,wash)
      bloom(B,clamp((p-.16)/.81),r,h*.008);layer(g,B)
    } else {
      const edge=edgeMask(p,r.kind);layer(g,B);g.save();g.globalAlpha=Math.pow(Math.sin(Math.PI*p),.62)*.88
      if(r.kind==='floral') {
        const R=seed(1417),d=h/540,{line,path,oval,place,linear}=tools(g),leaf=colors[0],flower=colors[1],gold=colors[2]
        for(let j=0;j<65;j++){let y=j*h/64;line(edge(y),y,edge(y+h/64),y+h/64,leaf,8*d)}
        for(let j=0;j<10;j++){const y=(j-.4)*h/8,x=edge(y),sgn=j%2?-1:1,xx=x+sgn*(70+R()*70)*d,yy=y+(R()*90-50)*d
          path('M'+x+' '+y+' Q'+((x+xx)/2)+' '+(yy+25*d)+' '+xx+' '+yy,null,leaf,4*d)
          for(let k=1;k<=3;k++){const u=k/3,a=x+(xx-x)*u,b=y+(yy-y)*u
            place(a,b,d,()=>{path('M0 0 Q-32 -6 -39 -31 Q-4 -32 0 0',linear(-28,-12,0,0,leaf,tint(leaf,30),leaf));line(-32,-25,0,0,gold,.7)},sgn*(.5+R()))
          }
          if (j%2) place(xx,yy,d*(.8+R()*.5),()=>g.drawImage(stamp(colors),-60,-60,120,120))
        }
      } else {
        const center=edge(0),left=center-w*.17,right=center+w*.15,gr=g.createLinearGradient(left,0,right,0)
        const [dark,mid,light]=colors
        ;[[0,dark],[.18,mid],[.32,light],[.4,mid],[.58,dark],[.72,mid],[.84,light],[1,dark]].forEach(([o,c])=>gr.addColorStop(o,c))
        g.fillStyle=gr;g.beginPath();g.moveTo(left,-10);g.bezierCurveTo(left+w*.14,h*.24,left,h*.6,left+w*.05,h+10);g.lineTo(right,h+10);g.bezierCurveTo(right-w*.05,h*.65,right+w*.024,h*.35,right,-10);g.closePath();g.fill();g.clip()
        const R=seed(4910);for(let i=0;i<22;i++){const x=left+(right-left)*i/22;g.beginPath();g.moveTo(x,-5);g.bezierCurveTo(x+w*.077,h*.3,x-w*.012,h*.55,x+w*.025,h+7);g.strokeStyle=i%2?light+'66':dark+'80';g.lineWidth=(.8+R()*2)*h/540;g.stroke()}
        for(let j=0;j<90;j++){const y=j*h/90+R()*2;g.beginPath();g.moveTo(left-w*.06,y);g.lineTo(right+w*.04,y+R()*3);g.strokeStyle=light+'25';g.lineWidth=.6*h/540;g.stroke()}
      }
      g.restore()
    }
  }
  return {A,B,apply,clear}
}
