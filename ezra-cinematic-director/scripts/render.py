"""Render an offline local page with window.ready and window.render(seconds) to a CFR clip."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import uuid
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("html", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--start", type=int, default=0)
p.add_argument("--frames", type=int, required=True)
p.add_argument("--fps", type=int, default=30)
p.add_argument("--music", type=Path)
p.add_argument("--space", help="Reuse this open ego task space and leave it open")
p.add_argument(
    "--trace",
    type=Path,
    help="New directory for renderer measurements and isolated layers",
)
a = p.parse_args()
if a.trace and a.trace.exists():
    p.error("trace directory exists")
if a.music and not a.music.is_file():
    p.error("audio file missing")
if a.out.exists() or not a.html.is_file() or min(a.frames, a.fps) < 1 or a.start < 0:
    p.error("check paths and range")


def ego(js):
    subprocess.run(["ego-browser", "nodejs"], input=js, text=True, check=True)


name = json.dumps(a.space or "逐帧验证 " + uuid.uuid4().hex[:8])
with tempfile.TemporaryDirectory() as temp:
    cfg = json.dumps(
        {
            "url": a.html.resolve().as_uri(),
            "trace": str(a.trace.resolve()) if a.trace else None,
            "dir": temp,
            "start": a.start,
            "n": a.frames,
            "fps": a.fps,
        }
    )
    if not a.space:
        ego("const task=await createTaskSpace(" + name + ");")
    try:
        ego(
            "const task=await useTaskSpace("
            + name
            + ");const cfg="
            + cfg
            + ";"
            + """
const page=task.page('p1'),fs=await import('node:fs/promises')
await page.goto(cfg.url)
await page.waitForFunction(()=>window.ready===true,undefined,{timeout:15000})
const det=await page.evaluate(async c=>{
 await document.fonts.ready
 if(window.plan&&(window.plan.fps!==c.fps||window.plan.frames<c.start+c.n))throw Error('Frame range or fps mismatch')
 const grab=async i=>{await window.render((i+c.start)/c.fps);return document.querySelector('canvas').toDataURL()}
 const a=await grab(0),b=await grab(Math.floor(c.n/2));await grab(c.n-1)
 return a===await grab(0)&&b===await grab(Math.floor(c.n/2))
},cfg)
if(!det)throw Error('Non deterministic frame')
let trace
if(cfg.trace){
 trace=await page.evaluate(()=>{
  if(!window.inspectFrame||!window.sourceDigests)throw Error("Renderer does not support evidence")
  return {sources:window.sourceDigests,frames:[],boards:{}}
 })
 await fs.mkdir(cfg.trace,{recursive:true})
}
for(let i=0;i<cfg.n;i+=4){
 const frames=await page.evaluate(async ([i,c])=>{
  let out=[]
  for(let j=i;j<Math.min(i+4,c.n);j++){
   const t=(c.start+j)/c.fps
   const data=await window.render(t)
   const grab=()=>document.querySelector('canvas').toDataURL('image/png').split(',')[1]
   const item={image:grab()}
   if(c.trace){
    item.data=data
    const sh=window.plan.shots.find(x=>x.id===data.shot)
    const mid=Math.floor((Math.max(sh.start,c.start)+Math.min(sh.end,c.start+c.n)-1)/2)
    if(c.start+j===mid){
     item.boards={}
     if(window.layerCoverage)data.layerPixels=await window.layerCoverage(t)
     for(const layer of ['far','mid','near','people','clean']){
      if(layer==='people'&&!data.people.length)continue
      await window.inspectFrame(t,layer==='clean'?{noText:true}:{layer})
      item.boards[layer]=grab()
     }
    }
   }
   out.push(item)
  }return out
 },[i,cfg])
 for(const [j,item] of frames.entries()){
  await fs.writeFile(cfg.dir+'/'+(i+j)+'.png',Buffer.from(item.image,'base64'))
  if(trace)trace.frames.push(item.data)
  for(const [name,data] of Object.entries(item.boards||{})){
   const file=name+'-'+item.data.frame+'.png'
   await fs.writeFile(cfg.trace+'/'+file,Buffer.from(data,'base64'))
   trace.boards[file]=(await import('node:crypto')).createHash('sha256').update(Buffer.from(data,'base64')).digest('hex')
  }
 }
}
if(trace)await fs.writeFile(cfg.trace+'/capture.json',JSON.stringify(trace))

"""
        )
    except subprocess.CalledProcessError:
        print("保留同一任务空间排错", name)
        raise
    if not a.space:
        ego("const task=await useTaskSpace(" + name + ");await task.finish({keep:[]})")
    if len(list(Path(temp).glob("*.png"))) != a.frames:
        raise RuntimeError("missing frames")
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-framerate",
        str(a.fps),
        "-i",
        temp + "/%d.png",
    ]
    if a.music:
        cmd += [
            "-ss",
            str(a.start / a.fps),
            "-i",
            str(a.music),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
        ]
    subprocess.run(
        cmd
        + [
            "-t",
            str(a.frames / a.fps),
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(a.out),
        ],
        check=True,
    )

if a.trace:
    capture = a.trace / "capture.json"
    data = json.loads(capture.read_text())
    with a.out.open("rb") as f:
        data.update(
            start=a.start,
            sha256=hashlib.file_digest(f, "sha256").hexdigest(),
            schema_version=2,
        )
    (a.trace / "renderer.json").write_text(json.dumps(data, ensure_ascii=False))
    capture.unlink()
