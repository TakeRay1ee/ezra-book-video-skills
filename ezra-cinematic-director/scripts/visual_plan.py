"""V2 production plan and renderer contract. Coordinates are 1920×1080 design pixels."""

import json
import math
import re
from collections import defaultdict
from pathlib import Path

from review import digest
from timeline import derive, need

VISUAL = [
    "人物造型与身份",
    "衣装丰富度与材质",
    "环境世界与细节",
    "光色与画面统一",
    "电影构图、视差与信息",
    "UI 与可读性",
]


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def present(x):
    return isinstance(x, str) and bool(x.strip())


def fields(row, *names):
    need(
        isinstance(row, dict) and all(present(row.get(k)) for k in names),
        "字段缺失 " + str(names),
    )


def unique(rows, *names):
    need(type(rows) is list, "需要数组")
    by_id = {}
    for row in rows:
        fields(row, "id", *names)
        need(row["id"] not in by_id, "重复 ID " + row["id"])
        by_id[row["id"]] = row
    return by_id


def strings(seq):
    return (
        type(seq) is list and all(present(x) for x in seq) and len(seq) == len(set(seq))
    )


def color(value):
    return isinstance(value, str) and re.fullmatch("#[a-fA-F0-9]{6}", value)


def validate(plan, timeline, base):
    derive(timeline)
    need(plan["schema_version"] == 2, "视觉计划需要 v2")
    fields(plan, "project_id", "version", "art_direction", "reference")
    assets = unique(plan["assets"], "file", "sha256")
    for a in assets.values():
        p = (base / a["file"]).resolve(strict=True)
        need(
            (p.is_relative_to(base.resolve()) or (a["file"] == "../ink-wash/fusion.mjs" and p == base.resolve().parent / "ink-wash/fusion.mjs")) and digest(p) == a["sha256"],
            "源资产变化 " + a["id"],
        )
    if "visualStyle" in plan:
        style = plan["visualStyle"]
        fields(style, "medium", "identity", "depth", "lighting")
        need(type(style["painterly"]) is bool, "painterly 需要布尔值")
        need(strings(style["negative"]) and style["negative"], "缺负面约束")
        need(strings(style["materials"]) and style["materials"], "缺局部材质类别")
    trans = unique(plan.get("transitions", []), "from", "to", "kind", "motif", "reason")
    seq = timeline["shots"]
    by_shot = {r["id"]:i for i,r in enumerate(seq)}
    seen = set()
    for tr in trans.values():
        need(tr["kind"] in ("floral", "watercolor", "curtain"), "未知艺术转场")
        need(tr["to"] in by_shot and tr["from"] in by_shot, "未知转场镜号")
        i = by_shot[tr["to"]]
        need(i > 0 and seq[i-1]["id"] == tr["from"] and tr["to"] not in seen, "转场必须相邻且不重复")
        seen.add(tr["to"])
        n = tr["frames"]
        need(type(n) is int and 2 <= n <= min(3*timeline["fps"],seq[i]["end"]-seq[i]["start"]), "转场持续帧数无效")
        need(not timeline.get("opening") or seq[i]["start"] >= 11*timeline["fps"], "转场不得打断题名归位")
        need(strings(tr["palette"]) and len(tr["palette"]) == 3 and all(map(color,tr["palette"])), "转场三色板无效")
        if "origin" in tr:
            need(type(tr["origin"]) is list and len(tr["origin"]) == 2 and all(type(v) in (int,float) and 0 <= v <= 1 for v in tr["origin"]), "水彩起点无效")
    people = unique(
        plan["characters"],
        "identity",
        "face_profile",
        "body_profile",
        "hair_family",
        "asset",
    )
    wear = unique(
        plan["costumes"],
        "character",
        "scene",
        "main",
        "accent",
        "cut",
        "material",
        "asset",
    )
    scenes = unique(plan["scenes"], "asset", "light")
    for item in [*people.values(), *wear.values(), *scenes.values()]:
        need(item["asset"] in assets, "未声明的资产 " + item["asset"])
    for r in wear.values():
        need(
            r["character"] in people
            and r["scene"] in scenes
            and color(r["main"])
            and color(r["accent"]),
            "衣装绑定或颜色错误",
        )
    for r in scenes.values():
        need(
            strings(r["palette"]) and r["palette"] and all(map(color, r["palette"])),
            "场景色板无效",
        )
        need(
            strings(r["layers"]) and strings(r["details"]) and r["layers"],
            "层或陈设无效",
        )
        if len(r["layers"]) < 3 or not r["details"]:
            fields(r, "exception")
        for k in ("continuity", "exception"):
            if k in r:
                fields(r, k)
    shots = unique(plan["shots"], "scene", "shot_size")
    need(list(shots) == [s["id"] for s in timeline["shots"]], "镜号、顺序或覆盖错误")
    for s in timeline["shots"]:
        r = shots[s["id"]]
        need(
            r["scene"] in scenes
            and all(strings(r[k]) for k in ("costumes", "protect", "props")),
            "镜头绑定错误",
        )
        need(
            type(r["keys"]) is list
            and all(type(k) is int and s["start"] <= k < s["end"] for k in r["keys"]),
            "动作帧越界",
        )
        need(
            all(k in wear and wear[k]["scene"] == r["scene"] for k in r["costumes"]),
            "镜头引用了其他场的衣装",
        )
        chars = [wear[w]["character"] for w in r["costumes"]]
        need(len(set(chars)) == len(chars), "同角色重复入镜")
        for k in ("layout", "exception"):
            if k in r:
                fields(r, k)
        if "poses" in r:
            need(
                isinstance(r["poses"], list) and len(r["poses"]) == len(chars),
                "姿态与角色数不符",
            )
        for pose in r.get("poses", []) + ([r["pose"]] if "pose" in r else []):
            need(
                type(pose) is list
                and len(pose) == 3
                and all(type(x) in (float, int) and math.isfinite(x) for x in pose)
                and pose[2] > 0,
                "姿态坐标或缩放错误",
            )
        if chars:
            need(r["protect"] or present(r.get("exception")), "缺角色保护区或画外说明")
    story_file = base / "visual-story.json"
    if story_file.is_file():
        from check_visual_story import validate as validate_visual_story
        validate_visual_story(load(story_file), timeline, plan)
    return shots, scenes, wear


def intervals(timeline, shots, start, n):
    need(
        type(start) is int and 0 <= start < start + n <= timeline["frames"],
        "取段超出主轴",
    )
    for sh in timeline["shots"]:
        a = max(start, sh["start"])
        b = min(start + n, sh["end"])
        if a >= b:
            continue
        s = shots[sh["id"]]
        mid = (a + b - 1) // 2
        keys = sorted({a, mid, b - 1, *[f for f in s["keys"] if a <= f < b]})
        if timeline.get("opening"):
            fps=timeline["fps"]
            keys=sorted(set(keys)|{k for k in (9*fps-1,9*fps,10*fps,10*fps+fps//2,11*fps-1,11*fps,11*fps+1) if a<=k<b})
        yield {
            "id": sh["id"],
            "scene": s["scene"],
            "start": a,
            "end": b,
            "mid": mid,
            "frames": keys,
            "shot_size": s["shot_size"],
            "props": s["props"],
            "costumes": s["costumes"],
        }


def rect(b):
    need(
        type(b) is list
        and len(b) == 4
        and all(type(x) in (int, float) and math.isfinite(x) for x in b)
        and b[0] < b[2]
        and b[1] < b[3],
        "无效矩形",
    )
    return b


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def expected_text(t):
    text = defaultdict(dict)

    def add(start, end, key, value):
        for f in range(start, end):
            text[f][key] = value

    for r in t["lines"]:
        a, _, _, e = r["frames"]
        add(a + 1, e, r["id"], r["text"])
        if "second" in r:
            u = r["second"]
            add(u["start"] + 1, e, r["id"] + ".2", u["text"])
    if o := t.get("opening"):
        fps=t["fps"]
        add(5*fps+1,9*fps,"focus",o["focus"])
        for k in ("title","author"):
            add(9*fps,t["frames"],k,o[k])
    return text


def credit_issue(frame, fps, boxes):
    """Measure ink in 1920x1080 design coordinates, without trying to score the artwork."""
    if frame < 9*fps:
        return None
    credits = [b for b in boxes if b["id"] in ("title","author")]
    if len(credits)!=2 or len({b["id"] for b in credits})!=2:
        return "书名或作者缺失、重影"
    u=.5-.5*math.cos(math.pi*min(1,max(0,frame/fps-10)))
    for b in credits:
        l,y,r,h=rect(b["box"])
        title=b["id"]=="title"
        if b.get("opacity")!=1:
            return "题名透明度不足或未测"
        if frame<=10*fps:
            if abs((l+r)/2-960)>65 or r-l<(min(1200,290*len(b["text"])) if title else min(900,100*len(b["text"]))):
                return "全屏题名过小或偏移"
        if frame>=11*fps and (l<940 or not 1740<=r<=1872 or h>210):
            return "右上角标未落稳"
        target=(425 if title else 802)*(1-u)+(76 if title else 145)*u
        if abs((y+h)/2-target)>max(38,(h-y)*.24):
            return "题名缩移偏离连续路径"
    return None


def analyze(t, plan, base, start, n, trace=None):
    shots, scenes, wear = validate(plan, t, base)
    coverage = list(intervals(t, shots, start, n))
    flags, warnings = [], []
    groups = defaultdict(list)
    by_id = {s["id"]: s for s in coverage}

    def record(dst, sh, f, reason, assets):
        dst.append(
            {"shot": sh, "frame": f, "end": f + 1, "reason": reason, "assets": assets}
        )

    for row in coverage:
        sh = row["id"]
        s = scenes[row["scene"]]
        row.update(
            layers=s["layers"],
            palette=s["palette"],
            people=[wear[k]["character"] for k in row["costumes"]],
        )
        if s.get("continuity") or s.get("exception") or shots[sh].get("exception"):
            continue
        for k in ("palette", "layers"):
            groups[(k, tuple(s[k]))].append(sh)
        for wid in row["costumes"]:
            w = wear[wid]
            groups[
                ("costume", w["character"], w["cut"], w["material"], w["main"].lower())
            ].append(sh)
    for key, seq in groups.items():
        if len({by_id[k]["scene"] for k in seq}) > 1:
            record(
                warnings,
                seq[-1],
                by_id[seq[-1]]["start"],
                "跨场重复 " + key[0] + " " + ", ".join(seq),
                seq,
            )
    if trace is None:
        return coverage, flags, warnings
    need(
        trace["schema_version"] == 2
        and len(trace["frames"]) == n
        and start == trace["start"],
        "测量帧数或起点错误",
    )
    expected = expected_text(t)
    transitions = {r["to"]:r for r in plan.get("transitions",[])}
    shot_start = {r["id"]:r["start"] for r in t["shots"]}
    safe = {}
    for line in t["lines"]:
        safe[line["id"]] = line.get("layout", {}).get("safe", [48, 24, 1872, 1056])
        if "second" in line:
            safe[line["id"] + ".2"] = (
                line["second"].get("layout", {}).get("safe", safe[line["id"]])
            )
    latest = {}

    def problem(row, f, why):
        k = (row["id"], why)
        if k in latest and latest[k]["end"] == f:
            latest[k]["end"] += 1
        else:
            record(
                flags,
                row["id"],
                f,
                why,
                [row["scene"], *row["costumes"], *row["props"]],
            )
            latest[k] = flags[-1]

    for row in coverage:
        sh = shots[row["id"]]
        for f in range(row["start"], row["end"]):
            actual = trace["frames"][f - start]
            need(
                actual["frame"] == f and actual["shot"] == row["id"], "测量帧缺失或错镜"
            )
            for k in ["scene", "costumes", "people", "layers"]:
                if actual[k] != row[k]:
                    problem(row, f, "渲染与计划不符 " + k)
            if f == row["mid"]:
                row["visibility"] = actual.get("layerPixels", "NOT_TESTED")
                row["subject_height_estimate"] = actual.get("subjectHeight")
                if isinstance(row["visibility"], dict):
                    for name in ["far", "mid", "near"] + (
                        ["people"] if row["people"] else []
                    ):
                        count = row["visibility"].get(name)
                        need(
                            type(count) is int and 0 <= count <= 1920 * 1080,
                            "图层测量无效",
                        )
                        if not count:
                            record(
                                warnings,
                                row["id"],
                                f,
                                "合成中不可见 " + name,
                                [row["scene"]],
                            )
            tr = transitions.get(row["id"])
            progress = f - shot_start[row["id"]]
            if tr and progress < tr["frames"]:
                measured = actual.get("transition", {})
                if (measured.get("id") != tr["id"] or measured.get("kind") != tr["kind"]
                    or type(measured.get("progress")) not in (int,float)
                    or not math.isclose(measured["progress"],progress/(tr["frames"]-1),abs_tol=1e-8)):
                    problem(row,f,"转场实际进度与配置不符")
            elif actual.get("transition"):
                problem(row,f,"未配置的转场")
            zones = actual["regions"]
            need(
                isinstance(zones, dict) and type(actual["boxes"]) is list, "缺测量数据"
            )
            for area in zones.values():
                rect(area)
            if set(sh["protect"]) - zones.keys():
                problem(row, f, "保护区缺测")
            if t.get("opening"):
                why=credit_issue(f,t["fps"],actual["boxes"])
                if why: problem(row,f,why)
            if {b["id"]: b["text"] for b in actual["boxes"]} != expected[f]:
                problem(row, f, "文字或时序偏离主轴")
            for i, b in enumerate(actual["boxes"]):
                l, y, r, h = rect(b["box"])
                L, Y, R, H = rect(b["safe"])
                if b["safe"] != safe.get(b["id"], [48, 24, 1872, 1056]):
                    problem(row, f, "安全区与主轴不符 " + b["id"])
                if not (0 <= L <= l < r <= R <= 1920 and 0 <= Y <= y < h <= H <= 1080):
                    problem(row, f, "文字越界 " + b["id"])
                for k, area in zones.items():
                    # Opaque credit artwork hides the underlying set and its protection zones.
                    if b["id"] in ("title","author") and t.get("opening") and 9*t["fps"] <= f <= 10.56*t["fps"]:
                        continue
                    if overlaps(b["box"], rect(area)):
                        problem(row, f, b["id"] + " 遮挡 " + k)
                for q in actual["boxes"][:i]:
                    if overlaps(b["box"], q["box"]):
                        problem(row, f, b["id"] + " 文字相撞 " + q["id"])
    return coverage, flags, warnings


if __name__ == "__main__":
    import sys

    try:
        p, t = map(Path, sys.argv[1:])
        validate(load(p), load(t), p.resolve().parent)
        print("OK visual-plan v2")
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as e:
        sys.exit("BLOCKED " + str(e))
