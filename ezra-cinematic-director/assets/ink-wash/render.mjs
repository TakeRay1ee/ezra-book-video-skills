import {fileURLToPath} from 'node:url'
import {scene} from './scene.mjs'
import {loadImage,createCanvas,ImageData} from '@napi-rs/canvas'
import {writeFileSync} from 'node:fs'
import {once} from 'node:events'
import {finish} from './fusion.mjs'
const w=1920,h=1080
async function plate(n){
 let c=createCanvas(w,h),x=c.getContext('2d')
 x.drawImage(await loadImage(fileURLToPath(new URL('plate'+n+'.jpg',import.meta.url))),0,0,w,h)
 return c.data()
}
const wash=await plate(0),ink=await plate(5)
export function frame(time){
 const [canvas,mask]=scene(time)
 return finish(canvas.data(),mask.data(),wash,ink)
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const film=process.argv.includes('--film')
 if(film){
   for(let f=0;f<150;f++) if(!process.stdout.write(frame(f/30))) await once(process.stdout,'drain')
 }else{
  const canvas=createCanvas(w,h)
  canvas.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(frame(1.65)),w,h),0,0)
  writeFileSync('preview.png',canvas.toBuffer('image/png'))
 }
}
