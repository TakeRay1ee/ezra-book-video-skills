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
            p.is_relative_to(base.resolve()) and digest(p) == a["sha256"],
            "源资产变化 " + a["id"],
        )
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
        for k, tenths in [("focus", 50), ("author", 55), ("title", 68)]:
            add(
                tenths * t["fps"] // 10 + 1,
                (79 * t["fps"] + 9) // 10 if k == "focus" else t["frames"],
                k,
                o[k],
            )
    return text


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
            zones = actual["regions"]
            need(
                isinstance(zones, dict) and type(actual["boxes"]) is list, "缺测量数据"
            )
            for area in zones.values():
                rect(area)
            if set(sh["protect"]) - zones.keys():
                problem(row, f, "保护区缺测")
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
