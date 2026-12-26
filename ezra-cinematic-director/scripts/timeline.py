"""Validate the compact production timeline and derive a single SRT."""

import argparse
import hashlib
import json
import re
from pathlib import Path


def need(test, why):
    if not test:
        raise ValueError(why)


def layout(v):
    need(
        isinstance(v, dict)
        and set(v) <= {"x", "y", "align", "size", "spacing", "safe", "theme", "layer"},
        "未知排版参数",
    )
    for k, lo, hi in [
        ("x", 0, 1920),
        ("y", 0, 1080),
        ("size", 36, 240),
        ("spacing", 0, 36),
    ]:
        if k in v:
            need(type(v[k]) in (float, int) and lo <= v[k] <= hi, "排版数值越界 " + k)
    for k, choices in [
        ("align", ("left", "center", "right")),
        ("theme", ("serif", "sans")),
        ("layer", ("body", "label", "display")),
    ]:
        need(k not in v or v[k] in choices, "排版枚举错误 " + k)
    if "safe" in v:
        box = v["safe"]
        need(
            isinstance(box, list)
            and len(box) == 4
            and all(type(x) is int for x in box),
            "安全区格式",
        )
        l, t, r, b = box
        need(
            0 <= l < r <= 1920
            and 0 <= t < b <= 1080
            and l <= v.get("x", l) <= r
            and t <= v.get("y", t) <= b,
            "安全区越界",
        )


def derive(d):
    fps, n = d["fps"], d["frames"]
    need(all(type(x) is int and x > 0 for x in (fps, n)), "帧率和总帧数须为正整数")
    shots = {}
    edge = 0
    for s in d["shots"]:
        k, a, b = s["id"], s["start"], s["end"]
        need(
            isinstance(k, str)
            and k.strip()
            and k not in shots
            and type(a) is type(b) is int
            and a == edge < b <= n,
            "镜头 ID、边界或顺序错误",
        )
        shots[k] = (a, b)
        edge = b
    need(edge == n, "镜头未覆盖全片")

    def mark(row, text):
        m = row.get("mark")
        if m is None:
            return
        marks = m if isinstance(m, list) else [m]
        need(1 <= len(marks) <= 2, "重点词数量不合规")
        offset = 0
        for m in marks:
            need(
                isinstance(m, dict)
                and set(m) <= {"word", "line", "color", "delay"}
                and isinstance(m["word"], str)
                and m["word"],
                "强调参数或词序错误",
            )
            pos = text.find(m["word"], offset)
            need(pos >= 0, "关键词缺失或顺序错误")
            offset = pos + len(m["word"])
            delay = m.get("delay", 0.68)
            need(
                re.fullmatch("#[a-fA-F0-9]{6}", m.get("color", "#FFFFFF"))
                and type(delay) in [int, float]
                and 0.4 <= delay < float("inf")
                and type(m.get("line", False)) is bool,
                "颜色或白字时长不合规",
            )

    o = d.get("opening")
    if o is not None:
        need(
            n >= 10 * fps
            and all(
                isinstance(o[k], str) and o[k].strip()
                for k in ["title", "author", "focus"]
            ),
            "开幕不足十秒或缺必要文字",
        )
        need(
            set(o) <= {"focus", "mark", "author", "title", "badge", "center"}
            and isinstance(o.get("mark"), dict),
            "开幕需要一个重点词",
        )
        need(
            o.get("badge", "right") in ("left", "right")
            and type(o.get("center", 960)) is int
            and 380 <= o.get("center", 960) <= 1540,
            "开幕位置无效",
        )
        mark(o, o["focus"])

    def stamp(f):
        ms = (f * 2000 + fps) // (2 * fps)
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    blocks = []
    seen = set()
    edge = 0
    focus = False

    def put(a, e, text):
        blocks.append(f"{len(blocks) + 1}\n{stamp(a)} --> {stamp(e)}\n{text}\n\n")

    for r in d["lines"]:
        a, b, c, e = r["frames"]
        s, t = shots[r["shot"]]
        k = r["id"]
        text = r["text"]
        need(
            isinstance(k, str)
            and k.strip()
            and k not in seen
            and isinstance(text, str)
            and text.strip()
            and not any(x in text for x in "\r\n"),
            "重复句号、空句或隐式换行",
        )
        need(
            all(type(x) is int for x in [a, b, c, e])
            and s <= a < b < c < e <= t
            and edge <= a,
            "字幕越镜、重叠或区间错误",
        )
        if o:
            need(e <= 5 * fps or a >= 10 * fps, "阅读句侵入开幕标题区")
            if a >= 10 * fps and not focus:
                put(5 * fps, (79 * fps + 5) // 10, o["focus"])
                focus = True
        need(
            not set(r)
            - {"id", "shot", "frames", "text", "mark", "y", "second", "layout"},
            "不支持的行字段或字号变化",
        )
        layout(r.get("layout", {}))
        if "y" in r:
            layout({"y": r["y"]})
        mark(r, text)
        seen.add(k)
        edge = e
        if "second" in r:
            second = r["second"]
            line = second["text"]
            start, full = second["start"], second["full"]
            need(
                set(second) <= {"text", "start", "full", "mark", "layout"}
                and type(start) is type(full) is int
                and a <= start < full < c
                and isinstance(line, str)
                and line.strip()
                and not any(x in line for x in "\r\n"),
                "第二行文字或时序错误",
            )
            layout(second.get("layout", {}))
            mark(second, line)
            if start > a:
                put(a, start, text)
            put(start, e, text + "\n" + line)
        else:
            put(a, e, text)
    if o:
        need(any(r["frames"][0] < 5 * fps for r in d["lines"]), "开幕缺关系句")
    if o and not focus:
        put(5 * fps, (79 * fps + 5) // 10, o["focus"])
    return "".join(blocks).encode("utf-8")


def text_digest(d):
    """Preserve literal title, author and every reading interval apart from layout."""
    opening = d.get("opening")
    values = [
        d["fps"],
        d["frames"],
        [opening[k] for k in ("title", "author", "focus")] if opening else None,
    ]
    for line in d["lines"]:
        other = line.get("second")
        values.append(
            [
                line["id"],
                line["text"],
                line["frames"],
                [other[k] for k in ("text", "start", "full")] if other else None,
            ]
        )
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("plan", type=Path)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--srt", type=Path)
    g.add_argument("--check", type=Path)
    p.add_argument(
        "--text-sha256",
        help="Compare with a previously approved text and timing digest",
    )
    a = p.parse_args()
    try:
        data = json.loads(a.plan.read_text(encoding="utf-8"))
        result = derive(data)
        h = text_digest(data)
        if a.text_sha256 is not None:
            need(h == a.text_sha256, "文案、书名作者或阅读时间发生变化")
        print("text_sha256", h)
        if a.srt:
            with a.srt.open("xb") as out:
                out.write(result)
        if a.check:
            need(a.check.read_bytes() == result, "字幕与主轴不一致")
        print("OK", len(result), "SRT bytes")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        p.exit(1, "BLOCKED " + str(exc) + "\n")
