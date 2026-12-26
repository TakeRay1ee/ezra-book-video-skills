export const curve=x=>.5-.5*Math.cos(Math.PI*Math.max(0,Math.min(1,x)))
const lerp=(a,b,u)=>a+(b-a)*u
const mix=(hex,u)=>'#'+[1,3,5].map(i=>Math.round(lerp(255,parseInt(hex.slice(i,i+2),16),u)).toString(16).padStart(2,'0')).join('')
export const font=size=>'900 '+size+'px "Songti SC","Source Han Serif SC","Noto Serif CJK SC",serif'
export function phase(local,delay=.68,color='#FFDB9F'){
 const u=curve((local-Math.max(.4,delay))/.46)
 return {u,color:mix(color,u),scale:1}
}
function set(c,size,space){
 c.font=font(size);c.letterSpacing=space+'px';c.textAlign='center';c.textBaseline='middle'
 c.shadowColor='#051018bb';c.shadowBlur=9;c.shadowOffsetY=2
}
export function caption(c,text,time,mark={},y=950,opacity=1,size=68){
 if(time<0||opacity<=0)return
 c.save();set(c,size,2);c.globalAlpha=opacity
 const width=c.measureText(text).width
 if(width>1688)throw Error('请按语义分行或精简文字')
 const runs=[]
 let offset=0
 for(const m of (Array.isArray(mark)?mark:mark?.word?[mark]:[])){
  const pos=text.indexOf(m.word,offset)
  if(pos<0||!m.word)throw Error('重点词或顺序有误')
  if(pos>offset)runs.push([text.slice(offset,pos),null])
  runs.push([m.word,m]);offset=pos+m.word.length
 }
 if(offset<text.length)runs.push([text.slice(offset),null])
 let x=960-width/2
 for(const [s,m] of runs){
  const w=c.measureText(s).width
  const {u,color}=m?phase(time,m.delay,m.color):{u:0,color:'#FFFFFF'}
  c.fillStyle=color;c.fillText(s,x+w/2,y)
  if(m?.line&&u>0){c.fillStyle=m.color||'#FFDB9F';c.fillRect(x,y+size*.59,w*u,3)}
  x+=w
 }
 c.restore()
}
export function opening(c,o,t){
 if(t<5||!o)return
 const move=curve((t-7.9)/1.6),lift=curve((t-6)/1.2)
 caption(c,o.focus,t-5,o.mark,514-317*lift,curve((t-5)/.46)*(1-curve((t-7.3)/.6)),74)
 function width(s,z,k){set(c,z,k);return c.measureText(s).width}
 c.save()
 const largeSpace=width(o.title,244,20)>1650?5:20
 const size=244*Math.min(1,1650/width(o.title,244,largeSpace))
 const authorSize=54*Math.min(1,1620/width(o.author,54,4))
 let gap=width(o.title,49,4)+width(' · ',41,3)+width(o.author,41,3)>1300?1:3
 const tw=width(o.title,49,gap),aw=width(o.author,41,gap),dw=width(' · ',41,gap)
 const wrap=tw+aw+dw>1380,fit=Math.min(1,1380/(wrap?Math.max(tw,aw):tw+aw+dw))
 const ax=1824-aw*fit/2,tx=1824-(tw/2+(wrap?0:aw+dw))*fit
 const ay=wrap?151:92,ty=92
 const show=(s,x,y,z,k,alpha,color='#FFFFFF')=>{
  if(alpha<=0)return
  set(c,z,k);c.globalAlpha=alpha;c.fillStyle=color;c.fillText(s,x,y)
 }
 // Separate vertical lanes until the two measured text boxes clear one another.
 const lead=curve((t-7.9)/1.15),rise=curve((t-8.38)/1.12)
 show(o.author,lerp(960,ax,lead),lerp(wrap?890-122*lift:635-307*lift,ay,move),lerp(authorSize,41*fit,move),lerp(4,gap*fit,move),curve((t-5.5)/.5))
 show(o.title,lerp(960,tx,move)-(size*tw/49<1920?90:0)*Math.sin(Math.PI*move),
      lerp(588,ty,wrap?move:rise),lerp(size,49*fit,move),lerp(largeSpace,gap*fit,move),curve((t-6.8)/.5),phase(t-6.8,.6,'#FFF8E8').color)
 if(!wrap)show(' · ',1824-(aw+dw/2)*fit,92,41*fit,gap*fit,curve((t-9.24)/.26))
 c.restore()
}
