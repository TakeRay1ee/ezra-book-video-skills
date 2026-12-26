import fs from 'node:fs'
import { build } from 'esbuild'
import { createHash } from 'node:crypto'
const args = process.argv.slice(2)
const legacy = args.includes('--legacy')
const debug = legacy || args.includes('--debug'),
  prefix = debug ? 'debug/' : ''
const source = legacy
  ? {
      stdin: {
        contents: fs
          .readFileSync('debug/film.js', 'utf8')
          .replace('./timeline.json', '../timeline.json'),
        resolveDir: process.cwd() + '/debug',
      },
    }
  : { entryPoints: [prefix + 'film.js'] }
const sound = args.find((x) => !x.startsWith('--'))
const sha = (file) => createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const inputs = debug ? {} : { timeline: sha('timeline.json'), plan: sha('visual-plan.json') }
if (!debug) {
  for (const a of JSON.parse(fs.readFileSync('visual-plan.json', 'utf8')).assets)
    if (sha(a.file) !== a.sha256) throw Error('源资产有改动，请复查并更新视觉计划 ' + a.file)
}
const js = (
  await build({
    ...source,
    write: false,
    bundle: true,
    legalComments: 'inline',
    minify: true,
    define: { SOURCE_DIGESTS: JSON.stringify(inputs) },
  })
).outputFiles[0].text
const src = sound ? 'data:audio/mp4;base64,' + fs.readFileSync(sound).toString('base64') : ''
const html = fs
  .readFileSync(prefix + 'index.html', 'utf8')
  .replace('/*BUNDLE*/', () => js.replaceAll('</script', '<\\/script'))
  .replace('AUDIO_DATA', () => src)
fs.writeFileSync(debug ? 'debug.html' : 'preview.html', html)
