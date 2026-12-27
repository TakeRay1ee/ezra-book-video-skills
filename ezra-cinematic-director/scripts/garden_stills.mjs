// Local director adapter. Garden owns the browser, local server and frame capture setup.
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {loadChromium,launch,serve,resolveTarget,openPage} from '../../motion-showreel/scripts/lib/browser.mjs'

const input=JSON.parse(fs.readFileSync(0,'utf8'))
const {out,plan,timeline,size,withText,groups}=input
assert(/^\d+x\d+$/.test(size),'size must be WIDTHxHEIGHT')
const [w,h]=size.split('x').map(Number)
assert(w>0 && h>0)
const target=resolveTarget(input.page)
const browser=await launch(await loadChromium(target.root))
let server
try {
  const site=await serve(target.root)
  server=site.server
  const page=await openPage(browser,{port:site.port,rel:target.rel,w,h})
  if(timeline) assert.deepEqual(await page.evaluate(()=>window.plan),timeline,'网页主轴与核对版不一致')
  else assert.equal(await page.evaluate(()=>window.STILL_SOURCE),plan.handoff_sha256,'网页未绑定对应定稿')
  fs.mkdirSync(out)
  const manifest={project_id:plan.project_id,version:plan.version,series:plan.series,
    handoff_sha256:plan.handoff_sha256,size,art_review:'pending',frames:[]}
  const hash=buf=>createHash('sha256').update(buf).digest('hex')
  for(const [i,q] of plan.shots.entries()){
    const label=String(i+1).padStart(3,'0')+'-'+q.id.replace(/[^\p{L}\p{N}_-]/gu,'_').slice(0,50)
    let cleanHash
    for(const noText of (withText?[true,false]:[true])){
      const state=await page.evaluate(async ({id,frame,moment,lines,noText,fps})=>{
        const data=fps ? await window.inspectFrame(frame/fps,{noText}) :
          await window.inspectStill(id,{moment,lines,noText})
        await document.fonts.ready
        return {shot:data.shot,frame:data.frame,boxes:data.boxes}
      },{id:q.id,frame:q.frame,moment:q.moment,lines:noText?[]:q.visible_groups.map(k=>groups[k]),noText,fps:timeline?.fps})
      assert.equal(state.shot,q.id,'渲染镜号不符')
      if(timeline) assert.equal(state.frame,q.frame,'渲染帧号不符')
      assert(Array.isArray(state.boxes),'需返回实际字框数组')
      if(noText) assert.equal(state.boxes.length,0,'无字版还有文字')
      else if(!timeline) assert.deepEqual(state.boxes.map(b=>b.text),q.visible_groups.flatMap(k=>groups[k]),'字序或原句不一致')
      for (const b of state.boxes) {
        assert(typeof b.text==='string' && Array.isArray(b.box) && b.box.length===4 && b.box.every(Number.isFinite),'请报告实测字框')
        const [x,y,r,bottom]=b.box
        assert(x>=0 && x<r && r<=w && y>=0 && y<bottom && bottom<=h,'字框超出画面')
      }
      const img=await page.screenshot({type:'png',clip:{x:0,y:0,width:w,height:h}})
      assert(img.readUInt32BE(16)===w && img.readUInt32BE(20)===h,'导出尺寸不符')
      const sha256=hash(img)
      if(noText) cleanHash=sha256
      else if(state.boxes.length) assert.notEqual(sha256,cleanHash,'报告有文字但画面未变化')
      const file=label+(noText?'-clean.png':'-layout.png')
      fs.writeFileSync(path.join(out,file),img,{flag:'wx'})
      manifest.frames.push({file,shot:q.id,scene:q.scene,groups:q.groups,frame:q.frame,
        moment:q.moment,noText,boxes:state.boxes,sha256})
    }
  }
  fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify(manifest,null,2),{flag:'wx'})

} finally {
  await browser.close()
  server?.close()
}
