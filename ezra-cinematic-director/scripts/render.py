"""Render an offline local page with window.ready and window.render(seconds) to a CFR clip."""

import argparse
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
a = p.parse_args()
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
for(let i=0;i<cfg.n;i+=4){
 const frames=await page.evaluate(async ([i,c])=>{
  let out=[]
  for(let j=i;j<Math.min(i+4,c.n);j++){
   await window.render((c.start+j)/c.fps)
   out.push(document.querySelector('canvas').toDataURL('image/png').split(',')[1])
  }return out
 },[i,cfg])
 for(let j=0;j<frames.length;j++)await fs.writeFile(cfg.dir+'/'+(i+j)+'.png',Buffer.from(frames[j],'base64'))
}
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
