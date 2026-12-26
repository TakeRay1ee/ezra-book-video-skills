// Coastal correspondence. All pigment, paper fibres, foliage and moving edges are drawn locally.
const ink='#111945', blue='#203dcd', lake='#087b96', mint='#54dab8', cyan='#6fddd3',
  sun='#ffcb3e', red='#ff493b', pink='#fb87b3', plum='#782958', snow='#fff4d3', lime='#cedd43'
const {sin,cos,PI,abs}=Math
const ease=x=>.5-.5*cos(PI*Math.min(1,Math.max(0,x)))
let grain
function paper(c) {
  if(!grain){
    grain=document.createElement('canvas')
    grain.width=1920;grain.height=1080
    const ctx=grain.getContext('2d'),im=ctx.createImageData(1920,1080)
    let k=11
    for(let j=0;j<im.data.length;j+=4){
      k=(Math.imul(1664525,k)+1013904223)>>>0
      const v=k>>>24
      im.data[j]=im.data[j+1]=im.data[j+2]=v
      im.data[j+3]=24
    }
    ctx.putImageData(im,0,0)
  }
  c.drawImage(grain,0,0,960,540)
}
export function coast(c,set,layer,t) {
  let state=710
  const r=()=>((state=(Math.imul(1664525,state)+1013904223)>>>0)/4294967296)
  const box=(x,y,w,h,f)=>{c.fillStyle=f;c.fillRect(x,y,w,h)}
  const shape=(d,f)=>{c.fillStyle=f;c.fill(new Path2D(d))}
  const line=(d,f,w=1)=>{c.strokeStyle=f;c.lineWidth=w;c.stroke(new Path2D(d))}
  const dot=(x,y,a,b,f,angle=0)=>{
    c.beginPath();c.ellipse(x,y,a,b,angle,0,PI*2);c.fillStyle=f;c.fill()
  }
  function at(x,y,k,a,fn){
    c.save();c.translate(x,y);c.rotate(a);c.scale(k,k);fn();c.restore()
  }
  function flower(x,y,k,color,turn=0){
    at(x,y,k,turn+.055*sin(t*1.4+x),()=>{
      for(let j=0;j<7;j++)at(0,0,1,j*.898,()=>{
        shape('M0 4 Q-24 -6 -19 -25 Q-26 -42 -8 -44 Q-2 -50 8 -44 Q27 -46 21 -21 Q18 -2 0 4',color)
        line('M0 -7 Q-9 -20 -5 -35 M3 -8 Q11 -19 13 -29','#6e154640',1.2)
      })
      dot(0,0,12,11,ink)
      for(let i=0;i<14;i++)dot(9*cos(i*.45),8*sin(i*.45),1.6,1.3,sun)
    })
  }
  function leaf(x,y,k,a,f){
    at(x,y,k,a,()=>{
      shape('M0 0 Q-27 -28 -6 -59 Q10 -77 7 -109 Q40 -71 26 -41 Q20 -16 0 0',f)
      line('M0 0 Q12 -37 9 -89 M6 -23 L-6 -47 M10 -44 L23 -64',f===ink?mint:ink,1.3)
    })
  }
  function fern(x,y,k,a,col){
    at(x,y,k,a+.045*sin(t*1.41+y),()=>{
      line('M0 0 Q-9 -122 24 -195',col,3)
      for(let i=0;i<8;i++){
        const z=i/8
        for(let sign of [-1,1])at(18*z*z,-18-i*21,1-z*.6,sign*(1.31-z*.5),()=>{
          shape('M0 0 Q-24 -34 2 -66 Q13 -21 0 0',col)
        })
      }
    })
  }
  function flowerBank(x,y,k,a){
    at(x,y,k,a,()=>{
      fern(-55,0,1.24,-.4,ink);fern(-25,16,1.23,.66,lime)
      fern(41,18,1.17,1.19,mint)
      for(let i=0;i<9;i++)leaf(i*17-80,10,1+sin(i*2)*.42,-1.3+i*.32,[lake,ink,'#168648',mint][i%4])
      flower(66,-73,.75,pink);flower(-30,-123,1.2,red,.5)
      flower(-86,-57,.79,sun);flower(10,-32,.95,snow)
    })
  }
  function sea(y,night=false){
    box(-5,y,970,550,night?blue:lake)
    for(let j=0;j<8;j++){
      const h=y+7+j*26+sin(t*1.4+j)*4
      shape('M-10 '+h+' q145 -26 265 0t280 0t265 0t230 0v200h-1100Z',
        [night?lake:mint,blue,night?ink:lake,cyan,blue,ink,blue,ink][j])
    }
    for(let i=0;i<220;i++){
      const yy=r()*212,x=r()*990+16*sin(.75*t+i),a=r()*48+5
      const light=abs(x-596)<22+yy*.45
      line('M'+x+' '+(y+yy)+'q'+a*.4+' '+(3*sin(i+t))+' '+a+' 0',light?(i%2?sun:snow):[ink,mint,snow,blue][i%4],.5+r()*2.3)
    }
  }
  function boat(x,y,k){
    at(x,y+2*sin(2*t),k,.038*sin(1.8*t),()=>{
      line('M0 6V-127',ink,2.2)
      shape('M-2 -116Q-22 -56 -72 -12L-3 -16Z',snow)
      shape('M5 -103Q14 -50 57 -18L5 -17Z',sun)
      shape('M0 -129l-31 5 31 8Z',red)
      shape('M-79 -6Q-20 2 73 -7L46 15H-57Z',ink)
      line('M-70 -2Q0 6 62 -3',red,4)
      line('M-47 22h84m-64 7h32',snow,2)
    })
  }
  function hills(){
    shape('M0 284V162Q146 67 329 155T659 176Q778 66 977 103V290Z','#ab72be')
    shape('M0 286V191Q193 78 357 187T696 212Q875 94 980 128V288Z',blue)
    shape('M0 287V203Q211 141 380 240T780 204Q843 144 980 181V288Z',lake)
    for(let i=0;i<49;i++){
      const x=i<27?i%9*42-28:793+i%8*31,y=162+Math.floor(i%27/9)*41+sin(x*.022)*20+r()*28
      const h=36+r()*28,w=28+r()*20
      box(x,y,w,h,[snow,pink,sun,snow,red][i%5])
      shape('M'+x+' '+y+'l'+w*.51+' -14 '+w*.54+' 14Z',i%2?red:plum)
      box(x+w*.71,y,w*.29,h,'#4b215d60')
      box(x+6,y+8,6,11,blue);box(x+16,y+8,6,11,ink)
      if(i%3===2)dot(x-5,y,7,36,ink,.04)
    }
  }
  function harbour(){
    box(-5,-5,970,550,pink)
    dot(592,156,124,124,sun)
    for(let i=0;i<16;i++)dot(r()*960,r()*143,32+r()*120,1+r()*4,i%2?'#ffe2af88':'#fff4d34d',-.04)
    hills()
    sea(277)
    for(let j=0;j<4;j++)at(295+j*51+t*4,85+26*sin(j*1.4+t*.4),.68+j*.065,.12,()=>{
      const dy=-8+6*sin(3*t+j)
      line('M-17 '+dy+'Q-5 -6 0 2Q7 -7 19 '+dy,ink,2.6)
    })
  }
  function letter(open=0){
    shape('M-123 -64L124 -71L127 70L-125 69Z','#f3c18c')
    shape('M-124 -64L-5 20L123 -71L123 39L-124 35Z',plum)
    if(open>0){
      const lift=67*open
      box(-109,-56-lift,218,105+lift,snow)
      at(-98,-47-lift,1,0,()=>{
        box(0,0,74,46,pink)
        dot(40,14,11,11,sun)
        shape('M0 16Q22 6 37 23T74 14V46H0Z',blue)
        box(0,31,74,15,lake)
        shape('M44 15L32 34H44Z M45 18V33H53Z',snow)
        line('M33 36H53',red,2)
      })
      for(let i=0;i<5;i++)line('M-9 '+(-36-lift+i*10)+'q12 -3 27 0t29 0t40 -1','#444675',1.3)
    }
    shape('M-125 -64L-2 16L126 -70V71H-125Z',snow)
    shape('M-125 71L-5 -6L126 71Z','#ffe5b3')
    const flap=31-157*open
    if(open<.61){
      c.save();c.globalAlpha*=1-ease((open-.42)/.19)
      shape('M-125 -65L125 -71L0 '+flap+'Z','#fff7e1')
      line('M-125 -65L0 '+flap+'L125 -71','#c57c62',1)
      c.restore()
    }
    const sx=7+open*162,sy=19+open*51
    dot(sx,sy,18,18,plum);dot(sx-2,sy-3,17,16,red)
    at(sx-2,sy-3,1,0,()=>line('M-12 1Q-7 -10 0 1T12 1 M-8 6Q-3 0 2 6T9 5',snow,1.6))
  }
  function curtain(k){
    at(k,0,1,0,()=>{
      shape('M-20 -30H200Q192 114 109 281Q52 371 117 560H-25Z',red)
      for(let j=0;j<7;j++)line('M'+(j*28)+' -25 Q'+(j*25)+' 145 '+(j*14)+' 277 T'+(j*16)+' 560',j%2?pink:plum,8)
    })
  }
  const port=set==='port', desk=set==='desk',wake=set==='wake',card=set==='card'
  if(layer==='far'){
    if(port||desk)harbour()
    else if(wake){
      box(-2,-2,966,550,blue)
      dot(592,150,109,109,red)
      shape('M0 0L480 0Q377 60 401 128T0 226Z',pink)
      shape('M0 218Q117 114 263 187T658 196Q775 140 965 175V306H0Z','#6533ac')
      sea(245,true)
    }else box(-5,-5,970,550,card?blue:'#f39cbd')
  }
  if(layer==='mid'){
    if(port){
      boat(520+25*t,322,.98)
      box(0,407,970,141,ink)
      shape('M-12 412L970 356V404L0 470Z','#fb8854')
      at(367,394,1.05,-.105,()=>letter())
    }else if(desk){
      shape('M-20 -10H980V570H-20ZM110 430H516V189A203 176 0 0 0 110 189Z',ink)
      box(516,-5,450,552,ink)
      for(let i=0;i<21;i++)line('M'+(526+22*i)+' 0l-17 550','#313871',1.3)
      line('M99 430V188A214 188 0 0 1 527 188V432',sun,7)
      boat(340+29*(t-5),322,.49)
      shape('M-20 397L650 320L980 402V560H-20Z',red)
      for(let j=0;j<16;j++)line('M'+(j*78-88)+' 551l-141 -217','#ffc796',3)
      at(433,414,1.42,-.22,()=>letter())
    }else if(wake){
      boat(628+65*(t-11),261,.68-(t-11)*.08)
      for(let i=0;i<5;i++)line('M'+(550+65*(t-11))+' '+(280+i*6)+'q-180 16 -450 '+(17+i*11),i%2?pink:snow,1.45)
      shape('M-20 427Q212 352 430 405T983 412V560H-20Z',ink)
      at(648,391,1.07,.17,()=>letter())
    }else if(card){
      shape('M-5 25Q191 98 358 23T770 29T988 18V-12H-5Z',pink)
      dot(194,36,104,53,red,-.13)
      dot(740,48-90*ease((t-10)/.38),161,30,sun,.08)
      shape('M-10 363Q113 281 261 413T718 422T980 319V565H-10Z',mint)
      shape('M-10 389Q126 324 254 451T714 458T969 361V550H-10Z',lake)
      shape('M0 440Q282 564 509 488T975 441V554H0Z',ink)
      for(let i=0;i<17;i++)line('M-11 '+(439+i*6)+'q162 '+(-76+sin(i+t)*17)+' 268 12t420 -5t327 -20',i%4?cyan:snow,1.3)
    }else {
      shape('M-5 0H135L641 551H-5Z',red)
      for(let i=0;i<22;i++)line('M'+(-300+i*52)+' 0l460 560','#fff3cb',3)
      dot(510,254,418,198,blue,-.18)
      at(494,278,1.78,-.16,()=>letter(ease((t-15.5)/3.2)))
      shape('M0 407Q359 483 980 411V560H0Z',ink)
    }
  }
  if(layer==='near'){
    if(port){
      flowerBank(12,522,1.38,-.49);flowerBank(944,506,1.05,-.5)
      fern(23,275,1,.58,ink);fern(1000,8,1.09,3.8,ink)
    }else if(desk){
      curtain(-41+26*sin((t-5)*1.1))
      fern(168,340,1.35,.57,ink);fern(168,340,1.02,-.34,lime)
      flower(123,209,.95,pink);flower(210,159,1.12,red);flower(276,236,.82,sun)
      shape('M120 282H207Q183 323 220 356Q275 448 158 462Q61 449 111 352Q141 312 120 282',blue)
      for(let j=0;j<5;j++)line('M'+(134+j*15)+' 292q-4 27 '+(j*8-18)+' 68t-2 76',cyan,4)
      flowerBank(963,539,.9,-.1)
    }else if(wake){
      fern(11,366,1.6,.25,ink); flowerBank(984,531,1.26,-.12)
    }else if(card){
      fern(-23,195,1.04,.24,lime);fern(966,245,1.12,-.07,mint)
      flowerBank(48,541,1.27,-.03);flowerBank(923,512,1.18,-.43)
      flower(861,49-94*ease((t-10)/.38),.98,red);flower(82,52,.83,snow)
      if(t<10.28)at(480,72-110*ease((t-10)/.28),.34,.025*sin(2*t),()=>letter())
    }else{
      flowerBank(48,425,1.46,-.16);fern(852,427,1.33,.12,ink)
      flower(879,277,1.19,sun);flower(905,380,.91,red)
    }
  }
  if(layer==='light')paper(c)
}
