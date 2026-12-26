import * as T from 'three'
import {gsap} from 'gsap'
import plan from './timeline.json'
import {font,opening,caption,curve} from './captions.mjs'
const canvas=document.querySelector('canvas'),c=canvas.getContext('2d')
const camera=new T.PerspectiveCamera(32,16/9,.1,100)
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
renderer.setSize(1920,1080);renderer.shadowMap.enabled=true
renderer.shadowMap.type=T.PCFSoftShadowMap
const scene=new T.Scene();scene.background=new T.Color(0x243747)
const key=new T.DirectionalLight(0xffdeb0,2.6)
key.position.set(-4,6,4);key.castShadow=true;key.shadow.mapSize.set(1024,1024)
scene.add(key,new T.HemisphereLight(0xfff4dc,0x526883,1.4))
const mk=(parent,geo,color,x,y,z,metalness=0)=>{
 const m=new T.Mesh(geo,new T.MeshStandardMaterial({color,roughness:.66,metalness}))
 m.receiveShadow=m.castShadow=true;m.position.set(x,y,z);parent.add(m);return m
}
function group(p,x,y,z){let g=new T.Group();g.position.set(x,y,z);p.add(g);return g}
const brass=0xaf7944,wood=0xc69870,coat=0x4d7979,ink=0x253844
const joint=(p,x,y,r)=>mk(p,new T.SphereGeometry(r,24,18),brass,x,y,0,.52)
const bone=(p,l,a,b,col)=>mk(p,new T.CylinderGeometry(a,b,l,32),col,0,-l/2,0)
mk(scene,new T.BoxGeometry(20,.12,12),0x45565b,0,-.06,0)
mk(scene,new T.BoxGeometry(19,8,.2),0x2c4551,0,3,-2)
for(let k=-5;k<=5;k++)mk(scene,new T.BoxGeometry(.055,6,.16),0x364e57,k*1.16,2.9,-1.83)
const actor=group(scene,-1.78,0,0)
for(const s of [-1,1]){
 const hip=group(actor,s*.137,1.36,0)
 bone(hip,.603,.123,.093,ink);joint(hip,0,-.61,.087)
 const knee=group(hip,0,-.61,0);bone(knee,.59,.104,.074,ink)
 joint(knee,0,-.595,.074);mk(knee,new T.BoxGeometry(.193,.14,.353),0x392e2a,0,-.68,.07)
}
const chest=group(actor,0,1.29,0)
mk(chest,new T.CylinderGeometry(.28,.34,.77,36),coat,0,.37,0)
mk(chest,new T.CylinderGeometry(.115,.127,.25,24),wood,0,.83,0)
const head=group(chest,0,.88,0)
mk(head,new T.SphereGeometry(.223,36,24),wood,0,.166,0).scale.y=1.16
mk(head,new T.SphereGeometry(.235,36,24,0,Math.PI*2,0,1.34),ink,0,.173,0).scale.y=1.14
mk(head,new T.CylinderGeometry(.258,.253,.03,48),ink,0,.236,0)
const arms=[-1,1].map(s=>{
 const arm=group(chest,s*.314,.668,0);joint(arm,0,0,.098);bone(arm,.412,.093,.071,coat)
 const elbow=group(arm,0,-.42,0);joint(elbow,0,0,.073);bone(elbow,.35,.081,.064,coat)
 const wrist=group(elbow,0,-.365,0);joint(wrist,0,0,.055)
 mk(wrist,new T.SphereGeometry(.07,20,16),wood,0,-.085,0).scale.y=1.48
 return {arm,elbow,wrist}
})
const ease=gsap.parseEase('sine.inOut')
function render(seconds){
 const f=Math.max(0,Math.min(plan.frames-1,Math.round(seconds*plan.fps))),t=f/plan.fps
 const u=ease(.5-.5*Math.cos(t*.91))
 head.rotation.y=.34*u;head.rotation.z=-.06*u
 arms[1].arm.rotation.z=.13+.68*u;arms[1].elbow.rotation.z=.18+1.23*u
 arms[1].wrist.rotation.z=-.13*u;arms[0].arm.rotation.z=-.2
 camera.position.set(.54*u,1.55,6.24);camera.lookAt(0,1.37,0)
 renderer.render(scene,camera);c.drawImage(renderer.domElement,0,0)
 if(plan.opening&&t>=5){
  c.fillStyle='rgba(4,15,22,'+(.42*curve((t-5)/.4)*(1-curve((t-9)/.5)))+')'
  c.fillRect(0,0,1920,1080);opening(c,plan.opening,t)
 }
 for(const line of plan.lines){
  let [a,b,d,e]=line.frames
  if(f>=a&&f<e)caption(c,line.text,(f-a)/plan.fps,line.mark,line.y??(line.second?858:950),curve((f-a)/(b-a))*curve((e-f)/(e-d)))
  if(line.second){
   let r=line.second
   if(f>=r.start&&f<e)caption(c,r.text,(f-r.start)/plan.fps,r.mark,(line.y??858)+92,curve((f-r.start)/(r.full-r.start))*curve((e-f)/(e-d)))
  }
 }
 slider.value=f;out.textContent=f+' / '+(plan.frames-1)
}
const audio=document.querySelector('audio'),slider=document.querySelector('input'),out=document.querySelector('output')
const [play,save]=document.querySelectorAll('button')
slider.max=plan.frames-1
if(audio.dataset.src)audio.src=audio.dataset.src
let loop=0
function stop(){cancelAnimationFrame(loop);loop=0;audio.pause();play.textContent='播放'}
slider.oninput=()=>{stop();render(+slider.value/plan.fps)}
play.onclick=async()=>{
 if(loop)return stop()
 const start=+slider.value>=plan.frames-1?0:+slider.value/plan.fps
 if(audio.dataset.src){audio.currentTime=start;await audio.play()}
 const origin=performance.now()
 function tick(){
  let sec=audio.dataset.src?audio.currentTime:start+(performance.now()-origin)/1000
  render(Math.floor(sec*plan.fps)/plan.fps)
  if(sec>=plan.frames/plan.fps||audio.ended)return stop()
  loop=requestAnimationFrame(tick)
 }
 play.textContent='暂停';tick()
}
save.onclick=()=>{const a=document.createElement('a');a.href=canvas.toDataURL();a.download='frame-'+slider.value+'.png';a.click()}
window.DUR=plan.frames/plan.fps
window.READY=false
if(new URLSearchParams(location.search).get('render')==='1'){
  document.body.replaceChildren(canvas)
  canvas.style.cssText='display:block;width:100vw;height:100vh'
}
window.plan=plan;window.render=t=>{stop();render(t)}
document.fonts.load(font(68),'文字').then(()=>document.fonts.ready).then(()=>{render(0);window.READY=window.ready=true})
