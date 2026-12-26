"""Review a CFR export against its global timeline. Never assigns an art score."""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent

def need(ok, message):
    if not ok:
        raise ValueError(message)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def samples(t, start, count):
    fps = t['fps']
    stop = start + count
    need(type(fps) is int and fps>0 and 0<=start<stop<=t['frames'], '主轴范围错误')
    shots, ids, edge = {}, set(), 0
    for s in t['shots']:
        k, a, b = s['id'], s['start'], s['end']
        need(k and k not in ids and type(a) is int and type(b) is int and edge==a<b, '镜号重复或镜头断档')
        edge = b
        ids.add(k)
        if b<=start or a>=stop:
            continue
        left, right = max(start,a), min(stop,b)
        keys = {left,(left+right-1)//2,right-1}
        for cut in (a,b):
            for part in (-.2,-.1,0,.1,.2):
                keys.add(cut+round(fps*part))
        for f in s.get('keys',[]):
            need(type(f) is int and a<=f<b,'动作帧越镜')
            keys.add(f)
        if t.get('opening'):
            keys.update(f for f in [9*fps-1,9*fps,10*fps,10*fps+fps//2,11*fps-1,11*fps,11*fps+1] if a<=f<b)
        shots[k] = sorted(f for f in keys if start<=f<stop)
    need(edge==t['frames'] and shots,'主轴不完整')
    return shots

def collect(a):
    t=read(a.timeline)
    fps=t['fps']
    n=a.frames if a.frames is not None else t['frames']-a.start
    shots=samples(t,a.start,n)
    frames=sorted(set().union(*shots.values()))
    out=a.out
    out.mkdir(parents=True, exist_ok=False)
    video_hash=digest(a.video)
    timeline_hash=digest(a.timeline)
    def garden(script,*args):
        with (out/'garden.log').open('a') as log:
            subprocess.run(['node',TOOLS/script,*args],stdout=log,stderr=subprocess.STDOUT,check=True)
    garden('inspect.mjs','qa',a.video,'--timeline','none','--expect-size',a.size,
           '--expect-fps',str(fps),'--expect-duration',str(n/fps),'--audio',a.audio,'--out',out/'tech')
    actual=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames',
        '-show_entries','stream=nb_read_frames','-of','csv=p=0',a.video]))
    need(actual==n,'解码帧数与主轴不符')
    def ff(*args):
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-n',*args],check=True)
    selection='+'.join(f'eq(n\\,{f-a.start})' for f in frames)
    ff('-i',a.video,'-vf','select='+selection,'-fps_mode','passthrough','-q:v','2',
       '-start_number','0',out/'frame-%06d.jpg')
    ff('-start_number','0','-i',out/'frame-%06d.jpg','-vf','scale=320:-2,tile=4x5',
       '-q:v','2',out/'phone-%03d.jpg')
    if a.web:
        garden('render.mjs',a.web,'--size',a.size,'--fps',str(fps),'--determinism')
        garden('render.mjs',a.web,'--size',a.size,'--fps',str(fps),'--still',
               ','.join(str(f/fps) for f in frames),'--out',out/'web')
        ff('-pattern_type','glob','-i',out/'web/t_*.png','-start_number','0','-i',out/'frame-%06d.jpg',
           '-filter_complex','[0:v]scale=640:-2[l];[1:v]scale=640:-2[r];[l][r]hstack=shortest=1,tile=1x4',
           '-q:v','2',out/'pair-%03d.jpg')
    index={}
    for i,f in enumerate(frames):
        img=out/f'frame-{i:06d}.jpg'
        need(img.stat().st_size>0,'缺解码帧')
        target=out/f'f{f:07d}.jpg'
        img.rename(target)
        index[f]=target.name
    need(video_hash==digest(a.video) and timeline_hash==digest(a.timeline),'审片中版本已变')
    manifest=dict(video=video_hash,timeline=timeline_hash,start=a.start,count=n,shots=shots,
                  index=index,web=digest(a.web) if a.web else None,
                  files={str(f.relative_to(out)):digest(f) for f in out.rglob('*') if f.is_file()})
    form=dict(reviewer='',normal_speed='',small_screen='',preview_export='',shots=[
        dict(id=k,frames=fs,story='',art='',motion_cut='',status='PENDING') for k,fs in shots.items()])
    for name,data in [('manifest',manifest),('review',form)]:
        (out/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(len(shots),'镜',len(frames),'帧 · Garden 技术检查完成，美术待审',out/'review.json')

def verify(out,video_hash,timeline_hash=None):
    spec=read(out/'manifest.json')
    need(spec['video']==video_hash and (timeline_hash is None or spec['timeline']==timeline_hash),'Garden 版本不符')
    need(spec['shots'] and spec['files'] and 'garden.log' in spec['files'],'缺 Garden 证据')
    for name,h in spec['files'].items():
        f=(out/name).resolve()
        need(f.is_relative_to(out.resolve()) and digest(f)==h,'取证文件变化 '+name)
    review=read(out/'review.json')
    def note(v):
        return isinstance(v,str) and len(v.strip())>=4 and not re.search('待填|未测|未看|待审|待验|占位|不通过|需返修|PENDING|TODO',v,re.I)
    need(review['reviewer'].strip() and all(note(review[k]) for k in ('normal_speed','small_screen','preview_export')),'缺评阅者或实看片记录')
    need([r['id'] for r in review['shots']]==list(spec['shots']),'漏镜或错序')
    for row in review['shots']:
        k=row['id']
        need(row['frames']==spec['shots'][k] and row['frames'] and all(spec['index'][str(f)] in spec['files'] for f in row['frames']),'缺帧 '+k)
        need(row['status']=='PASS' and all(note(row[x]) for x in ('story','art','motion_cut')),k+' 叙事、美术或切点待复核')
    return spec

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('video','timeline','out'): p.add_argument(key,type=Path)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--frames',type=int)
    p.add_argument('--size',default='1920x1080')
    p.add_argument('--audio',choices=['required','none'])
    p.add_argument('--web',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    try:
        if a.check:
            result=verify(a.out,digest(a.video),digest(a.timeline))
            need(result['shots']==samples(read(a.timeline),result['start'],result['count']),'镜号或采样点不符')
            if a.web: need(digest(a.web)==result['web'],'网页版本变化')
            print('逐镜复核记录及版本齐全。艺术判断由看片人负责。')
        else:
            need(a.audio,'采集时需指定 --audio none 或 required')
            collect(a)
    except (ValueError,OSError,KeyError,TypeError,AttributeError,subprocess.CalledProcessError) as exc:
        sys.exit('BLOCKED '+str(exc))
