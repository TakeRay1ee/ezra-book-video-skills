import {createCanvas,Path2D} from '@napi-rs/canvas'
import {beginPart} from './proportions.mjs'
import {contour} from './fusion.mjs'
const pi=Math.PI,tau=2*pi,{sin,cos,abs,pow,sqrt}=Math
let mask
let c,T=0,seed=94
const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296)
const r=(l=0,h=1)=>l+(h-l)*rand(), pick=a=>a[Math.floor(rand()*a.length)]
const rep=(n,f)=>{for(let i=0;i<n;i++)f(i)}
const tint=(s,n)=>'#'+[1,3,5].map(i=>Math.min(255,Math.max(0,Math.round(parseInt(s.slice(i,i+2),16)+n))).toString(16).padStart(2,'0')).join('')
const alpha=(s,n)=>s.slice(0,7)+Math.min(255,Math.max(0,Math.round(n*255))).toString(16).padStart(2,'0')
const grad=(g,a)=>{a.forEach((v,i)=>g.addColorStop(i/(a.length-1),v));return g}
const L=(x,y,u,v,...a)=>grad(c.createLinearGradient(x,y,u,v),a),R=(x,y,s,...a)=>grad(c.createRadialGradient(x,y,0,x,y,s),a)
function style(f,s,w=1){if(f){c.fillStyle=f;c.fill()}if(s){c.strokeStyle=s;c.lineWidth=w;c.stroke()}}
function P(d,f,s,w=1){const a=new Path2D(d);if(f){c.fillStyle=f;c.fill(a);if(d.startsWith("M-33 32"))edge(new Path2D("M-30 14 Q-25 -8 -19 -16 L-16 -38 Q-13 -47 -6 -41 Q0 -33 -2 -11 L-1 8 Q3 16 0 25"));else if(!/^M(-42 39|-43 131)/.test(d))edge(a);if(typeof f!=='string'||f.length===7){mask.setTransform(c.getTransform());mask.fillStyle=/^M(-51 12|-42 39|-63 7|-53 37|-33 32)/.test(d)?'#fff':'#000';mask.fill(a)}}if(s){c.strokeStyle=s;c.lineWidth=w;c.stroke(a)}}
function S(d,s,w=1){P(d,null,s,w)}
function E(x,y,rx,ry,f,rot=0,s,w=1){c.beginPath();c.ellipse(x,y,rx,ry,rot,0,tau);style(f,s,w)}
function O(x,y,rad,f,s,w){E(x,y,rad,rad,f,0,s,w)}
function B(x,y,w,h,f){c.fillStyle=f;c.fillRect(x,y,w,h)}
function bg(...a){B(-60,-60,1080,660,L(0,0,0,540,...a))}
function g(x,y,rad,col){B(x-rad,y-rad,2*rad,2*rad,R(x,y,rad,col,alpha(col,0)))}
function ln(x,y,u,v,s,w=1){c.beginPath();c.moveTo(x,y);c.lineTo(u,v);style(null,s,w)}
function put(x,y,k,a,fn,flip=1){c.save();c.translate(x,y);c.rotate(a);c.scale(k*flip,k);fn();c.restore()}
function clip(d,fn){c.save();c.clip(new Path2D(d));fn();c.restore()}
function ring(x,y,rad,stroke,w=1){O(x,y,rad,null,stroke,w)}
function pearl(x,y,n,base='#e7c086'){O(x,y,n,R(x-n*.33,y-n*.4,n*1.38,'#fffdea',base,tint(base,-70)));O(x-n*.29,y-n*.39,n*.24,'#fffcec')}
function jewel(x,y,n,col='#1c7669'){put(x,y,n,0,()=>{P('M0 -1.3 Q1.25 -.14 .78 .54 Q.05 1.82 -.78 .54 Q-1.22 -.02 0 -1.3',L(-1,1,.5,-1,tint(col,-43),col,tint(col,61)),'#e9c582',.13);S('M-.42 .35 Q-.68 .1 -.17 -.54','#fff8d4',.13)})}
function star(x,y,n,col='#ffe6ac'){put(x,y,n,0,()=>P('M0 -1 Q.04 -.09 .67 0 Q.04 .07 0 1 Q-.06 .06 -.67 0 Q-.03 -.06 0 -1',col))}
let current=0
function onFace(x,y){const [u,v,w,h]=[[380,178,100,105],[428,194,91,110],[586,221,109,116],[598,180,107,125],[479,220,119,127],[619,236,70,80],[405,206,89,114],[552,173,65,73],[380,197,104,113],[556,254,70,106]][current-1];return abs(x-u)<w&&abs(y-v)<h}
function dust(n,col='',k=1){rep(n,()=>{let x=r(-20,980)+4*T,y=(r(0,620)-T*r(2,9)+620)%620-40,d=r(.5,2.4)*k,cl=col||'#ffdf9a';let tone=alpha(cl,r(.15,.75));if(onFace(x,y))return;O(x,y,d,tone);if(d>1.7)g(x,y,7*d,alpha(cl,.2))})}
function leaf(x,y,k,a,col){
 put(x,y,k,a,()=>{P('M0 0 Q-15 -17 2 -39 C6 -25 20 -14 0 0',L(-6,0,9,-3,tint(col,-18),tint(col,15),col));S('M0 0 Q3 -17 2 -34','#ffedc550',.8)})
}
function branch(x,y,k,a,col,n=9){
 put(x,y,k,a,()=>{S('M0 0 Q-32 -82 22 -165',tint(col,3),1.5);rep(n,i=>{let t=(i+.6)/n,b=(i%2?1:-1);leaf(-64*t+86*t*t,-165*t,r(.68,1.13)*(1.23-t*.62),b*r(.56,1.46)+t*.5,tint(col,r(-16,20)))})})
}
function rose(x,y,k,col,rot=0){
 put(x,y,k,rot,()=>{
   rep(3,i=>{let n=[9,7,5][i],q=[1,.72,.41][i];rep(n,j=>{let base=tint(col,r(-26,20)-i*12);put(0,0,q,tau*j/n+i*.71,()=>{P('M-1 3 C-7 -4 -21 -5 -20 -19 Q-19 -29 -8 -27 Q6 -35 17 -26 C25 -13 12 -3 -1 3',L(0,-31,3,-6,tint(base,38),base,tint(base,-49)));S('M-18 -24 Q-9 -32 -3 -28 Q8 -33 17 -25','#fff8ee78',1.1)})})})
   S('M-6 -3 Q0 -10 6 -2 Q6 5 -2 3 Q-7 -1 1 -3',tint(col,-60),2)
 })
}
function flower(x,y,k,col='#fff4df'){
 put(x,y,k,r(0,3),()=>{rep(5,i=>put(0,0,r(.86,1.15),i*tau/5,()=>P('M0 0 Q-15 -15 -6 -19 Q-3 -21 0 -18 Q13 -23 10 -13 Q9 -3 0 0',L(2,-20,0,0,tint(col,8),col,tint(col,-42)))));pearl(0,0,4,'#d4a04d');rep(6,i=>O(5*cos(i),5*sin(i),1.1,'#fed381'))})
}
function flutter(x,y,k,a){
 put(x,y,k,a,()=>{c.scale(.80+.19*cos(T*5+x),1);for(let d of [-1,1])put(0,0,1,0,()=>{P('M0 1 Q6 -17 25 -20 Q33 -9 18 -1 Q26 20 12 16 Q3 12 0 1',L(0,0,22,-8,'#a73520','#ed983c','#ffd988','#74341c'),'#583221',2);S('M0 1 Q8 -6 22 -15 M0 1 Q11 -2 20 -1 M2 1 Q10 4 15 12','#79361a',.9);O(20,-10,2.3,'#fff1c9')},d);E(0,0,1.8,9,'#372322');S('M0 -4 Q-1 -11 -7 -15 M0 -4 Q1 -11 7 -15','#372322',.8)})
}
function wave(n,x,y,w,h,col,b=0){
 rep(n,()=>{let u=r(x,x+w),v=r(y,y+h),m=r(2,57)*(.27+(v-y)/h);ln(u,v,u+m,v+sin(v)*.7,alpha(col,r(.06,.52)+b),r(.35,1.65))})
}
function gull(x,y,k,a=0,col='#3b4148'){
 put(x,y,k,a,()=>P('M-25 -8 Q-7 -8 0 2 Q8 -10 25 -10 Q10 -7 0 7 Q-10 -5 -25 -8',col))
}
function frame(x,y,w,h,a,b){B(x,y,w,h,L(x,y,x+w,y,a,b,a));ln(x+1,y,x+1,y+h,b,2)}
function plait(x,y,k,rot,dark,mid,tip,n=7){put(x,y,k,rot,()=>rep(n,i=>{put(0,i*18,1-i*.05,(i%2?.28:-.28),()=>{E(0,0,21,16,L(-19,9,18,-8,dark,mid,tip,mid,dark));S('M-18 4 Q0 -17 15 -5 M-14 9 Q0 -8 20 -1',alpha(tip,.6),.8)})}))}
function beads(x,y,u,v,a,b,n,k=2.8){rep(n+1,i=>{let t=i/n,s=1-t;pearl(x*s*s+2*s*t*u+a*t*t,y*s*s+2*s*t*v+b*t*t,k)})}
const skins=[['#9b5143','#d48c6e','#f0b489','#ffdbac'],['#8f4946','#c87e66','#f5bc90','#ffe5be'],['#612d29','#924a36','#bb714d','#efab74'],['#9f6259','#c88776','#eeb199','#ffdbb9'],['#875041','#ad715b','#d49573','#ffcf93']]
const hair=[['#201623','#462732','#774339','#bc7954'],['#4c1b20','#8a3026','#cd5e31','#ffaf59'],['#11121d','#242033','#453042','#92614f'],['#1c1b2a','#302e3e','#554144','#a17e66'],['#511d19','#9d3c1a','#cf6d31','#f6b055'],['#101524','#152336','#2e3947','#546979'],['#1e111a','#361d25','#572a27','#9e5434'],['#271621','#53303a','#8a4a36','#d38761'],['#34313e','#65616a','#a59e94','#e7ddbe'],['#0b112b','#111931','#243054','#637999']]
function shoulders(i,wide=1){
 const [d,m,l,h]=skins[i]
 P('M-51 12 Q-38 77 -55 112 C-68 133 -134 133 -156 165 Q-169 182 -170 235 L-140 380 L107 390 L134 227 Q131 162 76 148 Q18 139 20 101 L26 48 Z',L(-105,148,50,71,d,m,l,m,d))
 P('M-42 39 Q-34 111 -52 126 C-86 149 -119 135 -142 163 Q-130 143 -109 198 Q7 238 62 246 Q135 224 119 183 Q108 156 71 149 Q9 134 20 98 L24 66Z',L(-10,76,-18,200,d,m,l,h))
 P('M-43 131 Q-9 165 42 167 Q21 171 -43 131 M66 171 Q69 151 98 163 Q75 159 66 171','#913c342f')
}
function bun(x,y,k,rot,p){
 const [d,m,l,h]=p
 put(x,y,k,rot,()=>{
  P('M-39 10 Q-52 -19 -23 -36 Q4 -56 28 -25 Q55 -13 36 14 C23 53 -24 42 -39 10',L(-32,-26,30,24,l,m,d,m,d))
  rep(14,j=>{let a=j*2;S('M'+(-38+a)+' -21 Q'+(-38+a*.4)+' 20 '+(a+2)+' 36',alpha(h,.17+j%3*.1),j%3===0?2:.8)})
  S('M-19 -38 Q-1 -2 33 6 M-35 -26 Q-29 19 5 31 M-43 2 Q-37 38 10 37',alpha(h,.55),1.4)
 })
}
function face(s=0,i=0,tilt=0,style=0,ornament=()=>{}){
 const [d,m,l,h]=skins[s], [a,b,e,f]=hair[i]
 put(0,30,1,tilt,()=>{c.translate(0,-30)
 // One smooth closed silhouette. The entire visible face contains only broad tonal transitions.
 const outline=style===3?'M-65 7 Q-92 -88 -9 -91 C52 -95 82 -62 81 -6 C80 25 70 63 60 80 Q55 89 37 87 Q-4 84 -32 63 Z':style===4?'M-69 -2 Q-71 -88 -6 -92 Q72 -90 75 -17 C78 17 65 60 40 81 Q28 95 8 86 C-45 60 -59 36 -69 -2Z':'M-63 7 Q-80 -89 -2 -91 C50 -93 79 -65 78 -8 C77 26 67 67 50 84 Q43 92 29 88 C1 80 -31 57 -49 40 Z'
 P(outline,R(86,21,149,h,l,m,d))
 clip(outline,()=>{B(-100,-140,210,260,L(0,-85,15,84,alpha(d,.7),alpha(m,0),alpha(m,0),alpha(d,.17)))})
 if(style===3){
 P('M-36 66 Q-52 67 -73 31 C-103 -28 -79 -78 -48 -92 Q-31 -108 -8 -107 Q21 -125 56 -99 Q91 -102 98 -66 Q109 -45 80 -26 L73 -54 Q45 -34 9 -40 Q-32 -37 -27 5 L-34 19Z',L(-65,22,4,-119,a,b,a,e))
 rep(9,j=>{let u=26-j*6;S('M'+(u-80)+' '+(15-j*4)+' Q'+(u-100)+' -90 '+(2*j+43)+' '+(-80-j*2),alpha(f,.25),j%3?1:2.7)})
 S('M-71 -63 Q-34 -124 29 -104 Q58 -94 78 -103 M-58 -13 C-37 -70 79 -28 94 -78',alpha(f,.55),1.9)
 }else{
 const main=style===4?'M-55 55 Q-95 24 -91 -28 Q-90 -95 -27 -107 C25 -123 94 -95 88 -38 Q96 1 67 33 Q76 -23 33 -62 C28 -36 -25 -18 -36 38 Q-44 69 -33 87 Q-53 78 -55 55Z':'M-33 65 Q-65 62 -82 42 C-106 15 -109 -46 -76 -79 C-41 -120 20 -117 55 -93 Q95 -69 82 -20 C75 -31 59 -43 45 -56 Q27 -15 -13 0 Q-47 20 -33 65Z'
 P(main,L(-48,68,16,-115,a,b,a,e,b))
 clip(main,()=>{
  rep(21,j=>{let v=j*4.7;S('M-102 '+(-56+v)+' C-71 '+(-96+v)+' 1 '+(-104+v)+' 46 '+(-89+v*.23),alpha(f,.15+.19*(j%4===0)),j%5===0?2:.76)})
  P('M-90 -9 Q-51 -32 -14 -41 Q-64 -28 -79 -32 Q-68 -84 9 -101 Q-64 -102 -90 -48Z',alpha(f,.20))
  S('M-99 -4 C-45 -15 14 -14 44 -69 M45 -84 Q49 -52 88 -29 M36 -97 Q51 -88 71 -66',alpha(f,.58),1.2)
 })
 P('M35 -64 Q28 -25 -16 -2 C-33 8 -17 26 -24 44 Q-26 31 -33 26 C-61 -12 1 -12 35 -64',L(1,-45,-24,34,b,e,a))
 S('M36 -63 C34 -13 -19 -11 -16 13 Q-12 37 -25 47 M-56 -94 Q-17 -124 20 -105 M-97 -4 Q-117 -59 -55 -94',alpha(e,.93),1.45)
 S('M-70 -67 Q-29 -108 24 -96 M-74 -57 Q-23 -92 20 -94',alpha(f,.43),1.4)
 }
 ornament()
 })
}

function study1(){
 bg('#b4c5af','#feefc5','#fff4ca','#b69b83')
 g(676,158,320,'#fffbe0')
 rep(270,()=>{let x=r(0,965),y=r(180,430)+sin(x*.013)*86;garden(x,y,r(8,42),alpha(pick(['#b1bb7a','#e5cc83','#658b69','#fff5cf','#839b6d']),r(.13,.57)))})
 rep(90,()=>{let x=r(60,960),y=r(200,431)+sin(x*.013)*70;O(x,y,r(3,17),'#fffbdf65')})
 {B(0,0,960,460,L(140,405,866,75,'#162b40dc','#0b4764ae','#f9944466'));g(760,170,174,'#ffd887c9');B(0,0,960,460,L(380,100,890,270,'#33596725','#ffcf8060','#fbbf8140'))}
 for(let u of [150,478,817]){frame(u,-20,23,487,'#997462','#fff0c9');ln(u+27,0,u+27,462,'#ae8e68',3)}
 for(let v of [76,288,446]){B(100,v,840,14,L(0,v,0,v+13,'#e5c391','#ffefcb','#ac8d69'));ln(100,v-4,960,v-4,'#fff8e9',2)}
 B(0,449,960,100,L(0,448,0,540,'#ffe6c1','#bd9570','#9a7063','#68474b'))
 P('M-16 -25 L288 -25 Q184 149 80 256 Q149 410 143 559 H-17Z',L(2,0,229,98,'#4a3338','#885553','#c99172','#76464c','#e6ba8d'))
 rep(8,i=>S('M'+(38+i*31)+' -17 Q'+(54+13*i)+' 136 '+(25+i*7)+' 255 Q'+(89+i*6)+' 370 '+(6+18*i)+' 561',i%2?'#fff1be53':'#40253741',r(3,14)))
 S('M0 237 Q48 265 97 239 M-4 242 Q60 274 97 244','#dcb675',4)
 branch(983,258,1.65,-.68,'#637650')
 branch(970,171,1.47,-1.15,'#878953')
 rep(8,()=>flower(r(825,954),r(12,128),r(.6,1.3),'#ffebbd'))
 const u=(1-cos(pi*Math.min(1,T/2.45)))/2;let lift=-.092+.174*u
 put(364,164+sin(T*2)*1.3,1.13,0,()=>{
  beginPart(c,'torso')
  shoulders(1)
  // Tucked linen, a rose velvet bodice and two gathered sleeves.
  P('M-34 153 C45 141 109 142 137 173 Q162 205 158 261 L201 323 L135 378 L26 248Z',L(98,147,146,251,'#af765f','#fff2d3','#e2be9f','#bb8267'))
  P('M-176 399 Q-161 330 -171 239 C-184 159 -131 132 -64 123 L-51 108 Q-8 139 30 124 Q60 150 78 149 C105 158 111 212 130 247 Q149 274 115 315 L109 390Z',L(-155,174,117,239,'#6f3b44','#d4877b','#a55658','#663243','#a95958'))
  P('M-61 123 Q6 156 38 134 Q71 163 88 171 L85 299 L-6 217Z',L(-19,182,76,141,'#f1cbab','#fff1cf','#e7b692'))
  rep(12,i=>{let x=-61+i*9;S('M'+x+' 137 Q'+(x+46)+' 196 '+(71+i*1.2)+' 283','#a7765752',1.6)})
  P('M-74 135 Q-65 116 -55 98 Q-17 128 26 108 L44 141 Q-13 161 -74 135',L(-52,120,53,110,'#d9aa8d','#fff2d4','#e1b492'))
  S('M-60 103 Q-19 132 26 114 M-68 131 Q-14 154 40 137','#fff5de',2)
  beads(-60,102,-13,130,26,109,14,2.8)
  S('M-75 125 Q-37 177 0 205 Q51 244 87 305 L97 389 M49 141 Q92 216 87 305','#f3c688',2.2)
  rep(4,i=>pearl(93+i*1.3,304+i*20,4))
  P('M-121 172 Q-71 240 -89 316 Q-106 352 -84 390 L-201 390 Q-206 302 -210 241 Q-223 199 -199 172 Q-162 137 -121 172',L(-207,222,-81,190,'#865558','#ddaa93','#ffe4ba','#ffebc8','#aa715e'))
  rep(7,i=>S('M'+(-181+9*i)+' 170 Q'+(-225+20*i)+' 202 '+(-202+i*18)+' 302 Q'+(-170+i*11)+' 315 '+(-173+i*11)+' 373',i%2?'#bf80654d':'#fff5d982',2.7))
  jewel(35,146,10,'#295453')
  c.restore()
  // Letter and gripping thumb.
  put(181-6*u,243-23*u,1,-.36+lift,()=>{
   P('M-48 33 L-20 17 Q13 -20 46 -22 Q67 -26 53 -12 L41 0 L69 -7 Q87 -11 73 5 L44 25 Q41 53 14 62 L-34 72Z',L(24,-4,53,74,'#f9cf9c','#d8886d','#aa5a4d'))
   B(-20,-92,155,111,L(1,-89,99,21,'#fff5d8','#f5daac','#cca87c'))
   P('M-20 -92 L66 -13 L135 -92',L(77,-95,44,-19,'#fef1ca','#ffefca'),'#bf8d65',1.3)
   S('M-20 19 L40 -36 M135 19 L84 -33','#b6916e',1.25)
   O(65,-21,11,'#9c3932','#aa4f31',2);ring(65,-21,7,'#da7851',1);S('M63 -16 Q58 -24 68 -27 Q71 -22 63 -16','#e29a68',1.2)
   P('M-33 32 Q-31 5 -19 -16 L-16 -38 Q-13 -47 -6 -41 Q0 -33 -2 -11 L-1 8 Q8 22 -12 43Z',L(-25,0,-4,-3,'#c47a60','#eeaf89','#ffdbb5'))
  })
  P('M-130 355 Q-53 321 123 264 L154 312 L40 395 H-130Z',L(-12,296,18,380,'#fcdfb9','#ecc2a3','#c58870','#854451'))
  P('M103 261 L138 247 L169 308 L132 325Z',L(109,255,148,308,'#fff8d5','#dfb293','#ffeecf'))
  rep(9,i=>pearl(138+3.5*i,249+i*7,4.3,'#edd0a8'))
  beginPart(c,'head')
  face(1,0,.16+lift*1.02,0,()=>{
   bun(-108,6,.97,.43,hair[0])
   S('M-100 -31 Q-125 4 -86 38 M-92 -31 Q-116 5 -75 35','#edc088',2)
   beads(-96,-27,-78,16,-53,28,10,2.85)
   for(let i=0;i<6;i++)leaf(-90,-23,.66,-1.76+i*.47,'#777943')
   rose(-96,-19,.69,'#ec9b83')
   flower(-78,-31,.47)
   flower(-114,-2,.42)
   pearl(-29,39,5,'#fff1d0');jewel(-29,54,5.2)
  }); c.restore()
 })
 g(795,116,280,'#ffffd444')
 rep(7,i=>branch(r(-64,242),590,r(.78,1.52),r(-.7,.8),pick(['#455b48','#676e45','#495944'])))
 for(const [x,y,s] of [[-6,448,1.8],[86,478,1.47],[151,446,.94],[181,533,1.64],[39,546,1.57]])rose(x,y,s,'#d27e70',x)
 branch(980,568,1.08,-1.04,'#4b5f49');branch(983,546,1.26,-.48,'#796d47')
 rose(940,453,1.4,'#e7a692');flower(878,489,.92)
 dust(47,'#fff9dc',.81)
}
function draw(n,t=1.5,k=2,grain=true){
 mask=createCanvas(960*k,540*k).getContext("2d");const surface=createCanvas(960*k,540*k); c=surface.getContext('2d');c.scale(k,k);c.lineJoin='round';c.lineCap='round';T=t;current=1;seed=9929
 study1()
 B(0,0,960,540,L(34,294,813,63,'#040d23aa','#5d303700','#ffba5c36'));g(712,154,250,'#ffd08f4f')
 B(0,0,960,540,R(470,216,580,'#180f2400','#180f2400','#180f2442'))

 return surface
}

function edge(a){contour(c,a)}
function garden(x,y,k,col){
 for(let i=0;i<5;i++)E(x+k*cos(i*2)*.6,y+k*sin(i*2)*.52,k*.85,k*(.16+i*.06),alpha(col,.18),.67*sin(x+i))
}
export function scene(t){const image=draw(6,t);return [image,mask.canvas]}
