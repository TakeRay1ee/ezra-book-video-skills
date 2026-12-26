import { coast } from './coast.mjs'
import plan from './timeline.json'
import art from './visual-plan.json'
import { typeset, font, titlePlate } from './captions.mjs'
import { tools, seed } from './materials.mjs'
import { camera, protect } from './camera.mjs'
import { proceduralPlates, paintLayer } from './painterly.mjs'
import { transitionAt, createTransitions } from './transitions.mjs'
import { mount } from './workbench.mjs'
const canvas = document.querySelector('canvas'),
  c = canvas.getContext('2d')
const layers = ['far', 'mid', 'people', 'near', 'light']
const cache = new Map()
let paper
const lookup = (rows, id) => {
  const v = rows.find((r) => r.id === id)
  if (!v) throw Error('资产缺失 ' + id)
  return v
}
const lighting = (t, s) => {
  const { rect, linear, line, halo } = tools(c)
  if (s.set === 'rain') {
    const rand = seed()
    for (let i = 0; i < 175; i++) {
      const y = (rand() * 540 + t * 216) % 540,
        x = rand() * 1020 - y * 0.081
      line(x, y, x - 1, y + 10, '#d3deec53', 0.8)
    }
    halo(684, 126, 174, '#ffd89745')
  }
  if (s.set === 'room') rect(430, 0, 530, 540, linear(430, 0, 958, 0, '#321d2600', '#29192dd9'))
  rect(0, 305, 960, 235, linear(0, 305, 0, 540, '#110f1f00', '#100e20cc'))
  rect(0, 0, 960, 113, linear(0, 0, 0, 113, '#160e2299', '#0c162000'))
}
async function boot() {
  const { landscape } = await import('./scenes.mjs'),
    { actor, dealer } = await import('./character.mjs'),
    { orbit } = await import('./concept.mjs')
  await Promise.all(['serif', 'sans'].map((v) => document.fonts.load(font(68, v), '文字')))
  await document.fonts.ready
  const effect=createTransitions((w,h)=>{const x=document.createElement('canvas');x.width=w;x.height=h;return x})
  function baseRender(seconds, { layer = '', noText = false, omit = '' } = {}) {
    const f = Math.max(0, Math.min(plan.frames - 1, Math.round(seconds * plan.fps)))
    const shot = plan.shots.find((r) => r.start <= f && r.end > f),
      v = lookup(art.shots, shot.id),
      s = lookup(art.scenes, v.scene)
    const t = f / plan.fps,
      progress = (f - shot.start) / (shot.end - shot.start),
      diagram = s.set === 'orbit'
    const costumes = [],
      visible = [],
      regions = {},
      people = []
    c.clearRect(0, 0, 1920, 1080)
    c.save()
    c.scale(2, 2)
    for (const l of layers) {
      if (l === omit) continue
      if (layer && l !== layer) continue
      c.save()
      if (s.asset==='coast') {
        coast(c,s.set,l,t)
        if (['far','mid','near'].includes(l)) visible.push(s.layers[['far','mid','near'].indexOf(l)])
        c.restore()
        continue
      }
      if (l !== 'light') camera(c, l, progress)
      if (l === 'light') lighting(t, s)
      else if (l === 'people') {
        v.costumes.forEach((id, j) => {
          const w = lookup(art.costumes, id),
            ch = lookup(art.characters, w.character)
          const pose = v.poses?.[j] ?? v.pose
          const extra = w.style === 'uniform'
          c.save()
          if (extra && s.set === 'salon') {
            const mask = new Path2D()
            mask.rect(-50, -50, 1060, 650)
            mask.ellipse(547, 356, 257, 66, 0, 0, 2 * Math.PI)
            c.clip(mask, 'evenodd')
          }
          tools(c).place(...pose, () => (extra ? dealer(c, t, w) : actor(c, w, t, s.set, progress)))
          c.restore()
          costumes.push(w.id)
          people.push(ch.id)
          if (extra)
            regions[ch.id + '.face'] = [
              (pose[0] - 47) * 2,
              (pose[1] - 44) * 2,
              (pose[0] + 47) * 2,
              (pose[1] + 44) * 2,
            ]
          else
            for (const [k, b] of Object.entries(protect(pose, progress)))
              regions[j ? ch.id + '.' + k : k] = b
        })
      } else {
        if (diagram) orbit(c, t, l)
        else {
          const key = s.id + '/' + l
          if (!cache.has(key)) {
            if (cache.size >= 9) cache.delete(cache.keys().next().value)
            const buf = document.createElement('canvas')
            buf.width = 2048
            buf.height = 1080
            const ctx = buf.getContext('2d')
            ctx.scale(2, 2)
            ctx.translate(32, 0)
            landscape(ctx, s, l)
            if (art.visualStyle?.painterly) {
              paper ??= proceduralPlates(buf.width,buf.height)
              paintLayer(ctx,paper)
            }
            cache.set(key, buf)
          }
          c.drawImage(cache.get(key), -32, 0, 1024, 540)
        }
        visible.push(s.layers[['far', 'mid', 'near'].indexOf(l)])
      }
      c.restore()
    }
    c.restore()
    if (plan.opening && !layer) titlePlate(c,t,s.asset)
    const boxes = layer || noText ? [] : typeset(c, plan, f)
    const subjectHeight = v.costumes.length
      ? Math.min(1, ((v.poses?.[0] ?? v.pose)[2] * 410) / 540)
      : null
    return {
      frame: f,
      shot: v.id,
      scene: s.id,
      costumes,
      people,
      layers: visible,
      regions,
      boxes,
      subjectHeight,
    }
  }
  function render(seconds,opts={}) {
    const f=Math.max(0,Math.min(plan.frames-1,Math.round(seconds*plan.fps)))
    const tr=transitionAt(art.transitions,plan.shots,f)
    if(!tr || opts.layer || opts.omit) return baseRender(seconds,opts)
    const ag=effect.A.getContext('2d'),bg=effect.B.getContext('2d')
    const old=baseRender((tr.start-1)/plan.fps,{noText:true})
    effect.clear(ag);ag.drawImage(canvas,0,0)
    const now=baseRender(seconds,{noText:true})
    effect.clear(bg);bg.drawImage(canvas,0,0)
    if(tr.progress===0) baseRender((tr.start-1)/plan.fps,{noText:true})
    else if(tr.progress!==1) effect.apply(c,tr)
    // Only the main timeline owns text; outgoing/incoming backgrounds are silent plates.
    now.boxes=opts.noText?[]:typeset(c,plan,f)
    if(tr.progress<1) for(const [k,v] of Object.entries(old.regions)) now.regions['outgoing.'+k]=v
    now.transition={id:tr.id,kind:tr.kind,progress:tr.progress,motif:tr.motif}
    return now
  }
  window.plan = plan
  window.art = art
  window.sourceDigests = SOURCE_DIGESTS
  window.inspectFrame = render
  // Compare the actual composite with each layer removed. Only sampled midpoints are measured.
  window.layerCoverage = (sec) => {
    const pixels = () => new Uint32Array(c.getImageData(0, 0, 1920, 1080).data.buffer)
    baseRender(sec, { noText: true })
    const full = pixels()
    const counts = {}
    for (const omit of layers) {
      baseRender(sec, { noText: true, omit })
      const partial = pixels()
      let changed = 0
      for (let i = 0; i < full.length; i++) if (partial[i] !== full[i]) changed++
      counts[omit] = changed
    }
    return counts
  }
  const capture = new URLSearchParams(location.search).get('render') === '1'
  if (capture) {
    document.body.replaceChildren(canvas)
    document.body.style.cssText='display:block;margin:0;padding:0;max-width:none;overflow:hidden'
    canvas.style.cssText='display:block;width:100vw;height:100vh;max-width:none'
  }
  const ui = capture ? null : mount(canvas, plan, art, render)
  window.DUR=plan.frames/plan.fps
  window.RENDER_CONTEXT = true
  window.render = (sec, context) => {
    ui?.stop()
    return render(context?.frameTime ?? sec)
  }
  window.render(0)
  window.READY = window.ready = true
}
boot().catch((e) => {
  document.querySelector('output').textContent = e.message
  throw e
})
