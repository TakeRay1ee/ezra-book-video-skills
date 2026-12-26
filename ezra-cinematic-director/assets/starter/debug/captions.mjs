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
import { opening as bookOpening, titlePlate } from '../captions.mjs'
export function opening(c,o,t) {
  titlePlate(c,t,'coast')
  bookOpening(c,o,t)
}
