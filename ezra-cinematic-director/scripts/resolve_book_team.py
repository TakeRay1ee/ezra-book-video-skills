"""Route one stage. No model calls, filesystem edits or app-to-app transmission."""
import argparse
import json
import os
from pathlib import Path

WRITE = 'ezra-screenwriting'
RESEARCH = 'ezra-content-research'
DIRECT = 'ezra-cinematic-director'
MYTH = 'ezra-mythology-horror'
GARDEN = 'motion-showreel'
NAMES = (WRITE, RESEARCH, DIRECT, MYTH, GARDEN)
PHASES = ('research','pitch','script','scenes','storyboard','stills','sample','production','review','general','maintenance')


def route(entry, stage, roots=None, standalone=False):
    raw=Path(entry).expanduser()
    name=raw.parent.name if raw.name=='SKILL.md' else raw.name
    if name not in NAMES or stage not in PHASES:
        raise ValueError('unknown entry or stage')
    if roots is None:
        roots=[Path(__file__).resolve().parents[2]]
        if raw.name=='SKILL.md':
            roots.append(raw.absolute().parent.parent)
        roots.extend([Path.home()/'.cc-switch/skills',
                      Path(os.getenv('CODEX_HOME',str(Path.home()/'.codex')))/'skills',
                      Path.home()/'.dsh/skills'])
    if stage in ('pitch','script','scenes','storyboard'):
        roles={WRITE:'Muse: content and written boards only'}
    elif stage=='research':
        roles={RESEARCH:'research only'}
    elif stage in ('stills','sample','production','review'):
        roles={MYTH:'free opening and mythology execution'} if name==MYTH else {}
        roles[DIRECT]='visual execution of approved material'
        roles[GARDEN]='render and inspect'
    else:
        roles={name:'current skill only'}
    if standalone:
        if name not in roles:
            raise ValueError('standalone skill does not own this stage')
        roles={name:roles[name]}
    found=[];missing=[]
    for role,action in roles.items():
        choices=[Path(r).expanduser().absolute()/role/'SKILL.md' for r in roots]
        p=next((x for x in choices if x.is_file() and os.access(x,os.R_OK)),None)
        if p is None:
            missing.append(role)
        else:
            found.append(dict(skill=role,skill_md=str(p),resolved=str(p.resolve()),action=action))
    return dict(entry=name,stage=stage,coordinator=next(iter(roles)),standalone=standalone,
                load_once=found,missing=missing,ready=not missing,
                series='myth' if name==MYTH else 'from project',
                note='Resolve only. For external Muse use the handoff document. No approval is implied.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--entry',required=True)
    p.add_argument('--stage',choices=PHASES,required=True)
    p.add_argument('--root',action='append')
    p.add_argument('--standalone',action='store_true')
    a=p.parse_args()
    try:
        out=route(a.entry,a.stage,a.root,a.standalone)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(out,ensure_ascii=False,indent=2))
    raise SystemExit(0 if out['ready'] else 2)
