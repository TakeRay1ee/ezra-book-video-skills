import { coast } from './coast.mjs'
// Design coordinates 1920 × 1080. All reported rectangles use measured ink bounds.
export const curve = (x) => 0.5 - 0.5 * Math.cos(Math.PI * Math.max(0, Math.min(1, x)))
const lerp = (a, b, u) => a + (b - a) * u
const mix = (hex, u) =>
  '#' +
  [1, 3, 5]
    .map((i) =>
      Math.round(lerp(255, parseInt(hex.slice(i, i + 2), 16), u))
        .toString(16)
        .padStart(2, '0'),
    )
    .join('')
export const font = (size, theme = 'serif') =>
  theme === 'sans'
    ? '600 ' + size + 'px "PingFang SC",sans-serif'
    : '900 ' + size + 'px "Songti SC","Source Han Serif SC","Noto Serif CJK SC",serif'
export function phase(local, delay = 0.68, color = '#FFDB9F') {
  const u = curve((local - Math.max(0.4, delay)) / 0.46)
  return { u, color: mix(color, u), scale: 1 }
}
function style(c, size, space, theme) {
  c.font = font(size, theme)
  c.letterSpacing = space + 'px'
  c.textAlign = 'left'
  c.textBaseline = 'middle'
  c.shadowColor = '#051018cc'
  c.shadowBlur = 9
  c.shadowOffsetY = 2
}
export function caption(
  c,
  text,
  time,
  mark = {},
  y = 950,
  opacity = 1,
  size = 68,
  opt = {},
  boxes = [],
  id = 'body',
) {
  if (time < 0 || opacity <= 0) return
  const {
    theme = 'serif',
    spacing = 2,
    align = 'center',
    x = 960,
    safe = [48, 24, 1872, 1056],
    layer = 'body',
  } = opt
  size = opt.size ?? { label: 52, display: 96 }[layer] ?? size
  y = opt.y ?? y
  c.save()
  style(c, size, spacing, theme)
  c.globalAlpha = opacity
  const runs = []
  let offset = 0
  for (const m of Array.isArray(mark) ? mark : mark?.word ? [mark] : []) {
    const pos = text.indexOf(m.word, offset)
    if (pos < 0 || !m.word) throw Error('重点词或顺序有误')
    if (pos > offset) runs.push([text.slice(offset, pos), null])
    runs.push([m.word, m])
    offset = pos + m.word.length
  }
  if (offset < text.length) runs.push([text.slice(offset), null])
  const width = runs.reduce((w, [s]) => w + c.measureText(s).width, 0)
  let left = x - width * { left: 0, center: 0.5, right: 1 }[align],
    box = [Infinity, Infinity, -Infinity, -Infinity]
  for (const [s, m] of runs) {
    const q = c.measureText(s),
      w = q.width
    const { u, color } = m ? phase(time, m.delay, m.color) : { u: 0, color: '#FFFFFF' }
    c.fillStyle = color
    c.fillText(s, left, y)
    const underline = m?.line && u > 0
    if (underline) {
      c.fillStyle = m.color || '#FFDB9F'
      c.fillRect(left, y + size * 0.59, w * u, 3)
    }
    box = [
      Math.min(box[0], left - q.actualBoundingBoxLeft),
      Math.min(box[1], y - q.actualBoundingBoxAscent),
      Math.max(box[2], left + q.actualBoundingBoxRight),
      Math.max(box[3], y + q.actualBoundingBoxDescent, underline ? y + size * 0.59 + 3 : 0),
    ]
    left += w
  }
  boxes.push({ id, layer, text, box: box.map((v, i) => (i < 2 ? Math.floor(v) : Math.ceil(v))), safe })
  c.restore()
}
// 这个示例沿用信纸、折痕和海面。换作品时按同片主形重绘底画。
let plate
export function titlePlate(c, t, asset) {
  if (t < 9 || t >= 11) return
  const u = curve((t - 10.56) / .44)
  c.save()
  c.globalAlpha = 1 - u
  if(asset==='coast'){
    if(u>0){
      c.globalAlpha=1
      c.save()
      c.scale(2,2)
      for (const l of ['far','mid','near','light'])coast(c,'wake',l,t)
      c.restore()
      c.globalAlpha=1-u
    }
    plate ??= Object.assign(document.createElement('canvas'),{width:1920,height:1080})
    const ctx=plate.getContext('2d')
    ctx.setTransform(2,0,0,2,0,0)
    for(const l of ['far','mid','near','light'])coast(ctx,'card',l,t)
    c.drawImage(plate,0,0)
    c.restore()
    return
  }
  const sky = c.createRadialGradient(830, 338, 80, 880, 450, 1260)
  for (const [x, color] of [[0,'#42515c'],[.57,'#213243'],[1,'#170f22']]) sky.addColorStop(x,color)
  c.fillStyle = sky
  c.fillRect(0,0,1920,1080)
  c.globalAlpha *= 1 - u
  // Fibre and warm light are stable in paper space.
  const glow=c.createRadialGradient(225,50,0,225,50,940)
  glow.addColorStop(0,'#df956249')
  glow.addColorStop(1,'#a5783900')
  c.fillStyle=glow
  c.fillRect(0,0,1920,1080)
  let seed=941
  const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  for(let i=0;i<17000;i++){
    c.fillStyle=i%2?'#faeecd14':'#16081e1a'
    c.fillRect(1920*rand(),1080*rand(),1+rand()*7,.8)
  }
  const ink = c.createLinearGradient(0,0,1920,0)
  ;['#886742','#ddba77','#ffefbf','#c99c64','#745231'].forEach((v,i)=>ink.addColorStop(i/4,v))
  const stroke = (path,w,color=ink) => {
    c.lineWidth=w
    c.strokeStyle=color
    c.stroke(new Path2D(path))
  }
  stroke('M-12 6L960 650L1932 6 M-12 1040L557 386 M1932 1040L1363 386',3,'#e7cf9817')
  for (let i=0;i<55;i++) {
    const y=895+i*4
    stroke('M0 '+y+'q280 '+(40*Math.sin(i*2.3+t*.6))+' 590 0t660 0t680 0',i%4+1,
      ['#b2ece614','#060b1919','#a4987715'][i%3])
  }
  stroke('M66 166Q152 166 152 80H790 M1130 80H1768Q1768 166 1854 166V915Q1768 915 1768 1000H152Q152 915 66 915V166',2)
  stroke('M890 80h-80 M1030 80h80 M880 666H475 M1040 666H1445 M950 666l10 -6 10 6 -10 6Z',2)
  for(const side of [-1,1]){
    c.save()
    if(side<0){c.translate(1920,0);c.scale(-1,1)}
    stroke('M21 417 Q24 25 396 30',2,'#c89354')
    for(let i=0;i<15;i++){
      const a=i/15
      c.save()
      c.translate(21+6*a+369*a*a,417-784*a+397*a*a)
      c.rotate(Math.atan2(-784+794*a,6+738*a))
      for(const flip of [-1,1]){
        c.save()
        c.scale(.7+.24*rand(),flip)
        const leaf=new Path2D('M0 0Q12 -25 49 -24Q31 -1 0 0Z')
        c.fillStyle=i%3?'#9e714b':'#c19963'
        c.fill(leaf)
        stroke('M1 0Q21 -14 48 -24',1.8,'#fce2a3')
        c.restore()
      }
      c.restore()
    }
    c.restore()
  }
  stroke('M918 57H1002V107H918Z M918 57L960 89L1002 57 M918 107L948 80 M1002 107L972 80',3)
  c.restore()
}

export function opening(c, o, t, boxes = []) {
  if (!o || t < 5) return
  const width = (text, size, gap) => {
    c.save()
    style(c,size,gap)
    const w=c.measureText(text).width
    c.restore()
    return w
  }
  if (t < 9) {
    const x=o.center ?? 960
    const focus=Math.min(76,74*2*Math.min(x-90,1830-x)/width(o.focus,76,2))
    if (focus<36) throw Error('中心句太长，请按语义精简')
    caption(c,o.focus,t-5,o.mark,418,curve((t-5)/.46)*(1-curve((t-8.55)/.45)),focus,{x},boxes,'focus')
    return
  }
  const u=curve(t-10)
  if(u>.8){
    c.save()
    const backing=c.createLinearGradient(0,0,0,235)
    backing.addColorStop(0,'#0a0d21cf')
    backing.addColorStop(1,'#0a0d2100')
    c.fillStyle=backing
    c.globalAlpha=curve((u-.8)/.2)
    c.fillRect(0,0,1920,235)
    c.restore()
  }
  // Scale positive letter spacing with font size so long names keep the same right edge.
  function credit(text,id,cap,fit,small,y,end) {
    const full=Math.min(cap,cap*fit/width(text,cap,cap*.055))
    const badge=Math.min(small,small*820/width(text,small,small*.055))
    if(full<72 || badge<32) throw Error('长标题或作者超出安全区，需单独设计断行')
    const size=lerp(full,badge,u), spacing=size*.055
    const x=lerp(960,1824-width(text,size,spacing)/2,u)
    caption(c,text,t-9,null,lerp(y,end,u),1,size,{x,spacing,layer:'credit'},boxes,id)
    Object.assign(boxes.at(-1),{size,opacity:1})
  }
  credit(o.title,'title',392,1580,50,425,76)
  credit(o.author,'author',145,1310,42,802,145)
}
export function typeset(c, plan, f) {
  const boxes = [],
    t = f / plan.fps
  opening(c, plan.opening, t, boxes)
  for (const line of plan.lines) {
    const [a, b, d, e] = line.frames
    if (f < a || f >= e) continue
    const y = line.layout?.y ?? line.y ?? (line.second ? 858 : 950)
    const show = (r, start, full, Y, layout, id) =>
      caption(
        c,
        r.text,
        (f - start) / plan.fps,
        r.mark,
        Y,
        curve((f - start) / (full - start)) * curve((e - f) / (e - d)),
        68,
        layout,
        boxes,
        id,
      )
    show(line, a, b, y, line.layout, line.id)
    if (line.second)
      show(
        line.second,
        line.second.start,
        line.second.full,
        y + 92,
        { ...line.layout, y: y + 92, ...line.second.layout },
        line.id + '.2',
      )
  }
  return boxes
}
