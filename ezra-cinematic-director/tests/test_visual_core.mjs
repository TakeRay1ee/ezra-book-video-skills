// Run after npm ci in assets/ink-wash. Uses only original synthetic canvas fixtures.
import assert from 'node:assert/strict'
import {createCanvas,Path2D} from '../assets/ink-wash/node_modules/@napi-rs/canvas/index.js'
import {adult,headBodyRatio,atHead} from '../assets/starter/anatomy.mjs'
import {paintLayer,proceduralPlates,fabric} from '../assets/starter/painterly.mjs'
import {createTransitions,transitionAt,types} from '../assets/starter/transitions.mjs'
globalThis.Path2D=Path2D
const W=320,H=180
const canvas=createCanvas(W,H),ctx=canvas.getContext('2d')
const rgba=()=>Buffer.from(ctx.getImageData(0,0,W,H).data)
const tr=createTransitions(createCanvas,W,H)
for(const [c,color] of [[tr.A,'#763c4a'],[tr.B,'#397e79']]) {const g=c.getContext('2d');g.fillStyle=color;g.fillRect(0,0,W,H)}
assert.ok(headBodyRatio(adult)>6 && headBodyRatio(adult)<9)
const before=ctx.getTransform()
atHead(ctx,()=>{const mat=ctx.getTransform();assert.ok(mat.a<1)})
assert.equal(ctx.getTransform().a,before.a)
const bytes={}
for(const kind of types){
 const r={kind,palette:['#493954','#ab6572','#e0c492'],origin:[.73,.28]}
 tr.apply(ctx,{...r,progress:0});const a=rgba();assert.equal(a.compare(tr.A.data()),0)
 tr.apply(ctx,{...r,progress:.5});const mid=rgba()
 assert.notEqual(mid.compare(tr.A.data()),0);assert.notEqual(mid.compare(tr.B.data()),0)
 assert.ok(mid.every((x,i)=>i%4!==3||x===255))
 tr.apply(ctx,{...r,progress:1});assert.equal(rgba().compare(tr.B.data()),0)
 tr.apply(ctx,{...r,progress:.5});assert.equal(rgba().compare(mid),0)
 bytes[kind]=mid
}
assert.notEqual(bytes.floral.compare(bytes.watercolor),0)
assert.notEqual(bytes.curtain.compare(bytes.watercolor),0)
const shots=[{id:'A',start:0},{id:'B',start:30}],t=[{id:'T',to:'B',frames:12}]
assert.equal(transitionAt(t,shots,29),null);assert.equal(transitionAt(t,shots,30).progress,0);assert.equal(transitionAt(t,shots,41).progress,1);assert.equal(transitionAt(t,shots,42),null)
const plate=proceduralPlates(W,H)
ctx.clearRect(0,0,W,H);ctx.fillStyle='#9a5c57';ctx.fillRect(5,5,150,100)
const original=rgba();paintLayer(ctx,plate);const painted=rgba();assert.notEqual(original.compare(painted),0)
assert.ok(painted.every((x,i)=>i%4!==3||x===original[i]))
function material(style){ctx.clearRect(0,0,W,H);const p=new Path2D('M10 10 H100 V160 H10 Z');ctx.fillStyle='#625f7b';ctx.fill(p);fabric(ctx,p,style);return rgba()}
const wool=material('cloak');assert.equal(material('cloak').compare(wool),0);assert.notEqual(material('silk').compare(wool),0)
console.log('PASS adult anchors, fixed painterly layers, material distinctions, 3 transitions: endpoints, opaque middle, cross-order deterministic')
