#!/usr/bin/env python3
"""Structure and cross-file checks for the shared book visual-story.json contract."""
import argparse,json,re,math
from pathlib import Path
MODES={"environment","object","symbol","phenomenon","character","graphic"}
EVIDENCE={"original","period_source","inference","visual_metaphor","concept"}
def need(ok,msg):
    if not ok: raise ValueError(msg)
def text(x): return isinstance(x,str) and bool(x.strip())
def string_list(x,nonempty=False):
    return isinstance(x,list) and (bool(x) or not nonempty) and all(text(v) for v in x) and len(x)==len(set(x))
def validate_people(story):
    rows=story.get("people")
    need(isinstance(rows,list),"v2 people must be array; empty permitted")
    result={}; aliases={}; colors=set()
    for row in rows:
        need(isinstance(row,dict) and text(row.get("id")) and text(row.get("name")),"invalid person registry")
        pid=row["id"]; color=row.get("color")
        need(pid not in result,"duplicate person ID "+pid)
        need(string_list(row.get("aliases"),False) and string_list(row.get("source_ids"),True),pid+": aliases/source_ids invalid")
        need(isinstance(color,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",color) and color.upper()!="#FFFFFF",pid+": nonwhite identity color required")
        need(color.upper() not in colors,pid+": shared identity color")
        colors.add(color.upper())
        for name in [row["name"],*row["aliases"]]:
            need(name not in aliases,"duplicate or ambiguous name/alias "+name)
            aliases[name]=pid
        result[pid]=row
    return result

def validate_name_marks(people,timeline):
    names={name:row["color"].upper() for row in people.values() for name in [row["name"],*row["aliases"]]}
    if not names: return
    pattern=re.compile("|".join(re.escape(n) for n in sorted(names,key=len,reverse=True)))
    def check(label,value,available):
        line=value["text"]; expected=[m.group() for m in pattern.finditer(line)]
        if not expected:return
        marks=value.get("mark",[])
        marks=marks if isinstance(marks,list) else [marks]
        actual=[]
        for m in marks:
            if isinstance(m,dict) and m.get("word") in names:
                word=m["word"]
                need(str(m.get("color","")).upper()==names[word],label+": wrong identity color for "+word)
                delay=m.get("delay",0.68)
                need(type(delay) in (int,float) and math.isfinite(delay) and delay>=0.4 and delay+0.4<=available,label+": insufficient white-entry/highlight reading time")
                actual.append(word)
        need(actual==expected,label+": missing/out-of-order name highlights: "+", ".join(expected))
    fps=timeline["fps"]
    opening=timeline.get("opening")
    if opening:
        check("opening focus",{"text":opening["focus"],"mark":opening.get("mark",[])},4.0)
    for cue in timeline.get("lines",[]):
        a,b,c,e=cue["frames"]
        check(cue["id"],cue,(c-a)/fps)
        if "second" in cue:
            second=cue["second"]
            check(cue["id"]+" second",second,(c-second["start"])/fps)


def validate(story,timeline=None,visual_plan=None):
    need(isinstance(story,dict) and story.get("schema_version") in (1,2),"visual-story schema_version must be 1 or 2")
    need(text(story.get("project_id")) and text(story.get("version")),"missing project/version")
    rows=story.get("shots");need(isinstance(rows,list) and rows,"shots required")
    ids=[]; prior=None; warnings=[]
    v2=story["schema_version"]==2
    if v2: people=validate_people(story); compositions={}; fingerprints={}
    for row in rows:
        need(isinstance(row,dict),"shot must be object")
        fields=("id","beat_id","mode","new_information","before","change","after","choice_reason","evidence_kind","signature","motion","transition")
        need(all(text(row.get(f)) for f in fields),"missing fields in "+str(row.get("id")))
        sid=row["id"];need(sid not in ids,"duplicate "+sid);ids.append(sid)
        need(row["mode"] in MODES,sid+": invalid mode")
        need(row["evidence_kind"] in EVIDENCE,sid+": invalid evidence kind")
        need(string_list(row.get("source_ids"),True),sid+": missing source IDs")
        need(string_list(row.get("visible_characters")),sid+": visible_characters must be distinct array (may be empty)")
        if row["mode"]=="character": need(row["visible_characters"],sid+": character mode without visible character")
        if row["motion"]=="hold": need(text(row.get("hold_reason")),sid+": hold needs narrative reason")
        if row["before"].strip()==row["after"].strip():
            need(row["motion"]=="hold" and text(row.get("hold_reason")),sid+": unchanged state requires intentional hold")
        if row["mode"]=="symbol": need(row["evidence_kind"]=="visual_metaphor",sid+": symbolic shot must be explicitly tagged as metaphor")
        if prior and prior["signature"]==row["signature"]:
            need(text(row.get("repeat_reason")),sid+": repeated composition must explain changed meaning")
            need(prior["after"]!=row["after"],sid+": repeated composition does not change result")
            warnings.append(sid+": repeated signature; inspect actual shot")
        if v2:
            if story.get("direction_version")==1:
                for key in ("audience_before","discovery","caption_cue","cut_reason","material_light"):
                    value=row.get(key)
                    need(text(value) and value.strip().strip("。").lower() not in {"无","待填","待定","略","todo","n/a"},sid+": missing "+key)
                need(row["audience_before"].strip()!=row["discovery"].strip(),sid+": describe the change in knowledge or attention")
                need(row["transition"].strip()!=row["cut_reason"].strip(),sid+": explain why the cut belongs here")
            design=row.get("scene_design")
            required=("setting","viewpoint","focus","foreground","midground","background","light","palette","composition_id","variation")
            need(isinstance(design,dict) and all(text(design.get(k)) for k in required),sid+": incomplete scene_design")
            if any(design[k].strip().lower() in ("n/a","none","无","不适用") for k in ("foreground","midground","background")):
                need(text(design.get("minimal_reason")),sid+": minimal scene requires reason")
            need(set(row["visible_characters"])<=set(people),sid+": unknown visible character")
            if row["visible_characters"]:
                need(text(row.get("non_character_alternative")) and text(row.get("character_necessity")),sid+": explain alternate visual and why visible characters are necessary")
            fp=tuple(design[k].strip().casefold() for k in ("setting","viewpoint","focus"))
            keys=((compositions,"id:"+design["composition_id"].strip()),(compositions,"signature:"+row["signature"].strip()),(fingerprints,fp))
            for lookup,key in keys:
                if key in lookup:
                    old=lookup[key]
                    need(text(row.get("repeat_reason")),sid+": repeated composition from "+old["id"]+" needs a narrative reason")
                    need(old["after"].strip()!=row["after"].strip() and old["new_information"].strip()!=row["new_information"].strip(),sid+": repeated view without changed result/information")
                    msg=sid+": repeated view from "+old["id"]+"; inspect real frames"
                    if msg not in warnings: warnings.append(msg)
                lookup[key]=row
        prior=row
    if timeline is not None:
        if v2: validate_name_marks(people,timeline)
        need(ids==[s["id"] for s in timeline["shots"]],"timeline shot ids/order/coverage mismatch")
    if visual_plan is not None:
        need(story["project_id"]==visual_plan.get("project_id"),"project_id mismatch")
        planrows=visual_plan["shots"];need(ids==[s["id"] for s in planrows],"visual-plan shot ids/order/coverage mismatch")
        wear={w["id"]:w["character"] for w in visual_plan["costumes"]}
        for row,plan in zip(rows,planrows):
            chars={wear[k] for k in plan["costumes"]}
            need(chars==set(row["visible_characters"]),row["id"]+": rendered character/costume plan mismatch")
    return warnings
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("story");p.add_argument("--timeline");p.add_argument("--visual-plan");p.add_argument("--directed",action="store_true");a=p.parse_args()
    def load(f): return json.loads(Path(f).read_text(encoding="utf-8")) if f else None
    try:
        story=load(a.story)
        if a.directed:
            need(story.get("schema_version")==2 and story.get("direction_version")==1,"需逐镜叙事版 v2 + direction_version=1")
        warnings=validate(story,load(a.timeline),load(a.visual_plan))
    except (ValueError,KeyError,TypeError,OSError) as e:
        print("FAIL:",e);return 1
    print("PASS: visual-story structural/name-mark checks only; actual art approval remains separate.")
    for w in warnings: print("WARN:",w)
    return 0
if __name__=="__main__": raise SystemExit(main())
