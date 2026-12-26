import assert from 'node:assert/strict'
import {createCanvas,loadImage} from '@napi-rs/canvas'
import {frame} from './render.mjs'
import {fileURLToPath} from 'node:url'
const image=await loadImage(fileURLToPath(new URL('approved.png',import.meta.url)))
const c=createCanvas(1920,1080)
c.getContext('2d').drawImage(image,0,0)
const ref=c.data(), now=frame(1.65)
let delta=0
for(let i=0;i<ref.length;i++)delta+=Math.abs(now[i]-ref[i])
console.log('Mean absolute channel error',delta/ref.length)
assert.ok(delta/ref.length<0.5)
assert.ok(!frame(0).equals(frame(2.5)))
assert.ok(frame(1.65).equals(now))
