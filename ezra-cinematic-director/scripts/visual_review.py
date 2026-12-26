"""Collect visual evidence for one cut. Automated checks never award art scores."""

import argparse
import json
import math
import os
import subprocess
from pathlib import Path

from review import digest
from timeline import need
from visual_plan import VISUAL, analyze, load


def file_ref(path, root):
    return {
        "file": os.path.relpath(path.resolve(), root.resolve()),
        "sha256": digest(path),
    }


def verify(root, ref):
    path = (root / ref["file"]).resolve(strict=True)
    need(digest(path) == ref["sha256"], "输入或证据变化 " + path.name)
    return path


def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def ff(*args):
    return subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", *map(str, args)]
    )


def measure(inputs, root, media):
    files = {k: verify(root, v) for k, v in inputs.items()}
    t, p = load(files["timeline"]), load(files["plan"])
    need(media["fps"] == t["fps"], "帧率与主轴不符")
    video = (root / media["video"]).resolve(strict=True)
    need(media["sha256"] == digest(video), "视频变化")
    trace = None
    start = 0
    if "trace" in files:
        trace = load(files["trace"])
        need(
            trace["sha256"] == media["sha256"]
            and all(
                trace["sources"][k] == inputs[k]["sha256"] for k in ["plan", "timeline"]
            ),
            "渲染测量版本不符",
        )
        start = trace["start"]
    else:
        need(media["frames"] == t["frames"], "取段须提供起点与渲染记录")
    rows, flags, warnings = analyze(
        t, p, files["plan"].parent, start, media["frames"], trace
    )
    boards = {}
    if trace:
        for r in rows:
            for layer in ["far", "mid", "near", "clean"] + (
                ["people"] if r["people"] else []
            ):
                file = f"{layer}-{r['mid']}.png"
                if file not in trace["boards"]:
                    continue
                img = files["trace"].parent / file
                need(digest(img) == trace["boards"][file], "分层证据已变 " + file)
                boards[file] = file_ref(img, root)
    return t, start, rows, flags, warnings, boards


def sheets(source, out, ids, prefix=""):
    # Decode selected frames once. Keep the contact sheets small even on long films.
    sel = "+".join(f"eq(n\\,{j})" for j in ids)
    ff(
        "-i",
        source,
        "-vf",
        "select=" + sel + ",scale=640:-2",
        "-fps_mode",
        "passthrough",
        "-q:v",
        2,
        "-start_number",
        0,
        out / (prefix + "%06d.jpg"),
    )
    return [out / (prefix + f"{j:06d}.jpg") for j in range(len(ids))]


def tile(out, pattern, count, name, width, gray=False):
    pages = []
    for a in range(0, count, 24):
        target = out / (name + ("" if a == 0 else f"-{a // 24 + 1}") + ".jpg")
        number = min(24, count - a)
        cols = next((x for x in [4, 3, 2] if number % x == 0), min(4, number))
        vf = (
            f"scale={width}:-2,"
            + ("format=gray," if gray else "")
            + f"tile={cols}x{math.ceil(number / cols)}:nb_frames={number}:color=0x191e28"
        )
        ff(
            "-start_number",
            a,
            "-i",
            out / pattern,
            "-vf",
            vf,
            "-frames:v",
            1,
            "-q:v",
            2,
            target,
        )
        pages.append(target)
    return pages


def compare(source, fps, ids, dest):
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=duration",
                "-of",
                "json",
                str(source),
            ]
        )
    )
    need(float(probe["streams"][0]["duration"]) > ids[-1] / fps, "前版不足同秒范围")
    # Match by presentation time even when the previous clip used a different fps.
    expr = "+".join(f"eq(n\\,{j})" for j in ids)
    ff(
        "-i",
        source,
        "-vf",
        f"fps={fps},select={expr},scale=640:-2",
        "-fps_mode",
        "passthrough",
        "-q:v",
        2,
        "-start_number",
        0,
        dest / "previous-%06d.jpg",
    )
    ff(
        "-start_number",
        0,
        "-i",
        dest / "previous-%06d.jpg",
        "-start_number",
        0,
        "-i",
        dest / "sample-%06d.jpg",
        "-filter_complex",
        "hstack=shortest=1",
        "-q:v",
        2,
        "-start_number",
        0,
        dest / "pair-%06d.jpg",
    )
    need((dest / f"pair-{len(ids) - 1:06d}.jpg").exists(), "前版对照不完整")
    return tile(dest, "pair-%06d.jpg", len(ids), "compare", 640)


def main(a):
    root = a.review.resolve()
    media = load(root / "media.json")
    video = (root / media["video"]).resolve()
    inputs = {
        k: file_ref(v, root)
        for k, v in {
            "timeline": a.timeline,
            "plan": a.plan,
            "trace": a.trace,
            "previous": a.previous,
        }.items()
        if v
    }
    t, start, rows, flags, warnings, boards = measure(inputs, root, media)
    out = root / "visual"
    out.mkdir()
    ids = sorted({f - start for r in rows for f in r["frames"]})
    samples = sheets(video, out, ids, "sample-")
    pages = []
    for name, size in [("visual-contact", 640), ("mobile-320", 320), ("gray", 320)]:
        pages += tile(out, "sample-%06d.jpg", len(ids), name, size, name == "gray")
    if a.previous:
        pages += compare(a.previous, t["fps"], ids, out)
    for l in ["clean", "people", "far", "mid", "near"]:
        images = [
            verify(root, boards[k])
            for r in rows
            if (k := f"{l}-{r['mid']}.png") in boards
        ]
        if images:
            for i, img in enumerate(images):
                os.symlink(os.path.relpath(img, out), out / f"{l}-{i:06d}.png")
            pages += tile(out, l + "-%06d.png", len(images), l, 480)
    # A small grayscale fingerprint warns about repeated framing. No scoring.
    raw = ff(
        "-i",
        out / "sample-%06d.jpg",
        "-vf",
        "scale=16:9,format=gray",
        "-f",
        "rawvideo",
        "-",
    )
    mids = []
    for row in rows:
        j = ids.index(row["mid"] - start)
        b = raw[j * 144 : (j + 1) * 144]
        for prev, data in mids:
            if sum(abs(x - y) for x, y in zip(data, b)) < 144 * 5:
                warnings.append(
                    {
                        "shot": row["id"],
                        "frame": row["mid"],
                        "end": row["mid"] + 1,
                        "reason": "疑似同构图 " + prev,
                        "assets": [row["scene"]],
                    }
                )
                break
        mids.append((row["id"], b))
    missing = not a.trace or any(
        not isinstance(r.get("visibility"), dict)
        or any(
            f"{layer}-{r['mid']}.png" not in boards
            for layer in ["clean", "far", "mid", "near"]
            + (["people"] if r["people"] else [])
        )
        for r in rows
    )
    status = "NEEDS_FIX" if flags else ("NOT_TESTED" if missing else "PASS")
    total = media["frames"]
    result = {
        "schema_version": 2,
        "scope": a.scope,
        "sha256": media["sha256"],
        "media_sha256": digest(root / "media.json"),
        "inputs": inputs,
        "coverage": rows,
        "boards": boards,
        "measurements": status,
        "flags": flags,
        "warnings": warnings,
        "samples": [
            {"frame": k + start, "second": round(k / media["fps"], 6), "file": p.name}
            for k, p in zip(ids, samples)
        ],
        "metrics": {
            "cuts": len(rows) - 1,
            "longest_shot_seconds": max(r["end"] - r["start"] for r in rows)
            / media["fps"],
            "character_frames": {
                key: sum(r["end"] - r["start"] for r in rows if key in r["people"])
                for key in sorted({key for r in rows for key in r["people"]})
            },
            "frames": total,
        },
        "evidence": {p.name: digest(p) for p in samples + pages},
        "art": "NOT_TESTED",
    }
    save(root / "visual-review.json", result)
    form = {
        "schema_version": 2,
        "scope": a.scope,
        "sha256": media["sha256"],
        "review_sha256": digest(root / "visual-review.json"),
        "reviewer": "",
        "playback": "NOT_TESTED",
        "audio": "NOT_TESTED",
        "red_flags": [],
        "warnings": ["" for _ in warnings],
        "shots": [
            {
                "id": r["id"],
                "frame": r["mid"],
                "status": "NOT_TESTED",
                "observation": "",
            }
            for r in rows
        ],
        "scores": {
            k: {
                "status": "NOT_TESTED",
                "score": None,
                "reason": "",
                "frame": None,
                "evidence": "",
                "comparison": "",
                "independent": "",
            }
            for k in VISUAL
        },
    }
    save(root / "art-review.json", form)
    print(
        len(rows),
        "shots",
        len(ids),
        "frames sampled | renderer:",
        status,
        "| flags",
        flags,
        "| warnings",
        warnings,
        "| art: NOT_TESTED",
    )
    return int(bool(flags or media["issues"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ["review", "timeline", "plan"]:
        p.add_argument(k, type=Path)
    p.add_argument("--scope", required=True)
    p.add_argument("--trace", type=Path)
    p.add_argument("--previous", type=Path)
    try:
        raise SystemExit(main(p.parse_args()))
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        OSError,
        AttributeError,
        subprocess.CalledProcessError,
    ) as e:
        p.exit(1, f"BLOCKED {e}\n")
