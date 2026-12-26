export function mount(canvas, plan, art, render) {
  const $ = (id) => document.getElementById(id),
    slider = $('seek'),
    out = document.querySelector('output')
  const audio = document.querySelector('audio'),
    old = document.querySelector('video')
  const { frames: n, fps } = plan
  slider.max = n - 1
  if (audio.dataset.src) audio.src = audio.dataset.src
  let loop = 0
  function stop() {
    cancelAnimationFrame(loop)
    loop = 0
    audio.pause()
    old.pause()
    $('play').textContent = '播放'
  }
  function draw(f) {
    slider.value = f
    const t = +slider.value / fps
    const data = render(t, { noText: $('clean').checked, layer: $('layer').value })
    if (old.src && !loop) old.currentTime = t
    out.textContent = slider.value + ' / ' + (n - 1) + '　' + t.toFixed(2) + ' s'
    canvas.style.filter = $('gray').checked ? 'grayscale(1)' : ''
    $('frame').style.maxWidth = $('small').checked ? '320px' : '100%'
    $('safe').replaceChildren()
    if ($('zones').checked)
      for (const [l, a, r, b] of [...Object.values(data.regions), ...data.boxes.map((o) => o.box)]) {
        const i = document.createElement('i')
        i.style.cssText =
          'left:' +
          l / 19.2 +
          '%;top:' +
          a / 10.8 +
          '%;width:' +
          (r - l) / 19.2 +
          '%;height:' +
          (b - a) / 10.8 +
          '%'
        $('safe').append(i)
      }
    const v = art.shots.find((s) => s.id === data.shot),
      s = art.scenes.find((s) => s.id === v.scene)
    for (const b of $('shots').children) b.classList.toggle('on', b.dataset.shot === v.id)
    $('colors').replaceChildren(
      ...s.palette.map((color) => {
        const i = document.createElement('i')
        i.style.background = color
        return i
      }),
    )
    $('detail').innerText = [
      s.light,
      ...(data.transition ? ["转场 · "+data.transition.kind+" · "+data.transition.motif+" · "+Math.round(data.transition.progress*100)+"%"] : []),
      v.shot_size,
      ...art.costumes
        .filter((w) => v.costumes.includes(w.id))
        .map((w) => w.id + ' · ' + w.material + ' ' + w.cut),
      ...data.boxes.map((b) => b.layer + ' / ' + b.text),
    ].join('\n')
  }
  const go = (f) => {
    stop()
    draw(f)
  }
  const button = (id, label, at) => {
    const b = document.createElement('button')
    b.textContent = label
    b.onclick = () => go(at)
    $(id).append(b)
    return b
  }
  $('version').textContent = art.art_direction + '　·　' + art.version
  for (const sh of plan.shots)
    button('shots', sh.id + ' · ' + (sh.start / fps).toFixed(1) + 's', sh.start).dataset.shot = sh.id
  for (const [name, intervals] of [
    ['镜头', plan.shots.map((s) => [s.start, s.end])],
    ['字幕', plan.lines.map((l) => [l.frames[0], l.frames[3]])],
    ['转场', (art.transitions??[]).map(r=>{const at=plan.shots.find(s=>s.id===r.to).start;return [at,at+r.frames]})],
    ['姿态', art.shots.flatMap((s) => s.keys.map((k) => [k, k + 2]))],
    ['音轨', audio.src ? [[0, n]] : []],
  ]) {
    const row = document.createElement('div')
    row.title = name
    for (const [a, b] of intervals) {
      const i = document.createElement('i')
      i.style.left = (a * 100) / n + '%'
      i.style.width = ((b - a) * 100) / n + '%'
      i.onclick = () => go(a)
      row.append(i)
    }
    $('tracks').append(row)
  }
  slider.oninput = () => go(+slider.value)
  for (const key of ['clean', 'gray', 'small', 'zones', 'layer']) $(key).onchange = slider.oninput
  $('jump').onchange = (e) => go(Math.round(+e.target.value * fps))
  $('prev').onclick = () => go(+slider.value - 1)
  $('next').onclick = () => go(+slider.value + 1)
  $('compare').onchange = (e) => {
    stop()
    if (old.src) URL.revokeObjectURL(old.src)
    old.src = URL.createObjectURL(e.target.files[0])
    old.onloadedmetadata = slider.oninput
  }
  $('report').onchange = async (e) => {
    const report = JSON.parse(await e.target.files[0].text())
    if (!Array.isArray(report.flags) || !Array.isArray(report.warnings)) {
      $('flags').textContent = '请选择 visual-review.json'
      return
    }
    const older = ['plan', 'timeline'].some(key => report.inputs?.[key]?.sha256 !== window.sourceDigests[key])
    $('flags').textContent = (older ? '其他版本 · ' : '') + (report.flags.length ? '退回' : report.measurements === 'PASS' ? '测量通过 · 待实评' : '未测')
    for (const f of [...report.flags, ...report.warnings])
      button('flags', f.shot + ' ' + f.reason, f.frame)
  }
  $('play').onclick = async () => {
    if (loop) return stop()
    const start = +slider.value >= n - 1 ? 0 : +slider.value / fps
    for (const v of [audio, old])
      if (v.src) {
        v.currentTime = start
        await v.play()
      }
    const origin = performance.now()
    function tick() {
      const t = audio.src ? audio.currentTime : start + (performance.now() - origin) / 1000
      if (t >= n / fps || audio.ended) return go(n - 1)
      loop = requestAnimationFrame(tick)
      draw(Math.floor(t * fps))
    }
    $('play').textContent = '暂停'
    tick()
  }
  document.onkeydown = (e) => {
    if (e.target.matches('input,select')) return
    const id = { Space: 'play', ArrowLeft: 'prev', ArrowRight: 'next' }[e.code]
    if (id) {
      e.preventDefault()
      $(id).click()
    }
  }
  $('snap').onclick = () => {
    const a = document.createElement('a')
    a.href = canvas.toDataURL()
    a.download = 'frame-' + slider.value + '.png'
    a.click()
  }
  function download(url, name) {
    const a = document.createElement('a')
    a.href = url
    a.download = name
    a.click()
  }
  $('contact').onclick = () => {
    stop()
    const page = document.createElement('canvas')
    const at = Math.floor(plan.shots.findIndex(s => s.end > +slider.value) / 24) * 24
    const range = plan.shots.slice(at, at + 24)
    const cols = range.length === 4 ? 2 : Math.min(3, range.length)
    page.width = cols * 480
    page.height = Math.ceil(range.length / cols) * 270
    const ctx = page.getContext('2d')
    range.forEach((sh, i) => {
      render(Math.floor((sh.start + sh.end - 1) / 2) / fps, { noText: $('clean').checked })
      ctx.drawImage(canvas, (i % cols) * 480, Math.floor(i / cols) * 270, 480, 270)
    })
    draw(+slider.value)
    download(page.toDataURL(), 'contact-' + (at + 1) + '.png')
  }
  $('export').onclick = () => {
    const data = render(+slider.value / fps)
    const record = { version: art.version, sources: window.sourceDigests, data, art: 'NOT_TESTED' }
    const blob = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], {type:'application/json'}))
    draw(+slider.value)
    download(blob, 'review-frame-' + slider.value + '.json')
    setTimeout(() => URL.revokeObjectURL(blob), 1000)
  }
  draw(0)
  return { stop }
}
