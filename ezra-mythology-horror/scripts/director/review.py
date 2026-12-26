"""Decode a CFR master, check every timestamp and generate review evidence."""

import argparse
import array
import hashlib
import json
import math
import os
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def run(*cmd):
    return subprocess.check_output(list(map(str, cmd)))


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def audit(a):
    v = a.video.resolve(strict=True)
    o = a.out.resolve()

    def ff(*opts):
        return run("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", v, *opts)

    def probe(*opts):
        return json.loads(run("ffprobe", "-v", "error", *opts, "-of", "json", v))

    streams = probe("-show_streams")["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    times = probe(
        "-select_streams", "v:0", "-show_entries", "frame=best_effort_timestamp_time"
    )["frames"]
    pts = [float(x["best_effort_timestamp_time"]) for x in times]
    if not pts:
        raise ValueError("没有可解码画面")
    o.mkdir(parents=True, exist_ok=False)
    issues = []
    warn = []
    rms = []
    changes = []
    fps = a.fps
    duration = a.frames / fps
    if len(pts) != a.frames or any(
        abs(t - i / fps) > 0.0001 for i, t in enumerate(pts)
    ):
        issues.append("帧数或时间戳异常")
    if (
        f"{video['width']}x{video['height']}" != a.size
        or Fraction(video["avg_frame_rate"]) != fps
    ):
        issues.append("画幅或帧率错误")
    if video["codec_name"] != a.codec or video["pix_fmt"] != a.pix_fmt:
        issues.append("编码或像素格式错误")
    if abs(float(video["duration"]) - duration) > 0.002:
        issues.append("时长不符")
    if not audio and not a.silent:
        issues.append("约定音轨缺失")
    if audio:
        if (
            abs(float(audio["duration"]) - duration) > 0.1
            or abs(float(audio.get("start_time", 0))) > 0.1
        ):
            issues.append("音频时长或偏移错误")
        pcm = array.array("h", ff("-vn", "-ac", 1, "-ar", 8000, "-f", "s16le", "-"))
        for i in range(0, len(pcm), 4000):
            w = pcm[i : i + 4000]
            rms.append(
                round(
                    10 * math.log10(max(1, sum(x * x for x in w) / len(w)) / 32768**2),
                    2,
                )
            )
        loud = max(rms, default=-99)
        if not a.silent and loud < -60:
            issues.append("未测得可听声音")
        if a.silent and loud >= -60:
            issues.append("静音版本含声音")
        if not a.silent and any(max(rms[i : i + 4]) < -45 for i in range(len(rms) - 3)):
            warn.append("检查至少两秒低电平")
    raw = ff(
        "-an",
        "-vf",
        "scale=96:54,format=gray",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    )
    step = 96 * 54
    prev = None
    still = 0
    dark = False
    if len(raw) != len(pts) * step:
        issues.append("解码帧数不符")
    for i in range(0, len(raw), step):
        frame = raw[i : i + step]
        k = i // step
        black = max(frame) < 12
        if black and not dark:
            warn.append(f"近黑画面起于帧 {k}")
        dark = black
        if prev is not None:
            d = sum(abs(x - y) for x, y in zip(frame, prev)) / step
            changes.append(round(d, 3))
            still = still + 1 if d < 0.09 else 0
            if still == 2 * fps:
                warn.append(f"持续低变化起于帧 {k - still}")
            if d > 35:
                warn.append(f"突变帧 {k}")
        prev = frame

    def sheet(ids, name):
        seq = sorted(set(ids))
        sel = "+".join(f"eq(n\\,{i})" for i in seq)
        ff(
            "-vf",
            f"select={sel},scale=384:-2,tile=4x{math.ceil(len(seq) / 4)}",
            "-frames:v",
            1,
            "-q:v",
            2,
            o / name,
        )

    sheet([round((len(pts) - 1) * i / 15) for i in range(16)], "overview.jpg")
    seen = set()
    for k in sorted({min(len(pts) - 1, round(t * fps)) for t in a.at}):
        start = max(0, min(k - 6, len(pts) - 12))
        if start not in seen:
            sheet(range(start, min(start + 12, len(pts))), f"motion-{start}.jpg")
            seen.add(start)
        ff("-vf", f"select=eq(n\\,{k})", "-frames:v", 1, o / f"frame-{k}.png")
    ev = {p.name: digest(p) for p in o.iterdir() if p.is_file()}
    report = {
        "video": os.path.relpath(v, o),
        "sha256": digest(v),
        "frames": len(pts),
        "fps": fps,
        "size": a.size,
        "codec": video["codec_name"],
        "pix_fmt": video["pix_fmt"],
        "audio": audio and audio["codec_name"],
        "silent": a.silent,
        "issues": issues,
        "warnings": warn,
        "rms_dbfs": rms,
        "change": changes,
        "evidence": ev,
    }
    (o / "media.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(len(pts), "frames", issues, warn)
    return int(bool(issues))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("video", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--size", default="1920x1080")
    p.add_argument("--silent", action="store_true")
    p.add_argument("--codec", default="h264")
    p.add_argument("--pix-fmt", default="yuv420p")
    p.add_argument("--at", type=float, nargs="+", required=True)
    a = p.parse_args()
    if min(a.frames, a.fps) < 1 or any(not 0 <= t < a.frames / a.fps for t in a.at):
        p.error("检查时刻越界")
    sys.exit(audit(a))
