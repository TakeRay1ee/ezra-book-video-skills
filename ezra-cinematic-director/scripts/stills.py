"""Select Muse shots, resolve local guides once, then render checked stills through Garden."""
import re
import argparse, json, os, subprocess, sys, tempfile, shutil
from pathlib import Path
from handoff import validate, require, text
from check_visual_story import validate as validate_story
from resolve_book_team import route, DIRECT, MYTH, GARDEN

HERE = Path(__file__).resolve().parent
STYLES = {
    # Local library, Garden fallback, narrowly scoped purpose
    'depth': ('paper-lantern','paper-cut','布景开孔、遮挡、层间投影'),
    'paint': ('impasto','painterly','局部按材质遮罩铺色与受光刀痕'),
    'profile': ('shadow-puppet','shadow-puppet','侧影姿态和关节，不移植戏台纹样'),
    'memory': ('double-exposure',None,'在轮廓内呈现已有回忆，核对时层'),
    'gold': ('gilded-illumination','illuminated-manuscript','仅在有依据的金属上响应光源'),
    'glass': ('stained-glass','stained-glass','透色落在实际承影面'),
    'engrave': ('engraving','copperplate-engraving','物证的随形刻线'),
    'print': ('risograph','risograph-print','局部套印与负形'),
    'geometry-art': (None,'generative-geometry','形状阵列变化服务关系'),
    'line': (None,'one-line','连续线条与留白'),
}
TOOLS = {
    'space': ('design-taste-frontend/subskills/space','框景、视线轴与字区'),
    'macro': ('design-taste-frontend/subskills/objects','轮廓、接触点和局部细节'),
    'ui': ('frontend-design','UI 层级与版式'),
    'audit': ('impeccable','复审排字可读性与界面层级'),
    **{k: ('threejs-'+('postprocessing' if k=='post' else k),v) for k,v in {
        'fundamentals':'三维场景和相机','geometry':'几何结构','materials':'表面反射',
        'lighting':'灯光与承影','shaders':'自定义材质','post':'景深与合成',
        'textures':'贴图','performance':'性能瓶颈'}.items()}
}
def style_file(library, slug):
    require(isinstance(slug,str) and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug),
            '风格标识应为小写英文、数字与连字符')
    base=(library/'styles').resolve()
    path=(base/slug/'STYLE.md').resolve()
    require(path.is_relative_to(base), '风格路径越界')
    return path

def guides(series, needs, root=HERE.parents[1], library=None, styles=()):
    lib = library or Path(os.getenv('LEMO_LIB',Path.home()/'lemo-opuscar')).expanduser()
    team = route(MYTH if series=='myth' else DIRECT,'stills',[root])
    files, missing = {}, []
    def add(p, purpose):
        if not p.is_file():
            missing.append(str(p))
            return
        files.setdefault(str(p.resolve()),[]).append(purpose)
    for role in team['load_once']:
        add(Path(role['resolved']), role['action'])
    add(root/GARDEN/'references/ezra-cinema.md','Garden 的本地渲染接口')
    # Resolve both ways to request the same technique before loading any guide.
    requests={key:STYLES[key] for key in needs if key in STYLES}
    known={slug:key for key,(slug,_,_) in STYLES.items() if slug}
    for slug in styles:
        key=known.get(slug)
        if key:
            requests[key]=STYLES[key]
        else:
            requests[('custom',slug)]=(slug,None,'仅参考指定局部的构图、材质或光色，遵守项目绘制与文字约束')
    if {'paint','depth'}.intersection(requests):
        add(root/DIRECT/'assets/layers/cut-paint.mjs','Canvas 按需使用 sheet 或 paint')
    for n in dict.fromkeys(needs):
        if n in TOOLS:
            name,job = TOOLS[n]
            add(root/name/'SKILL.md',job)
    for slug,fallback,job in requests.values():
        if slug is not None:
            path=style_file(lib,slug)
            if path.is_file():
                add(path,job)
                continue
            link=f'https://github.com/lemomo-ai/lemo-opuscar/blob/main/styles/{slug}/STYLE.md'
            note='仅列 Garden 近似指南' if fallback else '需另选技法'
            missing.append(f'{slug} 未载入，{note}。单项参考 {link}')
        if fallback:
            add(root/GARDEN/'references/styles'/(fallback+'.md'),job)
    return dict(load_once=files,missing=team['missing']+missing)

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

def scene_context(doc,shots):
    wanted={q['scene'] for q in shots}
    return [s for s in doc['scenes'] if s['id'] in wanted]

def make(doc, ids, needs, styles=()):
    digest=validate(doc)
    shots=[q for q in doc['shots'] if not ids or q['id'] in ids]
    require(not ids or len(shots)==len(ids)==len(set(ids)),'镜号重复或不存在')
    return dict(project_id=doc['project_id'],version=doc['version'],series=doc['series'],
                handoff_sha256=digest,locked=doc.get('locked',[]),scenes=scene_context(doc,shots),
                **guides(doc['series'],needs,styles=styles),shots=[dict(q,moment='',frame=None,visible_groups=[]) for q in shots])

def check(doc,plan,timeline=None,story=None):
    digest=validate(doc,True,timeline)
    require(plan['handoff_sha256']==digest and all(plan[k]==doc[k] for k in ('project_id','version','series')),'图片计划与定稿版本不符')
    require(plan['locked']==doc.get('locked',[]),'禁改项被改动')
    shots=plan['shots']
    require(isinstance(shots,list) and shots,'空的出图范围')
    ids=[s['id'] for s in shots]
    expected=[s for s in doc['shots'] if s['id'] in ids]
    require([s['id'] for s in expected]==ids,'镜号无效、重复或次序变化')
    require(plan['scenes']==scene_context(doc,expected),'原场次或事件发生变化')
    if story is not None:
        require(story.get('schema_version')==2 and story.get('direction_version')==1,'需导演版 v2')
        require(story['project_id']==doc['project_id'],'技术分镜项目不符')
        require(story.get('handoff_sha256',digest)==digest,'技术分镜对应另一版定稿')
        for warning in validate_story(story,timeline): print(warning,file=sys.stderr)
        lookup={s['id']:s for s in story['shots']}
        require([s for s in lookup if s in ids]==ids,'技术镜号或次序不符')
        for q in expected:
            row=lookup[q['id']]
            require(all(row[k]==q[k] for k in ('discovery','caption_cue','cut_reason')),q['id']+' 发现、出字或切点偏离 Muse')
            if 'groups' in row:require(row['groups']==q['groups'],q['id']+' 技术分镜组号不符')
    times={}
    if timeline is not None:
        require(type(timeline['fps']) is int and timeline['fps']>0,'帧率无效')
        if doc['series']=='myth': require(timeline.get('opening') is None,'神话禁止书籍开场')
        times={s['id']:s for s in timeline['shots']}
    for shot,row in zip(expected,shots):
        sid=shot['id']
        require(all(row[k]==shot[k] for k in shot),sid+' 原分镜字段被改动')
        require(text(row['moment']),sid+' 缺选帧的可见状态')
        visible=row['visible_groups']
        require(isinstance(visible,list) and visible==[g for g in shot['groups'] if g in visible],sid+' 出字组越界、重复或乱序')
        f=row['frame']
        if timeline is None:
            require(f is None,sid+' 无主轴请用事件状态')
        else:
            t=times[sid]
            require(type(f) is int and 0<=f<timeline['frames'] and t['start']<=f<t['end'],sid+' 帧号越界')
            require(not visible,sid+' 定时版由主轴控制出字，visible_groups 应为空')
    return digest

def verify_timed(timeline,manifest):
    from visual_plan import expected_text,credit_issue
    expected=expected_text(timeline)
    for image in manifest['frames']:
        if image['noText']:continue
        f=image['frame']
        boxes=image['boxes']
        actual={b['id']:b['text'] for b in boxes}
        require(len(boxes)==len(actual) and actual==expected[f],f'第 {f} 帧字框与原稿不符')
        if timeline.get('opening') and manifest['size']=='1920x1080':
            issue=credit_issue(f,timeline['fps'],boxes)
            require(not issue,f'第 {f} 帧 {issue}')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('plan')
    a.add_argument('handoff')
    a.add_argument('--shot',action='append',default=[])
    a.add_argument('--need',action='append',choices=list(STYLES)+list(TOOLS),default=[])
    a.add_argument('--style',action='append',default=[],metavar='SLUG',help='按名引用一份本地 Lemo 风格指南，可重复，不联网')
    a.add_argument('--out',type=Path)
    b=sub.add_parser('render')
    for name in ('handoff','plan','page'): b.add_argument(name,type=Path)
    b.add_argument('--out',type=Path,required=True)
    b.add_argument('--story',type=Path)
    b.add_argument('--timeline',type=Path)
    b.add_argument('--size',default='1920x1080')
    b.add_argument('--with-text',action='store_true')
    args=p.parse_args()
    doc=read(args.handoff)
    if args.cmd=='plan':
        data=json.dumps(make(doc,args.shot,args.need,args.style),ensure_ascii=False,indent=2)
        if args.out:
            with args.out.open('x',encoding='utf-8') as stream:print(data,file=stream)
        else:print(data)
        print('仅提取分镜与指南位置，未确认、未渲染。',file=sys.stderr)
        return
    plan=read(args.plan)
    timeline=read(args.timeline) if args.timeline else None
    check(doc,plan,timeline,read(args.story) if args.story else None)
    require(args.page.is_file() and args.page.suffix.lower()=='.html','需要制作好的本地 HTML 页面')
    require(not args.out.exists(),'请使用新的输出目录')
    payload=dict(page=str(args.page.resolve()),out=str(args.out.resolve()),size=args.size,
                 withText=args.with_text,timeline=timeline,plan=plan,groups={g['id']:g['lines'] for g in doc['groups']})
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        dest=Path(temp).resolve()/'images'
        payload['out']=str(dest)
        subprocess.run(['node',str(HERE/'garden_stills.mjs')],input=json.dumps(payload),text=True,check=True,
                       timeout=max(600,len(plan['shots'])*120))
        manifest=read(dest/'manifest.json')
        if args.with_text and timeline is not None:
            verify_timed(timeline,manifest)
        if shutil.which('ffmpeg'):
            proofs=dest/'qa'
            proofs.mkdir()
            for q in manifest['frames']:
                if q['noText']:
                    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(dest/q['file']),
                        '-vf','scale=320:-1,format=gray','-frames:v','1',str(proofs/q['file'])],check=True)
        require(not args.out.exists(),'目标已存在，未覆盖')
        dest.rename(args.out)
    print(len(manifest['frames']),'张 PNG 已渲染，待实审',args.out)

if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,AttributeError,OSError,IndexError,subprocess.SubprocessError) as e:
        sys.exit('BLOCKED '+str(e))
