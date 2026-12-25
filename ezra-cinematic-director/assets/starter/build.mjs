import fs from 'node:fs'
import {build} from 'esbuild'
const js=(await build({entryPoints:['film.js'],write:false,bundle:true,legalComments:'inline',minify:true})).outputFiles[0].text
const sound=process.argv[2]
const src=sound?'data:audio/mp4;base64,'+fs.readFileSync(sound).toString('base64'):''
const html=fs.readFileSync('index.html','utf8').replace('/*BUNDLE*/',()=>js.replaceAll('</script','<\\/script')).replace('AUDIO_DATA',()=>src)
fs.writeFileSync('preview.html',html)
