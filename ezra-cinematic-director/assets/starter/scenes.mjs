import { seed, tools, tint } from './materials.mjs'
export function landscape(c, s, layer) {
  const { rect, line, path, oval, halo, place, linear } = tools(c),
    rand = seed(813 + s.id.length)
  const [dark, base, lit, glint] = s.palette
  const night = s.set === 'rain',
    bay = s.set === 'bay',
    room = s.set === 'room',
    casino = s.set === 'salon'
  function leaves(x, y, k, sign = 1) {
    place(x, y, k, () => {
      c.scale(sign, 1)
      for (let j = 0; j < 8; j++) {
        const dx = 45 + rand() * 150,
          dy = rand() * 135 - 68
        path('M0 0 Q48 ' + dy * 0.2 + ' ' + dx + ' ' + dy, null, dark, 2.8)
        for (let i = 1; i <= 13; i++) {
          const v = i / 13,
            a = (i % 2 ? -1 : 1) * (0.24 + rand() * 0.9) + Math.atan2(dy, dx)
          const u = dx * v,
            b = dy * (0.4 * v + 0.6 * v * v)
          oval(
            u + Math.cos(a) * 10,
            b + Math.sin(a) * 10,
            6 + rand() * 13,
            3 + rand() * 4,
            tint(dark, Math.round(rand() * 43)),
            a,
          )
          if (bay && i % 4 === 0) oval(u, b, 3 + rand() * 4, 4, rand() < 0.5 ? '#e59876' : '#c65746')
        }
      }
    })
  }
  function column(x, h = 440, k = 1) {
    place(x, 0, k, () => {
      rect(-27, -5, 54, h, linear(-28, 0, 31, 0, dark, base, lit, base, dark))
      for (let j = -18; j < 22; j += 8) line(j, 62, j, h - 72, '#28142755', 2)
      for (const y of [34, 40, 55, h - 68, h - 55, h - 47]) {
        rect(-36, y, 72, 5, dark)
        line(-37, y, 37, y, glint, 1)
      }
      for (let j = -2; j <= 2; j++) oval(12 * j, 48, 4, 9, glint, 0.3 * j)
      rect(-43, h - 42, 86, 47, linear(-40, 0, 43, 0, dark, base, dark))
    })
  }
  function city(y, depth) {
    for (let x = -50; x < 1100; ) {
      const w = (22 + rand() * 54) * depth,
        h = (22 + rand() * 65) * depth
      const col = tint(base, Math.floor(rand() * 36 + 3))
      rect(x, y - h, w, h, col)
      path(
        'M' + x + ' ' + (y - h) + 'l' + w * 0.4 + ' -' + w * 0.32 + ' ' + w * 0.6 + ' ' + w * 0.32 + 'Z',
        bay ? '#bb8067' : dark,
      )
      rect(x + w * 0.74, y - h, w * 0.26, h, bay ? '#52666166' : '#16212d77')
      for (let j = 5; j < w - 3; j += 11)
        for (let b = y - h + 6; b < y - 8; b += 14)
          rect(x + j, b, 4, 7, night && rand() > 0.82 ? glint : dark + '99')
      x += w + rand() * 6
    }
  }
  function lamp(x, y, k) {
    place(x, y, k, () => {
      halo(0, 0, 142, '#ffb85da8')
      line(0, -100, 0, -35, dark, 3)
      path('M-20 -20 Q-5 -31 0 -43 Q6 -30 20 -20L12 23 -12 23Z', dark)
      path('M-16 -18H16L9 18H-9Z', '#ffdd8a')
      line(0, -18, 0, 18, '#946038', 2)
      halo(0, -2, 46, '#fff3c1ce')
      oval(0, 26, 4, 5, glint)
    })
  }
  function curtain(x, sign) {
    c.save()
    c.translate(x, 0)
    c.scale(sign, 1)
    path(
      'M-10 -20H181 Q169 152 68 288 Q111 403 85 602 H-9Z',
      linear(0, 0, 150, 12, dark, base, dark, tint(base, 22), dark, base, dark),
    )
    for (let j = 0; j < 5; j++)
      path(
        'M' + (177 - j * 17) + ' -12 Q149 155 ' + (65 - j * 4) + ' 289 Q100 417 74 596',
        null,
        j === 0 ? glint : '#e6ac8066',
        j === 0 ? 3 : 1,
      )
    path('M0 252 Q34 284 75 281 L74 296 Q37 296 0 269Z', glint)
    path('M68 293 Q94 317 80 342', null, glint, 2)
    oval(79, 345, 5, 14, glint)
    c.restore()
  }
  if (layer === 'far') {
    rect(-80, -80, 1120, 700, linear(0, -10, 0, 540, base, lit, night ? base : glint, dark))
    if (night || bay) {
      halo(647, 136, 235, night ? '#c7dde249' : '#fff6d7d9')
      for (let i = 0; i < 35; i++)
        oval(rand() * 1000, rand() * 170, rand() * 123, 3 + rand() * 12, '#ffead91a', -0.05)
      path(
        'M-50 201 Q50 166 152 219 T343 198 Q479 109 557 187 T800 184 Q893 121 1030 177 V298 H-50Z',
        base + '8a',
      )
      path('M-50 270 Q102 210 195 259 T423 244 Q548 181 691 229 T1050 176 V320 H-50Z', base)
      if (night) {
        city(326, 1.58)
        for (const [x, y] of [
          [553, 186],
          [153, 224],
          [786, 203],
        ]) {
          rect(x, y, 35, 326 - y, dark)
          path('M' + (x - 6) + ' ' + y + 'l23 -62 25 62Z', dark)
          oval(x + 17, y + 16, 9, 10, glint)
          line(x + 17, y + 16, x + 17, y + 10, dark, 1.5)
          line(x + 17, y + 16, x + 23, y + 19, dark, 1.5)
        }
        rect(-40, 132, 1050, 198, linear(0, 132, 0, 330, '#42617900', '#5b7c8d66'))
      } else {
        for (let j = 0; j < 4; j++) {
          path(
            'M-30 ' + (185 + j * 33) + ' Q159 ' + (183 + j * 43) + ' 337 349 H-30Z',
            tint(base, -8 * j),
          )
          path(
            'M1000 ' + (180 + j * 32) + ' Q810 ' + (224 + j * 34) + ' 678 350 H1000Z',
            tint(base, -9 * j),
          )
        }
        for (let i = 0; i < 60; i++) {
          let x = rand() * 254 + 22,
            y = 264 + x * 0.28 - rand() * 40
          rect(x, y, 30, 37, '#ebbfa2')
          rect(x + 25, y, 9, 37, '#a87562')
          path('M' + x + ' ' + y + 'l13 -10 21 10Z', '#b75b42')
          for (let j = 0; j < 3; j++) rect(x + 4 + j * 8, y + 3, 4, 9, base)
        }
      }
      rect(-60, 318, 1080, 254, linear(0, 318, 0, 515, night ? base : '#7dafab', dark))
      for (let i = 0; i < 650; i++) {
        const x = rand() * 1050,
          y = 321 + rand() * 192
        rect(x, y, rand() * 32, rand() * 2, rand() < 0.5 ? lit + '55' : dark + '77')
      }
      if (bay)
        for (const [x, y, k] of [
          [730, 345, 0.7],
          [436, 359, 1.7],
          [322, 340, 0.9],
        ]) {
          place(x, y, k, () => {
            line(0, 0, 0, -65, dark, 1)
            path('M-2 -60 L-3 -6 -33 -8Z M3 -49 L22 -7 2 -5Z', '#fff3ce')
            path('M-35 -3H30L22 4H-26Z', '#613f35')
          })
        }
    } else if (room || casino) {
      for (let i = -20; i < 1050; i += 66) {
        line(i, 0, i, 450, dark + '44', 3)
        for (let j = 4; j < 444; j += 42) {
          path('M' + i + ' ' + j + ' q-17 8 0 24 q17 -16 0 -24', null, glint + '44', 1.4)
        }
      }
      for (let x = 103; x < (room ? 320 : 930); x += 209) {
        path(
          'M' + x + ' 385 v-185 a82 82 0 0 1 164 0 v185Z',
          linear(x, 110, x + 40, 392, dark, base, dark),
          glint,
          4,
        )
        if (casino) lamp(x + 82, 228, 0.63)
      }
      rect(-70, 388, 1120, 170, linear(0, 388, 0, 549, base, dark))
      for (let i = -8; i <= 8; i++) line(482 + i * 80, 388, 482 + i * 160, 560, glint + '44', 2)
    }
  }
  if (layer === 'mid') {
    if (night || bay) {
      if (night)
        for (let x = -15; x <= 990; x += 29) {
          line(x, 318, x, 428, dark, 3)
          oval(x, 310, 3, 7, dark)
          oval(x + 14, 341, 14, 13, null, 0, dark, 2)
        }
      for (const y of night ? [318, 355, 411] : [386, 391, 415]) rect(-50, y, 1060, 5, dark)
      if (night) {
        for (const x of [68, 882]) column(x, 430)
        path('M-60 230 V-50H1030V230L891 230 C850 -42 143 -42 72 230Z', dark)
        path('M58 224 C128 -63 877 -65 900 229', null, base, 9)
        rect(-60, 421, 1080, 180, linear(0, 421, 0, 540, base, dark))
        for (let i = 0; i < 200; i++)
          rect(
            rand() * 980,
            425 + rand() * 134,
            rand() * 52,
            1 + rand() * 2,
            rand() > 0.85 ? '#f0b36555' : '#89a6b73b',
          )
        lamp(682, 136, 1)
        for (const x of [455, 752]) {
          line(x, 365, x - 4, 465, dark, 9)
          oval(x + 22, 399, 27, 20, null, 0, dark, 5)
        }
        for (const y of [348, 367, 386, 411]) {
          rect(428, y, 378, 15, '#543d36')
          rect(428, y, 378, 2, '#b78254')
          for (let i = 0; i < 28; i++)
            rect(432 + rand() * 314, y + rand() * 13, 16 + rand() * 36, 1, '#d5915544')
        }
      } else {
        rect(-40, 425, 1060, 150, linear(0, 425, 0, 535, '#d5ba94', '#826b54'))
        for (let i = 0; i < 10; i++) line(100 * i, 425, 162 * i - 240, 553, '#6148356b', 1.5)
        for (let x = 0; x < 1000; x += 35) rect(x, 395, 13, 30, base)
        column(84, 431)
        column(895, 432)
        leaves(92, 351, 1.12)
        leaves(874, 394, 0.64, -1)
      }
    } else if (room) {
      oval(341, 207, 133, 167, dark, 0, glint, 8)
      oval(341, 207, 118, 149, linear(222, 136, 435, 298, '#7d6560', '#fce1ba', '#997150'), 0, base, 5)
      for (let i = 0; i < 48; i++)
        oval(341 + 133 * Math.cos(i * 0.131), 207 + 167 * Math.sin(i * 0.131), 4, 8, glint, i * 0.131)
      path('M236 151L384 69 410 99 229 206 Z M230 234L437 123 443 137 230 252Z', '#fff6d03b')
      rect(132, 344, 417, 182, linear(141, 0, 526, 0, dark, base, dark))
      for (let i = 0; i < 3; i++) {
        rect(147, 361 + i * 51, 385, 41, '#492934')
        rect(151, 364 + i * 51, 377, 35, '#774537')
        for (const x of [207, 481]) oval(x, 381 + i * 51, 8, 6, glint)
      }
      rect(115, 336, 451, 15, dark)
      rect(115, 338, 451, 3, glint)
      for (let j = 0; j < 3; j++) {
        rect(172 + j * 35, 302 + j * 6, 24, 34 - j * 6, '#6c7470')
        rect(178 + j * 35, 295 + j * 6, 11, 8, glint)
      }
      curtain(975, -1)
    } else if (casino) {
      for (const x of [152, 801]) column(x, 414)
      for (const x of [399, 665]) {
        for (let j = -3; j <= 3; j++) {
          const h = 101 - Math.abs(j) * 8
          line(x, 9, x + j * 22, h, glint, 1)
          oval(x + j * 22, h, 2.8, 10, '#ffda9a')
          halo(x + j * 22, h, 27, '#ffac4880')
        }
        path('M' + (x - 70) + ' 75 q70 61 140 0', null, glint, 3)
      }
      oval(547, 366, 278, 81, '#192b30', 0, glint, 9)
      oval(547, 356, 257, 66, '#356259')
    }
  }
  if (layer === 'near') {
    if (room || casino) curtain(-12, 1)
    if (casino) {
      oval(766, 552, 444, 137, '#351e28', 0, '#af7149', 19)
      oval(766, 520, 444, 113, '#1e4845', 0, '#cd9b55', 6)
      for (let j = 0; j < 9; j++)
        for (let i = 0; i < 3 + (j % 4); i++)
          oval(
            533 + j * 41,
            451 - 4 * i + Math.sin(j * 4) * 14,
            19,
            6,
            ['#a74046', '#e2c89e', '#183338'][j % 3],
            0,
            '#dbaf78',
            1,
          )
    }
    if (night || bay) {
      leaves(-32, 49, 1.48)
      leaves(995, 116, bay ? 1.07 : 1.4, -1)
      leaves(-8, 498, 1.23)
      leaves(970, 487, 1.38, -1)
    }
    if (room) leaves(964, 495, 1.22, -1)
  }
}
